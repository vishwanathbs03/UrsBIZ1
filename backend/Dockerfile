FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt constraints-linux-py312.txt ./
RUN pip install --no-cache-dir -c constraints-linux-py312.txt -r requirements.txt && pip check

COPY . .

EXPOSE 8001

CMD ["sh", "./entrypoint.sh"]
