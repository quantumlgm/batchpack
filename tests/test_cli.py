import io
import json
import random
from pathlib import Path

import pytest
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


def _noisy_jpeg(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pixels = random.Random(11).randbytes(128 * 128 * 3)  # noqa: S311
    Image.frombytes("RGB", (128, 128), pixels).save(
        path, format="JPEG", quality=95, subsampling=0
    )
    return path


@pytest.mark.parametrize(
    ("args", "expected_path"),
    [
        (["convert", "webp"], "2024/a.webp"),
        (["optimize"], "2024/a_hard.jpg"),
        (["clear"], "2024/a_cleared.jpg"),
        (["resize", "--width", "32"], "2024/a_w32.jpg"),
    ],
)
def test_recursive_output_preserves_subfolders(
    tmp_path: Path, args: list[str], expected_path: str
) -> None:
    source = tmp_path / "source"
    _noisy_jpeg(source / "2024" / "a.jpg")
    _noisy_jpeg(source / "2025" / "a.jpg")
    output = tmp_path / "out"
    command, *rest = args
    result = runner.invoke(
        app,
        [
            command,
            str(source),
            *rest,
            "--recursive",
            "--output",
            str(output),
            "--jobs",
            "1",
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert len(data["results"]) == 2
    assert all(item["status"] == "success" for item in data["results"])
    assert (output / expected_path).exists()
    assert (output / "2024" / Path(expected_path).name).exists()
    assert (output / "2025" / Path(expected_path).name).exists()


def test_quality_and_jobs_validation_cli_json(png_image: Path) -> None:
    for value in ("0", "101"):
        result = runner.invoke(
            app,
            [
                "convert",
                str(png_image),
                "webp",
                "--quality",
                value,
                "--json",
            ],
        )
        assert result.exit_code == 1
        assert (
            "Quality must be between 1 and 100." in json.loads(result.output)["error"]
        )

    result = runner.invoke(
        app,
        ["resize", str(png_image), "--width", "32", "--jobs", "0", "--json"],
    )
    assert result.exit_code == 1
    assert "--jobs must be greater than 0." in json.loads(result.output)["error"]


@pytest.mark.parametrize(
    ("args", "expected_status"),
    [
        (["convert", "webp"], "success"),
        (["optimize"], "success"),
        (["clear"], "success"),
        (["resize", "--width", "32"], "success"),
    ],
)
def test_single_file_json_output(
    tmp_path: Path, args: list[str], expected_status: str
) -> None:
    source = _noisy_jpeg(tmp_path / "source.jpg")
    command, *rest = args
    result = runner.invoke(app, [command, str(source), *rest, "--json"])

    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["status"] == expected_status
    assert data["path"] == str(source)
    assert data["output"] is not None


def test_cli_json_batch_error_result(tmp_path: Path) -> None:
    bad = tmp_path / "bad.png"
    bad.write_text("not an image")

    result = runner.invoke(app, ["clear", str(tmp_path), "--json"])

    assert result.exit_code == 1
    data = json.loads(result.output)
    assert data["results"][0]["status"] == "error"
    assert data["results"][0]["error"] == (
        "The file is not an image or contains an unsupported format."
    )


def test_cli_rejects_lossless_unsupported_format(noisy_jpeg: Path) -> None:
    result = runner.invoke(
        app,
        [
            "convert",
            str(noisy_jpeg),
            "jpeg",
            "--lossless",
            "--force",
            "--json",
        ],
    )

    assert result.exit_code == 1
    assert "Lossless mode is only supported" in json.loads(result.output)["error"]
