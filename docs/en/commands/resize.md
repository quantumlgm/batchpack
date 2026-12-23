# `bp resize`

Resize a single image or a directory of images using presets or custom dimensions.

## Usage

```bash
bp resize [OPTIONS] {path} [preset]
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
| `--help` | `-h` | — | Show help message and exit. |

!!! note "Resize modes"
    - **contain** — scales the image to fit within the target size while keeping its aspect ratio. Default.
    - **cover** — crops and scales the image to fill the target size exactly while keeping its aspect ratio.
    - **stretch** — scales the image to the exact target width and height, ignoring aspect ratio.

!!! note "Preserved data"
    Orientation is normalised before resizing so photos are not rotated incorrectly. The ICC profile and EXIF metadata are preserved automatically.

## Output naming

Preset results are saved as `image_<preset>.<ext>` (for example, `photo_fhd.jpg`). Custom dimensions produce `image_w32.png` (width only), `image_h16.png` (height only), or `image_32x32.png` (both width and height).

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

=== "Cover mode with exact dimensions"

    ```bash
    bp resize photo.jpg --width 1920 --height 1080 -m cover
    ```

=== "Height only"

    ```bash
    bp resize photo.jpg --height 400
    ```
