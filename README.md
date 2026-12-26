<div align="right">
  <b>English</b> | <a href="https://github.com/quantumlgm/batchpack/blob/main/README.ru.md">Русский</a>
</div>

<img src="https://raw.githubusercontent.com/quantumlgm/batchpack/main/docs/assets/logo.png" alt="batchpack logo" width="120" />

# batchpack

[![GitHub звезды](https://img.shields.io/github/stars/quantumlgm/batchpack?style=flat&label=Stars)](https://github.com/quantumlgm/batchpack)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/quantumlgm/batchpack/blob/main/LICENSE)
[![CI](https://github.com/quantumlgm/batchpack/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/quantumlgm/batchpack/actions/workflows/ci.yml)
[![Status](https://img.shields.io/badge/status-in%20development-orange)](https://github.com/quantumlgm/batchpack)
[![Last Commit](https://img.shields.io/github/last-commit/quantumlgm/batchpack)](https://github.com/quantumlgm/batchpack/commits/main)

**batchpack** (`bp`) is a fast, UX-focused CLI utility for batch image processing. It works out of the box with sensible defaults while giving you clean control over target formats, compression presets, quality settings, output directories, and parallel processing.

> **Documentation:** Full guides, command references, and usage examples are available in the **[Batchpack Documentation](https://quantumlgm.github.io/batchpack/)**

![batchpack demo](https://raw.githubusercontent.com/quantumlgm/batchpack/main/docs/assets/demo.gif)

## Features

- **Zero-friction UX** — clean terminal output, progress tracking, machine-readable `--json` output, and intuitive commands without complex flags to memorize.
- **Batch-first workflow** — process single files or recursively traverse entire directories in parallel with `--jobs`, preserving relative subfolder structure when writing to an output directory.
- **Smart presets and flexible control** — use built-in compression presets for quick results, choose target formats and output directories, set `--quality 1–100` or `--lossless`, and control file overwriting with `--force`.
- **Broad format support** — work seamlessly with `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp`, and `tiff`, including `.jpg`/`.jfif`/`.tif` aliases and animated GIF/WebP/AVIF resizing.
- **Powerful resize and cleanup tools** — resize with presets, crop gravity, no-upscale mode, on-the-fly format conversion, and strip metadata while optionally keeping ICC profiles or `--strip-icc`; inspect both single files and directories.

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

For detailed usage instructions, command options, and examples, visit the **[Documentation](https://quantumlgm.github.io/batchpack/)**

## License

GNU General Public License v3.0

[![Please Star](https://img.shields.io/badge/Please_Star_this_repo-%E2%AD%90-yellow?style=for-the-badge&logo=github)](https://github.com/quantumlgm/batchpack)
