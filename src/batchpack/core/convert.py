
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.core.exceptions import EmptyDirectoryError, ImageAlreadyExistError, ImageSkippedError
from batchpack.core.types import SupportedExtension, TargetFormat


def convert_image(
    path: Path, 
    target_format: TargetFormat,

    force: bool = False,
    soft: bool = False,    
    overwrite: bool = False,
) -> Path:
    image_check(path)

    output_path = path.with_suffix(f".{target_format}")
    if output_path.exists():
        if force or overwrite:
            pass
        elif soft:
            raise ImageSkippedError()
        else:
            raise ImageAlreadyExistError()

    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)

        if target_format in (TargetFormat.JPEG, TargetFormat.BMP):
            if image.mode in ("RGBA", "LA", "P"):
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


def collect_paths(path: Path, recursive: bool = False) -> list[Path]:
    entries = path.rglob("*") if recursive else path.iterdir()

    paths = [
        item for item in entries
        if item.is_file() and item.suffix.lower() in SupportedExtension 
    ]

    if not paths:
        raise EmptyDirectoryError(path.name)

    return paths


def convert_directory(
    files: list[Path],
    target_format: TargetFormat,
    overwrite: bool = False,
):
    with ProcessPoolExecutor() as executor:        
        tasks = [
            executor.submit(
                    convert_image, 
                    path=path, 
                    target_format=target_format, 
                    overwrite=overwrite
                ) for path in files                         
        ]
        for task in as_completed(tasks):
            yield task.result()     
