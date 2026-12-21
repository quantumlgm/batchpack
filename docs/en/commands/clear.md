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
    All metadata is stripped by default. Use `--geo`, `--date`, and `--camera` to preserve specific groups of metadata. The color ICC profile is always kept automatically.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save cleared files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--geo` | — | `False` | Keep GPS location data. |
| `--date` | — | `False` | Keep original date and time. |
| `--camera` | — | `False` | Keep camera and lens info. |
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
