from PIL import Image, JpegImagePlugin

from batchpack.exceptions import UnsupportedLosslessError

LOSSY_FORMATS = {"JPEG", "WEBP", "AVIF"}
LOSSLESS_FORMATS = {"WEBP", "PNG", "AVIF"}


def validate_lossless(lossless: bool, save_format: str) -> None:
    if lossless and save_format.upper() not in LOSSLESS_FORMATS:
        raise UnsupportedLosslessError()


def apply_quality_params(
    params: dict,
    save_format: str,
    quality: int | None,
    lossless: bool,
) -> None:
    fmt = save_format.upper()
    if lossless:
        validate_lossless(lossless=True, save_format=fmt)
        if fmt == "WEBP":
            params["lossless"] = True
        elif fmt == "AVIF":
            params["quality"] = 100
            params["subsampling"] = "4:4:4"
        return

    if quality is not None and fmt in LOSSY_FORMATS:
        params["quality"] = quality


def preserve_jpeg_quality(image: Image.Image, params: dict) -> None:
    if quantization := getattr(image, "quantization", None):
        params["qtables"] = quantization
    sampling = JpegImagePlugin.get_sampling(image)
    if sampling in (0, 1, 2):
        params["subsampling"] = sampling
    if "qtables" not in params:
        params.update({"quality": 95, "subsampling": 0})
