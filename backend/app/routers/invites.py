import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import InviteCode, User
from ..schemas import InviteIn
from ..security import get_current_user

router = APIRouter(prefix="/invites", tags=["invites"])


@router.post("")
def create_invites(
    data: InviteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    expires = (
        datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=data.expires_days)
        if data.expires_days
        else None
    )
    codes = []
    for _ in range(data.count):
        code = "JYS-" + secrets.token_hex(4).upper()
        db.add(InviteCode(code=code, created_by=user.id, expires_at=expires))
        codes.append(code)
    db.commit()
    return {"codes": codes}
