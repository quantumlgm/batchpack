from typing import Annotated

import typer

from batchpack.core.resize import (
    resize_directory,
    resize_image,
    resize_output_suffix,
    validate_resize_options,
)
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
    ResizeGravity,
    ResizeMode,
    ResizePreset,
    TargetFormat,
)


def resize_command(
    path: PathParam,
    preset: Annotated[
        ResizePreset | None, typer.Argument(help="Resize preset.")
    ] = None,
    force: ForceParam = False,
    recursive: RecursiveParam = False,
    output_dir: OutputDirParam = None,
    mode: Annotated[
        ResizeMode,
        typer.Option("--mode", "-m", help="Resize mode: contain, cover, stretch."),
    ] = ResizeMode.CONTAIN,
    width: Annotated[
        int | None,
        typer.Option("--width", "-w", help="Target width in pixels."),
    ] = None,
    height: Annotated[
        int | None,
        typer.Option("--height", "-H", help="Target height in pixels."),
    ] = None,
    quality: QualityParam = None,
    lossless: LosslessParam = False,
    no_upscale: Annotated[
        bool,
        typer.Option("--no-upscale", help="Do not enlarge images."),
    ] = False,
    gravity: Annotated[
        ResizeGravity,
        typer.Option("--gravity", help="Crop anchor for cover mode."),
    ] = ResizeGravity.CENTER,
    target_format: Annotated[
        TargetFormat | None,
        typer.Option(
            "--format",
            parser=TargetFormat,
            help="Convert image to the specified format.",
        ),
    ] = None,
    jobs: JobsParam = None,
    as_json: JsonParam = False,
) -> None:
    try:
        validate_resize_options(
            preset=preset,
            width=width,
            height=height,
            mode=mode,
            gravity=gravity,
        )
        validate_quality(quality)
        validate_jobs(jobs)
    except BatchpackError as error:
        exit_with_error(error, as_json=as_json)

    suffix = resize_output_suffix(preset=preset, width=width, height=height)

    if path.is_file():
        validate_input_path(
            path=path,
            force=force,
            recursive=recursive,
            suffix=suffix,
        )
        result = resize_image(
            path=path,
            output_dir=output_dir,
            force=force,
            preset=preset,
            mode=mode,
            width=width,
            height=height,
            quality=quality,
            lossless=lossless,
            no_upscale=no_upscale,
            gravity=gravity,
            target_format=target_format,
        )
        if as_json:
            print_json(result)
        else:
            print_result(result, action_label="Resized")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error, as_json=as_json)
        if as_json:
            result = resize_directory(
                paths=paths,
                output_dir=output_dir,
                force=force,
                preset=preset,
                mode=mode,
                width=width,
                height=height,
                quality=quality,
                lossless=lossless,
                no_upscale=no_upscale,
                gravity=gravity,
                target_format=target_format,
                root_dir=path,
                jobs=jobs,
            )
            print_json(result)
        else:
            with track_progress(total=len(paths)) as on_progress:
                result = resize_directory(
                    paths=paths,
                    output_dir=output_dir,
                    force=force,
                    preset=preset,
                    mode=mode,
                    width=width,
                    height=height,
                    on_progress=on_progress,
                    quality=quality,
                    lossless=lossless,
                    no_upscale=no_upscale,
                    gravity=gravity,
                    target_format=target_format,
                    root_dir=path,
                    jobs=jobs,
                )
            print_result(result)
        if result.error_count > 0:
            raise typer.Exit(code=1)
