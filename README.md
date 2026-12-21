<div align="right">
  <b>English</b> | <a href="README.ru.md">Русский</a>
</div>

<img src="docs/assets/logo.png" alt="batchpack logo" width="120" />

# batchpack

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/quantumlgm/batchpack/blob/main/LICENSE)
[![CI](https://shields.io/github/actions/workflow/status/quantumlgm/batchpack/ci.yml?label=CI)](https://github.com)
[![Last Commit](https://shields.io/badge/status-in%20development-orange)](https://github.com./quantumlgm/batchpack)
[![MVP Status](https://img.shields.io/github/last-commit/quantumlgm/batchpack)](https://github.com/quantumlgm/batchpack/commits/main)

**batchpack** (`bp`) is a fast, UX-focused CLI utility for batch image processing. It works out of the box with sensible defaults while giving you clean control over target formats, compression presets, and output directories.

> **Documentation:** Full guides, command references, and configuration details are available in the **[Batchpack Documentation](https://example.com)**

<div align="center">
  <img src="docs/assets/demo.gif" alt="batchpack demo" width="800" />
</div>

## Features

- **Zero-friction UX** — clean terminal output, progress tracking, and intuitive commands without complex flags to memorize.
- **Batch-first workflow** — process single files or recursively traverse entire directories in parallel.
- **Smart defaults and deep control** — use built-in presets for quick results, or manually tune quality, formats, and file conflict handling.
- **Broad format support** — work seamlessly with `jpeg`, `png`, `webp`, `avif`, `ico`, `bmp`, and `tiff`.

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
bp optimize ./images hard
```

Run `bp --help` or `bp <command> --help` to see all available arguments and flags in your terminal.

## Documentation

For detailed usage instructions, command options, and examples, visit the **[Documentation](https://example.com)**:

- [Getting Started](https://example.com)
- [Commands Reference](https://example.com)
- [Русская документация](https://example.com)

## License

GNU General Public License v3.0
