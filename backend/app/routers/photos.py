import os

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Photo, User
from ..security import get_current_user
from ..utils_images import save_photo

router = APIRouter(prefix="/photos", tags=["photos"])

ALLOWED_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")


@router.post("")
async def upload_photo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = await file.read()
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
        "file_url": f"/api/photos/{photo.id}/file",
        "thumb_url": f"/api/photos/{photo.id}/thumb",
    }


def _serve(photo: Photo, kind: str):
    if not photo:
        raise HTTPException(status_code=404, detail="照片不存在")
    path = photo.file_path if kind == "file" else photo.thumb_path
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件缺失")
    return FileResponse(path)


@router.get("/{photo_id}/file")
def get_file(photo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serve(db.get(Photo, photo_id), "file")


@router.get("/{photo_id}/thumb")
def get_thumb(photo_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serve(db.get(Photo, photo_id), "thumb")
