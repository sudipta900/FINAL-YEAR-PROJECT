"""Shared inference image validation and MobileNetV2 preprocessing."""
from io import BytesIO
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError, ImageStat
from config import IMAGE_SIZE, MIN_IMAGE_HEIGHT, MIN_IMAGE_WIDTH

class InvalidImage(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

class ImageTooLarge(ValueError):
    pass

SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_MESSAGE = "Upload a static JPEG, PNG or WebP image."
CORRUPTED_MESSAGE = "The uploaded image could not be read. Please upload a new copy."
MAX_DIMENSIONS_MESSAGE = "Image dimensions exceed the 4096 px / 16 MP limit."

def open_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data))
    except UnidentifiedImageError as exc:
        # Pillow may reject a damaged image before identifying its format.
        if (data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n"))
                or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")):
            raise InvalidImage("CORRUPTED_IMAGE", CORRUPTED_MESSAGE) from exc
        raise InvalidImage("UNSUPPORTED_FILE_FORMAT", FORMAT_MESSAGE) from exc
    except Image.DecompressionBombError as exc:
        raise ImageTooLarge(MAX_DIMENSIONS_MESSAGE) from exc
    except (OSError, ValueError) as exc:
        raise InvalidImage("CORRUPTED_IMAGE", CORRUPTED_MESSAGE) from exc
    try:
        if image.format not in SUPPORTED_FORMATS:
            raise InvalidImage("UNSUPPORTED_FILE_FORMAT", FORMAT_MESSAGE)
        if image.width > 4096 or image.height > 4096 or image.width * image.height > 16_000_000:
            raise ImageTooLarge(MAX_DIMENSIONS_MESSAGE)
        image.verify()
        image = Image.open(BytesIO(data))
        if image.format == "WEBP" and (getattr(image, "is_animated", False) or getattr(image, "n_frames", 1) != 1):
            raise InvalidImage("UNSUPPORTED_FILE_FORMAT", FORMAT_MESSAGE)
        decoded = ImageOps.exif_transpose(image).convert("RGB")
        if decoded.width < MIN_IMAGE_WIDTH or decoded.height < MIN_IMAGE_HEIGHT:
            raise InvalidImage("IMAGE_TOO_SMALL", f"Image dimensions must be at least {MIN_IMAGE_WIDTH} × {MIN_IMAGE_HEIGHT} pixels.")
        if max(ImageStat.Stat(decoded.convert("L")).stddev) < 2.0:
            raise InvalidImage("BLANK_IMAGE", "The uploaded image is blank or nearly uniform. Please upload a clear scan.")
        return decoded
    except (InvalidImage, ImageTooLarge):
        raise
    except Image.DecompressionBombError as exc:
        raise ImageTooLarge(MAX_DIMENSIONS_MESSAGE) from exc
    except (OSError, ValueError, SyntaxError) as exc:
        raise InvalidImage("CORRUPTED_IMAGE", CORRUPTED_MESSAGE) from exc

def preprocess_image(image: Image.Image, config=None) -> np.ndarray:
    from predict import load_model_config
    config = config if config is not None else load_model_config()
    shape = config.get("input_shape", [IMAGE_SIZE[0], IMAGE_SIZE[1], 3])
    width, height = int(shape[1]), int(shape[0])
    resized = image.convert(config.get("input_format", "RGB")).resize((width, height), Image.Resampling.LANCZOS)
    array = np.asarray(resized, dtype=np.float32)
    pixel_range = config.get("input_pixel_range", [0, 255])
    lo, hi = float(pixel_range[0]), float(pixel_range[1])
    array = array / 255.0 * (hi - lo) + lo
    preprocessing = str(config.get("external_preprocessing", "")).lower()
    if "mobilenet" in preprocessing:
        from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
        array = preprocess_input(array)
    return np.expand_dims(array, axis=0)
