from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.slim import slim_image
from batchpack.core.types import SlimPreset


def slim_command(
    path: Annotated[
        Path,
        typer.Argument(
            file_okay=True, exists=True, readable=True, help="Path to the file"
        ),
    ],
    preset: Annotated[
        SlimPreset, typer.Argument(help="Compression preset")
    ] = SlimPreset.HARD,
    # options: Annotated[
    #     list[str] | None,
    #     typer.Option("--option", "-o", help="Custom Pillow save options")
    # ] = None
):
    slim_image(path=path, preset=preset)
