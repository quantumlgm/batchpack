Changelog

All notable changes to this project will be documented in this file.
The format is based on Keep a Changelog,
and this project adheres to Semantic Versioning.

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
