import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Photo, Record, User
from ..security import get_current_user
from ..serializers import iso_utc, user_brief
from ..utils_images import ensure_thumb_quality, save_photo

router = APIRouter(prefix="/photos", tags=["photos"])

ALLOWED_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")


@router.get("/gallery")
def gallery(
    page: int = 1,
    page_size: int = 60,
    author_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """相册模式：有效记录的照片按时间倒序分页（可按上传者筛选）"""
    query = (
        db.query(Photo, Record)
        .join(Record, Record.id == Photo.record_id)
        .filter(Record.deleted_at.is_(None))
    )
    if author_id:
        query = query.filter(Record.author_id == author_id)
    total = query.count()
    rows = (
        query.order_by(Photo.created_at.desc(), Photo.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = []
    for p, rec in rows:
        author = db.get(User, rec.author_id)
        items.append(
            {
                "id": p.id,
                "file_url": f"/api/photos/{p.id}/file{PHOTO_URL_V}",
                "thumb_url": f"/api/photos/{p.id}/thumb{PHOTO_URL_V}",
                "record_id": rec.id,
                "created_at": iso_utc(p.created_at),
                "author": user_brief(author) if author else None,
            }
        )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("")
def upload_photo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # 同步端点：FastAPI 自动放线程池，PIL 压缩（CPU 密集）不阻塞事件循环
    data = file.file.read()
    max_bytes = config.PHOTO_MAX_MB * 1024 * 1024
    if not data:
        raise HTTPException(status_code=400, detail="文件为空")
    if len(data) > max_bytes:
        raise HTTPException(status_code=400, detail=f"文件超过 {config.PHOTO_MAX_MB}MB")
    if not (file.filename or "").lower().endswith(ALLOWED_EXT):
        raise HTTPException(status_code=400, detail="仅支持 jpg/png/webp/gif 图片")
    try:
        orig, thumb, w, h = save_photo(data)
    except Exception:
        raise HTTPException(status_code=400, detail="图片解析失败")
    photo = Photo(file_path=orig, thumb_path=thumb)
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return {
        "id": photo.id,
        "file_url": f"/api/photos/{photo.id}/file{PHOTO_URL_V}",
        "thumb_url": f"/api/photos/{photo.id}/thumb{PHOTO_URL_V}",
    }


# 照片内容一经上传不再变化：缓存版本号 v2 用于缩略图升级后强制客户端刷新
PHOTO_URL_V = "?v=2"
PHOTO_CACHE = {"Cache-Control": "private, max-age=31536000, immutable"}


def _serve(photo: Photo, kind: str):
    if not photo:
        raise HTTPException(status_code=404, detail="照片不存在")
    path = photo.file_path if kind == "file" else photo.thumb_path
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件缺失")
    return FileResponse(path, headers=PHOTO_CACHE)


@router.get("/{photo_id}/file")
def get_file(photo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serve(db.get(Photo, photo_id), "file")


@router.get("/{photo_id}/thumb")
def get_thumb(photo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    photo = db.get(Photo, photo_id)
    if photo:
        # 旧版缩略图仅 400px，首次访问时原地升级为 800px（之后命中缓存）
        ensure_thumb_quality(photo.file_path, photo.thumb_path)
    return _serve(photo, "thumb")
