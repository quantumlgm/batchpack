from importlib.metadata import version
from typing import Annotated

import typer

from batchpack.commands.clear import clear_command
from batchpack.commands.convert import convert_command
from batchpack.commands.inspect import inspect_command
from batchpack.commands.optimize import optimize_command
from batchpack.commands.resize import resize_command
from batchpack.display import console

app = typer.Typer(
    no_args_is_help=True,
    context_settings={
        "help_option_names": ["--help", "-h"],
    },
    rich_markup_mode=None,
    pretty_exceptions_enable=False,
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


app.command(
    name="convert", help="Convert images between formats (JPEG, PNG, WebP, etc.)."
)(convert_command)
app.command(
    name="optimize",
    help="Compress images to reduce file size with minimal quality loss.",
)(optimize_command)
app.command(name="clear", help="Strip EXIF, GPS, and other metadata from images.")(
    clear_command
)
app.command(name="inspect", help="Displays detailed information about the image.")(
    inspect_command
)
app.command(
    name="resize",
    help="Resize images using presets or custom dimensions.",
)(resize_command)
