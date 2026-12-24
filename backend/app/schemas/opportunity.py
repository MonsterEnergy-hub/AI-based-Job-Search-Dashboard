from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=250)
    website_url: HttpUrl | None = None
    career_url: HttpUrl | None = None
    industry: str | None = Field(default=None, max_length=200)
    locations: list[str] = Field(default_factory=list)
    description: str | None = None
    source_urls: list[HttpUrl] = Field(default_factory=list)


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    website_url: str | None
    career_url: str | None
    industry: str | None
    locations: list
    description: str | None
    discovery_type: str
    source_urls: list
    created_at: datetime


class JobCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=250)
    title: str = Field(min_length=1, max_length=300)
    original_url: HttpUrl
    location: str | None = Field(default=None, max_length=250)
    employment_percent: str | None = Field(default=None, max_length=80)
    work_model: str | None = Field(default=None, max_length=80)
    description: str | None = None
    requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    salary_text: str | None = Field(default=None, max_length=250)
    source_name: str = Field(default="Manueller Import", max_length=200)
    verification_status: str = Field(default="Unverifiziert", max_length=40)
    source_language: str | None = Field(default=None, max_length=10)


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_id: str
    title: str
    location: str | None
    employment_percent: str | None
    work_model: str | None
    description: str | None
    requirements: list
    responsibilities: list
    salary_text: str | None
    original_url: str
    source_name: str
    verification_status: str
    ai_fit_score: int | None
    ai_fit_rationale: str | None
    ai_fit_details: dict | None
    ai_fit_provider: str | None
    ai_fit_model: str | None
    ai_fit_evaluated_at: datetime | None
    user_rating: int | None
    ranking_score: float | None = None
    rank: int | None = None
    discovery_status: str
    source_language: str | None
    discovered_at: datetime
    company: CompanyRead
