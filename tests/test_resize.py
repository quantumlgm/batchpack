import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image, JpegImagePlugin
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.resize import resize_directory, resize_image
from batchpack.exceptions import InvalidResizeOptionsError
from batchpack.types import ImageStatus, ResizeMode, ResizePreset

runner = CliRunner()


def test_resize_width_preserves_aspect_ratio(png_image: Path) -> None:
    result = resize_image(path=png_image, width=32)

    assert result.status is ImageStatus.SUCCESS
    assert result.output == png_image.with_name("sample_w32.png")
    assert result.dimensions_before == (64, 32)
    assert result.dimensions_after == (32, 16)
    assert result.output is not None
    with Image.open(result.output) as resized:
        assert resized.size == (32, 16)


def test_resize_height_preserves_aspect_ratio(png_image: Path) -> None:
    result = resize_image(path=png_image, height=16)

    assert result.status is ImageStatus.SUCCESS
    assert result.output == png_image.with_name("sample_h16.png")
    assert result.output is not None
    with Image.open(result.output) as resized:
        assert resized.size == (32, 16)


def test_resize_modes(png_image: Path) -> None:
    result = resize_image(
        path=png_image,
        width=32,
        height=32,
        mode=ResizeMode.CONTAIN,
        force=True,
    )
    assert result.output is not None
    with Image.open(result.output) as contained:
        assert contained.size == (32, 16)

    result = resize_image(
        path=png_image,
        width=32,
        height=32,
        mode=ResizeMode.COVER,
        force=True,
    )
    assert result.output is not None
    with Image.open(result.output) as covered:
        assert covered.size == (32, 32)

    result = resize_image(
        path=png_image,
        width=32,
        height=32,
        mode=ResizeMode.STRETCH,
        force=True,
    )
    assert result.output is not None
    with Image.open(result.output) as stretched:
        assert stretched.size == (32, 32)


def test_resize_preset(png_image: Path) -> None:
    result = resize_image(
        path=png_image,
        preset=ResizePreset.FAVICON,
        mode=ResizeMode.COVER,
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output == png_image.with_name("sample_favicon.png")
    assert result.output is not None
    with Image.open(result.output) as resized:
        assert resized.size == (64, 64)


def test_resize_preserves_orientation_and_metadata(tmp_path: Path) -> None:
    path = tmp_path / "rotated.jpg"
    pixels = random.Random(42).randbytes(96 * 64 * 3)  # noqa: S311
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

    result = resize_image(path=path, width=32)

    assert result.status is ImageStatus.SUCCESS
    assert result.dimensions_before == (64, 96)
    assert result.dimensions_after == (32, 48)
    assert result.output is not None
    with Image.open(result.output) as resized:
        assert resized.size == (32, 48)
        assert resized.getexif().get(ExifTags.Base.Orientation) is None
        assert resized.getexif().get(ExifTags.Base.Make) == "TestCam"
        assert resized.info.get("icc_profile") == b"test-icc-profile"


def test_resize_skips_existing_output_and_overwrites_with_force(
    png_image: Path,
) -> None:
    first = resize_image(path=png_image, width=32)
    second = resize_image(path=png_image, width=32)
    overwritten = resize_image(path=png_image, width=32, force=True)

    assert first.status is ImageStatus.SUCCESS
    assert second.status is ImageStatus.SKIPPED
    assert second.details is not None
    assert "already exists" in second.details
    assert overwritten.status is ImageStatus.SUCCESS


def test_resize_skips_already_resized_file(png_image: Path) -> None:
    first = resize_image(path=png_image, width=32)
    assert first.output is not None

    second = resize_image(path=first.output, width=32)

    assert second.status is ImageStatus.SKIPPED
    assert second.details == "already resized"


def test_resize_rejects_preset_with_dimensions(png_image: Path) -> None:
    with pytest.raises(InvalidResizeOptionsError):
        resize_image(path=png_image, preset=ResizePreset.SQUARE, width=32)


def test_resize_requires_target(png_image: Path) -> None:
    with pytest.raises(InvalidResizeOptionsError):
        resize_image(path=png_image)


def test_resize_directory_processes_batch(tmp_path: Path) -> None:
    paths = []
    for name in ("two.png", "one.png"):
        path = tmp_path / name
        Image.new("RGB", (64, 32), "red").save(path, format="PNG")
        paths.append(path)

    result = resize_directory(
        paths=paths,
        width=32,
        output_dir=tmp_path / "out",
    )

    assert result.success_count == 2
    assert result.error_count == 0
    assert [item.path.name for item in result.results] == ["one.png", "two.png"]
    assert (tmp_path / "out" / "one_w32.png").exists()
    assert (tmp_path / "out" / "two_w32.png").exists()


def test_resize_preserves_jpeg_quality(tmp_path: Path) -> None:
    path = tmp_path / "photo.jpg"
    pixels = random.Random(7).randbytes(96 * 64 * 3)  # noqa: S311
    Image.frombytes("RGB", (96, 64), pixels).save(
        path,
        format="JPEG",
        quality=70,
        subsampling=1,
    )
    with Image.open(path) as source:
        source_qtables = getattr(source, "quantization", None)
        source_sampling = JpegImagePlugin.get_sampling(source)
    assert source_qtables is not None

    result = resize_image(path=path, width=48)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    assert result.dimensions_before == (96, 64)
    assert result.dimensions_after == (48, 32)
    with Image.open(result.output) as resized:
        assert resized.size == (48, 32)
        assert getattr(resized, "quantization", None) == source_qtables
        assert JpegImagePlugin.get_sampling(resized) == source_sampling


def test_resize_cli(png_image: Path) -> None:
    result = runner.invoke(app, ["resize", str(png_image), "--width", "32"])

    assert result.exit_code == 0
    assert "Dimensions:" in result.output
    assert "64x32" in result.output
    assert "32x16" in result.output
    assert (png_image.with_name("sample_w32.png")).exists()


def test_resize_cli_batch_shows_dimensions(tmp_path: Path) -> None:
    for name in ("one.png", "two.png"):
        Image.new("RGB", (64, 32), "red").save(tmp_path / name, format="PNG")

    result = runner.invoke(
        app,
        ["resize", str(tmp_path), "--width", "32", "-o", str(tmp_path / "out")],
    )

    assert result.exit_code == 0
    assert "Resized:" in result.output
    assert "64x32" in result.output
    assert "32x16" in result.output


def test_resize_cli_invalid_options(png_image: Path) -> None:
    result = runner.invoke(
        app,
        ["resize", str(png_image), "square", "--width", "32"],
    )

    assert result.exit_code == 1
    assert "Preset cannot be combined" in result.output
