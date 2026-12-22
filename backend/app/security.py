import datetime as dt
import threading
import time

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from . import config
from .database import get_db
from .models import User

# ---- 登录/注册防爆破：内存滑动窗口限流（单进程部署，无需 Redis） ----
_fail_lock = threading.Lock()
_failures: dict[str, list[float]] = {}
RATE_MAX_FAILS = 5  # 窗口内最多失败次数
RATE_WINDOW_SECONDS = 600.0  # 滑动窗口 10 分钟


def client_ip(request: Request) -> str:
    """优先取 X-Forwarded-For（Azure 反代场景），否则取直连 IP"""
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check_auth_rate(key: str) -> None:
    """超过失败阈值时直接 429，滑动窗口过期自动放行"""
    now = time.time()
    with _fail_lock:
        tries = [t for t in _failures.get(key, []) if now - t < RATE_WINDOW_SECONDS]
        _failures[key] = tries
        if len(tries) >= RATE_MAX_FAILS:
            raise HTTPException(status_code=429, detail="失败次数过多，请 10 分钟后再试")


def record_auth_failure(key: str) -> None:
    with _fail_lock:
        _failures.setdefault(key, []).append(time.time())


def clear_auth_failures(key: str) -> None:
    with _fail_lock:
        _failures.pop(key, None)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=config.JWT_EXPIRE_DAYS),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """优先取 Authorization 头，其次取 Cookie（供 <img> 图片请求鉴权使用）"""
    token = None
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
    else:
        token = request.cookies.get(config.JWT_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    try:
        payload = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user
