from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Anniversary, User
from ..schemas import AnniversaryIn
from ..security import get_current_user

router = APIRouter(prefix="/anniversaries", tags=["anniversaries"])


def _local_today() -> datetime:
    return datetime.now(ZoneInfo(config.LOCAL_TZ)).date()


def _next_occurrence(today, month: int, day: int):
    """下一次到来的日期（含今天）；闰日 2-29 在平年按 2-28 展示"""
    import calendar

    year = today.year
    for offset in (0, 1):
        y = year + offset
        d = day
        if month == 2 and day == 29 and not calendar.isleap(y):
            d = 28
        try:
            occ = datetime(y, month, d).date()
        except ValueError:
            continue
        if occ >= today:
            return occ
    return None


def anniversary_json(a: Anniversary, today) -> dict:
    occ = _next_occurrence(today, a.month, a.day)
    days_until = (occ - today).days if occ else None
    return {
        "id": a.id,
        "title": a.title,
        "month": a.month,
        "day": a.day,
        "year": a.year,
        "next_date": occ.isoformat() if occ else None,
        "days_until": days_until,
        "is_today": days_until == 0,
        # 有起始年份时展示「第 N 年」：今年已过则按来年计
        "years_label": (
            f"第 {occ.year - a.year} 年" if a.year and occ and occ.year >= a.year else None
        ),
    }


@router.get("")
def list_anniversaries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = _local_today()
    rows = db.query(Anniversary).all()
    items = [anniversary_json(a, today) for a in rows]
    items.sort(key=lambda x: (x["days_until"] is None, x["days_until"]))
    return {"items": items}


@router.post("")
def create_anniversary(
    data: AnniversaryIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    ann = Anniversary(
        title=data.title.strip(),
        month=data.month,
        day=data.day,
        year=data.year,
        created_by=user.id,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return anniversary_json(ann, _local_today())


@router.put("/{anniversary_id}")
def update_anniversary(
    anniversary_id: int,
    data: AnniversaryIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ann = db.get(Anniversary, anniversary_id)
    if not ann:
        raise HTTPException(status_code=404, detail="纪念日不存在")
    ann.title = data.title.strip()
    ann.month = data.month
    ann.day = data.day
    ann.year = data.year
    db.commit()
    return anniversary_json(ann, _local_today())


@router.delete("/{anniversary_id}")
def delete_anniversary(
    anniversary_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    ann = db.get(Anniversary, anniversary_id)
    if not ann:
        raise HTTPException(status_code=404, detail="纪念日不存在")
    db.delete(ann)
    db.commit()
    return {"ok": True}
