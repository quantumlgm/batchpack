from typing import Annotated

import typer

from batchpack.core.resize import (
    resize_directory,
    resize_image,
    resize_output_suffix,
    validate_resize_options,
)
from batchpack.display import exit_with_error, print_result, track_progress
from batchpack.exceptions import BatchpackError
from batchpack.helpers import collect_paths, validate_input_path
from batchpack.types import (
    ForceParam,
    ImageStatus,
    OutputDirParam,
    PathParam,
    RecursiveParam,
    ResizeMode,
    ResizePreset,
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
) -> None:
    try:
        validate_resize_options(preset=preset, width=width, height=height)
    except BatchpackError as error:
        exit_with_error(error)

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
        )
        print_result(result, action_label="Resized")
        if result.status is ImageStatus.ERROR:
            raise typer.Exit(code=1)

    elif path.is_dir():
        try:
            paths = collect_paths(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error)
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
            )
        print_result(result)
        if result.error_count > 0:
            raise typer.Exit(code=1)
