import io
import json
import random
from pathlib import Path

from PIL import Image
from typer.testing import CliRunner

from batchpack.cli import app

runner = CliRunner()


def test_cli_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    for command in ("convert", "optimize", "clear", "inspect", "resize"):
        assert command in result.output


def test_inspect_cli_json_output(exif_jpeg: Path) -> None:
    result = runner.invoke(app, ["inspect", str(exif_jpeg), "--json"])

    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["name"] == "photo.jpg"
    assert data["format"] == "JPEG"
    assert data["exif"]["has_gps"] is True


def test_inspect_cli_hints_hidden_exif(exif_jpeg: Path) -> None:
    result = runner.invoke(app, ["inspect", str(exif_jpeg)])

    assert result.exit_code == 0
    assert "use --exif to view" in result.output
    assert "Not found" not in result.output


def test_inspect_cli_prints_exif_tags(exif_jpeg: Path) -> None:
    result = runner.invoke(app, ["inspect", str(exif_jpeg), "--exif"])

    assert result.exit_code == 0
    assert "Make:" in result.output
    assert "TestCam" in result.output


def test_inspect_cli_reports_missing_metadata(png_image: Path) -> None:
    result = runner.invoke(app, ["inspect", str(png_image)])

    assert result.exit_code == 0
    assert "Not found" in result.output


def test_cli_reports_empty_directory(tmp_path: Path) -> None:
    result = runner.invoke(app, ["convert", str(tmp_path), "webp"])

    assert result.exit_code == 1
    assert "The directory is empty" in result.output


def test_cli_reports_invalid_image(tmp_path: Path) -> None:
    path = tmp_path / "bad.png"
    path.write_text("not an image")

    result = runner.invoke(app, ["inspect", str(path)])

    assert result.exit_code == 1
    assert "not an image" in result.output


def test_cli_reports_batch_errors_and_skips(tmp_path: Path) -> None:
    Image.new("RGB", (8, 8), "red").save(tmp_path / "good.png", format="PNG")
    Image.new("RGB", (8, 8), "blue").save(tmp_path / "existing.webp", format="WEBP")
    (tmp_path / "bad.png").write_text("not an image")

    result = runner.invoke(app, ["convert", str(tmp_path), "webp"])

    assert result.exit_code == 1
    assert "existing.webp" in result.output
    assert "already in WEBP format" in result.output
    assert "bad.png" in result.output
    assert "not an image" in result.output


def test_clear_cli_reports_batch_errors(tmp_path: Path) -> None:
    bad = tmp_path / "bad.png"
    bad.write_text("not an image")

    result = runner.invoke(app, ["clear", str(tmp_path)])

    assert result.exit_code == 1
    assert "bad.png" in result.output
    assert "not an image" in result.output


def test_cli_reports_corrupted_image(tmp_path: Path) -> None:
    data = io.BytesIO()
    pixels = random.Random(42).randbytes(64 * 64 * 3)  # noqa: S311
    Image.frombytes("RGB", (64, 64), pixels).save(data, format="PNG")
    path = tmp_path / "broken.png"
    path.write_bytes(data.getvalue()[: len(data.getvalue()) // 2])

    result = runner.invoke(app, ["inspect", str(path)])

    assert result.exit_code == 1
    assert "The file is corrupted." in result.output
    assert "Traceback" not in result.output
