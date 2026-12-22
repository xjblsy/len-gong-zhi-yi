"""内置维护定时任务

Azure Linux App Service 免费层不支持计划 WebJob，因此在应用进程内
用 APScheduler 执行维护逻辑。免费层实例空闲会休眠，凌晨的 cron
基本赶不上，所以做了两层保障：

1. 每天 21:05（Asia/Shanghai）跑一次维护（回收站清理/孤儿照片清理/
   战报生成）—— 晚间是活跃时段，配合 misfire_grace_time 宽限，
   一周内基本都能执行到。
2. 应用每次启动时补生成历史缺失的周战报快照（防休眠错过）。

维护逻辑全部幂等，与服务器上的 host cron（scripts/weekly_maintenance.py）
并存也无害：战报快照已存在则跳过，回收站/孤儿照片清理重复执行安全。
"""
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler

# 让 scripts/weekly_maintenance.py 能被 import（它依赖 app 包）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_scheduler = None


def _run_maintenance():
    try:
        from scripts import weekly_maintenance

        weekly_maintenance.main()
    except Exception:
        logging.exception("内置维护任务执行失败")


def _catch_up_snapshots():
    """启动时补生成历史缺失的周战报（实例休眠可能错过定时任务）"""
    try:
        from app import config
        from app.database import SessionLocal
        from app.models import Record, ReportSnapshot
        from app.routers.reports import compute_weekly

        db = SessionLocal()
        try:
            earliest = db.query(Record).order_by(Record.created_at.asc()).first()
            if earliest is None:
                return
            tz = ZoneInfo(config.LOCAL_TZ)
            first_local = (
                earliest.created_at.replace(tzinfo=timezone.utc)
                .astimezone(tz)
                .date()
            )
            first_monday = first_local - timedelta(days=first_local.weekday())
            today_local = datetime.now(timezone.utc).astimezone(tz).date()
            last_complete_monday = today_local - timedelta(
                days=today_local.weekday() + 7
            )
            existing = {row[0] for row in db.query(ReportSnapshot.week_start).all()}
            week = first_monday
            added = 0
            while week <= last_complete_monday:
                key = week.strftime("%Y-%m-%d")
                if key not in existing:
                    data = compute_weekly(
                        db, datetime.combine(week, datetime.min.time())
                    )
                    db.add(
                        ReportSnapshot(
                            week_start=key,
                            data=json.dumps(data, ensure_ascii=False),
                        )
                    )
                    db.commit()
                    added += 1
                    logging.info("补生成战报快照 %s", key)
                week += timedelta(days=7)
            if added:
                logging.info("战报补生成完成，共 %d 周", added)
        finally:
            db.close()
    except Exception:
        logging.exception("战报补生成失败")


def start_scheduler():
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    _scheduler.add_job(
        _run_maintenance,
        "cron",
        hour=21,
        minute=5,
        id="maintenance",
        misfire_grace_time=21600,
    )
    _scheduler.start()
    logging.info("内置维护定时任务已启动（每天 21:05，幂等）")
    _catch_up_snapshots()
