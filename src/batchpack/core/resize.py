from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps, JpegImagePlugin

from batchpack.core.checks import checked_image
from batchpack.exceptions import (
    BatchpackError,
    ImageSkippedError,
    InvalidResizeOptionsError,
)
from batchpack.helpers import resolve_output_path
from batchpack.types import (
    FolderResult,
    ImageResult,
    ImageStatus,
    ResizeMode,
    ResizePreset,
)


def validate_resize_options(
    preset: ResizePreset | None = None,
    width: int | None = None,
    height: int | None = None,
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
) -> Image.Image:
    src_width, src_height = image.size
    if preset is not None:
        target_width, target_height = preset.dimensions
    else:
        target_width, target_height = width, height

    if target_width is not None and target_height is not None:
        if mode is ResizeMode.STRETCH:
            return image.resize((target_width, target_height), Image.Resampling.LANCZOS)
        if mode is ResizeMode.COVER:
            return ImageOps.fit(
                image,
                (target_width, target_height),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
        scale = min(target_width / src_width, target_height / src_height)
    elif target_width is not None:
        scale = target_width / src_width
    else:
        assert target_height is not None
        scale = target_height / src_height

    new_size = (
        max(1, round(src_width * scale)),
        max(1, round(src_height * scale)),
    )
    return image.resize(new_size, Image.Resampling.LANCZOS)


def resize_image(
    path: Path,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    force: bool = False,
    preset: ResizePreset | None = None,
    mode: ResizeMode = ResizeMode.CONTAIN,
    width: int | None = None,
    height: int | None = None,
) -> ImageResult:
    validate_resize_options(preset=preset, width=width, height=height)

    try:
        with checked_image(path) as image:
            if output_path is None:
                suffix = resize_output_suffix(preset=preset, width=width, height=height)
                try:
                    output_path = resolve_output_path(
                        path=path,
                        force=force,
                        output_dir=output_dir,
                        suffix=suffix,
                    )
                except ImageSkippedError as err:
                    return ImageResult(
                        path=path,
                        status=ImageStatus.SKIPPED,
                        details=str(err),
                    )

            bytes_before = path.stat().st_size
            save_format = image.format or path.suffix.lstrip(".").upper()
            save_params: dict = {}
            if save_format == "JPEG":
                if quantization := getattr(image, "quantization", None):
                    save_params["qtables"] = quantization
                sampling = JpegImagePlugin.get_sampling(image)
                if sampling in (0, 1, 2):
                    save_params["subsampling"] = sampling
                if "qtables" not in save_params:
                    save_params.update({"quality": 95, "subsampling": 0})

            image = ImageOps.exif_transpose(image)
            dimensions_before = image.size

            if icc := image.info.get("icc_profile"):
                save_params["icc_profile"] = icc
            if exif := image.info.get("exif"):
                save_params["exif"] = exif

            resized = _resize_pixels(
                image,
                preset=preset,
                mode=mode,
                width=width,
                height=height,
            )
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
) -> FolderResult:
    validate_resize_options(preset=preset, width=width, height=height)
    suffix = resize_output_suffix(preset=preset, width=width, height=height)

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

    with ProcessPoolExecutor() as executor:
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
