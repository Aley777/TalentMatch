from app.services.coach import build_plan
from app.services.extractor import extract_profile
from app.services.matcher import score_job

from .conftest import SAMPLE_CV

P = extract_profile(SAMPLE_CV, today_year=2026)


def test_exact_related_and_missing():
    r = score_job(P, ["React", "Docker", "Kubernetes"], [], 0)
    rows = {x["skill"]: x for x in r["rows"]}
    assert rows["Docker"]["status"] == "match"
    assert rows["React"]["status"] == "related" and rows["React"]["via"] == "Vue"
    assert rows["Kubernetes"]["status"] == "related" and rows["Kubernetes"]["via"] == "Docker"


def test_points_add_up_to_score():
    r = score_job(P, ["React", "Git"], ["Figma"], 2)
    assert abs(r["skill_points"] + r["experience_points"] - r["score"]) <= 1
    assert all(row["points"] <= row["max_points"] for row in r["rows"])


def test_experience_factor():
    low = score_job({"skills": {}, "years": 1}, ["React"], [], 4)
    assert low["experience_points"] == 3.8
    assert score_job({"skills": {}, "years": 9}, ["React"], [], 4)["experience_points"] == 15


def test_plan_ranks_by_gain():
    jobs = [{"id": 1, "title": "A", "required": ["Kubernetes", "Terraform"], "preferred": [], "min_years": 0}]
    plan = build_plan(P, jobs)
    assert plan and plan[0]["total_gain"] >= plan[-1]["total_gain"]
    assert {p["skill"] for p in plan} == {"Kubernetes", "Terraform"}
