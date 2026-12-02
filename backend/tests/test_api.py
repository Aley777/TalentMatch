import io

from docx import Document

from .conftest import SAMPLE_CV


def auth(client, email="a@example.com"):
    r = client.post("/api/auth/register", json={"email": email, "password": "supersecret", "name": "Ayşe"})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_health_and_auth_rules(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/matches").status_code == 401
    h = auth(client)
    assert client.get("/api/auth/me", headers=h).json()["email"] == "a@example.com"
    assert client.post("/api/auth/register", json={"email": "a@example.com", "password": "supersecret"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/auth/register", json={"email": "bad", "password": "supersecret"}).status_code == 422


def test_full_flow(client):
    h = auth(client, "flow@example.com")
    assert client.get("/api/matches", headers=h).json()["has_resume"] is False

    r = client.post("/api/resumes/text", headers=h, json={"text": SAMPLE_CV})
    assert r.status_code == 201 and "Vue" in r.json()["profile"]["skills"]

    m = client.get("/api/matches", headers=h).json()["matches"]
    assert len(m) >= 6 and m[0]["result"]["score"] >= m[-1]["result"]["score"]

    job = client.post("/api/jobs", headers=h, json={"title": "Vue Geliştirici", "source_url": "https://www.linkedin.com/jobs/view/123", "description": "Zorunlu:\n- Vue\n- JavaScript\nTercih edilen:\n- Docker\nEn az 2 yıl deneyim"})
    assert job.status_code == 201 and set(job.json()["required"]) == {"Vue", "JavaScript"}
    assert job.json()["source_url"] == "https://www.linkedin.com/jobs/view/123"
    bad = client.post("/api/jobs", headers=h, json={"title": "X ilanı", "source_url": "javascript:alert(1)", "description": "Zorunlu:\n- React"})
    assert bad.status_code == 422
    assert client.post("/api/jobs", headers=h, json={"title": "Boş ilan", "description": "yok"}).status_code == 422

    a = client.post("/api/applications", headers=h, json={"job_id": job.json()["id"]})
    assert a.status_code == 201
    assert client.post("/api/applications", headers=h, json={"job_id": job.json()["id"]}).json()["id"] == a.json()["id"]
    p = client.patch(f"/api/applications/{a.json()['id']}", headers=h, json={"status": "Mülakat", "notes": "Salı 14:00"})
    assert p.json()["status"] == "Mülakat"
    assert client.patch(f"/api/applications/{a.json()['id']}", headers=h, json={"status": "x"}).status_code == 422

    plan = client.get("/api/coach/plan", headers=h).json()
    assert plan["items"] and plan["ai_summary"] is None

    # isolation: another user cannot touch these resources
    h2 = auth(client, "other@example.com")
    assert client.patch(f"/api/applications/{a.json()['id']}", headers=h2, json={"notes": "x"}).status_code == 404
    assert client.delete(f"/api/jobs/{job.json()['id']}", headers=h2).status_code == 404
    assert all(j["id"] != job.json()["id"] for j in client.get("/api/jobs", headers=h2).json())


def test_docx_upload_and_bad_files(client):
    h = auth(client, "docx@example.com")
    doc = Document()
    for line in SAMPLE_CV.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    r = client.post("/api/resumes/upload", headers=h, files={"file": ("cv.docx", buf.getvalue())})
    assert r.status_code == 201 and "Docker" in r.json()["profile"]["skills"]
    assert client.post("/api/resumes/upload", headers=h, files={"file": ("cv.exe", b"x" * 100)}).status_code == 422
    assert client.post("/api/resumes/upload", headers=h, files={"file": ("cv.pdf", b"not a pdf")}).status_code == 422
