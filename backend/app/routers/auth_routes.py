import secrets as pysecrets

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import User
from ..routers.settings import registration_disabled
from ..schemas import LoginIn, PasswordIn, ProfileIn, ResetPasswordIn
from ..security import (
    check_auth_rate,
    clear_auth_failures,
    client_ip,
    create_token,
    get_current_user,
    hash_password,
    record_auth_failure,
    verify_password,
)
from ..utils_images import save_avatar

router = APIRouter(prefix="/auth", tags=["auth"])


def user_json(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "nickname": u.nickname,
        "avatar_url": f"/api/members/{u.id}/avatar" if u.avatar_path else None,
        "joined_at": u.joined_at.isoformat() + "Z" if u.joined_at else None,
    }


def _set_token_cookie(response: Response, token: str):
    response.set_cookie(
        config.JWT_COOKIE,
        token,
        max_age=config.JWT_EXPIRE_DAYS * 86400,
        httponly=True,
        samesite="lax",
        path="/",
    )


@router.post("/register")
async def register(
    request: Request,
    response: Response,
    key: str = Form(..., min_length=1, max_length=100),
    username: str = Form(..., min_length=2, max_length=50),
    password: str = Form(..., min_length=6, max_length=100),
    nickname: str = Form(..., min_length=1, max_length=50),
    avatar: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    rate_key = f"register:{client_ip(request)}:{username}"
    check_auth_rate(rate_key)
    if not config.REGISTER_KEY:
        record_auth_failure(rate_key)
        raise HTTPException(status_code=400, detail="注册密钥未配置，请联系站长")
    if registration_disabled(db):
        raise HTTPException(status_code=400, detail="注册已暂停，请稍后再试或联系站长")
    if not pysecrets.compare_digest(key, config.REGISTER_KEY):
        record_auth_failure(rate_key)
        raise HTTPException(status_code=400, detail="注册密钥无效")
    if db.query(User).filter(User.username == username).first():
        record_auth_failure(rate_key)
        raise HTTPException(status_code=400, detail="账号已存在")

    user = User(username=username, password_hash=hash_password(password), nickname=nickname)
    db.add(user)
    db.commit()
    db.refresh(user)

    if avatar is not None and avatar.filename:
        try:
            user.avatar_path = save_avatar(await avatar.read(), user.id)
        except Exception:
            raise HTTPException(status_code=400, detail="头像图片解析失败")
    db.commit()

    clear_auth_failures(rate_key)
    token = create_token(user.id)
    _set_token_cookie(response, token)
    return {"token": token, "user": user_json(user)}


@router.post("/login")
def login(request: Request, data: LoginIn, response: Response, db: Session = Depends(get_db)):
    rate_key = f"login:{client_ip(request)}:{data.username}"
    check_auth_rate(rate_key)
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        record_auth_failure(rate_key)
        raise HTTPException(status_code=400, detail="账号或密码错误")
    clear_auth_failures(rate_key)
    token = create_token(user.id)
    _set_token_cookie(response, token)
    return {"token": token, "user": user_json(user)}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(config.JWT_COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_json(user)


@router.put("/profile")
def update_profile(data: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.nickname = data.nickname
    db.commit()
    return user_json(user)


@router.post("/password")
def change_password(
    data: PasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    if not verify_password(data.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码错误")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    return {"ok": True}


@router.post("/reset-password")
def reset_password(
    data: ResetPasswordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """全员平权：任何成员可重置其他成员密码（信任模型）"""
    target = db.get(User, data.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    target.password_hash = hash_password(data.new_password)
    db.commit()
    return {"ok": True}


@router.post("/avatar")
async def upload_avatar(
    avatar: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        user.avatar_path = save_avatar(await avatar.read(), user.id)
    except Exception:
        raise HTTPException(status_code=400, detail="头像图片解析失败")
    db.commit()
    return user_json(user)
