from typing import Annotated

import typer

from batchpack.core.optimize import optimize_directory, optimize_image
from batchpack.display import exit_with_error, print_result, track_progress
from batchpack.exceptions import BatchpackError
from batchpack.helpers import collect_paths, validate_input_path
from batchpack.types import (
    ForceParam,
    ImageStatus,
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
        result = optimize_image(
            path=path, preset=preset, force=force, output_dir=output_dir
        )
        print_result(result, action_label="Optimized")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error)
        with track_progress(total=len(paths)) as on_progress:
            result = optimize_directory(
                paths=paths,
                output_dir=output_dir,
                preset=preset,
                force=force,
                on_progress=on_progress,
            )
        print_result(result)
        if result.error_count > 0:
            raise typer.Exit(code=1)
