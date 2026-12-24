from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.opportunity import JobRead


ApplicationStatus = Literal["Speichern", "Im Rennen", "Zu kontaktieren", "Angebote", "Archiviert"]


class ApplicationCreate(BaseModel):
    job_id: str = Field(min_length=36, max_length=36)
    status: ApplicationStatus = "Speichern"
    notes: str | None = Field(default=None, max_length=12000)
    contact_name: str | None = Field(default=None, max_length=200)
    contact_role: str | None = Field(default=None, max_length=200)
    contact_email: str | None = Field(default=None, max_length=320)
    applied_at: datetime | None = None
    follow_up_at: datetime | None = None


class ApplicationUpdate(BaseModel):
    status: ApplicationStatus | None = None
    @field_validator("status")
    @classmethod
    def status_must_not_be_null(cls, value: ApplicationStatus | None) -> ApplicationStatus:
        if value is None:
            raise ValueError("Der Bewerbungsstatus darf nicht leer sein.")
        return value
    notes: str | None = Field(default=None, max_length=12000)
    contact_name: str | None = Field(default=None, max_length=200)
    contact_role: str | None = Field(default=None, max_length=200)
    contact_email: str | None = Field(default=None, max_length=320)
    applied_at: datetime | None = None
    follow_up_at: datetime | None = None
    event_note: str | None = Field(default=None, max_length=2000)


class FollowUpComplete(BaseModel):
    note: str | None = Field(default=None, max_length=2000)
    next_follow_up_at: datetime | None = None


class ApplicationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    from_status: str | None
    to_status: str
    note: str | None
    created_at: datetime


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    job_id: str
    status: str
    notes: str | None
    contact_name: str | None
    contact_role: str | None
    contact_email: str | None
    applied_at: datetime | None
    follow_up_at: datetime | None
    follow_up_anchor_at: datetime | None
    last_follow_up_at: datetime | None
    created_at: datetime
    updated_at: datetime
    job: JobRead
