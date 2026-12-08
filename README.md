# MassApply

MassApply is a job-market intelligence dashboard that turns job postings into a ranked list of skills worth investigating. Import a set of roles, narrow it by job title, location, or source, and compare the skills mentioned in those postings with the skills you already know. Each recommendation links back to the postings that contributed to it.

## Features

- **Job posting import.** Load postings from JSON. The importer matches records by URL, updates changed fields, skips rows missing required fields, and reports how many were added, updated, unchanged, or skipped.
- **Skill demand and location charts.** View the share of matching postings that mention each skill and the number of matching postings in each top location. The dashboard also summarizes top employers.
- **Personalized skill recommendations.** Enter a comma-separated skill list to see missing skills ranked by posting frequency, their posting counts, and the projected coverage after learning each skill.
- **Skill market coverage.** Compare detected skill mentions covered by your skill list with mentions you haven't covered in a doughnut chart.
- **Skill detail and saved jobs.** Open a skill to see matching postings and related skills. The detail view carries over the dashboard filters. Your skill list and saved jobs are stored in the Django session.

## Tech stack

| Layer | Technology |
| --- | --- |
| Application | Python 3.13, Django 6.1 |
| Persistence | SQLite, Django ORM and migrations |
| Frontend | Django templates, HTML, CSS, JavaScript |
| Charts | Chart.js 4.5.1, loaded from cdnjs |
| Skill extraction | Case-insensitive regular expressions over a shared skill catalog |
| Testing | Django's built-in test runner |

## Getting started


Run these commands from the repository root in **Git Bash on Windows**. You'll need Python 3.13.

### 1. Create a virtual environment

```bash
py -3.13 -m venv .venv
source .venv/Scripts/activate
python -m pip install "Django==6.1.3" pypdf python-dotenv
```

### 2. Configure your local environment

On a fresh checkout, copy the example file:

```bash
test -f .env || cp .env.example .env
```

Generate a Django secret key locally:

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Open `.env` and paste the generated value after `DJANGO_SECRET_KEY=`. Keep the local development defaults for `DJANGO_DEBUG` and `DJANGO_ALLOWED_HOSTS`. `.env` is ignored by Git and should stay local.

### 3. Initialize the database and run the app

```bash
python manage.py migrate
python manage.py import_jobs data/jobs.json
python manage.py import_jobs data/sample_jobs.json
cd frontend
npm ci
npm run build
cd ..
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Select **Manual pilot** in the **Source** dropdown to explore the pilot data. Upload a PDF résumé or enter your skills manually, then open a recommended skill to see the postings that mention it.

## Importing your own postings

Save a UTF-8 JSON array using the following format. The `source` field is optional and defaults to `Manual`. Use a distinct source label for a batch you want to analyze on its own.

```json
[
  {
    "title": "Backend Software Engineer",
    "company": "Example Company",
    "location": "Raleigh, NC",
    "description": "Build Python APIs.\nExperience with PostgreSQL and Docker preferred.",
    "url": "https://example.com/careers/backend-engineer",
    "source": "Backend pilot"
  }
]
```

```bash
python manage.py import_jobs data/my_jobs.json
```

Rerunning an import with the same URLs updates existing rows. Each successful import refreshes skill tags across stored postings, including when the import reports all rows as unchanged. After editing the skill catalog, rerun an import to apply the catalog changes.

## How the analysis works

`Job` and `Skill` have a many-to-many relationship. The import pipeline scans job descriptions against the shared catalog and links each detected skill to the job once. The dashboard filters the job set before aggregating those links.

| Metric | Calculation |
| --- | --- |
| Skill demand | Matching postings that mention a skill ÷ all matching postings |
| Skill market coverage | Detected skill mentions covered by **My skills** ÷ all detected skill mentions in the matching postings |
| Coverage if learned | The same coverage calculation with one candidate skill added to **My skills** |

A posting can contribute several skill mentions to the coverage calculation. A detected mention can come from a requirement, a preferred qualification, or another part of the description. Use the skill detail page to review the underlying postings before acting on a recommendation.

## Project structure

| Path | Responsibility |
| --- | --- |
| [`dashboard/models.py`](dashboard/models.py) | Posting and skill data models |
| [`dashboard/views.py`](dashboard/views.py) | Dashboard filters, recommendations, skill detail, and saved jobs |
| [`dashboard/templates/dashboard/`](dashboard/templates/dashboard/) | Dashboard, skill detail, and saved job templates |
| [`dashboard/management/commands/import_jobs.py`](dashboard/management/commands/import_jobs.py) | JSON import command |
| [`core/skill_pipeline.py`](core/skill_pipeline.py) | Skill detection and job-to-skill synchronization |
| [`core/skill_extractor.py`](core/skill_extractor.py) | Shared skill catalog and summary counts |
| [`core/skill_gap.py`](core/skill_gap.py) | Skill gaps, coverage, and recommendation calculations |
| [`data/`](data/) | Example postings and manually collected pilot data |

## Tests

```bash
python manage.py test dashboard.tests
```

The importer tests cover valid and invalid input, repeat imports, updating an existing posting, and replacing its skill tags when the description changes.

## Project status

MassApply is in active development. The dashboard currently uses JSON imports for data collection. A planned next milestone is to connect one public job feed to the existing import workflow so postings can be refreshed without manual entry.
