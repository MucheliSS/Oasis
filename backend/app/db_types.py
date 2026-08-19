"""Database types shared by PostgreSQL, Azure SQL, and SQLite tests.

PostgreSQL remains the default Pechu AI database. Azure SQL uses native
``uniqueidentifier``, JSON-compatible ``nvarchar(max)``, and ``VECTOR``
columns without leaking dialect-specific types through the ORM models.
"""

from __future__ import annotations

import json
from typing import Any

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector as PgVector
from sqlalchemy.dialects.mssql import NVARCHAR
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import TypeDecorator, UserDefinedType


def uuid_type() -> sa.Uuid:
    """Return a UUID type that maps to UUID or UNIQUEIDENTIFIER by dialect."""

    return sa.Uuid(as_uuid=True)


def json_type() -> sa.TypeEngine[Any]:
    """Prefer JSONB on PostgreSQL and portable JSON elsewhere."""

    return sa.JSON().with_variant(JSONB(), "postgresql")


def string_type(length: int) -> sa.TypeEngine[str]:
    """Use Unicode-capable strings on Azure SQL."""

    return sa.String(length).with_variant(NVARCHAR(length), "mssql")


def text_type() -> sa.TypeEngine[str]:
    """Use NVARCHAR(MAX) on Azure SQL while retaining TEXT on PostgreSQL."""

    return sa.Text().with_variant(NVARCHAR(None), "mssql")


class AzureSqlVector(UserDefinedType):
    """Azure SQL's native VECTOR type with JSON-compatible parameter binding."""

    cache_ok = True

    def __init__(self, dimensions: int) -> None:
        self.dimensions = dimensions

    def get_col_spec(self, **_: Any) -> str:
        return f"VECTOR({self.dimensions})"

    def bind_processor(self, _dialect):
        def process(value):
            if value is None or isinstance(value, str):
                return value
            return json.dumps(value, separators=(",", ":"))

        return process

    def result_processor(self, _dialect, _coltype):
        def process(value):
            if value is None or isinstance(value, (list, tuple)):
                return value
            if isinstance(value, (bytes, bytearray)):
                value = value.decode("utf-8")
            return json.loads(value)

        return process


class PortableVector(TypeDecorator):
    """Select pgvector, Azure SQL VECTOR, or JSON by database dialect."""

    impl = sa.JSON
    cache_ok = True

    def __init__(self, dimensions: int) -> None:
        super().__init__()
        self.dimensions = dimensions

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PgVector(self.dimensions))
        if dialect.name == "mssql":
            return dialect.type_descriptor(AzureSqlVector(self.dimensions))
        return dialect.type_descriptor(sa.JSON())

    def copy(self, **_: Any):
        return PortableVector(self.dimensions)
