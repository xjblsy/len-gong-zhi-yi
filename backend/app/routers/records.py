from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import (
    Comment,
    Photo,
    PointsLog,
    Reaction,
    Record,
    RecordMember,
    RecordScore,
    User,
)
from ..schemas import CommentIn, ReactionIn, RecordIn, ScoreIn
from ..security import get_current_user
from ..serializers import record_json

router = APIRouter(prefix="/records", tags=["records"])


def _load_record(db: Session, record_id: int) -> Record:
    rec = db.get(Record, record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    return rec


def _check_members(db: Session, member_ids: list) -> None:
    ids = list(dict.fromkeys(member_ids))
    if not ids:
        raise HTTPException(status_code=400, detail="至少勾选一位关联成员")
    users = db.query(User).filter(User.id.in_(ids)).all()
    if len(users) != len(ids):
        raise HTTPException(status_code=404, detail="存在无效成员")


def _avg_points(db: Session, record_id: int) -> int:
    """记录最终糖度：所有打分的均值（四舍五入）"""
    db.flush()  # session autoflush=False，先把待写的打分落库再查询
    rows = db.query(RecordScore.points).filter(RecordScore.record_id == record_id).all()
    pts = [r[0] for r in rows]
    return round(sum(pts) / len(pts)) if pts else 0


def _sync_member_points(db: Session, rec: Record):
    """按最新打分均值重写该记录的成员加分流水（榜单/战报/趋势据此计算）"""
    avg = _avg_points(db, rec.id)
    db.query(PointsLog).filter(PointsLog.record_id == rec.id).delete()
    for uid, in db.query(RecordMember.user_id).filter(RecordMember.record_id == rec.id).all():
        db.add(PointsLog(user_id=uid, record_id=rec.id, points=avg))


def _rewrite_points(db: Session, rec: Record, member_ids: list):
    """创建/编辑记录时重设关联成员，并按当前打分均值写入加分流水"""
    db.query(RecordMember).filter(RecordMember.record_id == rec.id).delete()
    db.query(PointsLog).filter(PointsLog.record_id == rec.id).delete()
    avg = _avg_points(db, rec.id)
    for uid in dict.fromkeys(member_ids):
        db.add(RecordMember(record_id=rec.id, user_id=uid))
        db.add(PointsLog(user_id=uid, record_id=rec.id, points=avg))


def _attach_photos(db: Session, rec: Record, photo_ids: list):
    """把本次提交的照片挂到记录上，未被提交的旧照片解除关联"""
    new_ids = list(dict.fromkeys(photo_ids))
    db.query(Photo).filter(Photo.record_id == rec.id, ~Photo.id.in_(new_ids or [0])).update(
        {Photo.record_id: None}, synchronize_session=False
    )
    for pid in new_ids:
        ph = db.get(Photo, pid)
        if ph:
            ph.record_id = rec.id


@router.get("")
def list_records(
    page: int = 1,
    page_size: int = 20,
    member_id: int | None = None,
    author_id: int | None = None,
    tag: str | None = None,
    q: str | None = None,
    location: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    common_with: int | None = None,
    include_deleted: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Record)
    if include_deleted:
        query = query.filter(Record.deleted_at.isnot(None))
    else:
        query = query.filter(Record.deleted_at.is_(None))
    if member_id:
        query = query.join(RecordMember, RecordMember.record_id == Record.id).filter(
            RecordMember.user_id == member_id
        )
    if author_id:
        query = query.filter(Record.author_id == author_id)
    if tag:
        query = query.filter(Record.tag == tag)
    if q:
        query = query.filter(Record.content.like(f"%{q}%"))
    if location:
        query = query.filter(Record.location_name.like(f"%{location}%"))
    for param, op in ((start_date, ">="), (end_date, "<")):
        if param:
            try:
                dt_val = datetime.strptime(param, "%Y-%m-%d")
            except ValueError:
                raise HTTPException(status_code=400, detail="日期格式应为 YYYY-MM-DD")
            if op == ">=":
                query = query.filter(Record.happened_at >= dt_val)
            else:
                # end_date 含当天，故以次日零点为开区间上界
                query = query.filter(Record.happened_at < dt_val.replace(hour=23, minute=59, second=59))
    if common_with:
        # 我和某人的共同记录：双方都出现在 record_members 中
        from sqlalchemy.orm import aliased

        rm1 = aliased(RecordMember)
        rm2 = aliased(RecordMember)
        query = (
            query.join(rm1, rm1.record_id == Record.id)
            .join(rm2, rm2.record_id == Record.id)
            .filter(rm1.user_id == user.id, rm2.user_id == common_with)
            .distinct()
        )
    total = query.count()
    records = (
        query.order_by(Record.happened_at.desc().nullslast(), Record.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [record_json(db, r, user.id) for r in records],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/on-this-day")
def on_this_day(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """那年今日：往年（不含今年）同月同日发生的事件，按年份从远到近"""
    now_local = datetime.now(ZoneInfo(config.LOCAL_TZ))
    rows = (
        db.query(Record)
        .filter(Record.deleted_at.is_(None), Record.happened_at.isnot(None))
        .all()
    )
    matched = []
    for r in rows:
        h = r.happened_at
        years_ago = now_local.year - h.year
        if years_ago <= 0:
            continue
        if (h.month, h.day) != (now_local.month, now_local.day):
            continue
        matched.append((years_ago, r))
    matched.sort(key=lambda x: x[0])  # 越久远越靠前
    return {"items": [record_json(db, r, user.id) for years_ago, r in matched]}


@router.get("/recycled")
def list_recycled(
    page: int = 1,
    page_size: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Record).filter(Record.deleted_at.isnot(None))
    total = query.count()
    records = (
        query.order_by(Record.deleted_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [record_json(db, r, user.id) for r in records],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{record_id}")
def get_record(
    record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return record_json(db, _load_record(db, record_id), user.id, with_comments=True)


@router.post("")
def create_record(
    data: RecordIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    _check_members(db, data.member_ids)
    rec = Record(
        author_id=user.id,
        content=data.content,
        points=data.points,  # 发布者自己的打分（即其初始分值）
        happened_at=data.happened_at or datetime.now(),
        location_name=data.location_name,
        tag=data.tag or None,
    )
    db.add(rec)
    db.flush()
    db.add(RecordScore(record_id=rec.id, user_id=user.id, points=data.points))
    _rewrite_points(db, rec, data.member_ids)
    _attach_photos(db, rec, data.photo_ids)
    db.commit()
    db.refresh(rec)
    return record_json(db, rec, user.id, with_comments=True)


@router.put("/{record_id}")
def update_record(
    record_id: int,
    data: RecordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _load_record(db, record_id)
    if rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录在回收站中，请先恢复再编辑")
    _check_members(db, data.member_ids)
    rec.content = data.content
    rec.points = data.points
    rec.happened_at = data.happened_at or rec.happened_at
    rec.location_name = data.location_name
    rec.tag = data.tag or None
    # 编辑者修改分值 = 修改自己的打分（发布者编辑即改自己的初始打分）
    my_score = (
        db.query(RecordScore)
        .filter(RecordScore.record_id == rec.id, RecordScore.user_id == user.id)
        .first()
    )
    if my_score:
        my_score.points = data.points
    else:
        db.add(RecordScore(record_id=rec.id, user_id=user.id, points=data.points))
    _rewrite_points(db, rec, data.member_ids)
    _attach_photos(db, rec, data.photo_ids)
    db.commit()
    db.refresh(rec)
    return record_json(db, rec, user.id, with_comments=True)


@router.post("/{record_id}/scores")
def score_record(
    record_id: int,
    data: ScoreIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """给记录打糖度分：每人一条（重复打分即修改自己的分），最终糖度取所有打分均值"""
    rec = _load_record(db, record_id)
    if rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录在回收站中")
    existing = (
        db.query(RecordScore)
        .filter(RecordScore.record_id == rec.id, RecordScore.user_id == user.id)
        .first()
    )
    if existing:
        existing.points = data.points
    else:
        db.add(RecordScore(record_id=rec.id, user_id=user.id, points=data.points))
    _sync_member_points(db, rec)
    db.commit()
    return record_json(db, rec, user.id)


@router.delete("/{record_id}")
def delete_record(
    record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """软删除：进入回收站，7 天后由维护脚本彻底清除；期间可恢复"""
    rec = _load_record(db, record_id)
    if rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录已在回收站中")
    rec.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return {"ok": True}


@router.post("/{record_id}/restore")
def restore_record(
    record_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    rec = _load_record(db, record_id)
    if not rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录不在回收站中")
    rec.deleted_at = None
    db.commit()
    return {"ok": True}


@router.post("/{record_id}/comments")
def add_comment(
    record_id: int,
    data: CommentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _load_record(db, record_id)
    if rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录在回收站中")
    comment = Comment(record_id=rec.id, user_id=user.id, content=data.content)
    db.add(comment)
    db.commit()
    return record_json(db, rec, user.id, with_comments=True)


@router.delete("/{record_id}/comments/{comment_id}")
def delete_comment(
    record_id: int,
    comment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """全员平权：任何成员可删除评论（与删除记录同信任模型）"""
    rec = _load_record(db, record_id)
    comment = db.get(Comment, comment_id)
    if not comment or comment.record_id != rec.id:
        raise HTTPException(status_code=404, detail="评论不存在")
    db.delete(comment)
    db.commit()
    return {"ok": True}


@router.post("/{record_id}/reactions")
def toggle_reaction(
    record_id: int,
    data: ReactionIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = _load_record(db, record_id)
    if rec.deleted_at:
        raise HTTPException(status_code=400, detail="记录在回收站中")
    existing = (
        db.query(Reaction)
        .filter(Reaction.record_id == rec.id, Reaction.user_id == user.id, Reaction.emoji == data.emoji)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"added": False}
    db.add(Reaction(record_id=rec.id, user_id=user.id, emoji=data.emoji))
    db.commit()
    return {"added": True}
