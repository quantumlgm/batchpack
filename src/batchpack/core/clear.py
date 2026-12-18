from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import ExifTags, Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.core.exceptions import ImageSkippedError
from batchpack.core.helpers import resolve_output_path


def clear_image(
    path: Path,
    force: bool = False,
    output_path: Path | None = None,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
) -> Path:
    image_check(path=path)

    if output_path is None:
        output_path = resolve_output_path(path=path, output_dir=output_dir, force=force)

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

            if keep_geo:
                if gps_ifd := raw_exif.get_ifd(ExifTags.IFD.GPSInfo):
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

    return output_path


def clear_directory(
    files: list[Path],
    force: bool = False,
    output_dir: Path | None = None,
    keep_geo: bool = False,
    keep_date: bool = False,
    keep_camera: bool = False,
):
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []

    for path in files:
        try:
            output_path = resolve_output_path(
                path=path,
                force=force,
                reserved=reserved,
                output_dir=output_dir,
            )
            reserved.add(output_path)
            planned.append((path, output_path))
        except ImageSkippedError:
            continue

    with ProcessPoolExecutor() as executor:
        saved_paths: list[Path] = []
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
            try:
                saved_paths.append(task.result())
            except ImageSkippedError:
                continue

        return saved_paths
