from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps, JpegImagePlugin

from batchpack.core.checks import checked_image
from batchpack.core.encoding import apply_quality_params, preserve_jpeg_quality
from batchpack.exceptions import (
    BatchpackError,
    ImageSkippedError,
    InvalidResizeOptionsError,
)
from batchpack.helpers import (
    resolve_output_path,
    validate_jobs,
    validate_quality,
)
from batchpack.types import (
    FolderResult,
    ImageResult,
    ImageStatus,
    ResizeGravity,
    ResizeMode,
    ResizePreset,
    TargetFormat,
)

ANIMATED_FORMATS = {"GIF", "WEBP", "AVIF"}


def validate_resize_options(
    preset: ResizePreset | None = None,
    width: int | None = None,
    height: int | None = None,
    mode: ResizeMode = ResizeMode.CONTAIN,
    gravity: ResizeGravity = ResizeGravity.CENTER,
) -> None:
    if preset is not None and (width is not None or height is not None):
        raise InvalidResizeOptionsError(
            "Preset cannot be combined with --width or --height."
        )
    if preset is None and width is None and height is None:
        raise InvalidResizeOptionsError("Specify a preset or --width / --height.")
    if width is not None and width <= 0:
        raise InvalidResizeOptionsError("--width must be greater than 0.")
    if height is not None and height <= 0:
        raise InvalidResizeOptionsError("--height must be greater than 0.")
    if gravity is not ResizeGravity.CENTER and mode is not ResizeMode.COVER:
        raise InvalidResizeOptionsError("--gravity can only be used with --mode cover.")


def resize_output_suffix(
    preset: ResizePreset | None = None,
    width: int | None = None,
    height: int | None = None,
) -> str:
    if preset is not None:
        return f"_{preset.value}"
    if width is not None and height is not None:
        return f"_{width}x{height}"
    if width is not None:
        return f"_w{width}"
    if height is not None:
        return f"_h{height}"
    raise InvalidResizeOptionsError("Specify a preset or --width / --height.")


def _resize_pixels(
    image: Image.Image,
    preset: ResizePreset | None,
    mode: ResizeMode,
    width: int | None,
    height: int | None,
    no_upscale: bool = False,
    gravity: ResizeGravity = ResizeGravity.CENTER,
) -> Image.Image:
    src_width, src_height = image.size
    if preset is not None:
        target_width, target_height = preset.dimensions
    else:
        target_width, target_height = width, height

    if target_width is not None and target_height is not None:
        if mode is ResizeMode.STRETCH:
            out_width, out_height = target_width, target_height
            if no_upscale:
                out_width = min(out_width, src_width)
                out_height = min(out_height, src_height)
            return image.resize((out_width, out_height), Image.Resampling.LANCZOS)
        if mode is ResizeMode.COVER:
            factor = 1.0
            if no_upscale:
                factor = min(
                    1.0,
                    src_width / target_width,
                    src_height / target_height,
                )
            output_size = (
                max(1, round(target_width * factor)),
                max(1, round(target_height * factor)),
            )
            return ImageOps.fit(
                image,
                output_size,
                method=Image.Resampling.LANCZOS,
                centering=gravity.centering,
            )
        scale = min(target_width / src_width, target_height / src_height)
    elif target_width is not None:
        scale = target_width / src_width
    else:
        assert target_height is not None
        scale = target_height / src_height

    if no_upscale:
        scale = min(scale, 1.0)

    new_size = (
        max(1, round(src_width * scale)),
        max(1, round(src_height * scale)),
    )
    return image.resize(new_size, Image.Resampling.LANCZOS)


def _to_resizable_frame(frame: Image.Image) -> Image.Image:
    if frame.mode in ("RGB", "RGBA", "L"):
        return frame
    if frame.mode in ("P", "LA", "PA") or "transparency" in frame.info:
        return frame.convert("RGBA")
    return frame.convert("RGB")


def _prepare_output_frame(
    frame: Image.Image, target_format: TargetFormat | None
) -> Image.Image:
    if target_format in (TargetFormat.JPEG, TargetFormat.BMP) and (
        frame.mode in ("RGBA", "LA", "P") or "transparency" in frame.info
    ):
        rgba = frame.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[-1])
        return background
    if (
        target_format
        in (
            TargetFormat.JPEG,
            TargetFormat.BMP,
            TargetFormat.ICO,
        )
        and frame.mode == "CMYK"
    ):
        return frame.convert("RGB")
    return frame


def _resize_animated(
    image: Image.Image,
    *,
    preset: ResizePreset | None,
    mode: ResizeMode,
    width: int | None,
    height: int | None,
    no_upscale: bool,
    gravity: ResizeGravity,
    target_format: TargetFormat | None,
) -> tuple[list[Image.Image], list[int], int | None]:
    frames: list[Image.Image] = []
    durations: list[int] = []
    default_duration = int(image.info.get("duration", 0))
    loop = image.info.get("loop")
    for index in range(getattr(image, "n_frames", 1)):
        image.seek(index)
        image.load()
        duration = int(image.info.get("duration", default_duration))
        durations.append(duration)
        frame = _to_resizable_frame(image.copy())
        resized = _resize_pixels(
            frame,
            preset=preset,
            mode=mode,
            width=width,
            height=height,
            no_upscale=no_upscale,
            gravity=gravity,
        )
        frames.append(_prepare_output_frame(resized, target_format))
    return frames, durations, loop


def _save_animated(
    output_path: Path,
    frames: list[Image.Image],
    durations: list[int],
    loop: int | None,
    save_format: str,
    save_params: dict,
) -> None:
    params = dict(save_params)
    params.update(
        save_all=True,
        append_images=frames[1:],
        duration=durations,
    )
    if loop is not None and save_format in ("GIF", "WEBP"):
        params["loop"] = loop
    frames[0].save(output_path, format=save_format, **params)


def resize_image(
    path: Path,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    force: bool = False,
    preset: ResizePreset | None = None,
    mode: ResizeMode = ResizeMode.CONTAIN,
    width: int | None = None,
    height: int | None = None,
    quality: int | None = None,
    lossless: bool = False,
    no_upscale: bool = False,
    gravity: ResizeGravity = ResizeGravity.CENTER,
    target_format: TargetFormat | None = None,
    root_dir: Path | None = None,
) -> ImageResult:
    validate_resize_options(
        preset=preset,
        width=width,
        height=height,
        mode=mode,
        gravity=gravity,
    )
    validate_quality(quality)

    try:
        with checked_image(path) as image:
            if output_path is None:
                suffix = resize_output_suffix(preset=preset, width=width, height=height)
                extension = (
                    f".{target_format.value}" if target_format is not None else None
                )
                try:
                    output_path = resolve_output_path(
                        path=path,
                        force=force,
                        output_dir=output_dir,
                        suffix=suffix,
                        root_dir=root_dir,
                        extension=extension,
                    )
                except ImageSkippedError as err:
                    return ImageResult(
                        path=path,
                        status=ImageStatus.SKIPPED,
                        details=str(err),
                    )

            bytes_before = path.stat().st_size
            source_format = image.format or path.suffix.lstrip(".").upper()
            save_format = (
                target_format.value.upper()
                if target_format is not None
                else source_format
            )
            save_params: dict = {}
            if save_format == "JPEG":
                if quality is None:
                    if source_format == "JPEG":
                        preserve_jpeg_quality(image, save_params)
                elif source_format == "JPEG":
                    sampling = JpegImagePlugin.get_sampling(image)
                    if sampling in (0, 1, 2):
                        save_params["subsampling"] = sampling

            is_animated = bool(
                getattr(image, "is_animated", False)
                and getattr(image, "n_frames", 1) > 1
            )
            if is_animated and save_format in ANIMATED_FORMATS:
                dimensions_before = image.size
                if icc := image.info.get("icc_profile"):
                    save_params["icc_profile"] = icc
                if exif := image.info.get("exif"):
                    save_params["exif"] = exif
                apply_quality_params(
                    save_params,
                    save_format,
                    quality=quality,
                    lossless=lossless,
                )
                frames, durations, loop = _resize_animated(
                    image,
                    preset=preset,
                    mode=mode,
                    width=width,
                    height=height,
                    no_upscale=no_upscale,
                    gravity=gravity,
                    target_format=target_format,
                )
                output_path.parent.mkdir(parents=True, exist_ok=True)
                _save_animated(
                    output_path,
                    frames,
                    durations,
                    loop,
                    save_format,
                    save_params,
                )
                bytes_after = output_path.stat().st_size
                return ImageResult(
                    path=path,
                    output=output_path,
                    status=ImageStatus.SUCCESS,
                    bytes_before=bytes_before,
                    bytes_after=bytes_after,
                    dimensions_before=dimensions_before,
                    dimensions_after=frames[0].size,
                )

            image = ImageOps.exif_transpose(image)
            dimensions_before = image.size

            if icc := image.info.get("icc_profile"):
                save_params["icc_profile"] = icc
            if exif := image.info.get("exif"):
                save_params["exif"] = exif
            apply_quality_params(
                save_params,
                save_format,
                quality=quality,
                lossless=lossless,
            )

            resized = _resize_pixels(
                image,
                preset=preset,
                mode=mode,
                width=width,
                height=height,
                no_upscale=no_upscale,
                gravity=gravity,
            )
            resized = _prepare_output_frame(resized, target_format)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            resized.save(output_path, format=save_format, **save_params)
            bytes_after = output_path.stat().st_size

            return ImageResult(
                path=path,
                output=output_path,
                status=ImageStatus.SUCCESS,
                bytes_before=bytes_before,
                bytes_after=bytes_after,
                dimensions_before=dimensions_before,
                dimensions_after=resized.size,
            )
    except (BatchpackError, OSError) as err:
        return ImageResult(path=path, status=ImageStatus.ERROR, error=str(err))


def resize_directory(
    paths: list[Path],
    force: bool = False,
    output_dir: Path | None = None,
    preset: ResizePreset | None = None,
    mode: ResizeMode = ResizeMode.CONTAIN,
    width: int | None = None,
    height: int | None = None,
    on_progress: Callable[[ImageResult], None] | None = None,
    quality: int | None = None,
    lossless: bool = False,
    no_upscale: bool = False,
    gravity: ResizeGravity = ResizeGravity.CENTER,
    target_format: TargetFormat | None = None,
    root_dir: Path | None = None,
    jobs: int | None = None,
) -> FolderResult:
    validate_resize_options(
        preset=preset,
        width=width,
        height=height,
        mode=mode,
        gravity=gravity,
    )
    validate_quality(quality)
    validate_jobs(jobs)
    suffix = resize_output_suffix(preset=preset, width=width, height=height)
    extension = f".{target_format.value}" if target_format is not None else None

    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []
    results: list[ImageResult] = []

    for path in sorted(paths, key=str):
        try:
            output_path = resolve_output_path(
                path=path,
                force=force,
                reserved=reserved,
                output_dir=output_dir,
                suffix=suffix,
                root_dir=root_dir,
                extension=extension,
            )
            reserved.add(output_path)
            planned.append((path, output_path))
        except ImageSkippedError as err:
            result = ImageResult(
                path=path,
                status=ImageStatus.SKIPPED,
                details=str(err) or None,
            )
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    with ProcessPoolExecutor(max_workers=jobs) as executor:
        tasks = [
            executor.submit(
                resize_image,
                path=path,
                output_path=output_path,
                force=force,
                preset=preset,
                mode=mode,
                width=width,
                height=height,
                quality=quality,
                lossless=lossless,
                no_upscale=no_upscale,
                gravity=gravity,
                target_format=target_format,
            )
            for path, output_path in planned
        ]
        for task in tasks:
            result = task.result()
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    results.sort(key=lambda result: str(result.path))
    details = f"Preset: {preset}" if preset is not None else f"Mode: {mode}"
    return FolderResult(
        action_label="Resized",
        results=results,
        details=details,
    )
