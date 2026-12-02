from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Job, User
from ..schemas import JobIn
from ..services.jobparser import parse_job_text
from ..services.skills import find_skills

router = APIRouter(prefix="/jobs", tags=["jobs"])


def job_out(j: Job, user_id: int | None = None) -> dict:
    return {"id": j.id, "title": j.title, "company": j.company, "location": j.location,
            "description": j.description, "source_url": j.source_url or "", "required": j.required, "preferred": j.preferred,
            "min_years": j.min_years, "own": j.owner_id is not None and j.owner_id == user_id}


def visible_jobs(db: Session, user: User) -> list[Job]:
    q = select(Job).where(or_(Job.owner_id.is_(None), Job.owner_id == user.id)).order_by(Job.id.desc())
    return list(db.scalars(q))


@router.get("")
def list_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [job_out(j, user.id) for j in visible_jobs(db, user)]


@router.post("", status_code=201)
def create_job(data: JobIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    parsed = parse_job_text(data.description)
    required = find_skills(", ".join(data.required)) if data.required else parsed["required"]
    preferred = find_skills(", ".join(data.preferred)) if data.preferred else parsed["preferred"]
    preferred = [s for s in preferred if s not in required]
    if not required:
        raise HTTPException(422, "İlandan zorunlu yetkinlik çıkarılamadı. Açıklamaya teknolojileri ekleyin.")
    min_years = data.min_years if data.min_years is not None else parsed["min_years"]
    job = Job(owner_id=user.id, title=data.title.strip(), company=data.company.strip(), location=data.location.strip(),
              description=data.description, source_url=data.source_url, required=required, preferred=preferred, min_years=min_years)
    db.add(job)
    db.commit()
    return job_out(job, user.id)


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or job.owner_id != user.id:
        raise HTTPException(404, "İlan bulunamadı.")
    db.delete(job)
    db.commit()
