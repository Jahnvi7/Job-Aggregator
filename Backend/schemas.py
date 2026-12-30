from datetime import datetime
from pydantic import BaseModel

class CompanyResponse(BaseModel):
    id: int
    name: str
    source: str

class JobSummary(BaseModel):
    id: int
    title: str
    company: str
    source: str
    location: str | None
    remote: bool | None
    posted_date: datetime | None
    apply_url: str
    department: str | None
    employment_type: str | None

class JobDetail(JobSummary):
    description: str | None

class JobPage(BaseModel):
    total: int
    page: int
    page_size: int
    results: list[JobSummary]