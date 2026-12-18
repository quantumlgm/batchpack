from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.core.exceptions import (
    ImageSkippedError,
)
from batchpack.core.helpers import resolve_output_path
from batchpack.core.types import TargetFormat


def convert_image(
    path: Path,
    target_format: TargetFormat,
    force: bool = False,
    output_dir: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    image_check(path=path)

    if output_path is None:
        output_path = resolve_output_path(
            path=path, mode=target_format, output_dir=output_dir, force=force
        )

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


def convert_directory(
    files: list[Path],
    target_format: TargetFormat,
    force: bool = False,
    output_dir: Path | None = None,
) -> list[Path]:
    reserved: set[Path] = set()
    planned: list[tuple[Path, Path]] = []

    for path in files:
        try:
            output_path = resolve_output_path(
                path=path,
                mode=target_format,
                force=force,
                reserved=reserved,
                output_dir=output_dir,
            )
            reserved.add(output_path)
            planned.append((path, output_path))
        except ImageSkippedError:
            continue

    with ProcessPoolExecutor() as executor:
        saved_paths: list[Path] = []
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
        for task in as_completed(tasks):
            try:
                saved_paths.append(task.result())
            except ImageSkippedError:
                continue

        return saved_paths
