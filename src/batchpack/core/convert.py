from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.core.exceptions import (
    EmptyDirectoryError,
    ImageSkippedError,
)
from batchpack.core.types import SupportedExtension, TargetFormat


def convert_image(
    path: Path,
    target_format: TargetFormat,
    force: bool = False,
    output: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    image_check(path)

    if output_path is None:
        output_path = _resolve_output_path(path, target_format, output, force)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)

        if target_format in (TargetFormat.JPEG, TargetFormat.BMP) and image.mode in (
            "RGBA",
            "LA",
            "P",
        ):
            background = Image.new("RGB", image.size, (255, 255, 255))
            image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1])
            background.save(output_path, format=target_format.upper())
            return output_path

        if target_format == TargetFormat.ICO:
            image.thumbnail((256, 256))
        if image.mode == "CMYK":
            image = image.convert("RGB")

        image.save(output_path, format=target_format.upper())
        return output_path


def _resolve_output_path(
    path: Path,
    target_format: TargetFormat,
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


def convert_directory(
    files: list[Path],
    target_format: TargetFormat,
    force: bool = False,
    output: Path | None = None,
) -> list[Path]:
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []

    for path in files:
        try:
            output_path = _resolve_output_path(
                path=path,
                target_format=target_format,
                force=force,
                reserved=reserved,
                output=output,
            )
            reserved.add(output_path)
            planned.append((path, output_path))
        except ImageSkippedError:
            continue

    with ProcessPoolExecutor(max_workers=2) as executor:
        tasks = [
            executor.submit(
                convert_image,
                path=path,
                target_format=target_format,
                force=force,
                output_path=output_path,
            )
            for path, output_path in planned
        ]
        return [task.result() for task in as_completed(tasks)]
