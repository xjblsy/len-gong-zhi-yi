import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps

from . import config


def _save(img: Image.Image, path: Path, max_side: int, quality: int):
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    w, h = img.size
    scale = min(1.0, max_side / max(w, h))
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    img.save(path, "JPEG", quality=quality, optimize=True)
    return img.size


def save_photo(data: bytes):
    """压缩原图（最长边 1920、质量 85）并生成缩略图（最长边 400），剥离 EXIF"""
    img = Image.open(io.BytesIO(data))
    name = uuid.uuid4().hex
    orig_path = config.PHOTO_DIR / f"{name}.jpg"
    thumb_path = config.PHOTO_DIR / f"{name}_thumb.jpg"
    w, h = _save(img, orig_path, max_side=1920, quality=85)
    _save(img, thumb_path, max_side=400, quality=80)
    return str(orig_path), str(thumb_path), w, h


def save_avatar(data: bytes, user_id: int) -> str:
    img = Image.open(io.BytesIO(data))
    path = config.AVATAR_DIR / f"u{user_id}.jpg"
    _save(img, path, max_side=400, quality=85)
    return str(path)
