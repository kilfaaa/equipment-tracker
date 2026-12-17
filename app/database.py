from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

import os

import psycopg
from psycopg import Connection
from psycopg.rows import DictRow, dict_row

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def get_connection() -> Connection[DictRow]:
    database_url = os.getenv("DATABASE_URL")
    if database_url is None:
        raise RuntimeError("Переменная окружения DATABASE_URL не задана")
    return psycopg.connect(database_url, row_factory=dict_row)


@lru_cache
def get_engine() -> Engine:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Переменная окружения DATABASE_URL не задана")
    return create_engine(database_url)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(get_engine())


@lru_cache
def get_async_engine() -> AsyncEngine:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Переменная окружения DATABASE_URL не задана")

    url = make_url(database_url).set(drivername="postgresql+asyncpg")
    options = url.query.get("options")
    if isinstance(options, str) and options.startswith("-csearch_path="):
        schema = options.removeprefix("-csearch_path=")
        return create_async_engine(
            url.difference_update_query(["options"]),
            connect_args={"server_settings": {"search_path": schema}},
        )
    return create_async_engine(url)


@lru_cache
def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_async_engine())
