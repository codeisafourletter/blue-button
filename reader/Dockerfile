FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m reader
COPY bridge.py cloud.py ./
USER reader
ENV VA_ENV=sandbox
CMD ["sh","-c","exec uvicorn cloud:app --host 0.0.0.0 --port ${PORT:-10000} --no-access-log"]
