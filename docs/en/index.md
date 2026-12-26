---
icon: lucide/rocket
---

# Batchpack

**Batchpack** (`bp`) is a fast, UX-focused CLI utility for batch image processing. It works out of the box with sensible defaults while giving you clean control over target formats, compression presets, and output directories.

![batchpack demo](assets/demo.gif)

## Key Features

- **Zero-friction UX** — intuitive commands, shell autocompletion, clean terminal progress output, and machine-readable `--json` results.
- **Batch-first workflow** — process a single image or traverse entire directory trees recursively in parallel with `--jobs`, preserving relative folder structure in output directories.
- **Smart defaults & presets** — pick a compression preset (`gently`, `hard`, `extra`) or control formats, `--quality 1–100`, and `--lossless` directly.
- **Broad format support** — `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp`, and `tiff`, with format aliases and animated GIF/WebP/AVIF resizing.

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
| [`bp convert`](commands/convert.md) | Convert an image or directory to `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp`, or `tiff` with optional quality and lossless controls. |
| [`bp optimize`](commands/optimize.md) | Compress and reduce file size using built-in presets (`gently`, `hard`, `extra`) with quality and lossless overrides. |
| [`bp clear`](commands/clear.md) | Remove EXIF, GPS, and other metadata while optionally keeping selected fields or stripping ICC profiles. |
| [`bp inspect`](commands/inspect.md) | Inspect image details or analyze a whole directory, including format, dimensions, color mode, size, and EXIF metadata. |
| [`bp resize`](commands/resize.md) | Resize images or directories using presets or custom dimensions, with crop gravity, no-upscale, format conversion, and animation support. |

!!! tip "Quick help"
    Run `bp --help` or `bp <command> --help` anytime to view arguments and flags directly in your terminal.
