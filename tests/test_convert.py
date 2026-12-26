from pathlib import Path

import pytest
from PIL import ExifTags, Image

from batchpack.core.convert import convert_directory, convert_image
from batchpack.types import ImageStatus, TargetFormat


def test_convert_image_to_webp(png_image: Path, tmp_path: Path) -> None:
    result = convert_image(path=png_image, target_format=TargetFormat.WEBP)

    assert result.status is ImageStatus.SUCCESS
    assert result.output == tmp_path / "sample.webp"
    assert result.bytes_before > 0
    assert result.bytes_after > 0
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.format == "WEBP"


def test_convert_rgba_to_jpeg_flattens_transparency(rgba_png: Path) -> None:
    result = convert_image(path=rgba_png, target_format=TargetFormat.JPEG)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.format == "JPEG"
        assert image.mode == "RGB"


def test_convert_skips_existing_output_without_force(png_image: Path) -> None:
    existing = png_image.with_suffix(".webp")
    existing.write_bytes(b"keep-me")

    skipped = convert_image(path=png_image, target_format=TargetFormat.WEBP)

    assert skipped.status is ImageStatus.SKIPPED
    assert existing.read_bytes() == b"keep-me"

    converted = convert_image(
        path=png_image, target_format=TargetFormat.WEBP, force=True
    )

    assert converted.status is ImageStatus.SUCCESS
    with Image.open(existing) as image:
        assert image.format == "WEBP"


def test_convert_image_to_output_dir(png_image: Path, tmp_path: Path) -> None:
    output_dir = tmp_path / "export" / "nested"

    result = convert_image(
        path=png_image, target_format=TargetFormat.WEBP, output_dir=output_dir
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output == output_dir / "sample.webp"
    assert result.output is not None
    assert result.output.is_file()


def test_convert_skips_same_format(png_image: Path) -> None:
    result = convert_image(path=png_image, target_format=TargetFormat.PNG)

    assert result.status is ImageStatus.SKIPPED
    assert result.details is not None
    assert "already in PNG format" in result.details


def test_convert_preserves_metadata(tmp_path: Path) -> None:
    source = tmp_path / "meta.jpg"
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "TestCam"
    Image.new("RGB", (32, 32), "blue").save(
        source, format="JPEG", exif=exif, icc_profile=b"test-icc-profile"
    )

    result = convert_image(path=source, target_format=TargetFormat.WEBP)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.info.get("icc_profile") == b"test-icc-profile"
        assert image.getexif().get(ExifTags.Base.Make) == "TestCam"


def test_convert_directory_processes_files(tmp_path: Path) -> None:
    paths: list[Path] = []
    for name in ("a.png", "b.png"):
        path = tmp_path / name
        Image.new("RGB", (8, 8), "green").save(path, format="PNG")
        paths.append(path)
    progress: list[Path] = []

    result = convert_directory(
        paths=paths,
        target_format=TargetFormat.WEBP,
        on_progress=lambda item: progress.append(item.path),
    )

    assert result.success_count == 2
    assert len(progress) == 2
    assert (tmp_path / "a.webp").is_file()
    assert (tmp_path / "b.webp").is_file()


def test_convert_tif_to_png_and_skip_tiff_alias(tmp_path: Path) -> None:
    source = tmp_path / "scan.tif"
    Image.new("RGB", (8, 8), "red").save(source, format="TIFF")

    converted = convert_image(path=source, target_format=TargetFormat.PNG)

    assert converted.status is ImageStatus.SUCCESS
    assert converted.output == tmp_path / "scan.png"
    assert converted.output is not None
    with Image.open(converted.output) as image:
        assert image.format == "PNG"

    skipped = convert_image(path=source, target_format=TargetFormat.TIFF)

    assert skipped.status is ImageStatus.SKIPPED
    assert skipped.details is not None
    assert "already in TIFF format" in skipped.details


def test_convert_directory_returns_results_sorted(tmp_path: Path) -> None:
    paths: list[Path] = []
    for name in ("c.png", "a.png", "b.png"):
        path = tmp_path / name
        Image.new("RGB", (8, 8), "green").save(path, format="PNG")
        paths.append(path)

    result = convert_directory(
        paths=list(reversed(paths)),
        target_format=TargetFormat.WEBP,
    )

    assert [item.path.name for item in result.results] == [
        "a.png",
        "b.png",
        "c.png",
    ]
    assert result.success_count == 3


def test_convert_quality_controls_output_size(noisy_jpeg: Path) -> None:
    low = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.WEBP,
        quality=20,
        force=True,
    )
    high = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.WEBP,
        quality=95,
        force=True,
    )

    assert low.status is ImageStatus.SUCCESS
    assert high.status is ImageStatus.SUCCESS
    assert low.bytes_after < high.bytes_after


def test_lossless_webp_preserves_pixels(noisy_png: Path) -> None:
    result = convert_image(
        path=noisy_png,
        target_format=TargetFormat.WEBP,
        lossless=True,
        force=True,
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(noisy_png) as source, Image.open(result.output) as converted:
        assert converted.format == "WEBP"
        assert converted.tobytes() == source.tobytes()


def test_convert_lossless_rejects_unsupported_format(noisy_jpeg: Path) -> None:
    result = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.JPEG,
        lossless=True,
        force=True,
    )

    assert result.status is ImageStatus.ERROR
    assert "Lossless mode is only supported" in str(result.error)


def test_convert_jfif_input_to_png(tmp_path: Path) -> None:
    jfif = tmp_path / "photo.jfif"
    Image.new("RGB", (32, 16), "red").save(jfif, format="JPEG")

    converted = convert_image(path=jfif, target_format=TargetFormat.PNG)

    assert converted.status is ImageStatus.SUCCESS
    assert converted.output is not None
    with Image.open(converted.output) as image:
        assert image.format == "PNG"
        assert image.size == (32, 16)


@pytest.mark.parametrize(
    ("target_format", "expected_format", "extension"),
    [
        (TargetFormat.AVIF, "AVIF", ".avif"),
        (TargetFormat.ICO, "ICO", ".ico"),
        (TargetFormat.TIFF, "TIFF", ".tiff"),
        (TargetFormat.WEBP, "WEBP", ".webp"),
    ],
)
def test_convert_real_encoding_and_roundtrip(
    tmp_path: Path,
    target_format: TargetFormat,
    expected_format: str,
    extension: str,
) -> None:
    source = tmp_path / "source.png"
    Image.new("RGB", (64, 64), (10, 120, 230)).save(source)

    converted = convert_image(path=source, target_format=target_format)

    assert converted.status is ImageStatus.SUCCESS
    assert converted.output is not None
    assert converted.output.suffix == extension
    with Image.open(converted.output) as image:
        assert image.format == expected_format
        assert image.size == (64, 64)
        image.load()
        pixel = image.getpixel((0, 0))
        assert isinstance(pixel, tuple)
        assert all(
            abs(channel - expected) <= 25
            for channel, expected in zip(pixel, (10, 120, 230), strict=True)
        )

    roundtrip = convert_image(
        path=converted.output, target_format=TargetFormat.PNG, force=True
    )
    assert roundtrip.status is ImageStatus.SUCCESS
    assert roundtrip.output is not None
    with Image.open(roundtrip.output) as image:
        assert image.format == "PNG"
        assert image.size == (64, 64)
