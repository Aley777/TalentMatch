"""Personalised development plan, ranked by simulated score gain."""
import json

import httpx

from ..config import settings
from .matcher import score_job
from .skills import taxonomy

RESOURCES = {
    "Frontend": ("MDN Web Docs", "https://developer.mozilla.org"),
    "Backend": ("Backend Roadmap", "https://roadmap.sh/backend"),
    "Veri": ("Kaggle Learn", "https://www.kaggle.com/learn"),
    "DevOps": ("DevOps Roadmap", "https://roadmap.sh/devops"),
    "Bulut": ("AWS Training", "https://aws.amazon.com/training/"),
    "Yapay Zeka": ("Kaggle Learn", "https://www.kaggle.com/learn"),
    "Tasarım": ("Figma Help", "https://help.figma.com"),
    "Araçlar": ("Git Docs", "https://git-scm.com/doc"),
    "Süreç": ("Scrum Guide", "https://scrumguides.org"),
    "Dil": ("BBC Learning English", "https://www.bbc.co.uk/learningenglish"),
}
TIPS = {
    "Frontend": "Küçük bir arayüz projesi yapıp GitHub'da yayınlayın.",
    "Backend": "Testli ve dokümante edilmiş küçük bir API yazın.",
    "Veri": "Açık bir veri seti üzerinde sorgu ve analiz çalışması yapın.",
    "DevOps": "Mevcut bir projenizi konteynerleştirip otomatik dağıtım kurun.",
    "Bulut": "Ücretsiz katmanda bir uygulama yayınlayın, temel sertifikayı hedefleyin.",
    "Yapay Zeka": "Uçtan uca bir model projesi çıkarıp sonuçlarını raporlayın.",
    "Tasarım": "Var olan bir uygulamanın ekranlarını yeniden tasarlayın.",
    "Araçlar": "Bir ekip projesinde dal ve pull request akışını uygulayın.",
    "Süreç": "Kendi projenizde sprint döngüsünü uygulayın.",
    "Dil": "Teknik dokümantasyon okuyup yazma pratiği yapın.",
}
SYNTHETIC = {"level": "Orta", "credit": 0.85, "years": 0, "evidence": "", "mentions": 1, "in_experience": True}


def build_plan(profile: dict, jobs: list[dict]) -> list[dict]:
    """jobs: dicts with id, title, required, preferred, min_years."""
    tax = taxonomy()
    skills = profile.get("skills", {})
    base = {j["id"]: score_job(profile, j["required"], j["preferred"], j["min_years"]) for j in jobs}
    candidates: dict[str, str] = {}
    for j in jobs:
        for r in base[j["id"]]["rows"]:
            if r["status"] != "match":
                candidates[r["skill"]] = "new"
            elif r["importance"] == "required" and r["credit"] < 1:
                candidates.setdefault(r["skill"], "level_up")
    plan = []
    for skill, kind in candidates.items():
        sim = {**profile, "skills": {**skills, skill: {**SYNTHETIC, "credit": 1.0 if kind == "level_up" else 0.85}}}
        gains, affected = [], []
        for j in jobs:
            if skill not in j["required"] and skill not in j["preferred"]:
                continue
            g = score_job(sim, j["required"], j["preferred"], j["min_years"])["score"] - base[j["id"]]["score"]
            if g > 0:
                gains.append(g)
                affected.append(j["title"])
        if not gains:
            continue
        cat = tax[skill]["category"]
        res = RESOURCES.get(cat)
        related = [k for k in tax[skill]["related"] if k in skills]
        plan.append({
            "skill": skill, "kind": kind, "category": cat,
            "avg_gain": round(sum(gains) / len(gains), 1), "total_gain": sum(gains),
            "jobs": affected, "tip": TIPS.get(cat, "Küçük bir proje ile pratik yapın."),
            "leverage": related, "resource": {"name": res[0], "url": res[1]} if res else None,
        })
    return sorted(plan, key=lambda p: -p["total_gain"])[:8]


def ai_commentary(profile: dict, plan: list[dict]) -> str | None:
    """Optional narrative from Claude. Returns None when unavailable; the plan itself never depends on it."""
    if not settings.anthropic_api_key or not plan:
        return None
    facts = {
        "yil_deneyim": profile.get("years"),
        "yetkinlikler": {k: v["level"] for k, v in profile.get("skills", {}).items()},
        "oneriler": [{"yetkinlik": p["skill"], "tur": p["kind"], "ortalama_puan_artisi": p["avg_gain"]} for p in plan],
    }
    prompt = (
        "Aşağıdaki JSON bir iş arayanın CV analizi ve hesaplanmış gelişim önerileridir. "
        "Sadece bu verilere dayanarak, Türkçe, 30-60-90 günlük kısa ve uygulanabilir bir plan yaz. "
        "Veride olmayan bilgi uydurma, en fazla 180 kelime.\n\n" + json.dumps(facts, ensure_ascii=False)
    )
    try:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": settings.anthropic_api_key, "anthropic-version": "2023-06-01"},
            json={"model": settings.anthropic_model, "max_tokens": 600, "messages": [{"role": "user", "content": prompt}]},
            timeout=30,
        )
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json().get("content", [])).strip() or None
    except Exception:
        return None
