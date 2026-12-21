# Quickstart

Here are the most common workflows to get started with `batchpack`.

## 1. Convert a folder of images to WebP

Convert all supported images in `./photos` to `webp`:

```bash
bp convert ./photos webp
```

To save converted files into a separate directory instead of placing them next to the originals, add `-o`:

```bash
bp convert ./photos webp -o ./dist/webp
```

## 2. Compress images for the web

Optimize a directory using the default `hard` preset:

```bash
bp optimize ./assets
```

If you need lighter or stronger compression, pass a preset explicitly (`gently`, `hard`, or `extra`):

```bash
bp optimize ./assets extra -o ./assets-compressed
```

## 3. Process nested folders and overwrite existing files

Combine `-r` (`--recursive`) and `-f` (`--force`) to traverse subdirectories and replace existing output files without prompts:

```bash
bp convert ./media avif -r -f
```
