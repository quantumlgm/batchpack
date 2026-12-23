from typing import Annotated

import typer

from batchpack.core.convert import convert_directory, convert_image
from batchpack.display import exit_with_error, print_result, track_progress
from batchpack.exceptions import BatchpackError
from batchpack.helpers import collect_paths, validate_input_path
from batchpack.types import (
    ForceParam,
    ImageStatus,
    OutputDirParam,
    PathParam,
    RecursiveParam,
    TargetFormat,
)


def convert_command(
    path: PathParam,
    ext: Annotated[TargetFormat, typer.Argument(parser=TargetFormat)],
    force: ForceParam = False,
    recursive: RecursiveParam = False,
    output_dir: OutputDirParam = None,
) -> None:

    if path.is_file():
        validate_input_path(path=path, force=force, mode=ext, recursive=recursive)

        result = convert_image(
            path=path, target_format=ext, force=force, output_dir=output_dir
        )
        print_result(result, action_label="Converted")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error)
        with track_progress(total=len(paths)) as on_progress:
            results = convert_directory(
                paths=paths,
                output_dir=output_dir,
                target_format=ext,
                force=force,
                on_progress=on_progress,
            )
        print_result(results)
        if results.error_count > 0:
            raise typer.Exit(code=1)
