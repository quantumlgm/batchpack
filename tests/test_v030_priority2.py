import json
import random
from pathlib import Path

import pytest
from PIL import Image
from typer.testing import CliRunner

from batchpack.cli import app
from batchpack.core.clear import clear_directory, clear_image
from batchpack.core.convert import convert_image
from batchpack.core.inspect import inspect_directory, inspect_image
from batchpack.core.optimize import optimize_image
from batchpack.core.resize import resize_directory, resize_image
from batchpack.exceptions import EmptyDirectoryError
from batchpack.helpers import collect_paths
from batchpack.types import (
    ImageStatus,
    OptimizePreset,
    SupportedExtension,
    TargetFormat,
)


def _save_animated(path: Path, image_format: str) -> None:
    frames = [Image.new("RGB", (24, 12), color) for color in ("red", "green", "blue")]
    frames[0].save(
        path,
        format=image_format,
        save_all=True,
        append_images=frames[1:],
        duration=[100, 120, 140],
        loop=0,
    )


def _noisy_image() -> Image.Image:
    pixels = random.Random(1).randbytes(64 * 64 * 3)  # noqa: S311
    return Image.frombytes("RGB", (64, 64), pixels)


def test_jfif_and_gif_extensions_are_supported(tmp_path: Path) -> None:
    assert ".jfif" in SupportedExtension
    assert ".gif" in SupportedExtension
    assert TargetFormat(".jfif") is TargetFormat.JPEG
    assert TargetFormat("jfif") is TargetFormat.JPEG

    jfif = tmp_path / "photo.jfif"
    Image.new("RGB", (32, 16), "red").save(jfif, format="JPEG")

    assert collect_paths(tmp_path) == [jfif]
    assert inspect_image(jfif).format == "JPEG"

    converted = convert_image(path=jfif, target_format=TargetFormat.PNG)
    assert converted.status is ImageStatus.SUCCESS
    assert converted.output is not None
    with Image.open(converted.output) as image:
        assert image.format == "PNG"
        assert image.size == (32, 16)


def test_optimize_handles_jfif_jpeg_parameters(tmp_path: Path) -> None:
    jfif = tmp_path / "noisy.jfif"
    _noisy_image().save(jfif, format="JPEG", quality=95)

    result = optimize_image(jfif, preset=OptimizePreset.HARD)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    with Image.open(result.output) as image:
        assert image.format == "JPEG"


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
        (".gif", "GIF"),
        (".webp", "WEBP"),
        (".avif", "AVIF"),
    ],
)
def test_resize_preserves_animation_frames(
    tmp_path: Path, suffix: str, image_format: str
) -> None:
    source = tmp_path / f"anim{suffix}"
    _save_animated(source, image_format)

    result = resize_image(source, width=12, force=True)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    assert result.output.suffix == suffix
    assert result.dimensions_before == (24, 12)
    assert result.dimensions_after == (12, 6)
    with Image.open(result.output) as image:
        assert image.format == image_format
        assert image.size == (12, 6)
        assert getattr(image, "is_animated", False) is True
        assert getattr(image, "n_frames", 1) == 3
        durations = []
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            image.load()
            assert image.size == (12, 6)
            durations.append(image.info.get("duration"))
        assert durations == [100, 120, 140]
        if image_format in ("GIF", "WEBP"):
            assert image.info.get("loop") == 0


def test_resize_animation_with_format_conversion(tmp_path: Path) -> None:
    source = tmp_path / "anim.gif"
    _save_animated(source, "GIF")

    animated_webp = resize_image(
        source, width=12, target_format=TargetFormat.WEBP, force=True
    )
    assert animated_webp.status is ImageStatus.SUCCESS
    assert animated_webp.output is not None
    assert animated_webp.output.name == "anim_w12.webp"
    with Image.open(animated_webp.output) as image:
        assert image.format == "WEBP"
        assert image.size == (12, 6)
        assert getattr(image, "n_frames", 1) == 3

    static_jpeg = resize_image(
        source, width=12, target_format=TargetFormat.JPEG, force=True
    )
    assert static_jpeg.status is ImageStatus.SUCCESS
    assert static_jpeg.output is not None
    assert static_jpeg.output.suffix == ".jpeg"
    with Image.open(static_jpeg.output) as image:
        assert image.format == "JPEG"
        assert image.size == (12, 6)
        assert not getattr(image, "is_animated", False)


def test_resize_cli_animation_format_json(tmp_path: Path) -> None:
    source = tmp_path / "anim.gif"
    _save_animated(source, "GIF")

    result = CliRunner().invoke(
        app,
        [
            "resize",
            str(source),
            "--width",
            "12",
            "--format",
            "webp",
            "--json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.output)
    output = Path(payload["output"])
    assert output.name == "anim_w12.webp"
    assert payload["dimensions_after"] == [12, 6]
    with Image.open(output) as image:
        assert image.format == "WEBP"
        assert getattr(image, "n_frames", 1) == 3


def test_resize_format_flattens_alpha_for_jpeg_and_bmp(tmp_path: Path) -> None:
    source = tmp_path / "alpha.png"
    Image.new("RGBA", (32, 16), (255, 0, 0, 0)).save(source)

    for target_format, expected_suffix in (
        (TargetFormat.JPEG, ".jpeg"),
        (TargetFormat.BMP, ".bmp"),
    ):
        result = resize_image(
            source,
            width=16,
            target_format=target_format,
            force=True,
        )
        assert result.status is ImageStatus.SUCCESS
        assert result.output is not None
        assert result.output.suffix == expected_suffix
        with Image.open(result.output) as image:
            assert image.size == (16, 8)
            assert image.mode == "RGB"
            assert image.getpixel((0, 0)) == (255, 255, 255)


def test_resize_format_supports_lossless_and_rejects_lossless_jpeg(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    Image.new("RGB", (32, 16), (10, 120, 230)).save(source)

    webp = resize_image(
        source,
        width=16,
        target_format=TargetFormat.WEBP,
        lossless=True,
        force=True,
    )
    assert webp.status is ImageStatus.SUCCESS
    assert webp.output is not None
    with Image.open(webp.output) as image:
        assert image.format == "WEBP"
        assert image.getpixel((0, 0)) == (10, 120, 230)

    jpeg = resize_image(
        source,
        width=16,
        target_format=TargetFormat.JPEG,
        lossless=True,
        force=True,
    )
    assert jpeg.status is ImageStatus.ERROR
    assert jpeg.error


def test_resize_directory_format_preserves_subfolders(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    nested = source_dir / "2024"
    nested.mkdir(parents=True)
    source = nested / "photo.png"
    Image.new("RGB", (32, 16), "red").save(source)
    output_dir = tmp_path / "out"

    result = resize_directory(
        paths=[source],
        width=16,
        target_format=TargetFormat.WEBP,
        output_dir=output_dir,
        root_dir=source_dir,
        force=True,
    )

    assert result.success_count == 1
    output = result.results[0].output
    assert output is not None
    assert output == output_dir / "2024" / "photo_w16.webp"
    with Image.open(output) as image:
        assert image.format == "WEBP"
        assert image.size == (16, 8)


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


@pytest.mark.parametrize(
    ("suffix", "image_format"),
    [
        (".webp", "WEBP"),
        (".avif", "AVIF"),
        (".ico", "ICO"),
        (".tiff", "TIFF"),
    ],
)
def test_resize_and_clear_real_formats(
    tmp_path: Path, suffix: str, image_format: str
) -> None:
    source = tmp_path / f"sample{suffix}"
    Image.new("RGB", (32, 32), (10, 120, 230)).save(source, format=image_format)

    resized = resize_image(source, width=16, force=True)
    assert resized.status is ImageStatus.SUCCESS
    assert resized.output is not None
    with Image.open(resized.output) as image:
        assert image.format == image_format
        assert image.size == (16, 16)

    cleared = clear_image(source, force=True)
    assert cleared.status is ImageStatus.SUCCESS
    assert cleared.output is not None
    with Image.open(cleared.output) as image:
        assert image.format == image_format
        assert image.size == (32, 32)


@pytest.mark.parametrize(
    ("suffix", "image_format", "preset"),
    [
        (".webp", "WEBP", OptimizePreset.HARD),
        (".avif", "AVIF", OptimizePreset.EXTRA),
        (".ico", "ICO", OptimizePreset.EXTRA),
        (".tiff", "TIFF", OptimizePreset.EXTRA),
    ],
)
def test_optimize_real_formats(
    tmp_path: Path, suffix: str, image_format: str, preset: OptimizePreset
) -> None:
    source = tmp_path / f"noisy{suffix}"
    _noisy_image().save(source, format=image_format)

    result = optimize_image(source, preset=preset, force=True)

    assert result.status is ImageStatus.SUCCESS
    assert result.output is not None
    assert result.bytes_after < result.bytes_before
    with Image.open(result.output) as image:
        assert image.format == image_format
        assert image.size == (64, 64)
