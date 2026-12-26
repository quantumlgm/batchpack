import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, is_dataclass
from datetime import datetime
from typing import NoReturn

import typer
from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)
from rich.theme import Theme

from batchpack.exceptions import BatchpackError
from batchpack.types import (
    FolderResult,
    ImageResult,
    ImageStatus,
    InspectDirectoryResult,
    InspectResult,
)

theme = Theme(
    {
        "brand": "bold cyan",
        "success": "green",
        "warning": "yellow",
        "error": "bold red",
        "muted": "dim",
        "value": "white",
    }
)

console = Console(theme=theme, highlight=False)
err_console = Console(stderr=True, theme=theme, highlight=False)


def _format_size(num_bytes: int) -> str:
    sign = "-" if num_bytes < 0 else ""
    value = abs(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            if unit == "B":
                return f"{sign}{int(value)} B"
            return f"{sign}{value:.1f} {unit}"
        value /= 1024
    return f"{num_bytes} B"


def _format_diff_line(bytes_before: int, bytes_after: int) -> str:
    diff = bytes_after - bytes_before
    pct = (diff / bytes_before) * 100
    style = "success" if diff <= 0 else "warning"
    sign = "+" if diff > 0 else ""
    return (
        f"[value]{_format_size(bytes_before)}[/value] [muted]->[/muted] "
        f"[value]{_format_size(bytes_after)}[/value] "
        f"[[{style}]{sign}{_format_size(diff)} | {pct:+.2f}%[/{style}]]"
    )


def _format_dimensions(
    dimensions_before: tuple[int, int],
    dimensions_after: tuple[int, int],
) -> str:
    before = f"{dimensions_before[0]}x{dimensions_before[1]}"
    after = f"{dimensions_after[0]}x{dimensions_after[1]}"
    return f"[value]{before}[/value] [muted]->[/muted] [value]{after}[/value]"


@contextmanager
def track_progress(total: int) -> Iterator[Callable[[ImageResult], None]]:
    progress = Progress(
        TextColumn("[muted][[/muted]"),
        TimeElapsedColumn(),
        TextColumn("[muted]] [[/muted]"),
        BarColumn(
            bar_width=40,
            complete_style="cyan",
            finished_style="success",
            pulse_style="brand",
        ),
        TextColumn("[muted]][/muted]"),
        MofNCompleteColumn(),
        console=console,
    )
    with progress:
        task_id = progress.add_task("processing", total=total)

        def advance(_: ImageResult) -> None:
            progress.advance(task_id)

        yield advance


def print_result(
    result: ImageResult | FolderResult, action_label: str = "Processed"
) -> None:
    if isinstance(result, FolderResult):
        total = len(result.results)
        console.print(
            f"[value]{result.action_label} {total} files[/value] "
            f"([success]{result.success_count} success[/success], "
            f"[warning]{result.skipped_count} skipped[/warning], "
            f"[error]{result.error_count} errors[/error])"
        )
        if result.total_before > 0:
            console.print(_format_diff_line(result.total_before, result.total_after))
        if result.details:
            console.print(f"[muted]{result.details}[/muted]")
        for item in result.results:
            if item.status is ImageStatus.SKIPPED:
                reason = f" ({item.details})" if item.details else ""
                console.print(
                    f"[warning]Skipped:[/warning] [value]{item.path}[/value][muted]{reason}[/muted]"
                )
            elif item.status is ImageStatus.ERROR:
                err_console.print(
                    f"[error]Error:[/error] [value]{item.path}[/value] [muted]({item.error})[/muted]"
                )
            elif (
                item.dimensions_before is not None and item.dimensions_after is not None
            ):
                output = item.output or item.path
                console.print(
                    f"[success]{result.action_label}:[/success] [value]{output}[/value] "
                    f"[muted]([/muted]"
                    f"{_format_dimensions(item.dimensions_before, item.dimensions_after)}"
                    f"[muted])[/muted]"
                )
        return

    if result.status is ImageStatus.SKIPPED:
        reason = f" ({result.details})" if result.details else ""
        console.print(
            f"[warning]Skipped:[/warning] [value]{result.path}[/value][muted]{reason}[/muted]"
        )
    elif result.status is ImageStatus.ERROR:
        err_console.print(
            f"[error]Error:[/error] [value]{result.path}[/value] [muted]({result.error})[/muted]"
        )
    else:
        console.print(
            f"[success]{action_label}:[/success] [value]{result.output}[/value]"
        )
        if result.dimensions_before is not None and result.dimensions_after is not None:
            console.print(
                f"[muted]Dimensions:[/muted] "
                f"{_format_dimensions(result.dimensions_before, result.dimensions_after)}"
            )
        if result.bytes_before > 0:
            console.print(_format_diff_line(result.bytes_before, result.bytes_after))
        if result.details:
            console.print(f"[muted]{result.details}[/muted]")


def print_json(value: object) -> None:
    payload = (
        asdict(value) if is_dataclass(value) and not isinstance(value, type) else value
    )
    console.print_json(json.dumps(payload, default=str))


def exit_with_error(error: BatchpackError, as_json: bool = False) -> NoReturn:
    if as_json:
        print_json({"error": str(error)})
    else:
        err_console.print(f"[error]Error:[/error] {error}")
    raise typer.Exit(code=1) from error


def print_inspect(info: InspectResult, show_exif: bool = False) -> None:
    modified = datetime.fromtimestamp(info.modified_at).strftime("%Y-%m-%d %H:%M:%S")
    megapixels = (info.width * info.height) / 1_000_000

    console.print(f"[brand]{info.name}[/brand] [muted]({info.full_path})[/muted]")
    console.print(
        f"  [muted]Format:[/muted] [value]{info.format}[/value] [muted]({info.mode})[/muted]  "
        f"[muted]Size:[/muted] [value]{_format_size(info.size_bytes)}[/value]  "
        f"[muted]Modified:[/muted] [value]{modified}[/value]"
    )
    console.print(
        f"  [muted]Dimensions:[/muted] [value]{info.width}x{info.height}[/value] "
        f"[muted]({megapixels:.2f} MP, {info.aspect_ratio or 'N/A'})[/muted]"
    )

    flags = []
    if info.has_transparency:
        flags.append("Transparency")
    if info.has_icc_profile:
        flags.append("ICC Profile")
    if info.is_progressive:
        flags.append("Progressive")
    if info.dpi:
        flags.append(f"DPI {int(info.dpi[0])}x{int(info.dpi[1])}")

    features_str = ", ".join(flags) if flags else "None"
    console.print(f"  [muted]Features:[/muted] [value]{features_str}[/value]")

    exif = info.exif
    gps_badge = "[warning]Yes[/warning]" if exif.has_gps else "[success]No[/success]"
    camera = " ".join(filter(None, (exif.make, exif.model))) or "Unknown"
    console.print(
        f"  [muted]Metadata:[/muted] [value]{exif.tags_count} tags[/value] [muted]|[/muted] "
        f"[muted]GPS:[/muted] {gps_badge} [muted]|[/muted] "
        f"[muted]Camera:[/muted] [value]{camera}[/value] [muted]|[/muted] "
        f"[muted]Date:[/muted] [value]{exif.date_taken or 'N/A'}[/value]"
    )
    if show_exif and exif.raw_tags:
        console.print("  [muted]EXIF Tags:[/muted]")
        for key, value in exif.raw_tags.items():
            console.print(f"    [muted]{key}:[/muted] [value]{value}[/value]")
    elif exif.raw_tags:
        console.print(
            f"  [muted]EXIF Tags:[/muted] [value]{exif.tags_count} tags[/value] "
            "[muted](use --exif to view)[/muted]"
        )
    else:
        console.print("  [muted]EXIF Tags:[/muted] [value]Not found[/value]")


def print_inspect_directory(result: InspectDirectoryResult) -> None:
    title = result.directory.name or str(result.directory)
    console.print(f"[brand]{title}[/brand] [muted]({result.directory})[/muted]")
    console.print(
        f"  [muted]Files:[/muted] [value]{result.total_files}[/value] "
        f"([success]{result.valid_files} valid[/success], "
        f"[error]{result.error_files} errors[/error])  "
        f"[muted]Size:[/muted] [value]{_format_size(result.total_bytes)}[/value]"
    )
    formats = ", ".join(f"{name}: {count}" for name, count in result.formats.items())
    console.print(f"  [muted]Formats:[/muted] [value]{formats or 'N/A'}[/value]")

    valid_entries = [
        entry
        for entry in result.entries
        if entry.status is ImageStatus.SUCCESS and entry.info is not None
    ]
    if valid_entries:
        console.print("  [muted]Images:[/muted]")
        for entry in valid_entries:
            assert entry.info is not None
            info = entry.info
            console.print(
                f"    [success]OK:[/success] [value]{entry.path}[/value] "
                f"[muted]({info.format}, {info.width}x{info.height}, "
                f"{_format_size(info.size_bytes)})[/muted]"
            )

    error_entries = [
        entry for entry in result.entries if entry.status is ImageStatus.ERROR
    ]
    if error_entries:
        console.print("  [muted]Problems:[/muted]")
        for entry in error_entries:
            console.print(
                f"    [error]Error:[/error] [value]{entry.path}[/value] "
                f"[muted]({entry.error})[/muted]"
            )
