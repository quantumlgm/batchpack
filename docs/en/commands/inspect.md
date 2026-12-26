# `bp inspect`

Display detailed information about a single image or inspect a whole directory of images: format, dimensions, color mode, file size, and EXIF metadata.

## Usage

```bash
bp inspect [OPTIONS] PATH
```

## Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `PATH` | Yes | Path to an image file or a directory containing images. |

!!! note "Reported details"
    For a single file the report shows format and color mode, file size, modification date, orientation-corrected dimensions in pixels (megapixels and aspect ratio), features (transparency, ICC profile, progressive encoding, DPI), and a metadata summary (tag count, GPS presence, camera model, capture date).

!!! note "Directory mode"
    For a directory, `bp inspect` lists the number of files, total size, format counts, valid images, and problem files with their errors. The command exits with code `1` if any files have problems. Use `--recursive` to include subdirectories.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--json` | — | `False` | Print the result as JSON instead of a formatted report. Works for files and directories. |
| `--exif` | — | `False` | Show all raw EXIF tags (single image files only). |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--help` | `-h` | — | Show help message and exit. |

## Examples

=== "Basic report"

    ```bash
    bp inspect photo.jpg
    ```

=== "Show all EXIF tags"

    ```bash
    bp inspect photo.jpg --exif
    ```

=== "Machine-readable output"

    ```bash
    bp inspect photo.jpg --json
    ```

=== "Inspect a directory recursively"

    ```bash
    bp inspect ./gallery --recursive --json
    ```
