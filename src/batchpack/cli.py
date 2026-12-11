from importlib.metadata import version
from pathlib import Path
from typing import Annotated
from rich.panel import Panel
from rich.prompt import Confirm
import typer

from batchpack.display import console, print_saved, run_with_progress, run_with_spinner
from batchpack.core.convert import collect_paths, convert_directory, convert_image
from batchpack.core.exceptions import ImageAlreadyExistError, ImageSkippedError
from batchpack.core.types import TargetFormat


app = typer.Typer(no_args_is_help=True)


def _version_callback(value: bool) -> None:
    if value:
        console.print("batchpack", version("batchpack"))
        raise typer.Exit()

    
@app.callback()
def main(
    _: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = False,
) -> None:
    pass


@app.command("convert")
def convert_command(
    path: Annotated[
        Path,
        typer.Argument(file_okay=True, dir_okay=True, exists=True, readable=True)
    ],
    ext: Annotated[
        TargetFormat,
        typer.Argument(
            parser=TargetFormat
        )
    ],
    force: Annotated[
        bool,
        typer.Option("--force", "-F", help="Overwrite existing files.")
    ] = False,
    soft: Annotated[
        bool,
        typer.Option("--soft", "-S", help="Skip existing files.")
    ] = False,
    recursive: Annotated[
        bool,
        typer.Option("--recursive", "-R", help="Process directories recursively")
    ] = False
):  
    if force and soft:
        raise typer.BadParameter("Flags --force and --soft cannot be used together.")
    
    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")
        
        description = f"Converting {path.name}..."
        try:
            result_path = run_with_spinner(
                func=convert_image, 
                description=description,
                path=path, 
                target_format=ext
            )                        
        except ImageAlreadyExistError:
            should_overwrite = Confirm.ask("Such file already exists. Overwrite?", default=False)
            if not should_overwrite:
                console.print("[yellow]Cancelled.[/yellow]")
                raise typer.Exit(code=0)

            result_path = run_with_spinner(
                func=convert_image, 
                description=description,
                path=path, 
                target_format=ext,  
                overwrite=True
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_suffix(f'.{ext}').resolve()}[/cyan]"
            )   
            raise typer.Exit(code=0)
        print_saved(result_path)    

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        description = f"Converting {path.name}..."
        try:
            converted = run_with_progress(
                items=convert_directory(files=files, target_format=ext),
                description=description,
                total=len(files),
            )
        except ImageAlreadyExistError:
            should_overwrite = Confirm.ask(
                "Such file already exists. Overwrite?",
                default=False,
            )
            if not should_overwrite:
                console.print("[yellow]Cancelled.[/yellow]")
                raise typer.Exit(code=0)

            converted = run_with_progress(
                items=convert_directory(
                    files=files,
                    target_format=ext,
                    overwrite=True,
                ),
                description=description,
                total=len(files),
            )

        console.print(
            Panel.fit(
                f"[bold green]✔[/bold green] Converted [cyan]{len(converted)}[/cyan] file(s)",
                border_style="green",
                title="Batchpack",
            )
        )