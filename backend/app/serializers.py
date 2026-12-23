from collections import Counter

from sqlalchemy.orm import Session

from .models import Comment, Photo, Reaction, Record, RecordMember, RecordScore, User


def iso_utc(dt_value):
    """无时区 UTC 时间转字符串，补 Z 后缀方便前端按 UTC 解析"""
    return dt_value.isoformat() + "Z" if dt_value else None


def user_brief(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "nickname": u.nickname,
        "avatar_url": f"/api/members/{u.id}/avatar" if u.avatar_path else None,
    }


def enrich_display(db: Session, briefs: list) -> list:
    """重名昵称自动附加 @账号 后缀（只在存在重名时）"""
    nicknames = [b["nickname"] for b in briefs]
    dup = {n for n in nicknames if nicknames.count(n) > 1}
    for b in briefs:
        b["display_name"] = f'{b["nickname"]}@{b["username"]}' if b["nickname"] in dup else b["nickname"]
    return briefs


def record_json(db: Session, r: Record, me_id: int, with_comments: bool = False) -> dict:
    author = db.get(User, r.author_id)
    members = (
        db.query(User)
        .join(RecordMember, RecordMember.user_id == User.id)
        .filter(RecordMember.record_id == r.id)
        .all()
    )
    photos = db.query(Photo).filter(Photo.record_id == r.id).all()
    reactions = db.query(Reaction).filter(Reaction.record_id == r.id).all()
    comments = (
        db.query(Comment).filter(Comment.record_id == r.id).order_by(Comment.created_at.asc()).all()
        if with_comments
        else []
    )
    scores = (
        db.query(RecordScore).filter(RecordScore.record_id == r.id).order_by(RecordScore.created_at.asc()).all()
    )
    avg_points = round(sum(s.points for s in scores) / len(scores)) if scores else 0

    counter = Counter(x.emoji for x in reactions)
    mine = {x.emoji for x in reactions if x.user_id == me_id}
    reaction_summary = [
        {"emoji": e, "count": c, "mine": e in mine} for e, c in counter.most_common()
    ]

    def comment_json(c):
        cu = db.get(User, c.user_id)
        return {
            "id": c.id,
            "content": c.content,
            "created_at": iso_utc(c.created_at),
            "user": user_brief(cu) if cu else None,
        }

    def score_json(s):
        su = db.get(User, s.user_id)
        return {
            "user": user_brief(su) if su else None,
            "points": s.points,
            "mine": s.user_id == me_id,
        }

    member_briefs = enrich_display(db, [user_brief(u) for u in members])

    return {
        "id": r.id,
        "content": r.content,
        "points": avg_points,  # 最终糖度：所有打分的均值（四舍五入）
        "score_count": len(scores),
        "scores": [score_json(s) for s in scores],
        "happened_at": r.happened_at.isoformat() if r.happened_at else None,
        "created_at": iso_utc(r.created_at),
        "deleted_at": iso_utc(r.deleted_at),
        "location_name": r.location_name,
        "tag": r.tag,
        "author": user_brief(author) if author else None,
        "mine": r.author_id == me_id,
        "members": member_briefs,
        "photos": [
            {
                "id": p.id,
                "file_url": f"/api/photos/{p.id}/file?v=2",
                "thumb_url": f"/api/photos/{p.id}/thumb?v=2",
            }
            for p in photos
        ],
        "reactions": reaction_summary,
        "comments_count": len(comments) if with_comments else db.query(Comment).filter(Comment.record_id == r.id).count(),
        "comments": [comment_json(c) for c in comments] if with_comments else [],
    }
