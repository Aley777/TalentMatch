"""Skill taxonomy and alias matching."""
import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "skills.json"
_WORD = "a-z0-9"
_FOLD = str.maketrans("ğüşıöçĞÜŞİÖÇ", "gusiocgusioc")


def normalize(text: str) -> str:
    """Lowercase and strip Turkish diacritics so PDFs that lost them (Gunumuz, Egitim) still match."""
    return text.translate(_FOLD).lower()


@lru_cache(maxsize=1)
def taxonomy() -> dict[str, dict]:
    return {s["name"]: s for s in json.loads(DATA.read_text(encoding="utf-8"))}


@lru_cache(maxsize=1)
def _patterns() -> dict[str, list[re.Pattern]]:
    return {
        name: [
            # an alias must not sit inside a longer token ("js" inside "node.js"), unless it starts with a dot (".net")
            re.compile(rf"(?<![{_WORD}{'' if a.startswith('.') else '.'}]){re.escape(normalize(a))}(?![{_WORD}+#])")
            for a in s["aliases"]
        ]
        for name, s in taxonomy().items()
    }


def find_skills(text: str) -> list[str]:
    """Return canonical skill names mentioned in text."""
    t = normalize(text)
    return [n for n, pats in _patterns().items() if any(p.search(t) for p in pats)]
