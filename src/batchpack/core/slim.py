from pathlib import Path

from PIL import Image

from batchpack.core.checks import image_check
from batchpack.core.types import SlimPreset, SupportedExtension


def slim_image(
    path: Path,
    preset: SlimPreset = SlimPreset.HARD,
) -> None:
    image_check(path=path)

    ext = path.suffix.lower()
    output_path = path.with_stem(f"{path.stem}_{preset}")

    if ext in [SupportedExtension.JPEG, SupportedExtension.JPG]:
        with Image.open(path) as image:
            params: dict = {"optimize": True, "progressive": True}

            if preset == SlimPreset.GENTLY:
                params.update({"quality": 80, "subsampling": 0})
                if exif := image.info.get("exif"):
                    params["exif"] = exif
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
            elif preset == SlimPreset.HARD:
                params.update({"quality": 75, "subsampling": 1})
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
            elif preset == SlimPreset.EXTRA:
                params.update({"quality": 60, "subsampling": 2})

            image.save(output_path, **params)
    elif ext == SupportedExtension.PNG:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                params["compress_level"] = 5
            elif preset == SlimPreset.HARD:
                params["compress_level"] = 7
            elif preset == SlimPreset.EXTRA:
                if image.mode != "P":
                    image = image.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                params.update({"compress_level": 9, "optimize": True})
            image.save(output_path, **params)
    elif ext == SupportedExtension.WEBP:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
                if exif := image.info.get("exif"):
                    params["exif"] = exif
                params.update({"quality": 80, "method": 4, "lossless": True})
            elif preset == SlimPreset.HARD:
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
                params.update({"quality": 75, "method": 5, "lossless": False})
            elif preset == SlimPreset.EXTRA:
                params.update(
                    {"quality": 60, "method": 6, "lossless": False, "alpha_quality": 80}
                )
            image.save(output_path, **params)

    elif ext == SupportedExtension.AVIF:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
                if exif := image.info.get("exif"):
                    params["exif"] = exif
                params.update({"quality": 80, "speed": 4, "subsampling": "4:4:4"})
            elif preset == SlimPreset.HARD:
                if icc := image.info.get("icc_profile"):
                    params["icc_profile"] = icc
                params.update({"quality": 65, "speed": 3, "subsampling": "4:2:2"})
            elif preset == SlimPreset.EXTRA:
                params.update({"quality": 50, "speed": 2, "subsampling": "4:2:0"})
            image.save(output_path, **params)

    elif ext == SupportedExtension.TIFF:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                params["compression"] = "tiff_lzw"
            elif preset == SlimPreset.HARD:
                params["compression"] = "tiff_adobe_deflate"
            elif preset == SlimPreset.EXTRA:
                params["compression"] = "jpeg"
            image.save(output_path, **params)

    elif ext == SupportedExtension.BMP:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                image = image.quantize(colors=256)
            elif preset == SlimPreset.HARD:
                image = image.quantize(colors=128)
            elif preset == SlimPreset.EXTRA:
                image = image.quantize(colors=32)
            image.save(output_path, **params)

    elif ext == SupportedExtension.ICO:
        with Image.open(path) as image:
            params: dict = {}

            if preset == SlimPreset.GENTLY:
                pass
            elif preset == SlimPreset.HARD:
                if image.mode != "P":
                    image = image.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
            elif preset == SlimPreset.EXTRA:
                if image.mode != "P":
                    image = image.quantize(colors=64, method=Image.Quantize.FASTOCTREE)
                params["sizes"] = [(128, 128), (64, 64), (32, 32), (16, 16)]
            image.save(output_path, **params)
