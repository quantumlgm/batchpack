from pathlib import Path
from typing import Annotated

import typer

from batchpack.core.exceptions import ImageSkippedError
from batchpack.core.helpers import collect_paths
from batchpack.core.optimize import slim_directory, slim_image
from batchpack.core.types import OptimizePreset
from batchpack.display import console, print_saved


def optimize_command(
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
    preset: Annotated[
        OptimizePreset, typer.Argument(help="Compression preset")
    ] = OptimizePreset.HARD,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Overwrite existing files.")
    ] = False,
    output_dir: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            help="Specify the output folder.",
            file_okay=False,
            dir_okay=True,
        ),
    ] = None,
    recursive: Annotated[
        bool, typer.Option("--recursive", "-r", help="Process directories recursively.")
    ] = False,
):

    if path.is_file():
        if recursive:
            raise typer.BadParameter("--recursive can only be used with a directory.")
        if not force and path.stem.endswith(f"_{preset}"):
            raise typer.BadParameter("The image is already compressed.")

        try:
            result_path = slim_image(
                path=path, preset=preset, force=force, output_dir=output_dir
            )
        except ImageSkippedError:
            console.print(
                f"[yellow]Skipped:[/yellow] [cyan]{path.with_stem(f'{path.stem}_{preset}').resolve()}[/cyan]"
            )
            raise typer.Exit(code=0) from None
        print_saved(result_path)

    elif path.is_dir():
        files = collect_paths(path=path, recursive=recursive)
        results = slim_directory(
            files=files, output_dir=output_dir, preset=preset, force=force
        )
        for r in results:
            print_saved(r)
