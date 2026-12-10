# Job-Search-Intelligence 

Job-Search-Intelligence is a job-market intelligence dashboard. Import job postings, filter them by title, location, or source, and compare the skills employers mention with the skills you already have. The dashboard helps you decide which jobs to review first, which skills to learn together, and how demand changed between Greenhouse snapshots.

## Features

- **Job ingestion and history.** Import a JSON file or fetch a public Greenhouse board. Imports match jobs by URL and report how many were added, updated, unchanged, or skipped. Greenhouse runs preserve the posting title, location, and detected skills as they appeared at import time.
- **Personalized recommendations.** Enter your skills or extract suggestions from a PDF résumé. See skill demand, market coverage, and the projected coverage from learning a missing skill. Save postings to a shortlist.
- **Two-skill learning plan.** Compare the recommended pair with the two most common missing skills. A posting that mentions both skills counts once toward the pair's reach.
- **Job fit report.** Rank filtered postings by the share of detected skills you already have. Postings with no detected skills appear last. Missing skills link to detail pages that retain the title, location, and source filters.
- **Skill Trends.** Compare weekly snapshots and see which postings were added, removed, or changed their skill mentions. Trends flags incomplete comparisons when either run skipped postings and shows a notice when detector versions differ or are unknown.
- **Analytics export.** Write two saved Greenhouse runs to JSON Lines for analysis in tools such as BigQuery. The export preserves postings with no detected skills.

## Tech stack

| Layer | Technology |
| --- | --- |
| Application | Python 3.13, Django 6.1 |
| Database | SQLite, Django ORM and migrations |
| Frontend | Django templates, React, TypeScript, Vite, Chart.js |
| Skill detection and résumé parsing | Shared skill catalog, regular expressions, pypdf |
| Container | Docker, Gunicorn, WhiteNoise |
| Testing and CI | Django test runner, GitHub Actions, GitHub Container Registry (GHCR) |

Django renders fallbacks for the React dashboard sections, including the learning plan and job fit report.

## Run locally

Run these commands from the repository root in **Git Bash on Windows**. Use Python 3.13 and Node.js 24. Node is needed to build the React bundle.

```bash
py -3.13 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Generate a Django secret key and paste it after `DJANGO_SECRET_KEY=` in your local `.env` file. Keep the example settings for debug mode and allowed hosts for local development.

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Apply the migrations, load the bundled sample postings, and build the frontend.

```bash
python manage.py migrate
python manage.py import_jobs data/sample_jobs.json
(cd frontend && npm ci && npm run build)
python manage.py runserver
```

Open [the local dashboard](http://127.0.0.1:8000/) and pick **Manual pilot** in the **Source** filter. Enter some skills under **My skills** and try the learning plan and job fit report.

## Import postings

### JSON files

Pass a UTF-8 JSON array to `import_jobs`. Each posting needs a URL, title, company, location, and description. The optional source defaults to `Manual`.

```json
[
  {
    "url": "https://example.com/careers/backend-engineer",
    "title": "Backend Software Engineer",
    "company": "Example Company",
    "location": "Raleigh, NC",
    "description": "Build Python APIs. Experience with PostgreSQL and Docker preferred.",
    "source": "Backend pilot"
  }
]
```

```bash
python manage.py import_jobs data/my_jobs.json
```

### Greenhouse boards

Pass the public board token and the company name you want to display. Replace `BOARD_TOKEN` with the token for the board you want to import.

```bash
python manage.py import_greenhouse BOARD_TOKEN --company "Example Company"
```

The command prints the run ID. Open **Import history** to see the run details, the number of postings with and without detected skills, and the saved observations. The **Current Greenhouse postings** filter uses the latest successful snapshot from each board.

## Compare and export snapshots

Skill Trends uses the latest successful run in each of the two most recent calendar weeks that have runs for the selected source. To compare two specific runs from the same board, pass their IDs from oldest to newest.

```bash
python manage.py compare_greenhouse_runs 12 19 --skill Docker
```

To export two saved Greenhouse runs, replace `12` and `19` with IDs from **Import history**.

```bash
python manage.py export_snapshot_observations 12 19 --output snapshots.jsonl
```

The export writes one UTF-8 JSON object per posting observation, with the run ID, job ID, source, snapshot timestamp, detector version, skip count, and skill names. A posting with no detected skills appears with `"skill_names": []`. A successful rerun replaces the output file. When loading it into BigQuery, use JSON Lines and set `skill_names` to a repeated string field.

## How the metrics work

| Metric | Calculation |
| --- | --- |
| Skill demand | Matching postings mentioning the skill divided by all matching postings |
| Skill market coverage | Detected skill mentions covered by **My skills** divided by all detected skill mentions in the matching postings |
| Learning plan reach | Unique matching postings mentioning at least one skill in the pair |
| Job fit | Detected skills the user already has divided by all detected skills for that posting |

A detected mention can come from a requirement, a preferred qualification, or another part of the posting. Skill detail pages link to the source postings so you can check the context.

## Tests and CI

```bash
python manage.py check
python manage.py test dashboard.tests
(cd frontend && npm run build)
```

[GitHub Actions](.github/workflows/backend-ci.yml) runs Django checks and tests, builds the frontend, and builds and tests the Docker image. A smoke test starts Gunicorn with debug disabled, checks the React bundle over HTTP, and confirms that a sample snapshot survives container replacement with SQLite on a mounted volume. On pushes to `main`, the workflow publishes the tested image to GHCR with a commit SHA tag after the Django and container jobs pass.

## Project structure

| Path | Responsibility |
| --- | --- |
| [`dashboard/models.py`](dashboard/models.py) | Jobs, skills, ingestion runs, and posting observations |
| [`dashboard/views.py`](dashboard/views.py) | Filters, recommendations, skill trends, and saved jobs |
| [`dashboard/management/commands/`](dashboard/management/commands/) | Import, snapshot comparison, and export commands |
| [`core/skill_catalog.py`](core/skill_catalog.py) | Shared list of recognized skills |
| [`core/skill_pipeline.py`](core/skill_pipeline.py) | Detector version, matching rules, and posting skill synchronization |
| [`frontend/src/`](frontend/src/) | React dashboard components |
| [`data/`](data/) | Sample postings for local development |

## Project status

The app, Greenhouse imports, snapshot comparisons, and JSON Lines export are implemented. The container build and registry publish workflow are in place. Next milestones include running the published image on a staging host, refining the dashboard styling, and comparing additional live snapshots.
