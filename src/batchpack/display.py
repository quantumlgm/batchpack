from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)

from batchpack.types import FolderResult, ImageResult, ImageStatus, InspectResult

console = Console()
err_console = Console(stderr=True)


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
    color = "green" if diff <= 0 else "yellow"
    sign = "+" if diff > 0 else ""
    return (
        f"{_format_size(bytes_before)} -> {_format_size(bytes_after)} "
        f"[[{color}]{sign}{_format_size(diff)} | {pct:+.2f}%[/{color}]]"
    )


@contextmanager
def track_progress(total: int) -> Iterator[Callable[[ImageResult], None]]:
    progress = Progress(
        TextColumn("["),
        TimeElapsedColumn(),
        TextColumn("] ["),
        BarColumn(
            bar_width=40,
            complete_style="green",
            finished_style="green",
            pulse_style="green",
        ),
        TextColumn("]"),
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
            f"{result.action_label} {total} files "
            f"([green]{result.success_count} success[/green], "
            f"[yellow]{result.skipped_count} skipped[/yellow], "
            f"[red]{result.error_count} errors[/red])"
        )
        if result.total_before > 0:
            console.print(_format_diff_line(result.total_before, result.total_after))
        if result.details:
            console.print(f"[dim]{result.details}[/dim]")

        return

    if result.status is ImageStatus.SKIPPED:
        reason = f" ({result.details})" if result.details else ""
        console.print(f"[yellow]Skipped:[/yellow] {result.path}[dim]{reason}[/dim]")
    elif result.status is ImageStatus.ERROR:
        console.print(f"[red]Error:[/red] {result.path} ({result.error})")
    else:
        console.print(f"[green]{action_label}:[/green] {result.output}")
        if result.bytes_before > 0:
            console.print(_format_diff_line(result.bytes_before, result.bytes_after))


def print_inspect(show_exif: bool, info: InspectResult) -> None:
    modified = datetime.fromtimestamp(info.modified_at).strftime("%Y-%m-%d %H:%M:%S")
    megapixels = (info.width * info.height) / 1_000_000

    console.print(f"[bold cyan]{info.name}[/bold cyan] [dim]({info.full_path})[/dim]")
    console.print(
        f"  [dim]Format:[/dim] {info.format} ({info.mode})  "
        f"[dim]Size:[/dim] {_format_size(info.size_bytes)}  "
        f"[dim]Modified:[/dim] {modified}"
    )
    console.print(
        f"  [dim]Dimensions:[/dim] {info.width}x{info.height} ({megapixels:.2f} MP, {info.aspect_ratio or 'N/A'})"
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

    console.print(f"  [dim]Features:[/dim] {', '.join(flags) if flags else 'None'}")

    exif = info.exif
    gps_badge = "[yellow]Yes[/yellow]" if exif.has_gps else "[green]No[/green]"
    camera = " ".join(filter(None, (exif.make, exif.model))) or "Unknown"
    console.print(
        f"  [dim]Metadata:[/dim] {exif.tags_count} tags | "
        f"GPS: {gps_badge} | "
        f"Camera: {camera} | "
        f"Date: {exif.date_taken or 'N/A'}"
    )
    if show_exif:
        if exif.raw_tags:
            console.print("  [dim]EXIF Tags:[/dim]")
            for key, value in exif.raw_tags.items():
                console.print(f"    [dim]{key}:[/dim] {value}")
        else:
            console.print("  [dim]EXIF Tags:[/dim] None")
