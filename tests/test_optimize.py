from pathlib import Path

import pytest
from PIL import Image

from batchpack.core.optimize import optimize_image
from batchpack.types import ImageStatus, OptimizePreset


@pytest.mark.parametrize(
    ("preset", "suffix"),
    [
        (OptimizePreset.GENTLY, "_gently"),
        (OptimizePreset.HARD, "_hard"),
        (OptimizePreset.EXTRA, "_extra"),
    ],
)
def test_optimize_jpeg_reduces_size(
    noisy_jpeg: Path, preset: OptimizePreset, suffix: str
) -> None:
    result = optimize_image(path=noisy_jpeg, preset=preset)

    assert result.status is ImageStatus.SUCCESS
    assert result.output == noisy_jpeg.with_name(f"noisy{suffix}.jpg")
    assert result.bytes_after < result.bytes_before


def test_optimize_png_extra_quantizes_image(noisy_png: Path) -> None:
    result = optimize_image(path=noisy_png, preset=OptimizePreset.EXTRA)

    assert result.status is ImageStatus.SUCCESS
    assert result.bytes_after < result.bytes_before
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.mode == "P"


def test_optimize_skips_already_optimized_file(tmp_path: Path) -> None:
    path = tmp_path / "photo_hard.jpg"
    Image.new("RGB", (16, 16), "red").save(path, format="JPEG", quality=95)

    result = optimize_image(path=path, preset=OptimizePreset.HARD)

    assert result.status is ImageStatus.SKIPPED
    assert result.details is not None
    assert "already optimized" in result.details
