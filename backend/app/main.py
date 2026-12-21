import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config
from .database import Base, SessionLocal, engine
from .models import User
from .routers import auth_routes, invites, members, photos, rankings, records, reports
from .scheduler import start_scheduler
from .security import hash_password

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="集英社 API",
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

Base.metadata.create_all(bind=engine)


def bootstrap():
    """首次启动自动创建初始账号（用于登录后生成邀请码）"""
    db = SessionLocal()
    try:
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
                "请登录后立即修改密码，并在设置页生成邀请码邀请朋友。",
                config.BOOTSTRAP_USERNAME,
            )
    finally:
        db.close()


bootstrap()

# 内置每周维护定时任务（与服务器 host cron 并存，幂等）
start_scheduler()

app.include_router(auth_routes.router, prefix="/api")
app.include_router(invites.router, prefix="/api")
app.include_router(photos.router, prefix="/api")
app.include_router(records.router, prefix="/api")
app.include_router(rankings.router, prefix="/api")
app.include_router(members.router, prefix="/api")
app.include_router(reports.router, prefix="/api")

# 一体部署模式：若 static_dist 存在（Azure 部署流程会拷入前端构建产物），
# 则由后端直接托管前端页面；否则保持纯 API 模式（Docker/Nginx 部署不受影响）
if config.STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(config.STATIC_DIR), html=True), name="static")
