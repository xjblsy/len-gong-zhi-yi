"""每周维护脚本：由 cron 在每周一 0:05 执行

1. 回收站清理：软删除超过 RECYCLE_DAYS 天的记录彻底清除（含照片文件与流水）
2. 孤儿照片清理：上传后 1 天内未挂到记录上的照片删除
3. 生成上周糖度战报快照（若不存在）

用法：
    python scripts/weekly_maintenance.py
crontab 示例（服务器上）：
    5 0 * * 1 cd /opt/jiyingshe/backend && /usr/local/bin/python scripts/weekly_maintenance.py >> /var/log/jys_maintenance.log 2>&1
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    Comment,
    Photo,
    PointsLog,
    Reaction,
    Record,
    RecordMember,
    ReportSnapshot,
)
from app.routers.reports import compute_weekly  # noqa: E402


def remove_file(path):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


def main():
    db = SessionLocal()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # 1. 回收站清理
    cutoff = now - timedelta(days=config.RECYCLE_DAYS)
    expired = (
        db.query(Record)
        .filter(Record.deleted_at.isnot(None), Record.deleted_at < cutoff)
        .all()
    )
    for rec in expired:
        for ph in db.query(Photo).filter(Photo.record_id == rec.id).all():
            remove_file(ph.file_path)
            remove_file(ph.thumb_path)
            db.delete(ph)
        db.query(PointsLog).filter(PointsLog.record_id == rec.id).delete()
        db.query(RecordMember).filter(RecordMember.record_id == rec.id).delete()
        db.query(Comment).filter(Comment.record_id == rec.id).delete()
        db.query(Reaction).filter(Reaction.record_id == rec.id).delete()
        db.delete(rec)
    print(f"[1] 回收站清理: {len(expired)} 条记录")

    # 2. 孤儿照片清理（上传后 1 天内未挂载的发布流弃稿；kept=True 的相册直传照片豁免）
    orphans = (
        db.query(Photo)
        .filter(
            Photo.record_id.is_(None),
            Photo.kept.is_(False),
            Photo.created_at < now - timedelta(days=1),
        )
        .all()
    )
    for ph in orphans:
        remove_file(ph.file_path)
        remove_file(ph.thumb_path)
        db.delete(ph)
    print(f"[2] 孤儿照片清理: {len(orphans)} 张")

    # 3. 生成上周战报快照
    tz = ZoneInfo(config.LOCAL_TZ)
    today_local = now.replace(tzinfo=timezone.utc).astimezone(tz).date()
    this_monday = today_local - timedelta(days=today_local.weekday())
    last_monday = this_monday - timedelta(days=7)
    week_key = last_monday.strftime("%Y-%m-%d")
    if db.query(ReportSnapshot).filter(ReportSnapshot.week_start == week_key).first():
        print(f"[3] 战报 {week_key} 已存在，跳过")
    else:
        data = compute_weekly(db, datetime.combine(last_monday, datetime.min.time()))
        db.add(
            ReportSnapshot(week_start=week_key, data=json.dumps(data, ensure_ascii=False))
        )
        print(f"[3] 已生成战报 {week_key}")
    db.commit()
    db.close()
    print("每周维护完成")


if __name__ == "__main__":
    main()
