from pathlib import Path

import pytest
import typer
from PIL import Image

from batchpack.core.checks import image_check
from batchpack.exceptions import (
    CorruptedImageError,
    EmptyDirectoryError,
    ImageNotFoundError,
    InvalidImageError,
)
from batchpack.helpers import collect_paths, validate_input_path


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
