"""
Pechu AI — SQLAlchemy declarative base.

All models inherit from this Base. It provides:
- A default `id` primary key (UUID).
- `created_at` / `updated_at` timestamps.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.db_types import uuid_type


class Base(DeclarativeBase):
    """Shared base class for all ORM models."""

    id: Mapped[uuid.UUID] = mapped_column(
        uuid_type(),
        primary_key=True,
        default=uuid.uuid4,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
