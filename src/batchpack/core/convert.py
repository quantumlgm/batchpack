from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

from batchpack.core.checks import checked_image
from batchpack.core.encoding import apply_quality_params, validate_lossless
from batchpack.exceptions import BatchpackError, ImageSkippedError
from batchpack.helpers import (
    resolve_output_path,
    validate_jobs,
    validate_quality,
)
from batchpack.types import FolderResult, ImageResult, ImageStatus, TargetFormat


def convert_image(
    path: Path,
    target_format: TargetFormat,
    force: bool = False,
    output_dir: Path | None = None,
    output_path: Path | None = None,
    quality: int | None = None,
    lossless: bool = False,
    root_dir: Path | None = None,
) -> ImageResult:
    validate_quality(quality)
    try:
        with checked_image(path) as image:
            validate_lossless(lossless, target_format.upper())
            if output_path is None:
                try:
                    output_path = resolve_output_path(
                        path=path,
                        mode=target_format,
                        output_dir=output_dir,
                        force=force,
                        root_dir=root_dir,
                    )
                except ImageSkippedError as err:
                    return ImageResult(
                        path=path,
                        status=ImageStatus.SKIPPED,
                        details=str(err),
                    )

            bytes_before = path.stat().st_size
            image = ImageOps.exif_transpose(image)
            save_params: dict = {}
            if icc := image.info.get("icc_profile"):
                save_params["icc_profile"] = icc
            if exif := image.info.get("exif"):
                save_params["exif"] = exif
            apply_quality_params(
                save_params,
                target_format.upper(),
                quality=quality,
                lossless=lossless,
            )

            if target_format in (
                TargetFormat.JPEG,
                TargetFormat.BMP,
            ) and image.mode in (
                "RGBA",
                "LA",
                "P",
            ):
                image = image.convert("RGBA")

                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1])
                background.save(
                    output_path, format=target_format.upper(), **save_params
                )

                bytes_after = output_path.stat().st_size
                return ImageResult(
                    status=ImageStatus.SUCCESS,
                    output=output_path,
                    path=path,
                    bytes_before=bytes_before,
                    bytes_after=bytes_after,
                )

            if target_format == TargetFormat.ICO:
                image.thumbnail((256, 256))
            if image.mode == "CMYK":
                image = image.convert("RGB")

            image.save(output_path, format=target_format.upper(), **save_params)
            bytes_after = output_path.stat().st_size

            return ImageResult(
                status=ImageStatus.SUCCESS,
                output=output_path,
                path=path,
                bytes_before=bytes_before,
                bytes_after=bytes_after,
            )
    except (BatchpackError, OSError) as err:
        return ImageResult(path=path, status=ImageStatus.ERROR, error=str(err))


def convert_directory(
    paths: list[Path],
    target_format: TargetFormat,
    force: bool = False,
    output_dir: Path | None = None,
    on_progress: Callable[[ImageResult], None] | None = None,
    quality: int | None = None,
    lossless: bool = False,
    root_dir: Path | None = None,
    jobs: int | None = None,
) -> FolderResult:
    validate_quality(quality)
    validate_jobs(jobs)
    validate_lossless(lossless, target_format.upper())
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []
    results: list[ImageResult] = []

    for path in sorted(paths, key=str):
        try:
            output_path = resolve_output_path(
                path=path,
                mode=target_format,
                force=force,
                reserved=reserved,
                output_dir=output_dir,
                root_dir=root_dir,
            )
            reserved.add(output_path)
            planned.append((path, output_path))
        except ImageSkippedError as err:
            result = ImageResult(
                path=path, status=ImageStatus.SKIPPED, details=str(err) or None
            )
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    with ProcessPoolExecutor(max_workers=jobs) as executor:
        tasks = [
            executor.submit(
                convert_image,
                path=path,
                target_format=target_format,
                force=force,
                output_path=output_path,
                quality=quality,
                lossless=lossless,
            )
            for path, output_path in planned
        ]
        for task in tasks:
            result = task.result()
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    results.sort(key=lambda result: str(result.path))
    return FolderResult(
        action_label="Converted",
        results=results,
        details=f"Target format: {target_format.upper()}",
    )
