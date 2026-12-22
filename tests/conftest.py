import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image


@pytest.fixture
def png_image(tmp_path: Path) -> Path:
    path = tmp_path / "sample.png"
    Image.new("RGB", (64, 32), "red").save(path, format="PNG")
    return path


@pytest.fixture
def rgba_png(tmp_path: Path) -> Path:
    path = tmp_path / "alpha.png"
    Image.new("RGBA", (32, 32), (0, 0, 255, 128)).save(path, format="PNG")
    return path


@pytest.fixture
def exif_jpeg(tmp_path: Path) -> Path:
    path = tmp_path / "photo.jpg"
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "TestCam"
    exif[ExifTags.Base.Model] = "Model X"
    exif[ExifTags.Base.DateTime] = "2024:05:06 07:08:09"
    exif[ExifTags.IFD.Exif] = {
        ExifTags.Base.DateTimeOriginal: "2024:05:06 07:08:09",
        ExifTags.Base.DateTimeDigitized: "2024:05:06 07:08:09",
        ExifTags.Base.LensModel: "50mm f/1.8",
    }
    exif[ExifTags.IFD.GPSInfo] = {
        1: "N",
        2: (55.0, 45.0, 0.0),
        3: "E",
        4: (37.0, 37.0, 0.0),
    }
    Image.new("RGB", (80, 40), "blue").save(path, format="JPEG", exif=exif)
    return path


@pytest.fixture
def noisy_jpeg(tmp_path: Path) -> Path:
    path = tmp_path / "noisy.jpg"
    pixels = random.Random(42).randbytes(96 * 96 * 3)  # noqa: S311
    Image.frombytes("RGB", (96, 96), pixels).save(
        path, format="JPEG", quality=95, subsampling=0
    )
    return path


@pytest.fixture
def noisy_png(tmp_path: Path) -> Path:
    path = tmp_path / "noisy.png"
    pixels = random.Random(42).randbytes(96 * 96 * 3)  # noqa: S311
    Image.frombytes("RGB", (96, 96), pixels).save(path, format="PNG")
    return path
