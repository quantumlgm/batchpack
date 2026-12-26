from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from batchpack.exceptions import (
    CorruptedImageError,
    ImageNotFoundError,
    ImageTooLargeError,
    InvalidImageError,
)
from batchpack.types import SupportedExtension


def _load_image(path: Path) -> Image.Image:
    try:
        image = Image.open(path)
    except UnidentifiedImageError as err:
        raise InvalidImageError() from err
    except Image.DecompressionBombError as err:
        raise ImageTooLargeError() from err
    except OSError as err:
        raise CorruptedImageError() from err

    try:
        image.load()
    except UnidentifiedImageError as err:
        image.close()
        raise InvalidImageError() from err
    except Image.DecompressionBombError as err:
        image.close()
        raise ImageTooLargeError() from err
    except OSError as err:
        image.close()
        raise CorruptedImageError() from err
    except BaseException:
        image.close()
        raise
    return image


@contextmanager
def checked_image(path: Path) -> Iterator[Image.Image]:
    if not path.is_file():
        raise ImageNotFoundError(path)

    if path.suffix.lower() not in SupportedExtension:
        raise InvalidImageError()

    if path.stat().st_size == 0:
        raise CorruptedImageError()

    image = _load_image(path)
    try:
        yield image
    finally:
        image.close()


def image_check(path: Path) -> None:
    with checked_image(path):
        pass
