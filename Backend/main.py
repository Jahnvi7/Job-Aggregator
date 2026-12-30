from typing import Annotated
from fastapi import FastAPI, HTTPException, Query
from queries import get_company, get_job, list_companies, search_jobs
from schemas import CompanyResponse, JobDetail, JobPage
from datetime import date
import os
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Job Aggregator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
    allow_methods=["GET"],
)

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/jobs", response_model=JobPage)
def list_jobs(
    keyword: str | None = None,
    location: str | None = None,
    remote: bool | None = None,
    posted_after: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    total, rows = search_jobs(
        keyword, location, remote, posted_after,
        limit=page_size, offset=(page - 1) * page_size,
    )
    return {"total": total, "page": page, "page_size": page_size, "results": rows}

@app.get("/jobs/{job_id}", response_model=JobDetail)
def job_detail(job_id: int):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.get("/companies", response_model=list[CompanyResponse])
def companies():
    return list_companies()

@app.get("/companies/{company_id}", response_model=CompanyResponse)
def company_detail(company_id: int):
    company = get_company(company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return company