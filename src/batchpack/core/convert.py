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
    soft: bool = False,
    output: Path | None = None,
    overwrite: bool = False,
) -> Path:
    image_check(path)

    base_dir = output if output is not None else path.parent
    output_path = (base_dir / path.name).with_suffix(f".{target_format}")

    if output_path.exists():
        if force or overwrite:
            pass
        elif soft:
            raise ImageSkippedError()
        else:
            output_path = _next_available_path(output_path)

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


def _next_available_path(candidate: Path) -> Path:
    counter = 1
    while True:
        next_path = candidate.with_name(
            f"{candidate.stem} ({counter}){candidate.suffix}"
        )
        if not next_path.exists():
            return next_path
        counter += 1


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
    output: Path | None = None,
    overwrite: bool = False,
) -> list[Path]:
    with ProcessPoolExecutor() as executor:
        tasks = [
            executor.submit(
                convert_image,
                path=path,
                target_format=target_format,
                output=output,
                overwrite=overwrite,
            )
            for path in files
        ]
        return [task.result() for task in as_completed(tasks)]
