

from pathlib import Path
from typing import Callable, Iterable, ParamSpec, TypeVar

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, MofNCompleteColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn


console = Console()
err_console = Console(stderr=True)


P = ParamSpec("P")
R = TypeVar("R")


def run_with_spinner(
    func: Callable[P, R],
    description: str,    
    *args: P.args,
    **kwargs: P.kwargs, 
) -> R:
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        TimeElapsedColumn(),
        transient=True,
    ) as progress:
        progress.add_task(description=description, total=None)
        return func(*args, **kwargs)


def print_saved(path: Path) -> None:
    console.print(
        Panel.fit(
            f"[bold green]✔[/bold green] File saved: [cyan]{path.resolve()}[/cyan]",
            border_style="green",
            title="Batchpack",
        )
    )


def run_with_progress(
    items: Iterable[R],
    description: str,
    total: int,
) -> list[R]:
    results: list[R] = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        transient=True,
    ) as progress:
        task_id = progress.add_task(description=description, total=total)
        for item in items:
            results.append(item)
            progress.advance(task_id)
    return results