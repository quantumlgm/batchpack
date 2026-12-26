# `bp resize`

Resize a single image or a directory of images using presets or custom dimensions, optionally converting to another format at the same time.

## Usage

```bash
bp resize [OPTIONS] PATH [PRESET]
```

## Arguments

| Argument | Required | Description |
| :--- | :--- | :--- |
| `PATH` | Yes | Path to an input image file or a directory containing images. |
| `PRESET` | No | Resize preset name. Cannot be combined with `--width` or `--height`. |

## Presets

| Preset | Dimensions |
| :--- | :--- |
| `reels` | 1080x1920 |
| `post` | 1080x1350 |
| `square` | 1080x1080 |
| `youtube` | 1280x720 |
| `hd` | 1280x720 |
| `fhd` | 1920x1080 |
| `qhd` | 2560x1440 |
| `uhd` | 3840x2160 |
| `avatar` | 512x512 |
| `icon` | 256x256 |
| `favicon` | 64x64 |

## Options

| Option | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--output <DIR>` | `-o` | `None` | Save resized files to the specified output directory. |
| `--recursive` | `-r` | `False` | Process subdirectories recursively when `PATH` is a directory. |
| `--force` | `-f` | `False` | Overwrite existing destination files without asking. |
| `--mode <MODE>` | `-m` | `contain` | Resize mode: `contain`, `cover`, or `stretch`. |
| `--width <PIXELS>` | `-w` | `None` | Target width in pixels. |
| `--height <PIXELS>` | `-H` | `None` | Target height in pixels. |
| `--gravity <GRAVITY>` | — | `center` | Crop anchor for `cover` mode: `center`, `top`, `bottom`, `left`, or `right`. |
| `--no-upscale` | — | `False` | Never enlarge images beyond their original dimensions. |
| `--quality <N>` | — | `None` | Output quality from 1 to 100 for lossy formats (`jpeg`, `webp`, `avif`). |
| `--lossless` | — | `False` | Use lossless encoding where supported (`webp`, `png`, `avif`). |
| `--format <FORMAT>` | — | `None` | Convert to a target format while resizing: `jpeg`, `png`, `webp`, `avif`, `gif`, `ico`, `bmp`, `tiff`. |
| `--jobs <N>` | `-j` | `None` | Number of worker processes for directory resizing. |
| `--json` | — | `False` | Print the result as JSON instead of terminal output. |
| `--help` | `-h` | — | Show help message and exit. |

!!! note "Resize modes"
    - **contain** — scales the image to fit within the target size while keeping its aspect ratio. Default.
    - **cover** — crops and scales the image to fill the target size exactly while keeping its aspect ratio. Use `--gravity` to choose the crop anchor.
    - **stretch** — scales the image to the exact target width and height, ignoring aspect ratio.

!!! note "Quality, format, and animations"
    By default, JPEG quantization tables and chroma subsampling are preserved when resizing JPEG files. `--quality` overrides JPEG quality, and applies to WebP/AVIF output as well. `--lossless` enables lossless encoding for WebP and AVIF and is accepted for PNG. With `--format`, animated GIF/WebP/AVIF files remain animated when saved to GIF, WebP, or AVIF; saving to a static format keeps the first frame. Transparent areas are flattened onto white when converting to JPEG or BMP.

!!! note "Preserved data"
    Orientation is normalised before resizing so photos are not rotated incorrectly. The ICC profile and EXIF metadata are preserved automatically.

## Output naming

Preset results are saved as `image_<preset>.<ext>` (for example, `photo_fhd.jpg`). Custom dimensions produce `image_w32.png` (width only), `image_h16.png` (height only), or `image_32x32.png` (both width and height). With `--format`, the output extension matches the target format. When processing a directory with `--output`, relative subdirectories are preserved.

## Examples

=== "Use a preset"

    ```bash
    bp resize photo.jpg fhd
    ```

=== "Directory with a preset"

    ```bash
    bp resize ./gallery fhd -r -o ./out
    ```

=== "Custom width keeping aspect ratio"

    ```bash
    bp resize photo.jpg --width 800
    ```

=== "Cover mode with top crop anchor"

    ```bash
    bp resize photo.jpg --width 1920 --height 1080 -m cover --gravity top
    ```

=== "Never upscale"

    ```bash
    bp resize photo.jpg --width 4000 --no-upscale
    ```

=== "Resize and convert to WebP with quality"

    ```bash
    bp resize ./gallery fhd -r --format webp --quality 80 -j 4 --json
    ```
