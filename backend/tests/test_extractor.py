from app.services.extractor import extract_profile
from app.services.jobparser import parse_job_text
from app.services.skills import find_skills

from .conftest import SAMPLE_CV


def test_alias_boundaries():
    assert "JavaScript" in find_skills("Java ve JavaScript")
    assert "Java" not in find_skills("sadece javascript biliyorum")
    assert "C#" in find_skills("C# ve .NET")
    assert "Go" not in find_skills("go to market")
    assert find_skills("Node.js ve Vue.js") == ["Vue", "Node.js"] or set(find_skills("Node.js ve Vue.js")) == {"Vue", "Node.js"}


def test_experience_from_date_ranges_ignores_education():
    p = extract_profile(SAMPLE_CV, today_year=2026)
    assert p["years"] == 7.0  # 2019-2026 union, education excluded


def test_levels_and_years():
    s = extract_profile(SAMPLE_CV, today_year=2026)["skills"]
    assert s["JavaScript"]["level"] == "İleri" and s["JavaScript"]["years"] == 5.0
    assert s["Vue"]["years"] == 5.0
    assert s["Node.js"]["years"] == 2.0
    assert s["TypeScript"]["level"] == "Başlangıç"
    assert s["Python"]["level"] == "Temel"  # listed only, no experience context


def test_job_text_parsing():
    j = parse_job_text("Zorunlu:\n- React ve Node.js\n- En az 3 yıl deneyim\nTercih edilen:\n- Docker\n- AWS")
    assert j["required"] == ["React", "Node.js"]
    assert set(j["preferred"]) == {"Docker", "AWS"}
    assert j["min_years"] == 3.0


def test_diacritics_lost_in_pdf_still_parse():
    ascii_cv = (SAMPLE_CV.replace("ü", "u").replace("ı", "i").replace("ö", "o").replace("ğ", "g")
                .replace("ş", "s").replace("İ", "I").replace("Ü", "U"))
    a = extract_profile(ascii_cv, today_year=2026)
    b = extract_profile(SAMPLE_CV, today_year=2026)
    assert a["years"] == b["years"] == 7.0
    assert a["skills"]["TypeScript"]["level"] == "Başlangıç"
