from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl


class ATSImportInput(BaseModel):
    company_name: str = Field(min_length=1, max_length=250)
    career_url: HttpUrl


class ATSImportResult(BaseModel):
    source_type: str
    status: str
    jobs_found: int
    jobs_imported: int
    jobs_skipped: int
    message: str
    log_id: str


class AccessLogRead(BaseModel):
    id: str
    source_type: str
    requested_url: str
    status: str
    http_status: int | None
    jobs_found: int
    jobs_imported: int
    message: str | None
    created_at: datetime
