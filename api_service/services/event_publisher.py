import json
import os
import time

import pika


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


class EventPublisher:
    def __init__(self) -> None:
        self.host = _required_env("RABBITMQ_HOST")
        self.port = int(_required_env("RABBITMQ_PORT"))
        self.user = _required_env("RABBITMQ_USER")
        self.password = _required_env("RABBITMQ_PASSWORD")
        self.queue_name = _required_env("RABBITMQ_QUEUE")

    def _connect(self, retries: int = 10, delay_seconds: float = 2.0):
        credentials = pika.PlainCredentials(self.user, self.password)
        parameters = pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            credentials=credentials,
            heartbeat=600,
            blocked_connection_timeout=300,
        )

        last_error: Exception | None = None
        for _ in range(retries):
            try:
                connection = pika.BlockingConnection(parameters)
                channel = connection.channel()
                channel.queue_declare(queue=self.queue_name, durable=True)
                return connection, channel
            except Exception as exc:  # pragma: no cover - network behavior
                last_error = exc
                time.sleep(delay_seconds)

        raise RuntimeError(f"Failed to connect to RabbitMQ: {last_error}")

    def publish_event(self, event: dict) -> None:
        connection, channel = self._connect()
        try:
            channel.basic_publish(
                exchange="",
                routing_key=self.queue_name,
                body=json.dumps(event),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                ),
            )
        finally:
            connection.close()
