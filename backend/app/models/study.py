"""
Pechu AI — Study model.

A Study represents a research project. Each study contains one or more Agents
that conduct the conversational interviews.
"""

import enum

from sqlalchemy import Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db_types import string_type, text_type
from app.models.base import Base


class StudyStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class Study(Base):
    __tablename__ = "studies"

    title: Mapped[str] = mapped_column(string_type(255), nullable=False)
    description: Mapped[str | None] = mapped_column(text_type(), nullable=True)
    status: Mapped[StudyStatus] = mapped_column(
        Enum(
            StudyStatus,
            name="study_status",
            values_callable=lambda e: [member.value for member in e],
        ),
        default=StudyStatus.DRAFT,
        server_default=StudyStatus.DRAFT.value,
    )

    # Relationships
    agents = relationship(
        "Agent",
        back_populates="study",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
