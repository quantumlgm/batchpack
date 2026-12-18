from pathlib import Path
from pprint import pprint
from typing import Annotated

import typer

from batchpack.core.inspect import inspect_image


def inspect_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True,
            exists=True,
            readable=True,
            help="Path to the file or directory",
        ),
    ],
) -> None:
    pprint(inspect_image(path=path))
