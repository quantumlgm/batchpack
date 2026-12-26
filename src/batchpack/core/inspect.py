import math
from pathlib import Path

from PIL.ExifTags import IFD, TAGS, Base

from batchpack.core.checks import checked_image
from batchpack.exceptions import BatchpackError, CorruptedImageError
from batchpack.helpers import collect_paths
from batchpack.types import (
    ExifSummary,
    ImageStatus,
    InspectDirectoryResult,
    InspectEntry,
    InspectResult,
)


def inspect_image(
    path: Path,
) -> InspectResult:
    try:
        with checked_image(path) as image:
            stat = path.stat()
            stored_width, stored_height = image.size
            exif = image.getexif()
            orientation = exif.get(Base.Orientation)
            if orientation in (5, 6, 7, 8):
                width, height = stored_height, stored_width
            else:
                width, height = stored_width, stored_height
            gcd = math.gcd(width, height)
            exif_ifd = exif.get_ifd(IFD.Exif)
            gps_ifd = exif.get_ifd(IFD.GPSInfo)
            raw_tags = {
                str(TAGS.get(tag_id, tag_id)): str(val)
                for tag_id, val in {**exif, **exif_ifd}.items()
            }
            exif_summary = ExifSummary(
                orientation=orientation,
                make=exif.get(Base.Make),
                model=exif.get(Base.Model),
                software=exif.get(Base.Software),
                date_taken=exif_ifd.get(Base.DateTimeOriginal),
                has_gps=bool(gps_ifd),
                tags_count=len(exif) + len(exif_ifd),
                raw_tags=raw_tags,
            )

            return InspectResult(
                name=path.name,
                full_path=path.resolve(),
                size_bytes=stat.st_size,
                modified_at=stat.st_mtime,
                format=image.format or path.suffix.lstrip(".").upper(),
                mode=image.mode,
                width=width,
                height=height,
                aspect_ratio=f"{width // gcd}:{height // gcd}" if gcd else None,
                dpi=image.info.get("dpi"),
                has_icc_profile="icc_profile" in image.info,
                has_transparency=(
                    image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
                ),
                is_progressive=bool(image.info.get("progressive")),
                exif=exif_summary,
            )
    except BatchpackError:
        raise
    except OSError as err:
        raise CorruptedImageError() from err


def inspect_directory(path: Path, recursive: bool = False) -> InspectDirectoryResult:
    paths = collect_paths(path, recursive=recursive)
    entries: list[InspectEntry] = []
    formats: dict[str, int] = {}
    total_bytes = 0
    valid_files = 0

    for image_path in paths:
        try:
            info = inspect_image(image_path)
        except BatchpackError as error:
            entries.append(
                InspectEntry(
                    path=image_path.resolve(),
                    status=ImageStatus.ERROR,
                    error=str(error),
                )
            )
            continue
        valid_files += 1
        total_bytes += info.size_bytes
        formats[info.format] = formats.get(info.format, 0) + 1
        entries.append(
            InspectEntry(
                path=info.full_path,
                status=ImageStatus.SUCCESS,
                info=info,
            )
        )

    return InspectDirectoryResult(
        directory=path.resolve(),
        recursive=recursive,
        total_files=len(paths),
        valid_files=valid_files,
        error_files=len(paths) - valid_files,
        total_bytes=total_bytes,
        formats=dict(sorted(formats.items())),
        entries=entries,
    )
