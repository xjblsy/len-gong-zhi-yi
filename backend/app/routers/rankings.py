from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import PointsLog, Record, ScoreFix, User
from ..schemas import FixIn
from ..security import get_current_user
from ..serializers import enrich_display, iso_utc, user_brief

router = APIRouter(prefix="", tags=["rankings"])


def _local_now():
    return datetime.now(ZoneInfo(config.LOCAL_TZ))


def period_start_utc(period: str):
    """返回统计窗口起点（无时区 UTC）"""
    if period == "total":
        return None
    now = _local_now()
    if period == "month":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "week":
        start = (now - timedelta(days=now.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
    else:
        raise HTTPException(status_code=400, detail="period 无效")
    return start.astimezone(timezone.utc).replace(tzinfo=None)


def _points_query(db: Session, start_utc=None):
    """有效流水求和：记录流水需排除已删除记录；人工修正（record_id 为 NULL）始终有效"""
    q = (
        db.query(PointsLog.user_id, func.sum(PointsLog.points).label("pts"))
        .outerjoin(Record, Record.id == PointsLog.record_id)
        .filter(or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)))
        .group_by(PointsLog.user_id)
    )
    if start_utc is not None:
        q = q.filter(PointsLog.created_at >= start_utc)
    return q


@router.get("/rankings")
def rankings(
    period: str = "total",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if period not in ("total", "month", "week"):
        raise HTTPException(status_code=400, detail="period 无效")
    start = period_start_utc(period)
    rows = _points_query(db, start).all()
    total_map = dict(_points_query(db).all())
    users = {u.id: u for u in db.query(User).all()}

    data = []
    for uid, pts in rows:
        if uid not in users:
            continue
        data.append(
            {
                "user": user_brief(users[uid]),
                "period_points": int(pts or 0),
                "total_points": int(total_map.get(uid) or 0),
            }
        )
    key = (
        (lambda x: (-x["total_points"], x["user"]["id"]))
        if period == "total"
        else (lambda x: (-x["period_points"], x["user"]["id"]))
    )
    data.sort(key=key)
    for i, d in enumerate(data, 1):
        d["rank"] = i
        d["user"]["display_name"] = d["user"]["nickname"]

    # 补充总榜中无周期分的成员（月榜/周榜只展示有分数的成员，无需补充）
    if period != "total":
        for d in data:
            d["total_points"] = int(total_map.get(d["user"]["id"]) or 0)
    enrich_display(db, [d["user"] for d in data])
    return {"period": period, "items": data}


@router.get("/members/{user_id}/points")
def member_points(
    user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    rows = (
        db.query(PointsLog, Record)
        .outerjoin(Record, Record.id == PointsLog.record_id)
        .filter(
            PointsLog.user_id == user_id,
            or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)),
        )
        .order_by(PointsLog.created_at.desc())
        .limit(300)
        .all()
    )
    items = []
    for pl, rec in rows:
        content = rec.content if rec else None
        if content and len(content) > 60:
            content = content[:60] + "…"
        items.append(
            {
                "id": pl.id,
                "points": pl.points,
                "created_at": iso_utc(pl.created_at),
                "kind": "record" if rec else "fix",
                "record": (
                    {"id": rec.id, "content": content, "tag": rec.tag} if rec else None
                ),
            }
        )
    return {"user": user_brief(target), "items": items}


@router.post("/fixes")
def create_fix(
    data: FixIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """全员平权：人工修正分数（可负），走留痕表 + 一条修正流水"""
    target = db.get(User, data.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")
    if data.points == 0:
        raise HTTPException(status_code=400, detail="修正值不能为 0")
    db.add(
        ScoreFix(
            user_id=data.user_id,
            points=data.points,
            reason=data.reason,
            operator_id=user.id,
        )
    )
    db.add(PointsLog(user_id=data.user_id, record_id=None, points=data.points))
    db.commit()
    return {"ok": True}
