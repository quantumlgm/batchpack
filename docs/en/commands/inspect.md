# `bp inspect`

Display detailed information about an image: format, dimensions, color mode, file size, and EXIF metadata.

## Usage

```bash
bp inspect [OPTIONS] PATH
```

## Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `PATH` | Yes | Path to an image file to inspect. |

!!! note "Reported details"
    The report shows format and color mode, file size, modification date, dimensions in pixels (megapixels and aspect ratio), features (transparency, ICC profile, progressive encoding, DPI), and a metadata summary (tag count, GPS presence, camera model, capture date).

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--json` | — | `False` | Print the result as JSON instead of a formatted report. |
| `--exif` | — | `False` | Show all raw EXIF tags. |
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
