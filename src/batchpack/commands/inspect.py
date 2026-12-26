from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.inspect import inspect_directory, inspect_image
from batchpack.display import (
    exit_with_error,
    print_inspect,
    print_inspect_directory,
    print_json,
)
from batchpack.exceptions import BatchpackError
from batchpack.types import RecursiveParam


def inspect_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True,
            dir_okay=True,
            exists=True,
            readable=True,
            help="Path to the file or directory",
        ),
    ],
    as_json: Annotated[
        bool, typer.Option("--json", help="Return result in json format")
    ] = False,
    show_exif: Annotated[
        bool, typer.Option("--exif", help="Show all exif tags")
    ] = False,
    recursive: RecursiveParam = False,
) -> None:
    if path.is_dir():
        try:
            summary = inspect_directory(path=path, recursive=recursive)
        except BatchpackError as error:
            exit_with_error(error, as_json=as_json)

        if as_json:
            print_json(summary)
        else:
            print_inspect_directory(summary)
        if summary.error_files > 0:
            raise typer.Exit(code=1)
        return

    if recursive:
        raise typer.BadParameter("--recursive can only be used with a directory.")

    try:
        info = inspect_image(path=path)
    except BatchpackError as error:
        exit_with_error(error, as_json=as_json)

    if as_json:
        print_json(info)
        return

    print_inspect(show_exif=show_exif, info=info)
