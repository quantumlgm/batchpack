from pathlib import Path

from batchpack.core.exceptions import EmptyDirectoryError, ImageSkippedError
from batchpack.core.types import SupportedExtension, TargetFormat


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
    target_format: TargetFormat | None = None,
    output: Path | None = None,
    force: bool = False,
    reserved: set[Path] | None = None,
) -> Path:
    base_dir = output if output is not None else path.parent
    output_path = (base_dir / path.name).with_suffix(f".{target_format}")

    if TargetFormat(path.suffix) == target_format:
        raise ImageSkippedError()

    if reserved is not None and output_path in reserved:
        raise ImageSkippedError()

    if output_path.exists() and not force:
        raise ImageSkippedError()

    return output_path


def create_output_path(path, target_format, output, force):
    output_path = resolve_output_path(path=path, target_format=target_format, output=output, force=force)
    output_path.parent.mkdir(parents=True, exist_ok=True)
