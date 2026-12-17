from pathlib import Path

from batchpack.core.exceptions import EmptyDirectoryError, ImageSkippedError
from batchpack.core.types import SlimPreset, SupportedExtension, TargetFormat


def collect_paths(path: Path, recursive: bool = False) -> list[Path]:
    entries = path.rglob("*") if recursive else path.iterdir()

    paths = [
        item
        for item in entries
        if item.is_file() and item.suffix.lower() in SupportedExtension
    ]

    if not paths:
        raise EmptyDirectoryError(path.name)

    return paths


def resolve_output_path(
    path: Path,
    mode: TargetFormat | SlimPreset,
    output_dir: Path | None = None,
    force: bool = False,
    reserved: set[Path] | None = None,
) -> Path:
    base_dir = output_dir if output_dir is not None else path.parent
    if isinstance(mode, TargetFormat):
        if TargetFormat(path.suffix) == mode:
            raise ImageSkippedError()
        output_path = (base_dir / path.name).with_suffix(f".{mode}")
    elif isinstance(mode, SlimPreset):
        if not force and path.stem.endswith(f"_{mode}"):
            raise ImageSkippedError()
        output_path = (base_dir / path.name).with_stem(f"{path.stem}_{mode}")

    if reserved is not None and output_path in reserved:
        raise ImageSkippedError()

    if output_path.exists() and not force:
        raise ImageSkippedError()

    return output_path
