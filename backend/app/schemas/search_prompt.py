from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class PromptGenerateInput(BaseModel):
    platforms: list[str] = Field(default_factory=lambda: ["general", "linkedin", "jobs_ch", "jobscout24", "company_sites"])
    additional_instructions: str | None = Field(default=None, max_length=3000)


class PromptSaveInput(BaseModel):
    platform: str = Field(default="general", pattern="^(general|linkedin|indeed|jobs_ch|jobscout24|company_sites|search|cv)$")
    prompt_text: str = Field(min_length=20, max_length=120_000)


class SearchPromptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    profile_id: str
    profile_version: int
    platform: str
    version: int
    prompt_text: str
    created_at: datetime
