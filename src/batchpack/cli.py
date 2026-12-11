from importlib.metadata import version
from pathlib import Path
from typing import Annotated
from rich.prompt import Confirm
import typer

from batchpack.display import console, print_saved, run_with_spinner
from batchpack.core.convert import convert_service
from batchpack.core.exceptions import ImageAlreadyExistError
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
def convert_image(
    path: Annotated[
        Path,
        typer.Argument(file_okay=True, dir_okay=False, exists=True, readable=True)
    ],
    ext: Annotated[
        TargetFormat,
        typer.Argument(
            parser=TargetFormat
        )
    ]
):
    description = f"Converting {path.name}..."
    try:
        result_path = run_with_spinner(
            func=convert_service, 
            description=description,
            path=path, 
            target_format=ext
        )
        print_saved(result_path)
    except ImageAlreadyExistError:
        should_overwrite = Confirm.ask("Such file already exists. Overwrite?", default=False)
        if not should_overwrite:
            console.print("[yellow]Cancelled.[/yellow]")
            raise typer.Exit(code=0)

        result_path = run_with_spinner(
            func=convert_service, 
            description=description,
            path=path, 
            target_format=ext,  
            overwrite=True
        )
        print_saved(result_path)
        raise typer.Exit(code=0)