from typing import Annotated

import typer

from batchpack.core.optimize import slim_directory, slim_image
from batchpack.display import console, print_saved
from batchpack.exceptions import ImageSkippedError
from batchpack.helpers import collect_paths
from batchpack.types import (
    ForceParam,
    OptimizePreset,
    OutputDirParam,
    PathParam,
    RecursiveParam,
)


def optimize_command(
    path: PathParam,
    force: ForceParam = False,
    recursive: RecursiveParam = False,
    output_dir: OutputDirParam = None,
    preset: Annotated[
        OptimizePreset, typer.Argument(help="Compression preset")
    ] = OptimizePreset.HARD,
):

    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")
        if not force and path.stem.endswith(f"_{preset}"):
            raise typer.BadParameter("The image is already compressed.")

        try:
            result_path = slim_image(
                path=path, preset=preset, force=force, output_dir=output_dir
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_stem(f'{path.stem}_{preset}').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0) from None
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        results = slim_directory(
            files=files, output_dir=output_dir, preset=preset, force=force
        )
        for r in results:
            print_saved(r)
