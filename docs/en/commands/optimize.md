# `bp optimize`

Optimize and compress a single image or a directory of images using built-in compression presets.

## Usage

```bash
bp optimize [OPTIONS] PATH [PRESET]
```

## Arguments

| Argument | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `PATH` | Yes | — | Path to an input image file or a directory containing images. |
| `PRESET` | No | `hard` | Compression level preset: `gently`, `hard`, or `extra`. |

### Compression Presets

| Preset | Best for | Behavior |
| :--- | :--- | :--- |
| `gently` | High-detail photography, portfolio assets | Light compression with minimal visual quality loss. |
| `hard` *(default)* | General web assets, UI graphics | Balanced size reduction and visual clarity. |
| `extra` | Thumbnails, previews, bandwidth-heavy pages | Aggressive compression for maximum file size savings. |

!!! note "Preserving folder structure"
    When `PATH` is a directory and `--output` is specified, relative subdirectories are preserved in the output directory. For example, `photos/2024/a.png` becomes `out/2024/a_hard.png`.

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save optimized files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--quality <N>` | — | `None` | Override preset quality with a value from 1 to 100 for lossy formats (`jpeg`, `webp`, `avif`). |
| `--lossless` | — | `False` | Use lossless encoding where supported (`webp`, `png`, `avif`). |
| `--jobs <N>` | `-j` | `None` | Number of worker processes for directory optimization. |
| `--json` | — | `False` | Print the result as JSON instead of terminal output. |
| `--help` | `-h` | — | Show help message and exit. |

!!! note "Quality and lossless encoding"
    `--quality` overrides the preset's quality value for lossy formats. `--lossless` enables lossless WebP, max-quality AVIF, and disables palette quantization for PNG in the `extra` preset. Using `--lossless` with an unsupported format reports an error for that file.

## Examples

=== "Default preset (`hard`)"

    ```bash
    bp optimize ./images
    ```

=== "Specific preset + output folder"

    ```bash
    bp optimize ./photos gently -o ./optimized
    ```

=== "Recursive aggressive compression"

    ```bash
    bp optimize ./static extra -r -f
    ```

=== "Custom quality and lossless PNG"

    ```bash
    bp optimize ./photos hard --quality 70
    bp optimize ./graphics extra --lossless
    ```

=== "Parallel JSON output"

    ```bash
    bp optimize ./gallery hard -j 4 --json
    ```
