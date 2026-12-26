from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from batchpack.core.inspect import inspect_image


def test_inspect_image_basic_properties(rgba_png: Path) -> None:
    info = inspect_image(path=rgba_png)

    assert info.name == "alpha.png"
    assert info.full_path == rgba_png.resolve()
    assert info.format == "PNG"
    assert info.mode == "RGBA"
    assert (info.width, info.height) == (32, 32)
    assert info.aspect_ratio == "1:1"
    assert info.has_transparency is True
    assert info.size_bytes > 0


def test_inspect_image_reads_exif_summary(exif_jpeg: Path) -> None:
    info = inspect_image(path=exif_jpeg)

    assert info.format == "JPEG"
    assert info.aspect_ratio == "2:1"
    assert info.exif.has_gps is True
    assert info.exif.make == "TestCam"
    assert info.exif.model == "Model X"
    assert info.exif.date_taken == "2024:05:06 07:08:09"
    assert info.exif.tags_count > 0
    assert "Make" in info.exif.raw_tags


def test_inspect_image_opens_file_once(
    monkeypatch: pytest.MonkeyPatch, png_image: Path
) -> None:
    opened: list[Any] = []
    original_open = Image.open

    def counting_open(*args: Any, **kwargs: Any) -> Image.Image:
        opened.append(args[0])
        return original_open(*args, **kwargs)

    monkeypatch.setattr(Image, "open", counting_open)

    inspect_image(path=png_image)

    assert opened == [png_image]
