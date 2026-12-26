import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image

from batchpack.core.optimize import optimize_directory, optimize_image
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


def test_optimize_normalizes_orientation_and_preserves_metadata(tmp_path: Path) -> None:
    path = tmp_path / "rotated.jpg"
    pixels = random.Random(43).randbytes(96 * 64 * 3)  # noqa: S311
    image = Image.frombytes("RGB", (96, 64), pixels)
    exif = Image.Exif()
    exif[ExifTags.Base.Orientation] = 6
    exif[ExifTags.Base.Make] = "TestCam"
    image.save(
        path,
        format="JPEG",
        quality=95,
        subsampling=0,
        exif=exif,
        icc_profile=b"test-icc-profile",
    )

    result = optimize_image(path=path, preset=OptimizePreset.HARD)

    assert result.status is ImageStatus.SUCCESS
    assert result.bytes_after < result.bytes_before
    assert result.output is not None
    with Image.open(result.output) as optimized:
        assert optimized.size == (64, 96)
        assert optimized.getexif().get(ExifTags.Base.Orientation) is None
        assert optimized.getexif().get(ExifTags.Base.Make) == "TestCam"
        assert optimized.info.get("icc_profile") == b"test-icc-profile"


def test_optimize_skips_already_optimized_file(tmp_path: Path) -> None:
    path = tmp_path / "photo_hard.jpg"
    Image.new("RGB", (16, 16), "red").save(path, format="JPEG", quality=95)

    result = optimize_image(path=path, preset=OptimizePreset.HARD)

    assert result.status is ImageStatus.SKIPPED
    assert result.details is not None
    assert "already optimized" in result.details


def test_optimize_directory_returns_results_sorted(tmp_path: Path) -> None:
    paths: list[Path] = []
    for name in ("c.png", "a.png", "b.png"):
        path = tmp_path / name
        Image.new("RGB", (8, 8), "green").save(path, format="PNG")
        paths.append(path)

    result = optimize_directory(
        paths=list(reversed(paths)),
        preset=OptimizePreset.GENTLY,
    )

    assert [item.path.name for item in result.results] == [
        "a.png",
        "b.png",
        "c.png",
    ]


def _noisy_rgb() -> Image.Image:
    pixels = random.Random(1).randbytes(64 * 64 * 3)  # noqa: S311
    return Image.frombytes("RGB", (64, 64), pixels)


def test_optimize_quality_controls_output_size(noisy_jpeg: Path) -> None:
    low = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        quality=20,
        force=True,
    )
    high = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        quality=95,
        force=True,
    )

    assert low.status is ImageStatus.SUCCESS
    assert high.status is ImageStatus.SUCCESS
    assert low.bytes_after < high.bytes_after


def test_optimize_lossless_png_extra_skips_quantization(tmp_path: Path) -> None:
    path = tmp_path / "gradient.png"
    image = Image.new("RGB", (64, 64))
    for x in range(64):
        for y in range(64):
            image.putpixel((x, y), ((x * 5) % 256, (y * 7) % 256, ((x + y) * 3) % 256))
    image.save(path, format="PNG")

    result = optimize_image(
        path=path,
        preset=OptimizePreset.EXTRA,
        lossless=True,
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as optimized:
        assert optimized.mode == "RGB"


def test_optimize_lossless_rejects_unsupported_format(noisy_jpeg: Path) -> None:
    result = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        lossless=True,
        force=True,
    )

    assert result.status is ImageStatus.ERROR
    assert "Lossless mode is only supported" in str(result.error)


def test_optimize_handles_jfif_jpeg_parameters(tmp_path: Path) -> None:
    jfif = tmp_path / "noisy.jfif"
    _noisy_rgb().save(jfif, format="JPEG", quality=95)

    result = optimize_image(jfif, preset=OptimizePreset.HARD)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.format == "JPEG"


@pytest.mark.parametrize(
    ("suffix", "image_format", "preset"),
    [
        (".webp", "WEBP", OptimizePreset.HARD),
        (".avif", "AVIF", OptimizePreset.EXTRA),
        (".ico", "ICO", OptimizePreset.EXTRA),
        (".tiff", "TIFF", OptimizePreset.EXTRA),
    ],
)
def test_optimize_real_formats(
    tmp_path: Path, suffix: str, image_format: str, preset: OptimizePreset
) -> None:
    source = tmp_path / f"noisy{suffix}"
    _noisy_rgb().save(source, format=image_format)

    result = optimize_image(source, preset=preset, force=True)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    assert result.bytes_after < result.bytes_before
    with Image.open(result.output) as image:
        assert image.format == image_format
        assert image.size == (64, 64)
