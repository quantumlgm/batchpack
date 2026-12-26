import json
import random
from pathlib import Path

import pytest
from PIL import Image
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.convert import convert_image
from batchpack.core.optimize import optimize_image
from batchpack.core.resize import resize_image
from batchpack.exceptions import InvalidJobsError, InvalidQualityError
from batchpack.helpers import validate_jobs, validate_quality
from batchpack.types import (
    ImageStatus,
    OptimizePreset,
    ResizeGravity,
    ResizeMode,
    TargetFormat,
)

runner = CliRunner()


def _noisy_jpeg(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pixels = random.Random(11).randbytes(128 * 128 * 3)  # noqa: S311
    Image.frombytes("RGB", (128, 128), pixels).save(
        path, format="JPEG", quality=95, subsampling=0
    )
    return path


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


def test_quality_changes_output_for_convert_optimize_resize(
    noisy_jpeg: Path,
) -> None:
    low_convert = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.WEBP,
        quality=20,
        force=True,
    )
    high_convert = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.WEBP,
        quality=95,
        force=True,
    )
    assert low_convert.status is ImageStatus.SUCCESS
    assert high_convert.status is ImageStatus.SUCCESS
    assert low_convert.bytes_after < high_convert.bytes_after

    low_opt = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        quality=20,
        force=True,
    )
    high_opt = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        quality=95,
        force=True,
    )
    assert low_opt.status is ImageStatus.SUCCESS
    assert high_opt.status is ImageStatus.SUCCESS
    assert low_opt.bytes_after < high_opt.bytes_after

    low_resize = resize_image(path=noisy_jpeg, width=64, quality=20, force=True)
    high_resize = resize_image(path=noisy_jpeg, width=64, quality=95, force=True)
    assert low_resize.status is ImageStatus.SUCCESS
    assert high_resize.status is ImageStatus.SUCCESS
    assert low_resize.bytes_after < high_resize.bytes_after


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


def test_lossless_optimize_png_extra_skips_quantization(tmp_path: Path) -> None:
    path = tmp_path / "gradient.png"
    image = Image.new("RGB", (64, 64))
    for x in range(64):
        for y in range(64):
            image.putpixel((x, y), ((x * 5) % 256, (y * 7) % 256, ((x + y) * 3) % 256))
    image.save(path, format="PNG")

    result = optimize_image(
        path=path,
        preset=OptimizePreset.EXTRA,
        lossless=True,
    )

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as optimized:
        assert optimized.mode == "RGB"


def test_lossless_rejects_unsupported_formats(noisy_jpeg: Path) -> None:
    converted = convert_image(
        path=noisy_jpeg,
        target_format=TargetFormat.JPEG,
        lossless=True,
        force=True,
    )
    resized = resize_image(path=noisy_jpeg, width=32, lossless=True, force=True)
    optimized = optimize_image(
        path=noisy_jpeg,
        preset=OptimizePreset.HARD,
        lossless=True,
        force=True,
    )

    assert converted.status is ImageStatus.ERROR
    assert resized.status is ImageStatus.ERROR
    assert optimized.status is ImageStatus.ERROR
    assert "Lossless mode is only supported" in str(converted.error)
    assert "Lossless mode is only supported" in str(resized.error)
    assert "Lossless mode is only supported" in str(optimized.error)

    cli = runner.invoke(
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
    assert cli.exit_code == 1
    assert "Lossless mode is only supported" in json.loads(cli.output)["error"]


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
