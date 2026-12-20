from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import ExifTags, Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.exceptions import BatchpackError, ImageSkippedError
from batchpack.helpers import resolve_output_path
from batchpack.types import FolderResult, ImageResult, ImageStatus


def clear_image(
    path: Path,
    force: bool = False,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
) -> ImageResult:
    try:
        image_check(path=path)
    except (BatchpackError, OSError) as err:
        return ImageResult(path=path, status=ImageStatus.ERROR, error=str(err))

    if output_path is None:
        try:
            output_path = resolve_output_path(
                path=path, output_dir=output_dir, force=force
            )
        except ImageSkippedError as err:
            return ImageResult(
                path=path,
                status=ImageStatus.SKIPPED,
                details=str(err) or None,
            )

    bytes_before = path.stat().st_size
    with Image.open(path) as image:
        save_format = image.format or path.suffix.lstrip(".").upper()
        image = ImageOps.exif_transpose(image)

        save_params: dict = {}
        if save_format == "JPEG":
            if getattr(image, "quantization", None):
                save_params["quality"] = "keep"
            else:
                save_params.update({"quality": 95, "subsampling": 0})

        if icc := image.info.get("icc_profile"):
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


def clear_directory(
    paths: list[Path],
    force: bool = False,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
    on_progress: Callable[[ImageResult], None] | None = None,
) -> FolderResult:
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []
    results: list[ImageResult] = []

    for path in paths:
        try:
            output_path = resolve_output_path(
                path=path,
                force=force,
                reserved=reserved,
                output_dir=output_dir,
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
                clear_image,
                path=path,
                force=force,
                output_path=output_path,
                keep_geo=keep_geo,
                keep_date=keep_date,
                keep_camera=keep_camera,
            )
            for path, output_path in planned
        ]
        for task in as_completed(tasks):
            result = task.result()
            results.append(result)
            if on_progress is not None:
                on_progress(result)

    return FolderResult(
        action_label="Cleared", results=results, details="Removed: EXIF, GPS, XMP"
    )
