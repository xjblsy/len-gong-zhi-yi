FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
# 国内部署使用清华 PyPI 镜像，加速依赖下载
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY app ./app
COPY scripts ./scripts

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
