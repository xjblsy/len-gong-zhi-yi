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
    """压缩原图（最长边 1920、质量 85）并生成缩略图（最长边 800），剥离 EXIF"""
    img = Image.open(io.BytesIO(data))
    name = uuid.uuid4().hex
    orig_path = config.PHOTO_DIR / f"{name}.jpg"
    thumb_path = config.PHOTO_DIR / f"{name}_thumb.jpg"
    w, h = _save(img, orig_path, max_side=1920, quality=85)
    _save(img, thumb_path, max_side=800, quality=82)
    return str(orig_path), str(thumb_path), w, h


def ensure_thumb_quality(orig_path: str, thumb_path: str, min_side: int = 800):
    """老缩略图按需升级：若缩略图最长边不足 min_side 且原图更大，就重生成一次（幂等）。

    用于历史照片（旧版 thumb 仅 400px）懒升级，首次请求后落盘缓存；
    任何异常都静默放过，不影响图片访问本身。
    """
    try:
        with Image.open(thumb_path) as im:
            tw, th = im.size
        if max(tw, th) >= min_side:
            return
        with Image.open(orig_path) as im:
            ow, oh = im.size
        if max(ow, oh) <= max(tw, th):
            return  # 原图本身就不大，缩略图已是全尺寸
        with Image.open(orig_path) as img:
            _save(img, Path(thumb_path), max_side=min_side, quality=82)
    except Exception:
        pass


def save_avatar(data: bytes, user_id: int) -> str:
    img = Image.open(io.BytesIO(data))
    path = config.AVATAR_DIR / f"u{user_id}.jpg"
    _save(img, path, max_side=400, quality=85)
    return str(path)
