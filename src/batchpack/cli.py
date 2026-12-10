from importlib.metadata import version
from pathlib import Path
from typing import Annotated
from rich import print
import typer

from batchpack.core.types import TargetFormat


app = typer.Typer(no_args_is_help=True)


def _version_callback(value: bool) -> None:
    if value:
        print("batchpack", version("batchpack"))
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
            help="Показать версию и выйти.",
        ),
    ] = False,
) -> None:
    pass


@app.command("convert")
def convert_image(
    image_path: Annotated[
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
    print("[green]success[/green]")
    