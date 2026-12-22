from pathlib import Path

from PIL import ExifTags, Image

from batchpack.core.clear import clear_image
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
