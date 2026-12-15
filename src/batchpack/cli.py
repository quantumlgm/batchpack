from importlib.metadata import version
from typing import Annotated

import typer

from batchpack.commands.convert import convert_command
from batchpack.commands.slim import slim_command
from batchpack.display import console

app = typer.Typer(
    no_args_is_help=True,
    context_settings={
        "help_option_names": ["--help", "-h"],
    },
)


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
            "-v",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = False,
) -> None:
    pass


app.command(name="convert")(convert_command)
app.command(name="slim")(slim_command)
