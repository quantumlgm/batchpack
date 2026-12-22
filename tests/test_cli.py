import json
from pathlib import Path

from typer.testing import CliRunner

from batchpack.cli import app

runner = CliRunner()


def test_cli_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    for command in ("convert", "optimize", "clear", "inspect"):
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
