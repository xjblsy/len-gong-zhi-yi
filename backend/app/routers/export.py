"""全站数据一键导出：数据库（一致性快照）+ 全部照片/头像，打包 zip 下载"""
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import User
from ..security import get_current_user

router = APIRouter(prefix="/export", tags=["export"])


def _db_path() -> Path:
    """从 DATABASE_URL 解析 SQLite 文件路径（默认 sqlite:///绝对路径）"""
    url = config.DATABASE_URL
    if url.startswith("sqlite:///"):
        return Path(url[len("sqlite:///") :])
    return config.DATA_DIR / "app.db"


@router.get("")
def export_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tmpdir = Path(tempfile.mkdtemp(prefix="jys-export-"))
    try:
        # 1) SQLite 在线备份拿到一致性快照（直接读原文件可能读到半写状态）
        src = sqlite3.connect(str(_db_path()))
        dst = sqlite3.connect(str(tmpdir / "app.db"))
        src.backup(dst)
        dst.close()
        src.close()

        # 2) 打包：图片已是压缩产物，ZIP_STORED 省 CPU（F1 配额宝贵）
        zip_path = tmpdir / "backup.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as z:
            z.write(tmpdir / "app.db", arcname="data/app.db")
            if config.UPLOAD_DIR.exists():
                for f in config.UPLOAD_DIR.rglob("*"):
                    if f.is_file():
                        z.write(f, arcname=f"uploads/{f.relative_to(config.UPLOAD_DIR)}")

        stamp = datetime.now(ZoneInfo(config.LOCAL_TZ)).strftime("%Y%m%d-%H%M")
        cleanup = BackgroundTask(shutil.rmtree, tmpdir, ignore_errors=True)
        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"jiuyingshe-backup-{stamp}.zip",
            background=cleanup,
        )
    except Exception:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise
