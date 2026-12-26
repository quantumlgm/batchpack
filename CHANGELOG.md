Changelog

All notable changes to this project will be documented in this file.
The format is based on Keep a Changelog,
and this project adheres to Semantic Versioning.

 - 2026-12-26


Added

• Output folder structure preservation for batch commands: when `-r` and `-o` are used together, relative subdirectories are mirrored in the output directory (`convert`, `optimize`, `clear`, `resize`).
• `--quality 1–100` option for `convert`, `optimize`, and `resize`.
• `--lossless` option for lossless WebP and AVIF output and lossless PNG optimization (`convert`, `optimize`, `resize`).
• `--jobs` / `-j` option to control the number of worker processes for directory processing.
• `--json` option for machine-readable output in `convert`, `optimize`, `clear`, and `resize`; errors are returned as JSON when enabled.
• Resize options: `--no-upscale`, `--gravity` (`center`, `top`, `bottom`, `left`, `right`) for cover cropping, and `--format` to resize and convert in one command.
• Animated GIF, WebP, and AVIF resize support with preserved frame durations and loop metadata.
• Directory inspection in `bp inspect` with `--recursive`, summary of files/formats, problem file listing, and exit code `1` when problems are found.
• `bp clear --strip-icc` option to remove embedded color profiles.
• Support for `.tif`, `.jfif`, and `.gif` input files, `jpg`/`jfif`/`tif` format aliases, and GIF as a target format.

Changed

• Directory commands now process images in deterministic sorted order.
• `bp inspect` reports dimensions corrected for EXIF orientation.
• `bp clear` preserves ICC profiles by default and removes them only with `--strip-icc`.
• Python version is pinned to 3.12.

Fixed

• Image validation now decodes each file once and maps I/O/decoding failures to proper CLI errors instead of unhandled tracebacks.
• `bp clear` and `bp resize` preserve JPEG quantization tables and chroma subsampling instead of re-encoding with fixed quality settings.
• Bilingual documentation (EN/RU) updated for all new options and behavior.

 - 2026-12-23


Added

• New bp resize command for batch image resizing with built-in presets (reels, post, square, youtube, hd, fhd, qhd, uhd, avatar, icon, favicon) and custom --width / --height options.
• Three resize modes via --mode / -m: contain (default), cover (center-cropped), and stretch.
• Dimension delta output (3072x4096 -> 1280x720) in terminal progress and summary logs.
• Bilingual documentation (EN/RU) for bp resize.

Changed

• Standardized ICC color profile preservation across all commands (convert, optimize, resize, clear) by default to prevent color shifts.
• Unified CLI error handling for BatchpackError with clean formatting and exit code 1.
• Improved batch processing logs to show exact file paths and reasons for skipped or failed files.

Fixed

• Applied EXIF orientation normalization (exif_transpose) during bp optimize so portrait photos do not rotate sideways after stripping EXIF tags.
• Handled empty directories and corrupted/unsupported files gracefully without unhandled tracebacks.

 - 2026-12-21


Added

• Initial release of batchpack (bp) CLI.
• bp convert command supporting jpeg, png, webp, avif, ico, bmp, and tiff.
• bp optimize command with gently, hard, and extra compression presets.
• bp inspect and bp clear commands for viewing and stripping image metadata.
