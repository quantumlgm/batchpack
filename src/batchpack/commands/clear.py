from typing import Annotated

import typer

from batchpack.core.clear import clear_directory, clear_image
from batchpack.display import console, print_saved
from batchpack.exceptions import ImageSkippedError
from batchpack.helpers import collect_paths
from batchpack.types import ForceParam, OutputDirParam, PathParam, RecursiveParam


def clear_command(
    path: PathParam,
    force: ForceParam = False,
    recursive: RecursiveParam = False,
    output_dir: OutputDirParam = None,
    keep_geo: Annotated[
        bool, typer.Option("--geo", help="Keep GPS location data.")
    ] = False,
    keep_date: Annotated[
        bool, typer.Option("--date", help="Keep original date and time.")
    ] = False,
    keep_camera: Annotated[
        bool, typer.Option("--camera", help="Keep camera and lens info.")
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
