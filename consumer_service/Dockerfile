FROM python:3.11-slim AS builder
WORKDIR /app
COPY consumer_service/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY consumer_service /app/consumer_service
CMD ["python", "-m", "consumer_service.app"]
