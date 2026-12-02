"""Shared inference image validation and MobileNetV2 preprocessing."""
from io import BytesIO
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from config import IMAGE_SIZE

class InvalidImage(ValueError):
    pass

class ImageTooLarge(ValueError):
    pass

def open_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data))
        if image.format not in {"JPEG", "PNG"}:
            raise InvalidImage("Only JPEG and PNG images are supported.")
        if image.width > 4096 or image.height > 4096 or image.width * image.height > 16_000_000:
            raise ImageTooLarge("Image dimensions exceed the 4096 px / 16 MP limit.")
        image.verify()
        image = Image.open(BytesIO(data))
        return ImageOps.exif_transpose(image).convert("RGB")
    except (InvalidImage, ImageTooLarge):
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise InvalidImage("The uploaded file is not a valid, readable JPEG or PNG image.") from exc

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
