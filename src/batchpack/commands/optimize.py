from typing import Annotated

import typer

from batchpack.core.optimize import optimize_directory, optimize_image
from batchpack.display import console, print_saved
from batchpack.exceptions import ImageSkippedError
from batchpack.helpers import collect_paths, validate_input_path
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
        validate_input_path(
            path=path,
            mode=preset,
            force=force,
            recursive=recursive,
        )

        try:
            result_path = optimize_image(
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
        results = optimize_directory(
            files=files, output_dir=output_dir, preset=preset, force=force
        )
        for r in results:
            print_saved(r)
