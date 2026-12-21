from pathlib import Path

import typer

from batchpack.exceptions import EmptyDirectoryError, ImageSkippedError
from batchpack.types import OptimizePreset, SupportedExtension, TargetFormat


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


type Modes = TargetFormat | OptimizePreset


def resolve_output_path(
    path: Path,
    mode: Modes | None = None,
    output_dir: Path | None = None,
    force: bool = False,
    reserved: set[Path] | None = None,
) -> Path:
    base_dir = output_dir if output_dir is not None else path.parent

    if isinstance(mode, TargetFormat):
        if TargetFormat(path.suffix) == mode:
            raise ImageSkippedError(f"already in {mode.upper()} format")
        output_path = (base_dir / path.name).with_suffix(f".{mode}")
    elif isinstance(mode, OptimizePreset):
        if not force and path.stem.endswith(f"_{mode}"):
            raise ImageSkippedError(f"already optimized with '{mode}' preset")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}_{mode}")
    else:
        if not force and path.stem.endswith("_cleared"):
            raise ImageSkippedError("metadata already cleared")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}_cleared")

    if reserved is not None and output_path in reserved:
        raise ImageSkippedError("output path conflict in batch")

    if output_path.exists() and not force:
        raise ImageSkippedError(
            f"'{output_path.name}' already exists (use --force to overwrite)"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def validate_input_path(
    path: Path,
    mode: Modes | None = None,
    force: bool = False,
    recursive: bool = False,
) -> None:
    if recursive:
        raise typer.BadParameter("--recursive can only be used with a directory.")

    if isinstance(mode, TargetFormat):
        if (
            path.suffix.lower() in SupportedExtension
            and TargetFormat(path.suffix) == mode
        ):
            raise typer.BadParameter("The image is already in target format.")

    elif not force:
        if isinstance(mode, OptimizePreset) and path.stem.endswith(f"_{mode}"):
            raise typer.BadParameter("The image is already compressed.")
        if mode is None and path.stem.endswith("_cleared"):
            raise typer.BadParameter("The image metadata is already cleared.")
