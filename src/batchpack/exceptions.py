from pathlib import Path


class BatchpackError(Exception):
    hint: str | None = None

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.hint)


class ImageNotFoundError(BatchpackError):
    def __init__(self, path: Path) -> None:
        self.path = path
        self.hint = f"The file was not found at the path: {path}."
        super().__init__(self.hint)


class InvalidImageError(BatchpackError):
    hint = "The file is not an image or contains an unsupported format."


class CorruptedImageError(BatchpackError):
    hint = "The file is corrupted."


class ImageTooLargeError(BatchpackError):
    hint = "The file is too large."


class ImageSkippedError(BatchpackError):
    hint = "The image is skipped."


class EmptyDirectoryError(BatchpackError):
    def __init__(self, directory: str):
        self.hint = f"The directory is empty: {directory}."

        super().__init__(self.hint)


class InvalidResizeOptionsError(BatchpackError):
    hint = "Specify either a preset or --width / --height, not both."


class InvalidQualityError(BatchpackError):
    hint = "Quality must be between 1 and 100."


class InvalidJobsError(BatchpackError):
    hint = "--jobs must be greater than 0."


class UnsupportedLosslessError(BatchpackError):
    hint = "Lossless mode is only supported for WebP, PNG, and AVIF."
