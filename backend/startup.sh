#!/bin/sh
# 九一集英社站自愈式启动脚本：首次启动在持久盘 /home 自建虚拟环境装依赖，
# 之后冷启动直接复用（.ready 标记防半装）。SCM_DO_BUILD_DURING_DEPLOYMENT=0
# 时 Oryx 不装依赖，此脚本补上；/home 为跨实例持久存储。
set -e
cd /home/site/wwwroot

if [ ! -f /home/venv/.ready ]; then
    echo "[startup] creating venv and installing requirements (first boot)"
    rm -rf /home/venv
    python -m venv /home/venv
    /home/venv/bin/pip install --no-cache-dir --disable-pip-version-check -q -r requirements.txt
    touch /home/venv/.ready
    echo "[startup] dependencies installed"
fi

exec /home/venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir /home/site/wwwroot
