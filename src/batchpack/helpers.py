from pathlib import Path

import typer

from batchpack.exceptions import (
    EmptyDirectoryError,
    ImageSkippedError,
    InvalidJobsError,
    InvalidQualityError,
)
from batchpack.types import (
    OptimizePreset,
    ResizePreset,
    SupportedExtension,
    TargetFormat,
)


def validate_quality(quality: int | None) -> None:
    if quality is not None and not 1 <= quality <= 100:
        raise InvalidQualityError()


def validate_jobs(jobs: int | None) -> None:
    if jobs is not None and jobs < 1:
        raise InvalidJobsError()


def collect_paths(path: Path, recursive: bool = False) -> list[Path]:
    entries = path.rglob("*") if recursive else path.iterdir()

    paths = sorted(
        (
            item
            for item in entries
            if item.is_file() and item.suffix.lower() in SupportedExtension
        ),
        key=str,
    )

    if not paths:
        raise EmptyDirectoryError(path.name)

    return paths


type Modes = TargetFormat | OptimizePreset | ResizePreset


def resolve_output_path(
    path: Path,
    mode: Modes | None = None,
    output_dir: Path | None = None,
    force: bool = False,
    reserved: set[Path] | None = None,
    suffix: str | None = None,
    root_dir: Path | None = None,
    extension: str | None = None,
) -> Path:
    if output_dir is not None:
        base_dir = output_dir
        if root_dir is not None:
            try:
                relative_parent = path.resolve().relative_to(root_dir.resolve()).parent
            except ValueError:
                relative_parent = Path()
            base_dir = output_dir / relative_parent
    else:
        base_dir = path.parent

    if isinstance(mode, TargetFormat):
        if TargetFormat(path.suffix) == mode:
            raise ImageSkippedError(f"already in {mode.upper()} format")
        output_path = (base_dir / path.name).with_suffix(f".{mode}")
    elif isinstance(mode, OptimizePreset):
        if not force and path.stem.endswith(f"_{mode}"):
            raise ImageSkippedError(f"already optimized with '{mode}' preset")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}_{mode}")
    elif isinstance(mode, ResizePreset):
        resize_suffix = f"_{mode.value}"
        if not force and path.stem.endswith(resize_suffix):
            raise ImageSkippedError(f"already resized with '{mode}' preset")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}{resize_suffix}")
    elif suffix is not None:
        if not force and path.stem.endswith(suffix):
            raise ImageSkippedError("already resized")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}{suffix}")
    else:
        if not force and path.stem.endswith("_cleared"):
            raise ImageSkippedError("metadata already cleared")
        output_path = (base_dir / path.name).with_stem(f"{path.stem}_cleared")

    if extension is not None:
        output_path = output_path.with_suffix(extension)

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
    suffix: str | None = None,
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
        if isinstance(mode, ResizePreset) and path.stem.endswith(f"_{mode}"):
            raise typer.BadParameter("The image is already resized.")
        if suffix is not None and path.stem.endswith(suffix):
            raise typer.BadParameter("The image is already resized.")
        if mode is None and suffix is None and path.stem.endswith("_cleared"):
            raise typer.BadParameter("The image metadata is already cleared.")
