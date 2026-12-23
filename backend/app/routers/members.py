import os
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import PointsLog, Record, User
from ..schemas import BirthdayIn
from ..security import get_current_user
from ..serializers import enrich_display, user_brief
from .anniversaries import _local_today, _next_occurrence

router = APIRouter(prefix="/members", tags=["members"])


def birthday_json(u: User, today: date):
    """成员生日信息：下一次到来日期、倒计时天数（无生日返回 None）"""
    if not u.birthday_month or not u.birthday_day:
        return None
    occ = _next_occurrence(today, u.birthday_month, u.birthday_day)
    days_until = (occ - today).days if occ else None
    return {
        "month": u.birthday_month,
        "day": u.birthday_day,
        "next_date": occ.isoformat() if occ else None,
        "days_until": days_until,
        "is_today": days_until == 0,
    }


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


@router.get("/birthdays/upcoming")
def upcoming_birthdays(
    days: int = Query(default=7, ge=1, le=60),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """未来 N 天内过生日的成员（含今天），按临近程度排序，供时间线提醒横幅使用"""
    today = _local_today()
    users = (
        db.query(User)
        .filter(User.birthday_month.isnot(None), User.birthday_day.isnot(None))
        .all()
    )
    items = []
    for u in users:
        bj = birthday_json(u, today)
        if bj["days_until"] is None or bj["days_until"] > days:
            continue
        items.append({**user_brief(u), "birthday": bj})
    enrich_display(db, items)
    items.sort(key=lambda x: x["birthday"]["days_until"])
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
    profile["birthday"] = birthday_json(target, _local_today())
    return {"user": profile}


@router.put("/{user_id}/birthday")
def set_birthday(
    user_id: int,
    data: BirthdayIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """设置/清空成员生日（平权：任何成员可代填），清空时 month/day 同时为空"""
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    if (data.month is None) != (data.day is None):
        raise HTTPException(status_code=400, detail="月份和日期必须同时填写或同时留空")
    if data.month is not None:
        try:
            datetime(2000, data.month, data.day)
        except ValueError:
            raise HTTPException(status_code=400, detail="日期不合法")
    target.birthday_month = data.month
    target.birthday_day = data.day
    db.commit()
    profile = user_brief(target)
    profile["display_name"] = target.nickname
    enrich_display(db, [profile])
    profile["birthday"] = birthday_json(target, _local_today())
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
