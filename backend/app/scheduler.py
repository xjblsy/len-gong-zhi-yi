"""内置每周维护定时任务

Azure Linux App Service 免费层不支持计划 WebJob，因此在应用进程内
用 APScheduler 每周一 03:30（Asia/Shanghai）执行维护逻辑。

与服务器上的 host cron（scripts/weekly_maintenance.py）并存时结果幂等：
- 战报快照已存在则跳过
- 回收站/孤儿照片清理重复执行无害
"""
import logging
import sys
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler

# 让 scripts/weekly_maintenance.py 能被 import（它依赖 app 包）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_scheduler = None


def _run_maintenance():
    try:
        from scripts import weekly_maintenance

        weekly_maintenance.main()
    except Exception:
        logging.exception("内置每周维护任务执行失败")


def start_scheduler():
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    _scheduler.add_job(
        _run_maintenance,
        "cron",
        day_of_week="mon",
        hour=3,
        minute=30,
        id="weekly_maintenance",
        misfire_grace_time=3600,
    )
    _scheduler.start()
    logging.info("内置每周维护定时任务已启动（每周一 03:30）")
