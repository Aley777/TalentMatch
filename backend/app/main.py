import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, select, text

from .config import settings
from .database import Base, SessionLocal, engine
from .models import Job
from .routers import applications, auth, jobs, matches, resumes
from .services.jobparser import parse_job_text

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
SEED = Path(__file__).resolve().parent / "data" / "seed_jobs.json"


def ensure_columns() -> None:
    """Tiny forward-only migration for databases created before source_url existed."""
    if "source_url" not in {c["name"] for c in inspect(engine).get_columns("jobs")}:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE jobs ADD COLUMN source_url VARCHAR(1000) DEFAULT ''"))


def seed_demo_jobs() -> None:
    with SessionLocal() as db:
        if db.scalar(select(Job.id).where(Job.owner_id.is_(None)).limit(1)):
            return
        for item in json.loads(SEED.read_text(encoding="utf-8")):
            parsed = parse_job_text(item["description"])
            db.add(Job(owner_id=None, title=item["title"], company=item["company"], location=item["location"],
                       description=item["description"], required=parsed["required"],
                       preferred=parsed["preferred"], min_years=parsed["min_years"]))
        db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    ensure_columns()
    if settings.seed_demo_jobs:
        seed_demo_jobs()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"],
                   allow_credentials=origins != ["*"])

for r in (auth, resumes, jobs, matches, applications):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok", "version": app.version}


if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
