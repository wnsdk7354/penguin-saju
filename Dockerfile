FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 DB_PATH=/data/penguin.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server ./server
COPY web ./web
# 호스팅이 /data 에 붙이는 영구 디스크는 root 소유로 붙는 경우가 많아, 컨테이너는 기본 사용자로 실행한다.
RUN mkdir -p /data
EXPOSE 8000
# AI 풀이는 1~2분 동안 글을 흘려 보내므로 timeout 을 넉넉히 둔다.
CMD ["sh", "-c", "gunicorn --chdir server -k gthread -w 2 --threads 16 --timeout 300 -b 0.0.0.0:${PORT} app:app"]
