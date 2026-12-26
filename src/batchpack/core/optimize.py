import io
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

from batchpack.core.checks import checked_image
from batchpack.core.encoding import (
    apply_quality_params,
    validate_lossless,
)
from batchpack.exceptions import BatchpackError, ImageSkippedError
from batchpack.helpers import (
    resolve_output_path,
    validate_jobs,
    validate_quality,
)
from batchpack.types import (
    FolderResult,
    ImageResult,
    ImageStatus,
    OptimizePreset,
    SupportedExtension,
)


def optimize_image(
    path: Path,
    preset: OptimizePreset = OptimizePreset.HARD,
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
            if output_path is None:
                try:
                    output_path = resolve_output_path(
                        path=path,
                        mode=preset,
                        force=force,
                        output_dir=output_dir,
                        root_dir=root_dir,
                    )
                except ImageSkippedError as err:
                    return ImageResult(
                        path=path,
                        status=ImageStatus.SKIPPED,
                        details=str(err),
                    )

            params: dict = {}
            ext = path.suffix.lower()
            save_format = image.format or ext.lstrip(".").upper()
            validate_lossless(lossless, save_format)
            image = ImageOps.exif_transpose(image)
            metadata = {
                key: image.info[key]
                for key in ("icc_profile", "exif")
                if key in image.info
            }
            if ext in [
                SupportedExtension.JPEG,
                SupportedExtension.JPG,
                SupportedExtension.JFIF,
            ]:
                params = {"optimize": True, "progressive": True}

                if preset == OptimizePreset.GENTLY:
                    params.update({"quality": 80, "subsampling": 0})
                elif preset == OptimizePreset.HARD:
                    params.update({"quality": 75, "subsampling": 1})
                elif preset == OptimizePreset.EXTRA:
                    params.update({"quality": 60, "subsampling": 2})

            elif ext == SupportedExtension.PNG:
                if preset == OptimizePreset.GENTLY:
                    params["compress_level"] = 5
                elif preset == OptimizePreset.HARD:
                    params["compress_level"] = 7
                elif preset == OptimizePreset.EXTRA:
                    if not lossless and image.mode != "P":
                        image = image.quantize(
                            colors=256, method=Image.Quantize.FASTOCTREE
                        )
                    params.update({"compress_level": 9, "optimize": True})

            elif ext == SupportedExtension.WEBP:
                if preset == OptimizePreset.GENTLY:
                    params.update({"quality": 80, "method": 4, "lossless": True})
                elif preset == OptimizePreset.HARD:
                    params.update({"quality": 75, "method": 5, "lossless": False})
                elif preset == OptimizePreset.EXTRA:
                    params.update(
                        {
                            "quality": 60,
                            "method": 6,
                            "lossless": False,
                            "alpha_quality": 80,
                        }
                    )

            elif ext == SupportedExtension.AVIF:
                if preset == OptimizePreset.GENTLY:
                    params.update({"quality": 80, "speed": 4, "subsampling": "4:4:4"})
                elif preset == OptimizePreset.HARD:
                    params.update({"quality": 65, "speed": 3, "subsampling": "4:2:2"})
                elif preset == OptimizePreset.EXTRA:
                    params.update({"quality": 50, "speed": 2, "subsampling": "4:2:0"})

            elif ext in (SupportedExtension.TIFF, SupportedExtension.TIF):
                if preset == OptimizePreset.GENTLY:
                    params["compression"] = "tiff_lzw"
                elif preset == OptimizePreset.HARD:
                    params["compression"] = "tiff_adobe_deflate"
                elif preset == OptimizePreset.EXTRA:
                    if image.mode not in ("RGB", "L"):
                        image = image.convert("RGB")
                    params["compression"] = "jpeg"

            elif ext == SupportedExtension.BMP:
                if preset == OptimizePreset.GENTLY:
                    image = image.quantize(colors=256)
                elif preset == OptimizePreset.HARD:
                    image = image.quantize(colors=128)
                elif preset == OptimizePreset.EXTRA:
                    image = image.quantize(colors=32)

            elif ext == SupportedExtension.ICO:
                if preset == OptimizePreset.GENTLY:
                    pass
                elif preset == OptimizePreset.HARD:
                    if image.mode != "P":
                        image = image.quantize(
                            colors=256, method=Image.Quantize.FASTOCTREE
                        )
                elif preset == OptimizePreset.EXTRA:
                    if image.mode != "P":
                        image = image.quantize(
                            colors=64, method=Image.Quantize.FASTOCTREE
                        )
                    params["sizes"] = [(128, 128), (64, 64), (32, 32), (16, 16)]

            apply_quality_params(
                params,
                save_format,
                quality=quality,
                lossless=lossless,
            )
            for key, value in metadata.items():
                params.setdefault(key, value)
            buf = io.BytesIO()
            image.save(buf, format=save_format, **params)

            original_size = path.stat().st_size
            new_size = buf.tell()

            if new_size < original_size:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(buf.getvalue())

                return ImageResult(
                    path=path,
                    output=output_path,
                    status=ImageStatus.SUCCESS,
                    bytes_before=original_size,
                    bytes_after=new_size,
                )
            return ImageResult(
                path=path,
                status=ImageStatus.SKIPPED,
                details="compressed size is larger than original",
            )
    except (BatchpackError, OSError) as err:
        return ImageResult(path=path, status=ImageStatus.ERROR, error=str(err))


def optimize_directory(
    paths: list[Path],
    preset: OptimizePreset,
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
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []
    results: list[ImageResult] = []

    for path in sorted(paths, key=str):
        try:
            output_path = resolve_output_path(
                path=path,
                mode=preset,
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
                optimize_image,
                path=path,
                preset=preset,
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
    return FolderResult(action_label="Optimized", results=results)
