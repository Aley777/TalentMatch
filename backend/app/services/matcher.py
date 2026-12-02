"""Explainable CV-to-job scoring.

score = 85 * (weighted skill coverage) + 15 * min(candidate_years / min_years, 1)

* required skills weigh 3, preferred skills weigh 1
* an exact skill earns its proficiency credit (Başlangıç .5, Temel .65, Orta .85, İleri 1.0)
* a missing skill can earn partial credit from a related skill (e.g. Vue -> React),
  multiplied by the related skill's own credit
Every point is attributed to a skill so the result can be explained row by row.
"""
from .skills import taxonomy

SKILL_SHARE = 85
EXP_SHARE = 15
WEIGHTS = {"required": 3, "preferred": 1}


def _verdict(score: int) -> str:
    if score >= 75:
        return "Güçlü eşleşme"
    if score >= 55:
        return "İyi eşleşme"
    if score >= 35:
        return "Kısmi eşleşme"
    return "Düşük eşleşme"


def score_job(profile: dict, required: list[str], preferred: list[str], min_years: float = 0) -> dict:
    tax = taxonomy()
    skills = profile.get("skills", {})
    items = [(s, "required") for s in required] + [(s, "preferred") for s in preferred if s not in required]
    total_w = sum(WEIGHTS[i] for _, i in items) or 1
    rows, covered, req_met = [], 0.0, 0
    for name, importance in items:
        w = WEIGHTS[importance]
        row = {"skill": name, "importance": importance, "status": "missing", "credit": 0.0,
               "level": None, "via": None, "evidence": "", "category": tax[name]["category"]}
        if name in skills:
            s = skills[name]
            row.update(status="match", credit=s["credit"], level=s["level"], evidence=s["evidence"])
            yrs = f", {s['years']:g} yıl" if s["years"] else ""
            row["explanation"] = f"CV'de {name} bulundu ({s['level']} seviye{yrs})."
        else:
            best, via = 0.0, None
            for other, coef in tax[name]["related"].items():
                if other in skills and coef * skills[other]["credit"] > best:
                    best, via = coef * skills[other]["credit"], other
            if via:
                row.update(status="related", credit=round(best, 2), level=skills[via]["level"],
                           via=via, evidence=skills[via]["evidence"])
                row["explanation"] = f"{via} deneyimi {name} için %{round(best * 100)} geçerli sayıldı."
            else:
                row["explanation"] = "CV'de bu yetkinliğe dair kanıt bulunamadı."
        covered += w * row["credit"]
        if importance == "required" and row["credit"] >= 0.5:
            req_met += 1
        row["points"] = round(w * row["credit"] / total_w * SKILL_SHARE, 1)
        row["max_points"] = round(w / total_w * SKILL_SHARE, 1)
        rows.append(row)
    years = float(profile.get("years", 0))
    exp_ratio = min(years / min_years, 1.0) if min_years else 1.0
    total = round(covered / total_w * SKILL_SHARE + exp_ratio * EXP_SHARE)
    return {
        "score": total, "verdict": _verdict(total), "rows": rows,
        "skill_points": round(sum(r["points"] for r in rows), 1),
        "experience_points": round(exp_ratio * EXP_SHARE, 1),
        "years": years, "min_years": min_years,
        "required_met": req_met, "required_total": len(required),
    }
