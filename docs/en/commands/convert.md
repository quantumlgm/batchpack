# `bp convert`

Convert a single image or a directory of images into a specified target format.

## Usage

```bash
bp convert [OPTIONS] PATH EXT
```

## Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `PATH` | Yes | Path to an input image file or a directory containing images. |
| `EXT` | Yes | Target output format. Supported values: `jpeg`, `png`, `webp`, `avif`, `ico`, `bmp`, `tiff`. |

!!! note "Format aliases"
    Common aliases like `jpg` are automatically normalized to `jpeg`.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save converted files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--help` | `-h` | — | Show help message and exit. |

## Examples

=== "Single file"

    ```bash
    bp convert banner.png webp
    ```

=== "Directory to separate folder"

    ```bash
    bp convert ./raw-images jpeg -o ./export
    ```

=== "Recursive with overwrite"

    ```bash
    bp convert ./gallery avif -r -f
    ```
