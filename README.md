\# Kopitiam Quick Order



\## Architecture Overview

\- \*\*Backend API:\*\* FastAPI with Pydantic schemas and SQLAlchemy ORM.

\- \*\*Database:\*\* PostgreSQL 16 (`postgres:16-alpine`) persisted via Docker named volume (`pgdata`).

\- \*\*Container Orchestration:\*\* Docker Compose connecting `db` and `backend` on internal network `kopitiam-net`, using a healthcheck on `db` and `depends\_on: condition: service\_healthy` on `backend`.

\- \*\*Client / Mobile \& CI/CD:\*\* Mobile/client ordering flow and a 3-stage GitHub Actions pipeline (lint \& unit tests, Docker Compose integration check, and GHCR image publish + mobile artifact on `main`).



\## Required Environment Variables

Create a local `.env` file (do not commit secrets) with values matching `docker-compose.yml`:

\- `POSTGRES\_USER=kopitiam\_user`

\- `POSTGRES\_PASSWORD=kopitiam\_pass`

\- `POSTGRES\_DB=kopitiam\_db`

\- `DATABASE\_URL=postgresql+psycopg2://kopitiam\_user:kopitiam\_pass@db:5432/kopitiam\_db`



\## Local Setup Instructions

1\. Create and activate a Python environment (Anaconda or `venv`).

2\. Install dependencies:

&#x20;  ```cmd

&#x20;  pip install -r backend\\requirements.txt

