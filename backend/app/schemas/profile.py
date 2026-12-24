from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CareerProfileInput(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    professional_summary: str | None = Field(default=None, max_length=10000)
    work_history: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    skills: list[dict | str] = Field(default_factory=list)
    languages: list[dict | str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    values: list[str] = Field(default_factory=list)
    preferences: dict = Field(default_factory=dict)
    ikigai: dict = Field(default_factory=dict)
    likert_assessments: list[dict] = Field(default_factory=list)
    change_note: str | None = Field(default=None, max_length=500)


class CareerProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str | None
    professional_summary: str | None
    work_history: list
    education: list
    skills: list
    languages: list
    interests: list
    values: list
    preferences: dict
    ikigai: dict
    likert_assessments: list
    ai_reviewed_for_context: bool
    version: int
    created_at: datetime
    updated_at: datetime
