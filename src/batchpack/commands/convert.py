from typing import Annotated

import typer

from batchpack.core.convert import convert_directory, convert_image
from batchpack.display import console, print_saved
from batchpack.exceptions import ImageSkippedError
from batchpack.helpers import collect_paths, validate_input_path
from batchpack.types import (
    ForceParam,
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
        validate_input_path(path=path, force=force, recursive=recursive)

        try:
            result_path = convert_image(
                path=path, target_format=ext, force=force, output_dir=output_dir
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_suffix(f'.{ext}').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0) from None
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        results = convert_directory(
            files=files, output_dir=output_dir, target_format=ext, force=force
        )
        for r in results:
            print_saved(r)
