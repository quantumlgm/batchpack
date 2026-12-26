import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.inspect import inspect_directory, inspect_image
from batchpack.exceptions import EmptyDirectoryError
from batchpack.types import ImageStatus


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


def test_inspect_image_supports_jfif(tmp_path: Path) -> None:
    path = tmp_path / "photo.jfif"
    Image.new("RGB", (32, 16), "red").save(path, format="JPEG")

    assert inspect_image(path).format == "JPEG"


def test_inspect_reports_orientation_correct_dimensions(tmp_path: Path) -> None:
    path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (40, 20), "red").save(path, format="JPEG", exif=exif)

    info = inspect_image(path)

    assert info.exif.orientation == 6
    assert (info.width, info.height) == (20, 40)
    assert info.aspect_ratio == "1:2"


def test_inspect_directory_summary_problems_and_recursion(tmp_path: Path) -> None:
    good = tmp_path / "a.png"
    Image.new("RGB", (32, 16), "red").save(good, format="PNG")

    rotated = tmp_path / "b.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (40, 20), "blue").save(rotated, format="JPEG", exif=exif)

    broken = tmp_path / "c.png"
    broken.write_bytes(b"not an image")

    nested = tmp_path / "sub" / "d.png"
    nested.parent.mkdir()
    Image.new("RGB", (8, 8), "green").save(nested, format="PNG")

    summary = inspect_directory(tmp_path)

    assert summary.total_files == 3
    assert summary.valid_files == 2
    assert summary.error_files == 1
    assert summary.formats == {"JPEG": 1, "PNG": 1}
    assert summary.total_bytes == good.stat().st_size + rotated.stat().st_size
    assert [entry.path.name for entry in summary.entries] == [
        "a.png",
        "b.jpg",
        "c.png",
    ]
    rotated_entry = next(
        entry for entry in summary.entries if entry.path.name == "b.jpg"
    )
    assert rotated_entry.info is not None
    assert (rotated_entry.info.width, rotated_entry.info.height) == (20, 40)
    error_entry = summary.entries[-1]
    assert error_entry.status is ImageStatus.ERROR
    assert error_entry.error

    recursive = inspect_directory(tmp_path, recursive=True)
    assert recursive.total_files == 4
    assert recursive.valid_files == 3
    assert recursive.error_files == 1
    assert {entry.path.name for entry in recursive.entries} == {
        "a.png",
        "b.jpg",
        "c.png",
        "d.png",
    }


def test_inspect_directory_empty_raises(tmp_path: Path) -> None:
    with pytest.raises(EmptyDirectoryError):
        inspect_directory(tmp_path)


def test_inspect_directory_cli_json_text_and_error_exit(tmp_path: Path) -> None:
    good = tmp_path / "a.png"
    Image.new("RGB", (32, 16), "red").save(good, format="PNG")
    rotated = tmp_path / "b.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (40, 20), "blue").save(rotated, format="JPEG", exif=exif)
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"broken")

    runner = CliRunner()
    json_result = runner.invoke(app, ["inspect", str(tmp_path), "--json"])
    assert json_result.exit_code == 1
    payload = json.loads(json_result.output)
    assert payload["total_files"] == 3
    assert payload["valid_files"] == 2
    assert payload["error_files"] == 1
    entries = {Path(entry["path"]).name: entry for entry in payload["entries"]}
    assert entries["b.jpg"]["info"]["width"] == 20
    assert entries["b.jpg"]["info"]["height"] == 40
    assert entries["broken.png"]["status"] == "error"

    text_result = runner.invoke(app, ["inspect", str(tmp_path)])
    assert text_result.exit_code == 1
    assert "Files:" in text_result.output
    assert "Problems:" in text_result.output
    assert "broken.png" in text_result.output
    assert "20x40" in text_result.output

    empty = tmp_path / "empty"
    empty.mkdir()
    empty_result = runner.invoke(app, ["inspect", str(empty), "--json"])
    assert empty_result.exit_code == 1
    assert "error" in json.loads(empty_result.output)


def test_inspect_cli_json_orientation_dimensions(tmp_path: Path) -> None:
    path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (40, 20), "red").save(path, format="JPEG", exif=exif)

    result = CliRunner().invoke(app, ["inspect", str(path), "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["width"] == 20
    assert payload["height"] == 40
    assert payload["exif"]["orientation"] == 6
