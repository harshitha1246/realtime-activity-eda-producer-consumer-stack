import os
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _db_settings() -> dict[str, object]:
    return {
        "host": _required_env("MYSQL_HOST"),
        "port": int(_required_env("MYSQL_PORT")),
        "user": _required_env("MYSQL_USER"),
        "password": _required_env("MYSQL_PASSWORD"),
        "database": _required_env("MYSQL_DATABASE"),
        "cursorclass": DictCursor,
        "autocommit": True,
    }


@contextmanager
def get_db_connection():
    connection = pymysql.connect(**_db_settings())
    try:
        yield connection
    finally:
        connection.close()
