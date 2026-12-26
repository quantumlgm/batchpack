import math
from pathlib import Path

from PIL.ExifTags import IFD, TAGS, Base

from batchpack.core.checks import checked_image
from batchpack.exceptions import BatchpackError, CorruptedImageError
from batchpack.types import ExifSummary, InspectResult


def inspect_image(
    path: Path,
) -> InspectResult:
    try:
        with checked_image(path) as image:
            stat = path.stat()
            width, height = image.size
            gcd = math.gcd(width, height)
            exif = image.getexif()
            exif_ifd = exif.get_ifd(IFD.Exif)
            gps_ifd = exif.get_ifd(IFD.GPSInfo)
            raw_tags = {
                str(TAGS.get(tag_id, tag_id)): str(val)
                for tag_id, val in {**exif, **exif_ifd}.items()
            }
            exif_summary = ExifSummary(
                orientation=exif.get(Base.Orientation),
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
