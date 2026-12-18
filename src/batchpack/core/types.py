from enum import StrEnum


class TargetFormat(StrEnum):
    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    AVIF = "avif"
    ICO = "ico"
    BMP = "bmp"
    TIFF = "tiff"

    @classmethod
    def _missing_(cls, value: object):
        if not isinstance(value, str):
            return None

        cleaned = value.lower().lstrip(".")
        if cleaned == "jpg":
            return cls.JPEG

        for ext in cls:
            if ext == cleaned:
                return ext

        return None


class SupportedExtension(StrEnum):
    JPG = ".jpg"
    JPEG = ".jpeg"
    PNG = ".png"
    WEBP = ".webp"
    AVIF = ".avif"
    ICO = ".ico"
    BMP = ".bmp"
    TIFF = ".tiff"


class OptimizePreset(StrEnum):
    GENTLY = "gently"
    HARD = "hard"
    EXTRA = "extra"
