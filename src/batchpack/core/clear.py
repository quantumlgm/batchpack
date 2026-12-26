from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import ExifTags, Image, ImageOps, JpegImagePlugin

from batchpack.core.checks import checked_image
from batchpack.exceptions import BatchpackError, ImageSkippedError
from batchpack.helpers import resolve_output_path, validate_jobs
from batchpack.types import FolderResult, ImageResult, ImageStatus


def clear_image(
    path: Path,
    force: bool = False,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
    strip_icc: bool = False,
    root_dir: Path | None = None,
) -> ImageResult:
    try:
        with checked_image(path) as image:
            if output_path is None:
                try:
                    output_path = resolve_output_path(
                        path=path,
                        output_dir=output_dir,
                        force=force,
                        root_dir=root_dir,
                    )
                except ImageSkippedError as err:
                    return ImageResult(
                        path=path,
                        status=ImageStatus.SKIPPED,
                        details=str(err) or None,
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
            if not strip_icc and (icc := image.info.get("icc_profile")):
                save_params["icc_profile"] = icc

            if keep_geo or keep_date or keep_camera:
                raw_exif = image.getexif()
                clean_exif = Image.Exif()
                exif_sub_ifd: dict = {}

                if keep_geo and (gps_ifd := raw_exif.get_ifd(ExifTags.IFD.GPSInfo)):
                    clean_exif[ExifTags.IFD.GPSInfo] = dict(gps_ifd)

                if keep_date:
                    for tag in (ExifTags.Base.DateTime,):
                        if isinstance(val := raw_exif.get(tag), str):
                            clean_exif[tag] = val

                    raw_sub = raw_exif.get_ifd(ExifTags.IFD.Exif)
                    for tag in (
                        ExifTags.Base.DateTimeOriginal,
                        ExifTags.Base.DateTimeDigitized,
                    ):
                        if isinstance(val := raw_sub.get(tag), str):
                            exif_sub_ifd[tag] = val

                if keep_camera:
                    for tag in (ExifTags.Base.Make, ExifTags.Base.Model):
                        if isinstance(val := raw_exif.get(tag), str):
                            clean_exif[tag] = val

                    raw_sub = raw_exif.get_ifd(ExifTags.IFD.Exif)
                    if isinstance(val := raw_sub.get(ExifTags.Base.LensModel), str):
                        exif_sub_ifd[ExifTags.Base.LensModel] = val

                if exif_sub_ifd:
                    clean_exif[ExifTags.IFD.Exif] = exif_sub_ifd

                if clean_exif:
                    save_params["exif"] = clean_exif.tobytes()

            image.save(output_path, format=save_format, **save_params)
            bytes_after = output_path.stat().st_size

            return ImageResult(
                path=path,
                output=output_path,
                status=ImageStatus.SUCCESS,
                bytes_before=bytes_before,
                bytes_after=bytes_after,
            )
    except (BatchpackError, OSError) as err:
        return ImageResult(path=path, status=ImageStatus.ERROR, error=str(err))


def clear_directory(
    paths: list[Path],
    force: bool = False,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
    strip_icc: bool = False,
    on_progress: Callable[[ImageResult], None] | None = None,
    root_dir: Path | None = None,
    jobs: int | None = None,
) -> FolderResult:
    validate_jobs(jobs)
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
                root_dir=root_dir,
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
                clear_image,
                path=path,
                force=force,
                output_path=output_path,
                keep_geo=keep_geo,
                keep_date=keep_date,
                keep_camera=keep_camera,
                strip_icc=strip_icc,
            )
            for path, output_path in planned
        ]
        for task in tasks:
            result = task.result()
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    results.sort(key=lambda result: str(result.path))
    details = "Removed: EXIF, GPS, XMP, ICC" if strip_icc else "Removed: EXIF, GPS, XMP"
    return FolderResult(action_label="Cleared", results=results, details=details)
