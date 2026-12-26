from dataclasses import dataclass, field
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
    GIF = "gif"

    @classmethod
    def _missing_(cls, value: object):
        if not isinstance(value, str):
            return None

        cleaned = value.lower().lstrip(".")
        if cleaned in ("jpg", "jfif"):
            return cls.JPEG
        if cleaned == "tif":
            return cls.TIFF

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
    TIF = ".tif"
    GIF = ".gif"
    JFIF = ".jfif"


class OptimizePreset(StrEnum):
    GENTLY = "gently"
    HARD = "hard"
    EXTRA = "extra"


class ResizePreset(StrEnum):
    REELS = "reels"
    POST = "post"
    SQUARE = "square"
    YOUTUBE = "youtube"
    HD = "hd"
    FHD = "fhd"
    QHD = "qhd"
    UHD = "uhd"
    AVATAR = "avatar"
    ICON = "icon"
    FAVICON = "favicon"

    @property
    def dimensions(self) -> tuple[int, int]:
        mapping: dict[ResizePreset, tuple[int, int]] = {
            ResizePreset.REELS: (1080, 1920),
            ResizePreset.POST: (1080, 1350),
            ResizePreset.SQUARE: (1080, 1080),
            ResizePreset.YOUTUBE: (1280, 720),
            ResizePreset.HD: (1280, 720),
            ResizePreset.FHD: (1920, 1080),
            ResizePreset.QHD: (2560, 1440),
            ResizePreset.UHD: (3840, 2160),
            ResizePreset.AVATAR: (512, 512),
            ResizePreset.ICON: (256, 256),
            ResizePreset.FAVICON: (64, 64),
        }
        return mapping[self]


class ResizeMode(StrEnum):
    CONTAIN = "contain"
    COVER = "cover"
    STRETCH = "stretch"


class ResizeGravity(StrEnum):
    CENTER = "center"
    TOP = "top"
    BOTTOM = "bottom"
    LEFT = "left"
    RIGHT = "right"

    @property
    def centering(self) -> tuple[float, float]:
        mapping: dict[ResizeGravity, tuple[float, float]] = {
            ResizeGravity.CENTER: (0.5, 0.5),
            ResizeGravity.TOP: (0.5, 0.0),
            ResizeGravity.BOTTOM: (0.5, 1.0),
            ResizeGravity.LEFT: (0.0, 0.5),
            ResizeGravity.RIGHT: (1.0, 0.5),
        }
        return mapping[self]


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

QualityParam = Annotated[
    int | None,
    typer.Option("--quality", help="Output quality from 1 to 100."),
]

LosslessParam = Annotated[
    bool,
    typer.Option("--lossless", help="Use lossless encoding (WebP, PNG, AVIF)."),
]

JobsParam = Annotated[
    int | None,
    typer.Option("--jobs", "-j", help="Number of worker processes."),
]

JsonParam = Annotated[
    bool,
    typer.Option("--json", help="Output result as JSON."),
]


class ImageStatus(StrEnum):
    SUCCESS = "success"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ImageResult:
    path: Path
    output: Path | None = None
    status: ImageStatus = ImageStatus.SUCCESS
    bytes_before: int = 0
    bytes_after: int = 0
    error: str | None = None
    details: str | None = None
    dimensions_before: tuple[int, int] | None = None
    dimensions_after: tuple[int, int] | None = None


@dataclass(slots=True)
class FolderResult:
    action_label: str
    results: list[ImageResult] = field(default_factory=list)
    details: str | None = None

    @property
    def success_count(self) -> int:
        return sum(1 for r in self.results if r.status is ImageStatus.SUCCESS)

    @property
    def skipped_count(self) -> int:
        return sum(1 for r in self.results if r.status is ImageStatus.SKIPPED)

    @property
    def error_count(self) -> int:
        return sum(1 for r in self.results if r.status is ImageStatus.ERROR)

    @property
    def total_before(self) -> int:
        return sum(
            r.bytes_before for r in self.results if r.status is ImageStatus.SUCCESS
        )

    @property
    def total_after(self) -> int:
        return sum(
            r.bytes_after for r in self.results if r.status is ImageStatus.SUCCESS
        )


@dataclass(frozen=True, slots=True)
class ExifSummary:
    orientation: int | None = None
    make: str | None = None
    model: str | None = None
    software: str | None = None
    date_taken: str | None = None
    has_gps: bool = False
    tags_count: int = 0
    raw_tags: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class InspectResult:
    name: str
    full_path: Path
    size_bytes: int
    modified_at: float
    format: str
    mode: str
    width: int
    height: int
    aspect_ratio: str | None
    dpi: tuple[float, float] | None
    has_icc_profile: bool
    has_transparency: bool
    is_progressive: bool
    exif: ExifSummary


@dataclass(frozen=True, slots=True)
class InspectEntry:
    path: Path
    status: ImageStatus
    info: InspectResult | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class InspectDirectoryResult:
    directory: Path
    recursive: bool
    total_files: int
    valid_files: int
    error_files: int
    total_bytes: int
    formats: dict[str, int]
    entries: list[InspectEntry]
