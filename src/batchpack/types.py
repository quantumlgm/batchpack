from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer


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


PathParam = Annotated[
    Path,
    typer.Argument(
        file_okay=True,
        dir_okay=True,
        exists=True,
        readable=True,
        help="Path to the file or directory",
    ),
]


ForceParam = Annotated[
    bool, typer.Option("--force", "-f", help="Overwrite existing files.")
]


RecursiveParam = Annotated[
    bool, typer.Option("--recursive", "-r", help="Process directories recursively.")
]

OutputDirParam = Annotated[
    Path | None,
    typer.Option(
        "--output",
        "-o",
        help="Specify the output folder.",
        file_okay=False,
        dir_okay=True,
    ),
]
