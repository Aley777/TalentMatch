from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Resume, User
from ..services.coach import ai_commentary, build_plan
from ..services.matcher import score_job
from .jobs import job_out, visible_jobs

router = APIRouter(tags=["matching"])


def _latest_profile(db: Session, user: User) -> dict | None:
    r = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.id.desc()).limit(1))
    return r.profile if r else None


@router.get("/matches")
def matches(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = _latest_profile(db, user)
    if not profile:
        return {"has_resume": False, "matches": []}
    out = [{"job": job_out(j, user.id), "result": score_job(profile, j.required, j.preferred, j.min_years)}
           for j in visible_jobs(db, user)]
    out.sort(key=lambda m: -m["result"]["score"])
    return {"has_resume": True, "matches": out}


@router.get("/matches/{job_id}")
def match_one(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile = _latest_profile(db, user)
    if not profile:
        raise HTTPException(400, "Önce CV yükleyin.")
    job = next((j for j in visible_jobs(db, user) if j.id == job_id), None)
    if not job:
        raise HTTPException(404, "İlan bulunamadı.")
    return {"job": job_out(job, user.id), "result": score_job(profile, job.required, job.preferred, job.min_years)}


@router.get("/coach/plan")
def plan(ai: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    from ..config import settings

    profile = _latest_profile(db, user)
    if not profile:
        return {"has_resume": False, "items": [], "ai_available": bool(settings.anthropic_api_key), "ai_summary": None}
    jobs = [{"id": j.id, "title": j.title, "required": j.required, "preferred": j.preferred, "min_years": j.min_years}
            for j in visible_jobs(db, user)]
    items = build_plan(profile, jobs)
    return {"has_resume": True, "items": items, "ai_available": bool(settings.anthropic_api_key),
            "ai_summary": ai_commentary(profile, items) if ai else None}
