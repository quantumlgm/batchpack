from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.clear import clear_directory, clear_image
from batchpack.core.exceptions import ImageSkippedError
from batchpack.core.helpers import collect_paths
from batchpack.display import console, print_saved


def clear_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True,
            dir_okay=True,
            exists=True,
            readable=True,
            help="Path to the file",
        ),
    ],
    keep_geo: Annotated[
        bool, typer.Option("--geo", help="Keep GPS location data.")
    ] = False,
    keep_date: Annotated[
        bool, typer.Option("--date", help="Keep original date and time.")
    ] = False,
    keep_camera: Annotated[
        bool, typer.Option("--camera", help="Keep camera and lens info.")
    ] = False,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Overwrite existing files.")
    ] = False,
    output_dir: Annotated[
        Path | None,
        typer.Option("--output", "-o", file_okay=False, dir_okay=True),
    ] = None,
    recursive: Annotated[
        bool, typer.Option("--recursive", "-r", help="Process directories recursively.")
    ] = False,
):
    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")
        if not force and path.stem.endswith("_cleared"):
            raise typer.BadParameter("The image is already compressed.")

        try:
            result_path = clear_image(
                path=path,
                output_dir=output_dir,
                force=force,
                keep_geo=keep_geo,
                keep_date=keep_date,
                keep_camera=keep_camera,
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_stem(f'{path.stem}_cleared').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0) from None
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        results = clear_directory(
            files=files,
            output_dir=output_dir,
            keep_geo=keep_geo,
            keep_date=keep_date,
            keep_camera=keep_camera,
        )
        for r in results:
            print_saved(r)
