

from pathlib import Path
from typing import Callable, ParamSpec, TypeVar

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

from batchpack.core.convert import convert_service
from batchpack.core.types import TargetFormat


console = Console()
err_console = Console(stderr=True)

P = ParamSpec("P")


def run_with_spinner(
    func: Callable[P, Path],
    description: str,
    *args: P.args,
    **kwargs: P.kwargs, 
) -> Path:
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