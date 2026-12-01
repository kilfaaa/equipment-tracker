import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.schema import CreateSchema, DropSchema


@pytest.fixture
def postgres_schema_url() -> Iterator[URL]:
    dsn = os.getenv("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Для интеграционных тестов задай TEST_DATABASE_URL")

    base_url = make_url(dsn)
    schema_name = f"test_{uuid4().hex}"
    engine = create_engine(base_url)

    try:
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema_name))

        try:
            yield base_url.update_query_dict(
                {"options": f"-csearch_path={schema_name}"}
            )
        finally:
            with engine.begin() as connection:
                connection.execute(DropSchema(schema_name, cascade=True))
    finally:
        engine.dispose()