import re

from pydantic import BaseModel, Field, field_validator

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
STATUSES = ["Başvurulacak", "Başvuruldu", "Mülakat", "Teklif", "Reddedildi"]


class RegisterIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL.match(v):
            raise ValueError("Geçerli bir e-posta girin.")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class ResumeTextIn(BaseModel):
    text: str = Field(min_length=30, max_length=60_000)


class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(default="", max_length=200)
    location: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=20_000)
    min_years: float | None = Field(default=None, ge=0, le=40)
    required: list[str] | None = None
    preferred: list[str] | None = None
    source_url: str = Field(default="", max_length=1000)

    @field_validator("source_url")
    @classmethod
    def valid_url(cls, v: str) -> str:
        v = v.strip()
        if v and not re.match(r"^https?://[^\s]+$", v, re.I):
            raise ValueError("İlan bağlantısı http:// veya https:// ile başlamalı.")
        return v


class ApplicationIn(BaseModel):
    job_id: int


class ApplicationPatch(BaseModel):
    status: str | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("status")
    @classmethod
    def valid_status(cls, v):
        if v is not None and v not in STATUSES:
            raise ValueError("Geçersiz durum.")
        return v
