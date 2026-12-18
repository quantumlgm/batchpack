from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.convert import convert_directory, convert_image
from batchpack.core.exceptions import ImageSkippedError
from batchpack.core.helpers import collect_paths
from batchpack.core.types import SupportedExtension, TargetFormat
from batchpack.display import console, print_saved


def convert_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True,
            dir_okay=True,
            exists=True,
            readable=True,
            help="Path to the file or directory",
        ),
    ],
    ext: Annotated[TargetFormat, typer.Argument(parser=TargetFormat)],
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Overwrite existing files.")
    ] = False,
    recursive: Annotated[
        bool, typer.Option("--recursive", "-r", help="Process directories recursively.")
    ] = False,
    output_dir: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Specify the output folder.",
            file_okay=False,
            dir_okay=True,
        ),
    ] = None,
):
    if path.suffix.lower() in SupportedExtension and TargetFormat(path.suffix) == ext:
        raise typer.BadParameter("The image already in target format.")

    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")

        try:
            result_path = convert_image(
                path=path, target_format=ext, force=force, output_dir=output_dir
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_suffix(f'.{ext}').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0) from None
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        results = convert_directory(
            files=files, output_dir=output_dir, target_format=ext, force=force
        )
        for r in results:
            print_saved(r)
