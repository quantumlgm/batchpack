import json
import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image, JpegImagePlugin
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.resize import resize_directory, resize_image
from batchpack.exceptions import InvalidResizeOptionsError
from batchpack.types import (
    ImageStatus,
    ResizeGravity,
    ResizeMode,
    ResizePreset,
    TargetFormat,
)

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


def _save_animated(path: Path, image_format: str) -> None:
    frames = [Image.new("RGB", (24, 12), color) for color in ("red", "green", "blue")]
    frames[0].save(
        path,
        format=image_format,
        save_all=True,
        append_images=frames[1:],
        duration=[100, 120, 140],
        loop=0,
    )


def test_resize_quality_controls_output_size(noisy_jpeg: Path) -> None:
    low = resize_image(path=noisy_jpeg, width=64, quality=20, force=True)
    high = resize_image(path=noisy_jpeg, width=64, quality=95, force=True)

    assert low.status is ImageStatus.SUCCESS
    assert high.status is ImageStatus.SUCCESS
    assert low.bytes_after < high.bytes_after


def test_resize_lossless_rejects_unsupported_format(noisy_jpeg: Path) -> None:
    result = resize_image(path=noisy_jpeg, width=32, lossless=True, force=True)

    assert result.status is ImageStatus.ERROR
    assert "Lossless mode is only supported" in str(result.error)


def test_no_upscale_keeps_dimensions(png_image: Path) -> None:
    single = resize_image(path=png_image, width=128, no_upscale=True, force=True)
    assert single.status is ImageStatus.SUCCESS
    assert single.dimensions_after == (64, 32)

    cover = resize_image(
        path=png_image,
        width=128,
        height=128,
        mode=ResizeMode.COVER,
        no_upscale=True,
        force=True,
    )
    assert cover.dimensions_after == (32, 32)

    stretch = resize_image(
        path=png_image,
        width=128,
        height=64,
        mode=ResizeMode.STRETCH,
        no_upscale=True,
        force=True,
    )
    assert stretch.dimensions_after == (64, 32)

    downscale = resize_image(path=png_image, width=32, no_upscale=True, force=True)
    assert downscale.dimensions_after == (32, 16)


@pytest.mark.parametrize(
    ("gravity", "expected"),
    [
        (ResizeGravity.LEFT, (255, 0, 0)),
        (ResizeGravity.RIGHT, (0, 0, 255)),
    ],
)
def test_cover_gravity_controls_crop_anchor(
    tmp_path: Path,
    gravity: ResizeGravity,
    expected: tuple[int, int, int],
) -> None:
    path = tmp_path / "wide.png"
    image = Image.new("RGB", (40, 20))
    for x in range(40):
        for y in range(20):
            image.putpixel((x, y), (255, 0, 0) if x < 20 else (0, 0, 255))
    image.save(path)

    result = resize_image(
        path=path,
        width=10,
        height=10,
        mode=ResizeMode.COVER,
        gravity=gravity,
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as cropped:
        assert cropped.size == (10, 10)
        assert cropped.getpixel((5, 5)) == expected


def test_cli_resize_no_upscale_and_gravity(tmp_path: Path, png_image: Path) -> None:
    no_upscale = runner.invoke(
        app,
        [
            "resize",
            str(png_image),
            "--width",
            "128",
            "--no-upscale",
            "--json",
        ],
    )
    assert no_upscale.exit_code == 0
    data = json.loads(no_upscale.output)
    assert data["dimensions_after"] == [64, 32]

    invalid_gravity = runner.invoke(
        app,
        ["resize", str(png_image), "--width", "32", "--gravity", "top"],
    )
    assert invalid_gravity.exit_code == 1
    assert "--gravity can only be used with --mode cover." in invalid_gravity.output


@pytest.mark.parametrize(
    ("suffix", "image_format"),
    [
        (".gif", "GIF"),
        (".webp", "WEBP"),
        (".avif", "AVIF"),
    ],
)
def test_resize_preserves_animation_frames(
    tmp_path: Path, suffix: str, image_format: str
) -> None:
    source = tmp_path / f"anim{suffix}"
    _save_animated(source, image_format)

    result = resize_image(source, width=12, force=True)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    assert result.output.suffix == suffix
    assert result.dimensions_before == (24, 12)
    assert result.dimensions_after == (12, 6)
    with Image.open(result.output) as image:
        assert image.format == image_format
        assert image.size == (12, 6)
        assert getattr(image, "is_animated", False) is True
        assert getattr(image, "n_frames", 1) == 3
        durations = []
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            image.load()
            assert image.size == (12, 6)
            durations.append(image.info.get("duration"))
        assert durations == [100, 120, 140]
        if image_format in ("GIF", "WEBP"):
            assert image.info.get("loop") == 0


def test_resize_animation_with_format_conversion(tmp_path: Path) -> None:
    source = tmp_path / "anim.gif"
    _save_animated(source, "GIF")

    animated_webp = resize_image(
        source, width=12, target_format=TargetFormat.WEBP, force=True
    )
    assert animated_webp.status is ImageStatus.SUCCESS
    assert animated_webp.output is not None
    assert animated_webp.output.name == "anim_w12.webp"
    with Image.open(animated_webp.output) as image:
        assert image.format == "WEBP"
        assert image.size == (12, 6)
        assert getattr(image, "n_frames", 1) == 3

    static_jpeg = resize_image(
        source, width=12, target_format=TargetFormat.JPEG, force=True
    )
    assert static_jpeg.status is ImageStatus.SUCCESS
    assert static_jpeg.output is not None
    assert static_jpeg.output.suffix == ".jpeg"
    with Image.open(static_jpeg.output) as image:
        assert image.format == "JPEG"
        assert image.size == (12, 6)
        assert not getattr(image, "is_animated", False)


def test_resize_cli_animation_format_json(tmp_path: Path) -> None:
    source = tmp_path / "anim.gif"
    _save_animated(source, "GIF")

    result = runner.invoke(
        app,
        [
            "resize",
            str(source),
            "--width",
            "12",
            "--format",
            "webp",
            "--json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    output = Path(payload["output"])
    assert output.name == "anim_w12.webp"
    assert payload["dimensions_after"] == [12, 6]
    with Image.open(output) as image:
        assert image.format == "WEBP"
        assert getattr(image, "n_frames", 1) == 3


def test_resize_format_flattens_alpha_for_jpeg_and_bmp(tmp_path: Path) -> None:
    source = tmp_path / "alpha.png"
    Image.new("RGBA", (32, 16), (255, 0, 0, 0)).save(source)

    for target_format, expected_suffix in (
        (TargetFormat.JPEG, ".jpeg"),
        (TargetFormat.BMP, ".bmp"),
    ):
        result = resize_image(
            source,
            width=16,
            target_format=target_format,
            force=True,
        )
        assert result.status is ImageStatus.SUCCESS
        assert result.output is not None
        assert result.output.suffix == expected_suffix
        with Image.open(result.output) as image:
            assert image.size == (16, 8)
            assert image.mode == "RGB"
            assert image.getpixel((0, 0)) == (255, 255, 255)


def test_resize_format_supports_lossless_and_rejects_lossless_jpeg(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    Image.new("RGB", (32, 16), (10, 120, 230)).save(source)

    webp = resize_image(
        source,
        width=16,
        target_format=TargetFormat.WEBP,
        lossless=True,
        force=True,
    )
    assert webp.status is ImageStatus.SUCCESS
    assert webp.output is not None
    with Image.open(webp.output) as image:
        assert image.format == "WEBP"
        assert image.getpixel((0, 0)) == (10, 120, 230)

    jpeg = resize_image(
        source,
        width=16,
        target_format=TargetFormat.JPEG,
        lossless=True,
        force=True,
    )
    assert jpeg.status is ImageStatus.ERROR
    assert jpeg.error


def test_resize_directory_format_preserves_subfolders(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    nested = source_dir / "2024"
    nested.mkdir(parents=True)
    source = nested / "photo.png"
    Image.new("RGB", (32, 16), "red").save(source)
    output_dir = tmp_path / "out"

    result = resize_directory(
        paths=[source],
        width=16,
        target_format=TargetFormat.WEBP,
        output_dir=output_dir,
        root_dir=source_dir,
        force=True,
    )

    assert result.success_count == 1
    output = result.results[0].output
    assert output is not None
    assert output == output_dir / "2024" / "photo_w16.webp"
    with Image.open(output) as image:
        assert image.format == "WEBP"
        assert image.size == (16, 8)


@pytest.mark.parametrize(
    ("suffix", "image_format"),
    [
        (".webp", "WEBP"),
        (".avif", "AVIF"),
        (".ico", "ICO"),
        (".tiff", "TIFF"),
    ],
)
def test_resize_real_formats(tmp_path: Path, suffix: str, image_format: str) -> None:
    source = tmp_path / f"sample{suffix}"
    Image.new("RGB", (32, 32), (10, 120, 230)).save(source, format=image_format)

    resized = resize_image(source, width=16, force=True)
    assert resized.status is ImageStatus.SUCCESS
    assert resized.output is not None
    with Image.open(resized.output) as image:
        assert image.format == image_format
        assert image.size == (16, 16)
