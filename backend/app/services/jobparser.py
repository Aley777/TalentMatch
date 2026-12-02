"""Turn a free-text job posting into required/preferred skills and minimum experience."""
import re

from .extractor import YEARS
from .skills import find_skills, normalize

PREFERRED = re.compile(r"\btercih|\b(?:arti|avantaj|plus|bonus|preferred|nice to have)\b|olmasi guzel")
REQUIRED = re.compile(r"zorunlu|aranan|gereklilik|nitelik|requirements?|required|\bmust\b|olmazsa olmaz")


def parse_job_text(text: str) -> dict:
    mode = "required"
    required: list[str] = []
    preferred: list[str] = []
    years = 0
    for line in (ln.strip() for ln in text.splitlines() if ln.strip()):
        skills = find_skills(line)
        nline = normalize(line)
        is_header = len(line) < 60 and not skills
        if PREFERRED.search(nline) and (is_header or line.endswith(":")):
            mode = "preferred"
            continue
        if REQUIRED.search(nline) and (is_header or line.endswith(":")):
            mode = "required"
            continue
        line_mode = "preferred" if PREFERRED.search(nline) else mode
        for s in skills:
            target = preferred if line_mode == "preferred" else required
            if s not in required and s not in preferred:
                target.append(s)
        if re.search(r"deneyim|tecrube|experience", nline):
            years = max([years] + [int(m.group(1)) for m in YEARS.finditer(nline)])
    return {"required": required, "preferred": preferred, "min_years": float(years)}
