from datetime import datetime, timezone
from pydantic import BaseModel, Field, HttpUrl, field_validator

class Job(BaseModel):
    external_id: str
    title: str
    company: str
    location: str | None = None
    remote: bool | None = None
    posted_date: datetime | None = None
    apply_url: HttpUrl
    source: str
    department: str | None = None
    employment_type: str | None = None
    description: str | None = None
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    @field_validator("posted_date")
    @classmethod
    def make_utc(cls, value):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value