from typing import Annotated

import typer

from batchpack.core.clear import clear_directory, clear_image
from batchpack.display import exit_with_error, print_result, track_progress
from batchpack.exceptions import BatchpackError
from batchpack.helpers import collect_paths, validate_input_path
from batchpack.types import (
    ForceParam,
    ImageStatus,
    OutputDirParam,
    PathParam,
    RecursiveParam,
)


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
) -> None:
    if path.is_file():
        validate_input_path(path=path, force=force, recursive=recursive)
        result = clear_image(
            path=path,
            output_dir=output_dir,
            force=force,
            keep_geo=keep_geo,
            keep_date=keep_date,
            keep_camera=keep_camera,
        )
        print_result(result, action_label="Cleared")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error)
        with track_progress(total=len(paths)) as on_progress:
            result = clear_directory(
                paths=paths,
                output_dir=output_dir,
                force=force,
                keep_geo=keep_geo,
                keep_date=keep_date,
                keep_camera=keep_camera,
                on_progress=on_progress,
            )
        print_result(result)
        if result.error_count > 0:
            raise typer.Exit(code=1)
