import json
import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image, JpegImagePlugin
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.clear import clear_directory, clear_image
from batchpack.types import ImageStatus


def test_clear_removes_metadata(exif_jpeg: Path) -> None:
    result = clear_image(path=exif_jpeg)

    assert result.status is ImageStatus.SUCCESS
    assert result.output == exif_jpeg.with_name("photo_cleared.jpg")
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.format == "JPEG"
        exif = image.getexif()
        assert dict(exif) == {}
        assert exif.get_ifd(ExifTags.IFD.GPSInfo) == {}


def test_clear_keeps_only_requested_metadata(exif_jpeg: Path) -> None:
    result = clear_image(path=exif_jpeg, keep_camera=True)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        exif = image.getexif()
        assert exif.get(ExifTags.Base.Make) == "TestCam"
        assert exif.get(ExifTags.Base.Model) == "Model X"
        assert exif.get_ifd(ExifTags.IFD.GPSInfo) == {}
        assert (
            exif.get_ifd(ExifTags.IFD.Exif).get(ExifTags.Base.DateTimeOriginal) is None
        )


def test_clear_keeps_all_metadata_groups(exif_jpeg: Path) -> None:
    result = clear_image(
        path=exif_jpeg, keep_geo=True, keep_date=True, keep_camera=True
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        exif = image.getexif()
        assert exif.get(ExifTags.Base.Make) == "TestCam"
        assert exif.get(ExifTags.Base.DateTime) == "2024:05:06 07:08:09"
        assert (
            exif.get_ifd(ExifTags.IFD.Exif).get(ExifTags.Base.DateTimeOriginal)
            == "2024:05:06 07:08:09"
        )
        assert exif.get_ifd(ExifTags.IFD.GPSInfo) != {}


def test_clear_skips_already_cleared_file(tmp_path: Path) -> None:
    path = tmp_path / "photo_cleared.jpg"
    Image.new("RGB", (8, 8), "white").save(path, format="JPEG")

    result = clear_image(path=path)

    assert result.status is ImageStatus.SKIPPED
    assert result.details is not None
    assert "already cleared" in result.details


def test_clear_preserves_jpeg_quality(tmp_path: Path) -> None:
    path = tmp_path / "photo.jpg"
    pixels = random.Random(7).randbytes(96 * 96 * 3)  # noqa: S311
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "TestCam"
    Image.frombytes("RGB", (96, 96), pixels).save(
        path,
        format="JPEG",
        quality=70,
        subsampling=1,
        exif=exif,
    )
    with Image.open(path) as source:
        source_qtables = getattr(source, "quantization", None)
        source_sampling = JpegImagePlugin.get_sampling(source)
    assert source_qtables is not None

    result = clear_image(path=path)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as cleared:
        assert getattr(cleared, "quantization", None) == source_qtables
        assert JpegImagePlugin.get_sampling(cleared) == source_sampling
        assert cleared.getexif().get(ExifTags.Base.Make) is None
    assert result.bytes_after < result.bytes_before


def test_clear_directory_returns_results_sorted(tmp_path: Path) -> None:
    paths: list[Path] = []
    for name in ("c.png", "a.png", "b.png"):
        path = tmp_path / name
        Image.new("RGB", (8, 8), "green").save(path, format="PNG")
        paths.append(path)

    result = clear_directory(paths=list(reversed(paths)))

    assert [item.path.name for item in result.results] == [
        "a.png",
        "b.png",
        "c.png",
    ]
    assert result.success_count == 3


def test_clear_preserves_or_strips_icc_profile(tmp_path: Path) -> None:
    source = tmp_path / "profile.jpg"
    Image.new("RGB", (16, 16), "red").save(
        source, format="JPEG", icc_profile=b"fake-icc-profile"
    )

    kept = clear_image(path=source, output_path=tmp_path / "kept.jpg")
    assert kept.status is ImageStatus.SUCCESS
    assert kept.output is not None
    with Image.open(kept.output) as image:
        assert image.info.get("icc_profile") == b"fake-icc-profile"

    stripped = clear_image(
        path=source, output_path=tmp_path / "stripped.jpg", strip_icc=True
    )
    assert stripped.status is ImageStatus.SUCCESS
    assert stripped.output is not None
    with Image.open(stripped.output) as image:
        assert "icc_profile" not in image.info

    output_dir = tmp_path / "out"
    folder = clear_directory(
        paths=[source], output_dir=output_dir, strip_icc=True, force=True
    )
    assert folder.success_count == 1
    assert folder.details is not None
    assert "ICC" in folder.details
    output = folder.results[0].output
    assert output is not None
    with Image.open(output) as image:
        assert "icc_profile" not in image.info


def test_clear_cli_strip_icc(tmp_path: Path) -> None:
    source = tmp_path / "profile.jpg"
    Image.new("RGB", (16, 16), "red").save(
        source, format="JPEG", icc_profile=b"fake-icc-profile"
    )

    result = CliRunner().invoke(
        app, ["clear", str(source), "--strip-icc", "--force", "--json"]
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    with Image.open(payload["output"]) as image:
        assert "icc_profile" not in image.info


@pytest.mark.parametrize(
    ("suffix", "image_format"),
    [
        (".webp", "WEBP"),
        (".avif", "AVIF"),
        (".ico", "ICO"),
        (".tiff", "TIFF"),
    ],
)
def test_clear_real_formats(tmp_path: Path, suffix: str, image_format: str) -> None:
    source = tmp_path / f"sample{suffix}"
    Image.new("RGB", (32, 32), (10, 120, 230)).save(source, format=image_format)

    cleared = clear_image(source, force=True)
    assert cleared.status is ImageStatus.SUCCESS
    assert cleared.output is not None
    with Image.open(cleared.output) as image:
        assert image.format == image_format
        assert image.size == (32, 32)
