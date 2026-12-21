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

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save optimized files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--help` | `-h` | — | Show help message and exit. |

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
