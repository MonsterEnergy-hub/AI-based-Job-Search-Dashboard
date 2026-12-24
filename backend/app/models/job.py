from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_company_title_location", "company_id", "title", "location"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    location: Mapped[str | None] = mapped_column(String(250), nullable=True)
    employment_percent: Mapped[str | None] = mapped_column(String(80), nullable=True)
    work_model: Mapped[str | None] = mapped_column(String(80), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirements: Mapped[list] = mapped_column(JSON, default=list)
    responsibilities: Mapped[list] = mapped_column(JSON, default=list)
    salary_text: Mapped[str | None] = mapped_column(String(250), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    original_url: Mapped[str] = mapped_column(String(1500), unique=True, nullable=False)
    source_name: Mapped[str] = mapped_column(String(200), default="Manueller Import")
    ai_fit_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_fit_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_fit_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ai_fit_provider: Mapped[str | None] = mapped_column(String(30), nullable=True)
    ai_fit_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ai_fit_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="Unverifiziert")
    discovery_status: Mapped[str] = mapped_column(String(40), default="Aktuell")
    source_language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    company: Mapped["Company"] = relationship(back_populates="jobs")
