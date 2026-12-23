import json
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.inspect import inspect_image
from batchpack.display import console, exit_with_error, print_inspect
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
        exit_with_error(error)

    if as_json:
        console.print_json(json.dumps(asdict(info), default=str))
        return

    print_inspect(show_exif=show_exif, info=info)
