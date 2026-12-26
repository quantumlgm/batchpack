# `bp clear`

Remove EXIF, GPS, and other metadata from a single image or a directory of images.

## Usage

```bash
bp clear [OPTIONS] PATH
```

## Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `PATH` | Yes | Path to an input image file or a directory containing images. |

!!! note "Selective metadata removal"
    All metadata is stripped by default. Use `--geo`, `--date`, and `--camera` to preserve specific groups of metadata. The color ICC profile is kept automatically unless `--strip-icc` is specified.

!!! note "Preserving folder structure"
    When `PATH` is a directory and `--output` is specified, relative subdirectories are preserved in the output directory. For example, `photos/2024/a.jpg` becomes `out/2024/a_cleared.jpg`.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save cleared files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--geo` | — | `False` | Keep GPS location data. |
| `--date` | — | `False` | Keep original date and time. |
| `--camera` | — | `False` | Keep camera and lens info. |
| `--strip-icc` | — | `False` | Remove the embedded color (ICC) profile as well. |
| `--jobs <N>` | `-j` | `None` | Number of worker processes for directory processing. |
| `--json` | — | `False` | Print the result as JSON instead of terminal output. |
| `--help` | `-h` | — | Show help message and exit. |

## Examples

=== "Single file"

    ```bash
    bp clear photo.jpg
    ```

=== "Directory to separate folder"

    ```bash
    bp clear ./raw-images -o ./clean
    ```

=== "Keep GPS and date recursively"

    ```bash
    bp clear ./gallery --geo --date -r
    ```

=== "Remove all metadata including ICC profile"

    ```bash
    bp clear ./gallery -r -o ./clean --strip-icc
    ```

=== "JSON output with custom jobs"

    ```bash
    bp clear ./gallery -r --json -j 4
    ```
