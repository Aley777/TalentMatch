from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import current_user
from ..models import Resume, User
from ..schemas import ResumeTextIn
from ..services.extractor import extract_profile
from ..services.parser import ParseError, extract_text

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _out(r: Resume) -> dict:
    return {"id": r.id, "filename": r.filename, "created_at": r.created_at, "profile": r.profile}


def _save(db: Session, user: User, text: str, filename: str) -> Resume:
    resume = Resume(user_id=user.id, filename=filename, text=text, profile=extract_profile(text))
    db.add(resume)
    db.commit()
    return resume


@router.post("/upload", status_code=201)
async def upload(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Dosya en fazla {settings.max_upload_mb} MB olabilir.")
    try:
        text = extract_text(file.filename or "", data)
    except ParseError as exc:
        raise HTTPException(422, str(exc))
    return _out(_save(db, user, text, file.filename or ""))


@router.post("/text", status_code=201)
def from_text(data: ResumeTextIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _out(_save(db, user, data.text, "yapıştırılan-metin"))


@router.get("/latest")
def latest(user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.scalar(select(Resume).where(Resume.user_id == user.id).order_by(Resume.id.desc()).limit(1))
    return _out(r) if r else None


@router.delete("/latest", status_code=204)
def delete_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    for r in db.scalars(select(Resume).where(Resume.user_id == user.id)):
        db.delete(r)
    db.commit()
