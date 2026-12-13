from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
from rich.prompt import Confirm

from batchpack.core.convert import collect_paths, convert_directory, convert_image
from batchpack.core.exceptions import ImageAlreadyExistError, ImageSkippedError
from batchpack.core.types import TargetFormat
from batchpack.display import console, print_saved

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
        Path, typer.Argument(file_okay=True, dir_okay=True, exists=True, readable=True)
    ],
    ext: Annotated[TargetFormat, typer.Argument(parser=TargetFormat)],
    force: Annotated[
        bool, typer.Option("--force", "-F", help="Overwrite existing files.")
    ] = False,
    soft: Annotated[
        bool, typer.Option("--soft", "-S", help="Skip existing files.")
    ] = False,
    recursive: Annotated[
        bool, typer.Option("--recursive", "-R", help="Process directories recursively.")
    ] = False,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-O",
            help="Specify the output folder.",
            file_okay=False,
            dir_okay=True,
        ),
    ] = None,
):
    if force and soft:
        raise typer.BadParameter("Flags --force and --soft cannot be used together.")

    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")

        try:
            result_path = convert_image(
                path=path, target_format=ext, soft=soft, force=force, output=output
            )
        except ImageAlreadyExistError:
            should_overwrite = Confirm.ask(
                "Such file already exists. Overwrite?", default=False
            )
            if not should_overwrite:
                console.print("[yellow]Cancelled.[/yellow]")
                raise typer.Exit(code=0)

            result_path = convert_image(
                path=path,
                target_format=ext,
                soft=soft,
                output=output,
                overwrite=should_overwrite,
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_suffix(f'.{ext}').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0)
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        try:
            converted = convert_directory(files=files, output=output, target_format=ext)
        except ImageAlreadyExistError:
            should_overwrite = Confirm.ask(
                "Such file already exists. Overwrite?",
                default=False,
            )
            if not should_overwrite:
                console.print("[yellow]Cancelled.[/yellow]")
                raise typer.Exit(code=0)

            converted = convert_directory(
                files=files,
                target_format=ext,
                output=output,
                overwrite=True,
            )
        for c in converted:
            print_saved(c)
