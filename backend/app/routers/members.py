import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import PointsLog, Record, User
from ..security import get_current_user
from ..serializers import enrich_display, user_brief

router = APIRouter(prefix="/members", tags=["members"])


def _totals(db: Session) -> dict:
    rows = (
        db.query(PointsLog.user_id, func.sum(PointsLog.points))
        .outerjoin(Record, Record.id == PointsLog.record_id)
        .filter(or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)))
        .group_by(PointsLog.user_id)
        .all()
    )
    return {uid: int(pts or 0) for uid, pts in rows}


@router.get("")
def list_members(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.joined_at.asc()).all()
    totals = _totals(db)
    items = [{**user_brief(u), "total_points": totals.get(u.id, 0)} for u in users]
    enrich_display(db, items)
    items.sort(key=lambda x: -x["total_points"])
    return {"items": items}


@router.get("/{user_id}")
def member_detail(
    user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    totals = _totals(db)
    profile = user_brief(target)
    profile["display_name"] = target.nickname
    enrich_display(db, [profile])
    profile["joined_at"] = (
        target.joined_at.isoformat() + "Z" if target.joined_at else None
    )
    profile["total_points"] = totals.get(target.id, 0)
    return {"user": profile}


@router.get("/{user_id}/trend")
def member_trend(
    user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """最近 12 个自然月（Asia/Shanghai）的糖度趋势，供成员主页曲线图使用"""
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    rows = (
        db.query(PointsLog)
        .outerjoin(Record, Record.id == PointsLog.record_id)
        .filter(
            PointsLog.user_id == user_id,
            or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)),
        )
        .all()
    )
    tz = ZoneInfo(config.LOCAL_TZ)
    buckets = {}
    for pl in rows:
        local = pl.created_at.replace(tzinfo=timezone.utc).astimezone(tz)
        key = f"{local.year}-{local.month:02d}"
        buckets[key] = buckets.get(key, 0) + pl.points

    now = datetime.now(tz)
    items = []
    for i in range(11, -1, -1):
        y, m = now.year, now.month - i
        while m <= 0:
            y -= 1
            m += 12
        key = f"{y}-{m:02d}"
        items.append({"month": key, "points": buckets.get(key, 0)})
    return {"user": user_brief(target), "items": items}


@router.get("/{user_id}/avatar")
def get_avatar(
    user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    target = db.get(User, user_id)
    if not target or not target.avatar_path or not os.path.exists(target.avatar_path):
        raise HTTPException(status_code=404, detail="无头像")
    return FileResponse(target.avatar_path)
