
from pathlib import Path

from PIL import Image, ImageOps

from batchpack.core.checks import image_check
from batchpack.core.exceptions import ImageAlreadyExistError
from batchpack.core.types import TargetFormat


def convert_service(
    path: Path, target_format: TargetFormat, overwrite: bool = False
) -> Path:
    image_check(path)

    output_path = path.with_suffix(f".{target_format}")
    if output_path.exists() and not overwrite:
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