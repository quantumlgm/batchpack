from pathlib import Path

from PIL import Image, UnidentifiedImageError

from batchpack.core.exceptions import BatchpackError, CorruptedImageError, ImageNotFoundError, ImageTooLargeError, InvalidImageError
from batchpack.core.types import SupportedExtension


def image_check(path: Path):
    if not path.is_file():
        raise ImageNotFoundError(path)
    
    if path.suffix.lower() not in SupportedExtension:
        raise InvalidImageError()

    if path.stat().st_size == 0:
        raise CorruptedImageError()

    try:
        with Image.open(path) as image:
            if image.format not in SupportedExtension:
                raise
            image.verify()

        with Image.open(path) as image:
            image.load()            
    except BatchpackError:
        raise
    except UnidentifiedImageError as err:
        raise InvalidImageError() from err
    except Image.DecompressionBombError as err:
        raise ImageTooLargeError() from err
    except OSError as err:
        raise CorruptedImageError() from err
    