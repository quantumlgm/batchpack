from typing import Annotated

import typer

from batchpack.core.convert import convert_directory, convert_image
from batchpack.core.encoding import validate_lossless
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
    OutputDirParam,
    PathParam,
    QualityParam,
    RecursiveParam,
    TargetFormat,
)


def convert_command(
    path: PathParam,
    ext: Annotated[TargetFormat, typer.Argument(parser=TargetFormat)],
    force: ForceParam = False,
    recursive: RecursiveParam = False,
    output_dir: OutputDirParam = None,
    quality: QualityParam = None,
    lossless: LosslessParam = False,
    jobs: JobsParam = None,
    as_json: JsonParam = False,
) -> None:
    try:
        validate_quality(quality)
        validate_jobs(jobs)
        validate_lossless(lossless, ext.upper())
    except BatchpackError as error:
        exit_with_error(error, as_json=as_json)

    if path.is_file():
        validate_input_path(path=path, force=force, mode=ext, recursive=recursive)

        try:
            result = convert_image(
                path=path,
                target_format=ext,
                force=force,
                output_dir=output_dir,
                quality=quality,
                lossless=lossless,
            )
        except BatchpackError as error:
            exit_with_error(error, as_json=as_json)
        if as_json:
            print_json(result)
        else:
            print_result(result, action_label="Converted")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error, as_json=as_json)
        if as_json:
            results = convert_directory(
                paths=paths,
                output_dir=output_dir,
                target_format=ext,
                force=force,
                quality=quality,
                lossless=lossless,
                root_dir=path,
                jobs=jobs,
            )
            print_json(results)
        else:
            with track_progress(total=len(paths)) as on_progress:
                results = convert_directory(
                    paths=paths,
                    output_dir=output_dir,
                    target_format=ext,
                    force=force,
                    on_progress=on_progress,
                    quality=quality,
                    lossless=lossless,
                    root_dir=path,
                    jobs=jobs,
                )
            print_result(results)
        if results.error_count > 0:
            raise typer.Exit(code=1)
