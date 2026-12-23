---
icon: lucide/rocket
---

# Batchpack

**Batchpack** (`bp`) is a fast, UX-focused CLI utility for batch image processing. It works out of the box with sensible defaults while giving you clean control over target formats, compression presets, and output directories.

![batchpack demo](assets/demo.gif)

## Key Features

- **Zero-friction UX** — intuitive commands, shell autocompletion, and clean terminal progress output.
- **Batch-first workflow** — process a single image or traverse entire directory trees recursively in parallel.
- **Smart defaults & presets** — pick a compression preset (`gently`, `hard`, `extra`) or specify formats directly.

## Installation

Install `batchpack` globally using `uv` (recommended) or `pipx`:

=== "uv"

    ```bash
    uv tool install batchpack
    ```

=== "pipx"

    ```bash
    pipx install batchpack
    ```

### Shell Completion

Enable tab completion for commands, options, and file paths in your current shell:

```bash
bp --install-completion
```

## Commands Overview

| Command | Description |
| :--- | :--- |
| [`bp convert`](commands/convert.md) | Convert an image or directory to `jpeg`, `png`, `webp`, `avif`, `ico`, `bmp`, or `tiff`. |
| [`bp optimize`](commands/optimize.md) | Compress and reduce file size using built-in presets (`gently`, `hard`, `extra`). |
| [`bp clear`](commands/clear.md) | Remove EXIF, GPS, and other metadata while optionally keeping selected fields. |
| [`bp inspect`](commands/inspect.md) | Display image details: format, dimensions, color mode, file size, and EXIF metadata. |
| [`bp resize`](commands/resize.md) | Resize an image or directory using presets or custom dimensions. |

!!! tip "Quick help"
    Run `bp --help` or `bp <command> --help` anytime to view arguments and flags directly in your terminal.
