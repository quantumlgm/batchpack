from typing import Annotated

import typer

from batchpack.core.optimize import optimize_directory, optimize_image
from batchpack.display import (
    exit_with_error,
    print_json,
    print_result,
    track_progress,
)
from batchpack.exceptions import BatchpackError
from batchpack.helpers import (
    collect_paths,
    validate_input_path,
    validate_jobs,
    validate_quality,
)
from batchpack.types import (
    ForceParam,
    ImageStatus,
    JobsParam,
    JsonParam,
    LosslessParam,
    OptimizePreset,
    OutputDirParam,
    PathParam,
    QualityParam,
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
    quality: QualityParam = None,
    lossless: LosslessParam = False,
    jobs: JobsParam = None,
    as_json: JsonParam = False,
):
    try:
        validate_quality(quality)
        validate_jobs(jobs)
    except BatchpackError as error:
        exit_with_error(error, as_json=as_json)

    if path.is_file():
        validate_input_path(
            path=path,
            mode=preset,
            force=force,
            recursive=recursive,
        )
        result = optimize_image(
            path=path,
            preset=preset,
            force=force,
            output_dir=output_dir,
            quality=quality,
            lossless=lossless,
        )
        if as_json:
            print_json(result)
        else:
            print_result(result, action_label="Optimized")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error, as_json=as_json)
        if as_json:
            result = optimize_directory(
                paths=paths,
                output_dir=output_dir,
                preset=preset,
                force=force,
                quality=quality,
                lossless=lossless,
                root_dir=path,
                jobs=jobs,
            )
            print_json(result)
        else:
            with track_progress(total=len(paths)) as on_progress:
                result = optimize_directory(
                    paths=paths,
                    output_dir=output_dir,
                    preset=preset,
                    force=force,
                    on_progress=on_progress,
                    quality=quality,
                    lossless=lossless,
                    root_dir=path,
                    jobs=jobs,
                )
            print_result(result)
        if result.error_count > 0:
            raise typer.Exit(code=1)
