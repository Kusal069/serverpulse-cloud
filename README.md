# ServerPulse Cloud

Cloud Server Fleet Monitoring, SLA Availability Analytics, and Automated Incident Management Web Service & Browser Client built for **COMP637 — Cloud Computing Development**.

## Architecture

- **Web Service (REST API):** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Gunicorn + Uvicorn workers (`/api/v1/*`, Swagger UI at `/docs`).
- **Browser Client:** Same-origin Operations Dashboard (`templates/index.html`, `static/app.js`, `static/styles.css`) communicating exclusively through REST JSON endpoints with a live API inspector.
- **Cloud Platform (PaaS on EC2):** AWS Elastic Beanstalk (64-bit Amazon Linux 2023, Python 3.12).
- **Managed Relational Database:** Amazon Aurora PostgreSQL (Serverless v2, 0.0–2.0 ACU auto-pause) inside an isolated VPC security group permitting TCP 5432 strictly from the Elastic Beanstalk EC2 security group.

## Core Capabilities

1. **Server Fleet Registry (`servers`)** — Register cloud/on-prem servers with region, OS, compute specs, environment, and SLA target (%).
2. **Telemetry Ingestion & Health Scoring (`metric_snapshots`)** — Ingest CPU, memory, disk, latency, and HTTP status heartbeats; compute a weighted 0–100 health score and classify status (`HEALTHY`, `DEGRADED`, `CRITICAL`).
3. **Automated Incident Lifecycle (`incidents`)** — Transactionally open `WARNING`/`CRITICAL` incidents on threshold breach, escalate existing warnings on critical spikes, and auto-resolve or manually resolve incidents with audit notes.
4. **SLA Availability Analytics** — Compute monthly error budgets (30-day minutes), observed availability %, SLA compliance (`COMPLIANT`, `AT_RISK`, `BREACHED`), and resource averages.

## Local Development & Testing

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```

## AWS Deployment

```bash
chmod +x scripts/deploy_aws.sh scripts/teardown_aws.sh
./scripts/deploy_aws.sh
```
