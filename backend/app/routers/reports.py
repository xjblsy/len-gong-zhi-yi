import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Comment, Photo, PointsLog, Reaction, Record, ReportSnapshot, User
from ..security import get_current_user
from ..serializers import enrich_display, user_brief

router = APIRouter(prefix="/reports", tags=["reports"])


def _local_monday() -> datetime:
    now = datetime.now(ZoneInfo(config.LOCAL_TZ))
    monday = (now - timedelta(days=now.weekday())).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return monday


def compute_weekly(db: Session, week_start_local: datetime) -> dict:
    """汇总 [week_start_local, week_start_local+7天) 的战报数据"""
    tz = ZoneInfo(config.LOCAL_TZ)
    start_utc = week_start_local.replace(tzinfo=tz).astimezone(timezone.utc).replace(tzinfo=None)
    end_utc = start_utc + timedelta(days=7)
    prev_start_utc = start_utc - timedelta(days=7)

    def week_points(s, e):
        rows = (
            db.query(PointsLog.user_id, func.sum(PointsLog.points))
            .outerjoin(Record, Record.id == PointsLog.record_id)
            .filter(
                PointsLog.created_at >= s,
                PointsLog.created_at < e,
                or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)),
            )
            .group_by(PointsLog.user_id)
            .all()
        )
        return {uid: int(pts or 0) for uid, pts in rows}

    this_week = week_points(start_utc, end_utc)
    last_week = week_points(prev_start_utc, start_utc)
    users = {u.id: u for u in db.query(User).all()}

    top3 = sorted(
        ((uid, pts) for uid, pts in this_week.items() if uid in users),
        key=lambda x: -x[1],
    )[:3]

    gains = {
        uid: this_week.get(uid, 0) - last_week.get(uid, 0)
        for uid in set(this_week) | set(last_week)
        if uid in users
    }
    gain_star = max(gains.items(), key=lambda x: x[1]) if gains else None

    # 最热记录：本周内发布且互动（评论+表情）最多
    week_records = (
        db.query(Record)
        .filter(Record.created_at >= start_utc, Record.created_at < end_utc)
        .all()
    )
    hottest = None
    for rec in week_records:
        interactions = (
            db.query(Comment).filter(Comment.record_id == rec.id).count()
            + db.query(Reaction).filter(Reaction.record_id == rec.id).count()
        )
        if hottest is None or interactions > hottest[1]:
            hottest = (rec, interactions)

    records_in_week = len(week_records)
    quotes_count = sum(1 for r in week_records if r.tag == "语录")
    photos_count = (
        db.query(Photo)
        .join(Record, Record.id == Photo.record_id)
        .filter(Photo.created_at >= start_utc, Photo.created_at < end_utc)
        .count()
    )
    total_points = sum(this_week.values())

    def brief(uid, pts):
        return {"user": user_brief(users[uid]), "points": pts}

    hottest_json = None
    if hottest:
        rec, n = hottest
        author = users.get(rec.author_id)
        content = rec.content if len(rec.content) <= 60 else rec.content[:60] + "…"
        hottest_json = {
            "record_id": rec.id,
            "content": content,
            "author": user_brief(author) if author else None,
            "interactions": n,
        }

    return {
        "week_start": week_start_local.strftime("%Y-%m-%d"),
        "week_end": (week_start_local + timedelta(days=6)).strftime("%Y-%m-%d"),
        "top3": [brief(uid, pts) for uid, pts in top3],
        "gain_star": brief(gain_star[0], gain_star[1]) if gain_star else None,
        "hottest": hottest_json,
        "stats": {
            "records": records_in_week,
            "quotes": quotes_count,
            "photos": photos_count,
            "total_points": total_points,
        },
    }


@router.get("/history")
def report_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    snaps = (
        db.query(ReportSnapshot)
        .order_by(ReportSnapshot.week_start.desc())
        .limit(52)
        .all()
    )
    return {
        "items": [
            {
                "week_start": s.week_start,
                "created_at": s.created_at.isoformat() + "Z" if s.created_at else None,
            }
            for s in snaps
        ]
    }


@router.get("/years")
def report_years(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """年度战报可选年份：最早记录年份到今年"""
    first = db.query(Record).order_by(Record.created_at.asc()).first()
    last = db.query(Record).order_by(Record.created_at.desc()).first()
    cur = datetime.now(ZoneInfo(config.LOCAL_TZ)).year
    lo = first.created_at.year if first else cur
    hi = max(last.created_at.year if last else cur, cur)
    return {"years": list(range(lo, hi + 1))}


@router.get("/yearly/{year}")
def yearly_report(
    year: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """年度战报：按记录发布时间（created_at）统计每月糖度/记录/照片 + 年度个人榜"""
    tz = ZoneInfo(config.LOCAL_TZ)

    def month_utc_range(y: int, m: int):
        start_local = datetime(y, m, 1, tzinfo=tz)
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        end_local = datetime(ny, nm, 1, tzinfo=tz)
        return (
            start_local.astimezone(timezone.utc).replace(tzinfo=None),
            end_local.astimezone(timezone.utc).replace(tzinfo=None),
        )

    months = []
    for m in range(1, 13):
        s, e = month_utc_range(year, m)
        pts = (
            db.query(func.sum(PointsLog.points))
            .outerjoin(Record, Record.id == PointsLog.record_id)
            .filter(
                PointsLog.created_at >= s,
                PointsLog.created_at < e,
                or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)),
            )
            .scalar()
        )
        recs = (
            db.query(Record)
            .filter(Record.created_at >= s, Record.created_at < e, Record.deleted_at.is_(None))
            .count()
        )
        phs = db.query(Photo).filter(Photo.created_at >= s, Photo.created_at < e).count()
        months.append(
            {"month": f"{year}-{m:02d}", "points": int(pts or 0), "records": recs, "photos": phs}
        )

    s0, e0 = month_utc_range(year, 1)[0], month_utc_range(year, 12)[1]
    rows = (
        db.query(PointsLog.user_id, func.sum(PointsLog.points))
        .outerjoin(Record, Record.id == PointsLog.record_id)
        .filter(
            PointsLog.created_at >= s0,
            PointsLog.created_at < e0,
            or_(PointsLog.record_id.is_(None), Record.deleted_at.is_(None)),
        )
        .group_by(PointsLog.user_id)
        .all()
    )
    users = {u.id: u for u in db.query(User).all()}
    top = [
        {"user": user_brief(users[uid]), "points": int(pts or 0)}
        for uid, pts in rows
        if uid in users
    ]
    top.sort(key=lambda x: (-x["points"], x["user"]["id"]))
    for i, d in enumerate(top, 1):
        d["rank"] = i
        d["user"]["display_name"] = d["user"]["nickname"]
    enrich_display(db, [d["user"] for d in top])

    stats = {
        "points": sum(m["points"] for m in months),
        "records": sum(m["records"] for m in months),
        "photos": sum(m["photos"] for m in months),
    }
    return {"year": year, "months": months, "top": top, "stats": stats}


@router.get("")
def latest_report(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    snap = db.query(ReportSnapshot).order_by(ReportSnapshot.week_start.desc()).first()
    if snap:
        return {"week_start": snap.week_start, "data": json.loads(snap.data), "snapshot": True}
    # 无快照时实时计算本周战报
    monday = _local_monday()
    return {
        "week_start": monday.strftime("%Y-%m-%d"),
        "data": compute_weekly(db, monday),
        "snapshot": False,
    }


@router.get("/{week_start}")
def get_report(
    week_start: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    try:
        wsd = datetime.strptime(week_start, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="week_start 格式应为 YYYY-MM-DD")
    snap = db.query(ReportSnapshot).filter(ReportSnapshot.week_start == week_start).first()
    if snap:
        return {"week_start": snap.week_start, "data": json.loads(snap.data), "snapshot": True}
    # 允许查看当前周或过去周的实时计算
    if wsd > _local_monday().date():
        raise HTTPException(status_code=404, detail="该周战报尚未生成")
    data = compute_weekly(db, datetime.combine(wsd, datetime.min.time()))
    return {"week_start": week_start, "data": data, "snapshot": False}
