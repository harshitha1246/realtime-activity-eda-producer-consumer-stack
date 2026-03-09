import time
from typing import Callable, TypeVar

T = TypeVar("T")


def retry(operation: Callable[[], T], retries: int = 20, delay_seconds: float = 2.0) -> T:
    last_error: Exception | None = None
    for _ in range(retries):
        try:
            return operation()
        except Exception as exc:  # pragma: no cover - depends on infra readiness
            last_error = exc
            time.sleep(delay_seconds)
    raise RuntimeError(f"Operation failed after retries: {last_error}")
