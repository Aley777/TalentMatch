"""CV analysis: sections, date ranges, skill evidence and proficiency level."""
import re
from datetime import date

from .skills import find_skills, normalize, taxonomy

SECTIONS = [
    ("exp", re.compile(r"deneyim|tecrube|experience|is gecmisi|calisma gecmisi|employment")),
    ("edu", re.compile(r"egitim|education|universite")),
    ("skills", re.compile(r"yetenek|beceri|skills|teknoloji|yetkinlik|araclar")),
    ("proj", re.compile(r"proje|project")),
]
DATE_RANGE = re.compile(
    r"(?:(?:0?[1-9]|1[0-2])[/.])?((?:19|20)\d\d)\s*[-–—]+\s*(?:(?:0?[1-9]|1[0-2])[/.])?"
    r"((?:19|20)\d\d|gunumuz|halen|devam|present|now|current)",
)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:yil|sene|years?|yrs?)")
LEARNING = re.compile(r"ogren|ilgileniyorum|temel bilgi|baslangic|basic knowledge|learning|beginner")


def _level(e: dict) -> tuple[str, float]:
    if e["learning"] and not e["in_experience"]:
        return "Başlangıç", 0.5
    if e["years"] >= 3 or (e["in_experience"] and e["mentions"] >= 3):
        return "İleri", 1.0
    if e["years"] >= 1 or e["in_experience"]:
        return "Orta", 0.85
    return "Temel", 0.65


def _union_length(intervals: list[tuple[float, float]]) -> float:
    total, cur = 0.0, None
    for a, b in sorted(intervals):
        if cur is None:
            cur = [a, b]
        elif a <= cur[1]:
            cur[1] = max(cur[1], b)
        else:
            total += cur[1] - cur[0]
            cur = [a, b]
    return total + (cur[1] - cur[0] if cur else 0.0)


def extract_profile(text: str, today_year: int | None = None) -> dict:
    now_year = today_year or date.today().year
    tax = taxonomy()
    section, block, block_years = "other", 0, 0.0
    intervals: list[tuple[float, float]] = []
    skills: dict[str, dict] = {}
    explicit = max((int(m.group(1)) for m in YEARS.finditer(normalize(text))), default=0)

    for line in (ln.strip() for ln in text.splitlines()):
        if not line:
            continue
        nline = normalize(line)
        if len(line) < 42 and len(line.split()) <= 3 and not DATE_RANGE.search(nline):
            hit = next((k for k, rx in SECTIONS if rx.search(nline)), None)
            if hit:
                section = hit
                continue
        m = DATE_RANGE.search(nline)
        if m and section != "edu":
            a = int(m.group(1))
            b = int(m.group(2)) if m.group(2)[0].isdigit() else now_year
            if a <= b < a + 45:
                block += 1
                block_years = max(b - a, 0.5)
                intervals.append((a, max(b, a + 0.5)))
        elif m:
            block_years = 0.0
        in_exp = section in ("exp", "proj")
        for sentence in re.split(r"(?<=[.!?;])\s+", line):
            ym = YEARS.search(normalize(sentence))
            # "learning" markers only apply to skills in the same clause ("Python, TypeScript öğreniyorum")
            learning_skills = {
                n for clause in re.split(r"[,;]| ve | and ", sentence) if LEARNING.search(normalize(clause))
                for n in find_skills(clause)
            }
            for name in find_skills(sentence):
                e = skills.setdefault(
                    name,
                    {"mentions": 0, "in_experience": False, "learning": False, "blocks": {},
                     "explicit_years": 0, "evidence": "", "_ev_exp": False},
                )
                e["mentions"] += 1
                e["learning"] |= name in learning_skills
                if in_exp:
                    e["in_experience"] = True
                    if block_years and section == "exp":
                        e["blocks"][block] = block_years
                if ym:
                    e["explicit_years"] = max(e["explicit_years"], int(ym.group(1)))
                if not e["evidence"] or (in_exp and not e["_ev_exp"]):
                    e["evidence"], e["_ev_exp"] = line[:160], in_exp

    out = {}
    for name, e in skills.items():
        e["years"] = round(max(e["explicit_years"], sum(e["blocks"].values())), 1)
        level, credit = _level(e)
        out[name] = {
            "level": level, "credit": credit, "years": e["years"], "mentions": e["mentions"],
            "in_experience": e["in_experience"], "evidence": e["evidence"],
            "category": tax[name]["category"],
        }
    return {
        "skills": out,
        "years": round(max(_union_length(intervals), explicit), 1),
        "word_count": len(text.split()),
    }
