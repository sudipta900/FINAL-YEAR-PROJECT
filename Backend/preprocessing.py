"""Shared inference image validation and MobileNetV2 preprocessing."""
from io import BytesIO
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from config import IMAGE_SIZE

class InvalidImage(ValueError):
    pass

def open_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data))
        if image.format not in {"JPEG", "PNG"}:
            raise InvalidImage("Only JPEG and PNG images are supported.")
        image.verify()
        image = Image.open(BytesIO(data))
        return ImageOps.exif_transpose(image).convert("RGB")
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImage("The uploaded file is not a valid, readable JPEG or PNG image.") from exc

def preprocess_image(image: Image.Image) -> np.ndarray:
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
    resized = image.resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
    array = np.asarray(resized, dtype=np.float32)
    return np.expand_dims(preprocess_input(array), axis=0)
