from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Application, Resume, User
from ..schemas import STATUSES, ApplicationIn, ApplicationPatch
from ..services.matcher import score_job
from .jobs import job_out, visible_jobs

router = APIRouter(prefix="/applications", tags=["applications"])


def app_out(a: Application, user_id: int) -> dict:
    return {"id": a.id, "status": a.status, "notes": a.notes, "match_score": a.match_score,
            "created_at": a.created_at, "updated_at": a.updated_at, "job": job_out(a.job, user_id)}


def _get(db: Session, user: User, app_id: int) -> Application:
    a = db.get(Application, app_id)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Başvuru bulunamadı.")
    return a


@router.get("")
def list_apps(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Application).where(Application.user_id == user.id).order_by(Application.updated_at.desc()))
    return {"statuses": STATUSES, "items": [app_out(a, user.id) for a in rows.unique()]}


@router.post("", status_code=201)
def create_app(data: ApplicationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(Application).where(Application.user_id == user.id, Application.job_id == data.job_id))
    if existing:
        return app_out(existing, user.id)
    job = next((j for j in visible_jobs(db, user) if j.id == data.job_id), None)
    if not job:
        raise HTTPException(404, "İlan bulunamadı.")
    resume = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.id.desc()).limit(1))
    score = score_job(resume.profile, job.required, job.preferred, job.min_years)["score"] if resume else 0
    a = Application(user_id=user.id, job_id=job.id, match_score=score)
    db.add(a)
    db.commit()
    return app_out(a, user.id)


@router.patch("/{app_id}")
def patch_app(app_id: int, data: ApplicationPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = _get(db, user, app_id)
    if data.status is not None:
        a.status = data.status
    if data.notes is not None:
        a.notes = data.notes
    db.commit()
    return app_out(a, user.id)


@router.delete("/{app_id}", status_code=204)
def delete_app(app_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_get(db, user, app_id))
    db.commit()
