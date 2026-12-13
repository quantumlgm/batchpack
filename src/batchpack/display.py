from pathlib import Path

from rich.console import Console
from rich.panel import Panel

console = Console()
err_console = Console(stderr=True)


def print_saved(path: Path) -> None:
    console.print(
        Panel.fit(
            f"[bold green]✔[/bold green] File saved: [cyan]{path.resolve()}[/cyan]",
            border_style="green",
            title="Batchpack",
        )
    )
