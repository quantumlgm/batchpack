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
| `EXT` | Yes | Target output format. Supported values: `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp`, `tiff`. |

!!! note "Format aliases"
    Common aliases are normalized automatically: `jpg` and `jfif` become `jpeg`, and `tif` becomes `tiff`.

!!! note "Preserving folder structure"
    When `PATH` is a directory and `--output` is specified, relative subdirectories are preserved in the output directory. For example, `photos/2024/a.jpg` becomes `out/2024/a.webp`.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save converted files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--quality <N>` | — | `None` | Output quality from 1 to 100 for lossy formats (`jpeg`, `webp`, `avif`). |
| `--lossless` | — | `False` | Use lossless encoding where supported (`webp`, `png`, `avif`). |
| `--jobs <N>` | `-j` | `None` | Number of worker processes for directory conversion. |
| `--json` | — | `False` | Print the result as JSON instead of terminal output. |
| `--help` | `-h` | — | Show help message and exit. |

!!! note "Quality and lossless encoding"
    `--quality` affects lossy formats; it is ignored for formats that do not accept a quality setting. `--lossless` enables lossless WebP, maximum-quality AVIF, and is accepted for PNG (which is already lossless). Using `--lossless` with an unsupported format returns an error.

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

=== "Custom quality"

    ```bash
    bp convert ./photos webp --quality 80
    ```

=== "Lossless WebP with custom jobs"

    ```bash
    bp convert ./photos webp --lossless -j 4 --json
    ```
