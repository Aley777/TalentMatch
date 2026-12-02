# TalentMatch · Smart CV & Job Matching

Upload a CV, see how well it matches each job posting, and **understand exactly which skills produced every point of the score**.
The platform finds missing skills, builds a personalised development plan, and tracks your applications.

**Live demo: https://talentmatch-jzbl.onrender.com**

> The demo runs on a free hosting plan. The first request after a period of inactivity can take about a minute while the service wakes up. The UI is in Turkish.

Instead of asking an AI for an opaque number, TalentMatch uses an **explainable, deterministic algorithm**: the same CV and job always produce the same score, and every point is attributed to a specific skill.

## Features

- **CV analysis:** upload PDF, DOCX or TXT. Detects sections (Experience, Education, Skills, Projects), computes years of experience from date ranges, and extracts an evidence sentence and a proficiency level (Beginner, Basic, Intermediate, Advanced) for every skill.
- **Job parsing:** required and preferred skills and the minimum experience are extracted automatically from the posting text.
- **Explainable matching:** a per-skill breakdown of the score, with evidence quoted from the CV.
- **Development plan:** skills are ranked by how much learning them would raise your scores, estimated by simulation.
- **Application tracking:** status and notes per application.
- **Accounts:** registration and login (JWT) with per-user data isolation.
- **Optional AI layer:** with an `ANTHROPIC_API_KEY`, the development plan gets a 30-60-90 day narrative from Claude. Scoring never depends on it.

## Job sources

The seeded jobs are demo data and are not real postings (disable them with `SEED_DEMO_JOBS=false`). You add real postings yourself: paste the posting URL (LinkedIn included) and its text, skills are extracted automatically, and the button on each card opens the original posting.

LinkedIn job data is not fetched automatically. LinkedIn does not offer a public job-search API, and automated collection conflicts with its terms of use.

## Matching algorithm

```
score = 85 × (weighted skill coverage) + 15 × min(candidate years / required years, 1)
```

| Part | Rule |
|---|---|
| Weights | Required skill = 3, preferred skill = 1 |
| Exact match | Earns credit equal to the proficiency level: Beginner 0.5, Basic 0.65, Intermediate 0.85, Advanced 1.0 |
| Related skill | A missing skill can earn partial credit from a related one (e.g. Vue → React 50%), multiplied by the related skill's own level credit |
| Level | Inferred from presence in the experience section, years from date ranges, and context such as "currently learning" |

The skill taxonomy lives in `backend/app/data/skills.json` (52 skills with aliases and related skills). To add a skill, edit that file. Matching is diacritic-insensitive, so PDFs that lose Turkish characters are still parsed correctly.

## Architecture

```
backend/            FastAPI + SQLAlchemy
  app/services/     skills, extractor, parser, jobparser, matcher, coach  (pure Python, tested)
  app/routers/      auth, resumes, jobs, matches, applications
  tests/            unit and API tests
frontend/           Build-free ES module SPA, served by FastAPI
Dockerfile · docker-compose.yml · render.yaml · .github/workflows/ci.yml
```

Interactive API docs are available at `/docs` while the app is running.

## Run locally

Requires Python 3.12.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example .env                              # Windows: copy ..\.env.example .env
uvicorn app.main:app --reload
# open http://localhost:8000
pytest -q
```

Run `uvicorn` from the `backend` folder.

## Docker

```bash
cp .env.example .env
docker compose up --build      # app + PostgreSQL on http://localhost:8000
```

## Configuration

| Variable | Description |
|---|---|
| `SECRET_KEY` | Signs login tokens. Required in production; use a long random value. |
| `DATABASE_URL` | SQLite by default. Use PostgreSQL in production (`postgresql://user:pass@host:5432/db`). |
| `CORS_ORIGINS` | Comma-separated allowed origins. `*` is fine when the frontend is served from the same domain. |
| `SEED_DEMO_JOBS` | Adds the demo jobs on first start (`true` by default). |
| `MAX_UPLOAD_MB` | CV upload size limit (5 by default). |
| `ANTHROPIC_API_KEY` | Optional. Enables the 30-60-90 day plan narrative. |
| `ANTHROPIC_MODEL` | Model used for that narrative. |

## Deploy

The app is a single container and reads the `PORT` environment variable.

- **Render:** push the repo to GitHub, choose **New → Blueprint**, and select it. `render.yaml` creates the web service and the database; `SECRET_KEY` is generated automatically.
- **Railway, Fly.io or any Docker host:** build with the `Dockerfile`, attach a PostgreSQL database, and set `SECRET_KEY` and `DATABASE_URL`.
- SQLite is for development only. Many hosts use ephemeral filesystems, so data is lost on restart; use PostgreSQL in production.
- On Render's free plan the web service sleeps after 15 minutes of inactivity, and the free Postgres database expires 30 days after creation and has no backups. Use paid plans for real user data.

## Known limitations and roadmap

- Tables are created at startup with `create_all`, plus one small forward-only column migration. Add Alembic migrations before making further schema changes.
- No OCR: scanned (image-only) PDFs cannot be read, so users are asked to paste the text instead.
- No email verification, password reset or rate limiting yet. Add them before opening to the public.
- The taxonomy is software-oriented. Extend `skills.json` for other industries.
- Ideas: embedding-based skill recognition, importing a posting from its URL, email reminders.

## License

MIT
