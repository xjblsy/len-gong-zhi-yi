from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import SiteSetting, User
from ..schemas import SettingIn
from ..security import get_current_user

router = APIRouter(prefix="/settings", tags=["settings"])

REG_KEY = "registration_enabled"


def registration_disabled(db: Session) -> bool:
    row = db.get(SiteSetting, REG_KEY)
    return bool(row and row.value == "0")


@router.get("/registration")
def get_registration(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "enabled": not registration_disabled(db),
        "key_configured": bool(config.REGISTER_KEY),
    }


@router.put("/registration")
def set_registration(
    data: SettingIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """全员平权：任意成员可切换注册开关（仅社团内部可见）"""
    if data.value not in ("0", "1"):
        raise HTTPException(status_code=400, detail="value 只能是 '0' 或 '1'")
    row = db.get(SiteSetting, REG_KEY)
    if row:
        row.value = data.value
    else:
        db.add(SiteSetting(key=REG_KEY, value=data.value))
    db.commit()
    return {"enabled": data.value == "1", "key_configured": bool(config.REGISTER_KEY)}
