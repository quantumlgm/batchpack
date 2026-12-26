import io
import random
from pathlib import Path
from typing import Any

import pytest
import typer
from PIL import Image

from batchpack.core.checks import image_check
from batchpack.exceptions import (
    CorruptedImageError,
    EmptyDirectoryError,
    ImageNotFoundError,
    InvalidImageError,
    InvalidJobsError,
    InvalidQualityError,
)
from batchpack.helpers import (
    collect_paths,
    validate_input_path,
    validate_jobs,
    validate_quality,
)
from batchpack.types import SupportedExtension, TargetFormat


def test_image_check_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ImageNotFoundError):
        image_check(tmp_path / "missing.png")


def test_image_check_rejects_unsupported_extension(tmp_path: Path) -> None:
    path = tmp_path / "image.gif"
    path.write_bytes(b"data")

    with pytest.raises(InvalidImageError):
        image_check(path)


def test_image_check_rejects_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.png"
    path.touch()

    with pytest.raises(CorruptedImageError):
        image_check(path)


def test_image_check_rejects_fake_image(tmp_path: Path) -> None:
    path = tmp_path / "fake.png"
    path.write_text("not an image")

    with pytest.raises(InvalidImageError):
        image_check(path)


def test_collect_paths_filters_and_recurses(tmp_path: Path) -> None:
    Image.new("RGB", (4, 4), "red").save(tmp_path / "root.png", format="PNG")
    nested = tmp_path / "nested"
    nested.mkdir()
    Image.new("RGB", (4, 4), "red").save(nested / "child.jpg", format="JPEG")
    (tmp_path / "notes.txt").write_text("skip")

    assert {p.name for p in collect_paths(tmp_path)} == {"root.png"}
    assert {p.name for p in collect_paths(tmp_path, recursive=True)} == {
        "root.png",
        "child.jpg",
    }


def test_collect_paths_rejects_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(EmptyDirectoryError):
        collect_paths(tmp_path)


def test_validate_input_path_rejects_recursive_for_file(tmp_path: Path) -> None:
    path = tmp_path / "sample.png"
    path.touch()

    with pytest.raises(typer.BadParameter):
        validate_input_path(path, recursive=True)


@pytest.mark.parametrize(
    ("image_format", "suffix"), [("PNG", ".png"), ("JPEG", ".jpg")]
)
def test_image_check_rejects_truncated_image(
    tmp_path: Path, image_format: str, suffix: str
) -> None:
    data = io.BytesIO()
    pixels = random.Random(42).randbytes(64 * 64 * 3)  # noqa: S311
    Image.frombytes("RGB", (64, 64), pixels).save(data, format=image_format)
    path = tmp_path / f"truncated{suffix}"
    path.write_bytes(data.getvalue()[: len(data.getvalue()) // 2])

    with pytest.raises(CorruptedImageError):
        image_check(path)


def test_image_check_opens_image_once(
    monkeypatch: pytest.MonkeyPatch, png_image: Path
) -> None:
    opened: list[Any] = []
    original_open = Image.open

    def counting_open(*args: Any, **kwargs: Any) -> Image.Image:
        opened.append(args[0])
        return original_open(*args, **kwargs)

    monkeypatch.setattr(Image, "open", counting_open)

    image_check(png_image)

    assert opened == [png_image]


def test_collect_paths_is_sorted_and_includes_tif(tmp_path: Path) -> None:
    for name, image_format in (
        ("c.png", "PNG"),
        ("a.tif", "TIFF"),
        ("b.jpg", "JPEG"),
    ):
        Image.new("RGB", (4, 4), "red").save(tmp_path / name, format=image_format)

    assert [p.name for p in collect_paths(tmp_path)] == [
        "a.tif",
        "b.jpg",
        "c.png",
    ]


def test_tif_extension_and_format_alias() -> None:
    assert ".tif" in SupportedExtension
    assert TargetFormat(".tif") is TargetFormat.TIFF
    assert TargetFormat("tif") is TargetFormat.TIFF


def test_validate_quality_and_jobs() -> None:
    validate_quality(None)
    validate_quality(1)
    validate_quality(100)
    with pytest.raises(InvalidQualityError):
        validate_quality(0)
    with pytest.raises(InvalidQualityError):
        validate_quality(101)

    validate_jobs(None)
    validate_jobs(1)
    with pytest.raises(InvalidJobsError):
        validate_jobs(0)
    with pytest.raises(InvalidJobsError):
        validate_jobs(-1)


def test_jfif_and_gif_extensions_are_supported(tmp_path: Path) -> None:
    assert ".jfif" in SupportedExtension
    assert ".gif" in SupportedExtension
    assert TargetFormat(".jfif") is TargetFormat.JPEG
    assert TargetFormat("jfif") is TargetFormat.JPEG

    jfif = tmp_path / "photo.jfif"
    Image.new("RGB", (32, 16), "red").save(jfif, format="JPEG")

    assert collect_paths(tmp_path) == [jfif]
