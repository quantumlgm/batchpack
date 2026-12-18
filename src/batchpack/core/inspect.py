import math
from pathlib import Path

from PIL import Image
from PIL.ExifTags import IFD, Base


def inspect_image(path: Path) -> dict[str, object]:
    image_info: dict = {
        "name": path.name,
        "extension": path.suffix,
        "full_path": path.resolve(),
        "st_size": path.stat().st_size,
        "st_mtime": path.stat().st_mtime,
        "st_ctime": path.stat().st_ctime,
    }

    with Image.open(path) as image:
        width, height = image.size
        gcd = math.gcd(width, height)

        image_info["format"] = image.format
        image_info["mode"] = image.mode
        image_info["width"] = width
        image_info["height"] = height
        image_info["aspect_ratio"] = f"{width // gcd}:{height // gcd}" if gcd else None

        image_info["dpi"] = image.info.get("dpi")
        image_info["has_icc_profile"] = "icc_profile" in image.info
        image_info["has_transparency"] = (
            image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
        )
        image_info["progressive"] = bool(image.info.get("progressive"))
        image_info["interlace"] = bool(image.info.get("interlace"))

        exif = image.getexif()
        exif_ifd = exif.get_ifd(IFD.Exif)
        gps_ifd = exif.get_ifd(IFD.GPSInfo)

        image_info["exif"] = {
            "orientation": exif.get(Base.Orientation),
            "make": exif.get(Base.Make),
            "model": exif.get(Base.Model),
            "software": exif.get(Base.Software),
            "date_taken": exif_ifd.get(Base.DateTimeOriginal),
            "has_gps": bool(gps_ifd),
            "raw_tags_count": len(exif) + len(exif_ifd),
        }

    return image_info
