<img src="assets/logo.png" alt="batchpack logo" width="128" />

# batchpack
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/quantumlgm/batchpack/blob/main/LICENSE)
[![MVP Status](https://img.shields.io/badge/status-in%20development-orange)](https://github.com/quantumlgm/batchpack/tree/feat/mvp-core)
[![Last Commit](https://img.shields.io/github/last-commit/quantumlgm/batchpack/feat/mvp-core)](https://github.com/quantumlgm/batchpack/commits/feat/mvp-core)

**batchpack** (`bp`) is a fast, UX-focused CLI utility for batch image processing. It works out of the box with sensible defaults while giving you clean control over target formats, compression presets, and output directories.

> **Documentation:** Full guides, command references, and configuration details are available in the **[Batchpack Documentation](https://example.com)** 

## Features

**Zero-friction UX** — clean terminal output, progress tracking, and intuitive commands without complex flags to memorize.
**Batch-first workflow** — process single files or recursively traverse entire directories in parallel.
**Smart defaults and deep control** — use built-in presets for quick results, or manually tune quality, formats, and file conflict handling.
**Broad format support** — work seamlessly with `jpeg`, `png`, `webp`, `avif`, `ico`, `bmp`, and `tiff`.


## Installation

Install `batchpack` globally using [`uv`](https://astral.sh) (recommended) or [`pipx`](https://pypa.io):

```bash
uv tool install batchpack
```

Or with `pipx`:

```bash
pipx install batchpack
```

## Quick Start

Convert a single image or an entire folder to WebP:

```bash
bp convert photo.jpg webp
bp convert ./images webp --recursive
```

Optimize images using built-in compression presets (`gently`, `hard`, `extra`):

```bash
bp optimize ./images
```

Run `bp --help` or `bp <command> --help` to see all available arguments and flags in your terminal.

## Documentation

For detailed usage instructions, command options, and examples, visit the **[Documentation](https://example.com)**:

- [Getting Started](https://example.com)
- [Commands Reference](https://example.com)
- [Русская документация](https://example.com)

## License
GNU General Public License v3.0