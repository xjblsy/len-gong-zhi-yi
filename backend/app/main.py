import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from . import config
from .database import Base, SessionLocal, engine
from .models import Photo, Record, RecordScore, User
from .routers import (
    anniversaries,
    auth_routes,
    export,
    members,
    photos,
    rankings,
    records,
    reports,
    settings,
)
from .scheduler import start_scheduler
from .security import hash_password

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="九一集英社 API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 压缩 JSON/HTML/JS/CSS 传输（图片本身已是 JPEG 不会被压），F1 带宽有限收益明显
app.add_middleware(GZipMiddleware, minimum_size=1024)


class CacheStaticFiles(StaticFiles):
    """分级缓存：assets/ 带内容哈希可永久缓存；HTML/SW/图标等必须即时更新"""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if path.startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response

Base.metadata.create_all(bind=engine)


def bootstrap():
    """首次启动自动创建初始账号（登录后改密，注册密钥由 REGISTER_KEY 环境变量提供）"""
    db = SessionLocal()
    try:
        # 迁移必须最先执行：老库缺新列时 ORM 全列查询（含 count）会直接 500，
        # 若先做业务查询再迁移，迁移永远没机会跑（2026-12-23 线上事故根因）
        for fn in (migrate_scores, migrate_photos, migrate_birthdays):
            try:
                fn(db)
            except Exception:
                logging.exception("启动迁移 %s 失败（不阻断服务）", fn.__name__)
        if db.query(User).count() == 0:
            db.add(
                User(
                    username=config.BOOTSTRAP_USERNAME,
                    password_hash=hash_password(config.BOOTSTRAP_PASSWORD),
                    nickname="社长",
                )
            )
            db.commit()
            logging.warning(
                "已创建初始账号 %s（默认密码来自 BOOTSTRAP_PASSWORD 环境变量）。"
                "请登录后立即修改密码。",
                config.BOOTSTRAP_USERNAME,
            )
        if not config.REGISTER_KEY:
            logging.warning(
                "REGISTER_KEY 环境变量未配置：注册接口将拒绝所有注册请求。"
                "请通过应用设置配置注册密钥后再邀请好友。"
            )
    finally:
        db.close()


def migrate_scores(db):
    """打分系统迁移：把历史记录的分值转为发布者的打分（幂等，仅补缺失）"""
    rows = db.query(Record).filter(Record.points > 0).all()
    for rec in rows:
        exists = (
            db.query(RecordScore)
            .filter(RecordScore.record_id == rec.id, RecordScore.user_id == rec.author_id)
            .first()
        )
        if not exists:
            db.add(RecordScore(record_id=rec.id, user_id=rec.author_id, points=rec.points))
    db.commit()


def migrate_photos(db):
    """照片表扩展迁移（幂等）：uploader_id（上传者）/ kept（相册直传保留标记）；
    老库先 ALTER 加列，再把历史照片的上传者回填为记录作者"""
    cols = {row[1] for row in db.execute(text("PRAGMA table_info(photos)"))}
    if "uploader_id" not in cols:
        db.execute(text("ALTER TABLE photos ADD COLUMN uploader_id INTEGER"))
    if "kept" not in cols:
        db.execute(text("ALTER TABLE photos ADD COLUMN kept BOOLEAN NOT NULL DEFAULT 0"))
    db.commit()
    db.execute(
        text(
            "UPDATE photos SET uploader_id = ("
            "SELECT r.author_id FROM records r WHERE r.id = photos.record_id"
            ") WHERE uploader_id IS NULL AND record_id IS NOT NULL"
        )
    )
    db.commit()


def migrate_birthdays(db):
    """生日字段迁移（幂等）：users 表加 birthday_month / birthday_day 两列"""
    cols = {row[1] for row in db.execute(text("PRAGMA table_info(users)"))}
    if "birthday_month" not in cols:
        db.execute(text("ALTER TABLE users ADD COLUMN birthday_month INTEGER"))
    if "birthday_day" not in cols:
        db.execute(text("ALTER TABLE users ADD COLUMN birthday_day INTEGER"))
    db.commit()


# 辅助逻辑失败不能拖垮主进程：F1 免费层修复一次要等配额重置，代价极高
try:
    bootstrap()
except Exception:
    logging.exception("引导账号初始化失败（不影响 API 服务）")

# 内置每周维护定时任务（与服务器 host cron 并存，幂等）
try:
    start_scheduler()
except Exception:
    logging.exception("内置维护定时任务启动失败（不影响 API 服务）")

app.include_router(auth_routes.router, prefix="/api")
app.include_router(photos.router, prefix="/api")
app.include_router(records.router, prefix="/api")
app.include_router(rankings.router, prefix="/api")
app.include_router(members.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(anniversaries.router, prefix="/api")
app.include_router(settings.router, prefix="/api")
app.include_router(export.router, prefix="/api")

# 一体部署模式：若 static_dist 存在（Azure 部署流程会拷入前端构建产物），
# 则由后端直接托管前端页面；否则保持纯 API 模式（Docker/Nginx 部署不受影响）
if config.STATIC_DIR.exists():
    app.mount("/", CacheStaticFiles(directory=str(config.STATIC_DIR), html=True), name="static")
