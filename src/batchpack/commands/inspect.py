from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.inspect import inspect_image
from batchpack.display import exit_with_error, print_inspect, print_json
from batchpack.exceptions import BatchpackError


def inspect_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True,
            exists=True,
            readable=True,
            help="Path to the file",
        ),
    ],
    as_json: Annotated[
        bool, typer.Option("--json", help="Return result in json format")
    ] = False,
    show_exif: Annotated[
        bool, typer.Option("--exif", help="Show all exif tags")
    ] = False,
) -> None:
    try:
        info = inspect_image(path=path)
    except BatchpackError as error:
        exit_with_error(error, as_json=as_json)

    if as_json:
        print_json(info)
        return

    print_inspect(show_exif=show_exif, info=info)
