import logging
import os
import time

import pika

from consumer_service.services.event_processor import EventProcessor
from consumer_service.services.retry import retry

logging.basicConfig(
    level=logging.INFO,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","service":"consumer_service","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("consumer_service.app")


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

RABBITMQ_HOST = _required_env("RABBITMQ_HOST")
RABBITMQ_PORT = int(_required_env("RABBITMQ_PORT"))
RABBITMQ_USER = _required_env("RABBITMQ_USER")
RABBITMQ_PASSWORD = _required_env("RABBITMQ_PASSWORD")
RABBITMQ_QUEUE = _required_env("RABBITMQ_QUEUE")

processor = EventProcessor()


def _connect_rabbitmq():
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASSWORD)
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        heartbeat=600,
        blocked_connection_timeout=300,
    )
    connection = pika.BlockingConnection(parameters)
    channel = connection.channel()
    channel.queue_declare(queue=RABBITMQ_QUEUE, durable=True)
    channel.basic_qos(prefetch_count=50)
    return connection, channel


def _on_message(channel, method, properties, body):
    try:
        inserted = processor.process_event(body)
        logger.info("message_processed inserted=%s", inserted)
        channel.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as exc:
        logger.exception("message_processing_failed")
        # Requeue for transient failures.
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


def run_consumer() -> None:
    while True:
        try:
            connection, channel = retry(_connect_rabbitmq, retries=20, delay_seconds=2)
            channel.basic_consume(queue=RABBITMQ_QUEUE, on_message_callback=_on_message)
            logger.info("consumer_started waiting_for_messages=true")
            channel.start_consuming()
        except Exception as exc:
            logger.exception("consumer_loop_crashed_retrying")
            time.sleep(2)


if __name__ == "__main__":
    run_consumer()
