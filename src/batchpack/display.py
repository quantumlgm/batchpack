from collections.abc import Callable, Iterator
from contextlib import contextmanager

from rich.console import Console
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)

from batchpack.types import FolderResult, ImageResult, ImageStatus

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
