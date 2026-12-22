import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend 目录

DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
AVATAR_DIR = UPLOAD_DIR / "avatars"
PHOTO_DIR = UPLOAD_DIR / "photos"
for d in (DATA_DIR, AVATAR_DIR, PHOTO_DIR):
    d.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'app.db'}")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me-in-prod")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))
JWT_COOKIE = "jys_token"

# 首次启动自动创建的初始账号（登录后立即修改密码，把注册密钥发给好友）
BOOTSTRAP_USERNAME = os.getenv("BOOTSTRAP_USERNAME", "shezhang")
BOOTSTRAP_PASSWORD = os.getenv("BOOTSTRAP_PASSWORD", "jiyingshe-2026")

# 注册密钥：注册接口只认这一个密钥（只发给好友），为空则注册不可用
REGISTER_KEY = os.getenv("REGISTER_KEY", "")

POINTS_MAX = int(os.getenv("POINTS_MAX", "999"))
RECYCLE_DAYS = int(os.getenv("RECYCLE_DAYS", "7"))
PHOTO_MAX_MB = int(os.getenv("PHOTO_MAX_MB", "15"))

LOCAL_TZ = "Asia/Shanghai"

# 前端静态文件目录（一体部署时由部署流程拷入 frontend/dist；不存在时后端纯 API 模式）
STATIC_DIR = Path(os.getenv("STATIC_DIR", str(BASE_DIR / "static_dist")))
