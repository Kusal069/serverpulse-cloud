"""Sections 3 (Development & Deployment) and 4 (Conclusion) for the COMP637 Report."""


def build_section_3_and_4(live_url: str, aurora_endpoint: str, eb_env_name: str, ec2_instance_id: str, health_json: str, version_label: str) -> dict:
    return {
        "3_1_intro": [
            (
                "To satisfy the software engineering standards of COMP637, ServerPulse Cloud was designed and "
                "implemented as an original cloud service rather than an adaptation of the module's tutorial exercises. "
                "Whereas the weekly laboratory sheets focused on single-operation arithmetic services (such as integer "
                "addition or currency conversion) without relational persistence, ServerPulse Cloud implements a "
                "multi-entity domain model combining server fleet registration, real-time telemetry evaluation, "
                "ACID-transactional incident lifecycle automation, and SLA error-budget analytics. Source code was "
                "maintained throughout development in Git and synchronised with GitHub "
                "(https://github.com/Kusal069/serverpulse-cloud) using incremental feature, testing, operations, "
                "and documentation commits."
            ),
        ],
        "3_1_1_spec": [
            (
                "ServerPulse Cloud exposes eleven versioned RESTful endpoints under /api/v1 alongside an OpenAPI 3.1 "
                "Swagger specification at /docs and a browser-based Operations Dashboard client at /. Functional and "
                "non-functional requirements were formalised prior to implementation to guide API contract design, "
                "relational schema normalisation, and automated test verification (Table 3)."
            ),
            (
                "Figure 1 illustrates the system boundary and actor interactions in a UML Use-Case diagram. Three "
                "actors interact with the service: Cloud Operations Engineers using the browser client, automated "
                "server agents or API clients invoking JSON endpoints via cURL or Swagger, and the AWS Elastic "
                "Beanstalk Enhanced Health daemon polling /api/v1/health. Every telemetry heartbeat mandates "
                "threshold and health-score evaluation (<<include>>) and conditionally triggers automated incident "
                "opening, severity escalation, or auto-resolution (<<extend>>)."
            ),
            (
                "Figure 2 presents the UML Component and Cloud Deployment Architecture diagram. Client requests "
                "traverse the Nginx reverse proxy on the Elastic Beanstalk EC2 instance (port 80 forwarded to "
                "Gunicorn/Uvicorn on port 8000), pass through FastAPI and Pydantic v2 validation, execute pure "
                "domain logic in the Telemetry and SLA Scoring Engine, and persist transactionally over TLS 1.3 "
                "(TCP 5432) to Amazon Aurora PostgreSQL 17.9 Serverless v2 using passwordless IAM database "
                "authentication."
            ),
        ],
        "requirements_table": [
            ["ID", "Category", "Requirement Description"],
            ["FR-01", "Functional", "Register, filter, inspect, and cascade-delete cloud servers with unique hostnames (HTTP 409 on duplicates)."],
            ["FR-02", "Functional", "Ingest server heartbeats (CPU %, memory %, disk %, latency ms, HTTP status) validated via Pydantic v2 bounds."],
            ["FR-03", "Functional", "Compute a weighted 0–100 composite health score and classify each server as HEALTHY, DEGRADED, or CRITICAL."],
            ["FR-04", "Functional", "Automatically open WARNING/CRITICAL incidents, escalate WARNING to CRITICAL, and support manual or auto-resolution."],
            ["FR-05", "Functional", "Compute monthly 30-day SLA error budgets (minutes), observed availability %, and compliance status per server."],
            ["FR-06", "Functional", "Provide an interactive browser client with live REST JSON inspector and idempotent fleet seeding (/api/v1/demo/seed)."],
            ["NFR-01", "Non-Functional", "Persist all records in Amazon Aurora PostgreSQL 17.9 with ACID transactional consistency and foreign-key cascades."],
            ["NFR-02", "Non-Functional", "Authenticate EC2-to-Aurora connections via short-lived AWS IAM tokens (rds-db:connect) over TLS (no static DB passwords)."],
            ["NFR-03", "Non-Functional", "Expose a live health probe (/api/v1/health) reporting database connectivity, round-trip latency, and host identity."],
        ],
        "api_table": [
            ["Method & Endpoint", "Input Payload / Query", "Output & Status Codes"],
            ["GET /api/v1/health", "None", "200 OK — DB engine, connection latency (ms), host name, server count"],
            ["POST /api/v1/servers", "JSON ServerCreate (hostname, IP, region, OS, specs, SLA %)", "201 Created — ServerOut; 409 Conflict on duplicate hostname; 422 on invalid input"],
            ["GET /api/v1/servers", "Optional ?environment=&status=&region=", "200 OK — JSON list of registered ServerOut objects"],
            ["GET /api/v1/servers/{id}", "Path integer server_id", "200 OK — Server metadata, 20 latest snapshots, open incidents; 404 Not Found"],
            ["DELETE /api/v1/servers/{id}", "Path integer server_id", "204 No Content — cascades snapshots & incidents; 404 Not Found"],
            ["POST /api/v1/servers/{id}/telemetry", "JSON TelemetryCreate (CPU, mem, disk, latency, HTTP status)", "201 Created — evaluated status, health score, breaches, incident_action; 422/404"],
            ["GET /api/v1/servers/{id}/sla", "Path integer server_id", "200 OK — error budget (min), availability %, compliance status, averages"],
            ["GET /api/v1/incidents", "Optional ?status=OPEN|RESOLVED&severity=", "200 OK — chronological IncidentOut audit list"],
            ["PATCH /api/v1/incidents/{id}/resolve", "JSON {resolution_note}", "200 OK — RESOLVED incident; 409 Conflict if already resolved"],
            ["GET /api/v1/fleet/summary", "None", "200 OK — fleet totals, health split, average score, SLA compliance rate"],
            ["POST /api/v1/demo/seed", "None (idempotent)", "200 OK — seeds 4 representative cloud servers and 6 baseline heartbeats"],
        ],
        "3_1_2_service_impl": [
            (
                "The backend service separates concerns cleanly across five Python modules: app/config.py "
                "(environment-driven configuration), app/database.py (SQLAlchemy 2.0 engine and Aurora IAM token "
                "injection), app/models.py (three normalised relational tables: servers, metric_snapshots, and "
                "incidents with composite indexes), app/engine.py (pure threshold evaluation and SLA analytics), and "
                "app/routes.py (FastAPI REST controllers). Figure 3 details the runtime UML Sequence Diagram for "
                "telemetry ingestion, transactional incident persistence, and subsequent SLA reporting."
            ),
            (
                "A core architectural highlight is passwordless Aurora connectivity in app/database.py. Rather than "
                "storing a static database password in EC2 environment variables, a SQLAlchemy do_connect event "
                "listener invokes boto3's generate_db_auth_token() on every new connection using the EC2 instance's "
                "IAM role, while pool_pre_ping=True and pool_recycle=300 seamlessly recover connections whenever "
                "Aurora Serverless v2 wakes from an idle auto-pause state (Listing 1)."
            ),
            (
                "In app/engine.py, evaluate_telemetry() enforces multi-tier threshold policies (HTTP 5xx, CPU >= 90%, "
                "memory >= 92%, disk >= 95%, latency >= 1500 ms for CRITICAL; lower warning bounds for DEGRADED) and "
                "computes a weighted composite health score between 0 and 100 (Listing 2). Inside ingest_telemetry() "
                "(app/routes.py), inserting the MetricSnapshot, updating Server.status, and opening, escalating, or "
                "auto-resolving the server's Incident execute within a single ACID database commit, preventing "
                "inconsistent fleet states if a network interruption occurs."
            ),
        ],
        "code_listing_1": (
            "# app/database.py — Aurora Serverless v2 Engine & Dynamic IAM Auth Token Injection\n"
            "pg_engine = create_engine(\n"
            "    url, pool_pre_ping=True, pool_recycle=300,\n"
            "    pool_size=5, max_overflow=10, connect_args={'connect_timeout': 20}\n"
            ")\n"
            "if settings.aurora_auth_mode.lower() == 'iam' and settings.aurora_host:\n"
            "    rds_client = boto3.client('rds', region_name=settings.aws_region)\n"
            "    @event.listens_for(pg_engine, 'do_connect')\n"
            "    def _inject_iam_auth_token(_dialect, _conn_rec, _cargs, cparams):\n"
            "        cparams['password'] = rds_client.generate_db_auth_token(\n"
            "            DBHostname=settings.aurora_host, Port=settings.aurora_port,\n"
            "            DBUsername=settings.aurora_user, Region=settings.aws_region\n"
            "        )\n"
            "        cparams['sslmode'] = settings.aurora_sslmode"
        ),
        "code_listing_2": (
            "# app/engine.py — Weighted Health Score & SLA Error Budget Computation\n"
            "cpu_penalty = payload.cpu_pct * 0.30\n"
            "mem_penalty = payload.memory_pct * 0.25\n"
            "disk_penalty = payload.disk_pct * 0.15\n"
            "latency_penalty = min(payload.latency_ms / settings.latency_crit_ms, 1.0) * 20.0\n"
            "http_penalty = 35.0 if payload.http_status >= 500 else (15.0 if payload.http_status >= 400 else 0.0)\n"
            "health_score = round(max(0.0, 100.0 - (cpu_penalty + mem_penalty + disk_penalty + latency_penalty + http_penalty)), 1)\n"
            "monthly_budget = round(43200.0 * (1.0 - (server.sla_target_pct / 100.0)), 2)"
        ),
        "3_1_3_client_impl": [
            (
                "To exceed the baseline command-line client requirement and achieve higher usability, an interactive "
                "browser-based Operations Dashboard client was implemented using Jinja2-rendered HTML5, modular CSS3, "
                "and vanilla ES2022 JavaScript (templates/index.html, static/styles.css, static/app.js). All state "
                "mutations and queries flow strictly through a centralised apiRequest() Fetch wrapper that sets JSON "
                "headers, parses structured error responses, and updates a real-time Live Client-to-Service API "
                "Inspector panel at the bottom of the screen (Listing 3)."
            ),
            (
                "The client displays four fleet KPI cards, forms for server registration and telemetry submission "
                "(including one-click Normal, Warning Latency, and Critical 503 Spike simulation profiles), a "
                "filterable Managed Server Fleet table, an on-demand Server SLA Analytics panel, and an Incident "
                "Audit Log supporting one-click manual resolution. In addition, FastAPI automatically serves an "
                "interactive OpenAPI 3.1 Swagger client at /docs, enabling direct endpoint verification alongside "
                "standard cURL clients."
            ),
        ],
        "code_listing_3": (
            "// static/app.js — Centralised Browser Fetch Client with Live API Inspector\n"
            "async function apiRequest(method, path, body = null) {\n"
            "  const options = { method, headers: { Accept: 'application/json' } };\n"
            "  if (body !== null) {\n"
            "    options.headers['Content-Type'] = 'application/json';\n"
            "    options.body = JSON.stringify(body);\n"
            "  }\n"
            "  const response = await fetch(path, options);\n"
            "  const parsed = await response.json().catch(() => ({ status: 'No Content' }));\n"
            "  lastApiCall.textContent = `${method} ${path} -> HTTP ${response.status}`;\n"
            "  apiOutput.textContent = JSON.stringify(parsed, null, 2);\n"
            "  if (!response.ok) throw new Error(parsed.detail || `HTTP ${response.status}`);\n"
            "  return parsed;\n"
            "}"
        ),
        "3_1_4_local_testing": [
            (
                "Before cloud provisioning, the service and client were verified locally on Python 3.12 using an "
                "automated pytest suite (14 unit and end-to-end API integration tests backed by isolated in-memory "
                "SQLite fixtures) as well as live browser and Swagger UI testing against Uvicorn on localhost. "
                "All 14 automated tests executed and passed in 0.14 seconds, validating both nominal workflows and "
                "negative failure paths including duplicate hostnames (HTTP 409), out-of-range telemetry bounds "
                "(HTTP 422), missing resources (HTTP 404), incident escalation/auto-resolution, and double-resolution "
                "rejection (Table 5; Figures 4–6)."
            ),
        ],
        "test_table": [
            ["Test Case", "Endpoint / Unit", "Input / Condition", "Expected Outcome", "Actual"],
            ["TC-01", "GET /api/v1/health", "Clean DB connection", "200 OK; database_connected: true", "PASS"],
            ["TC-02", "POST /api/v1/servers", "Valid server JSON; then repeat same hostname", "201 Created, then 409 Conflict", "PASS"],
            ["TC-03", "POST /servers/{id}/telemetry", "Out-of-range cpu_pct=145.0", "422 Unprocessable Entity (Pydantic)", "PASS"],
            ["TC-04", "Telemetry Escalation Lifecycle", "Warning (80.5% CPU) -> Critical (503) -> Healthy", "OPEN WARNING -> ESCALATE CRITICAL -> AUTO_RESOLVED", "PASS"],
            ["TC-05", "PATCH /incidents/{id}/resolve", "Resolve open incident twice", "200 RESOLVED, then 409 Conflict", "PASS"],
            ["TC-06", "GET /api/v1/servers/{id}/sla", "2 healthy + 1 critical beat on 99.9% target", "Error budget 43.2 min; 66.667%; BREACHED", "PASS"],
            ["TC-07", "POST /api/v1/demo/seed", "Called twice sequentially", "4 servers created first; 0 on repeat (idempotent)", "PASS"],
            ["TC-08", "DELETE /api/v1/servers/{id}", "Delete server then GET /servers/{id}", "204 No Content; subsequent GET returns 404", "PASS"],
        ],
        "3_2_deployment": [
            (
                "Deployment to Amazon Web Services was automated via an idempotent, reproducible AWS CLI pipeline "
                "(scripts/deploy_aws.sh) targeting ap-southeast-2 (Sydney), ensuring another engineer can replicate "
                "the exact environment without manual console drift. The deployment sequence comprised six steps:"
            ),
            (
                "Step 1 — AWS CLI Authentication: Short-term, auto-rotating developer credentials were established via "
                "'aws login --profile serverpulse' (AWS CLI v2.39.3), avoiding long-lived static IAM access keys on "
                "the local workstation. Identity was confirmed with 'aws sts get-caller-identity'."
            ),
            (
                "Step 2 — Provisioning Amazon Aurora PostgreSQL Serverless v2: During initial deployment, invoking "
                "a standard VPC-based Aurora cluster returned a FreeTierRestrictionError because AWS Free Plan "
                "accounts mandate Express Configuration for Aurora Serverless v2. Switching to "
                "'aws rds create-db-cluster --db-cluster-identifier serverpulse-aurora-cluster --engine "
                "aurora-postgresql --with-express-configuration' resolved the constraint cleanly, provisioning "
                f"Aurora PostgreSQL 17.9 ({aurora_endpoint}) with a Serverless v2 writer instance scaling from 0.0 "
                "to 4.0 ACUs (300-second auto-pause) and mandatory IAM database authentication enabled."
            ),
            (
                "Step 3 — Least-Privilege IAM Configuration: Rather than embedding static database passwords in EC2 "
                "configuration, an inline policy (ServerPulseAuroraIAMAuth) granting strictly 'rds-db:connect' on "
                "the cluster's specific resource ARN and postgres user was attached to aws-elasticbeanstalk-ec2-role, "
                "while aws-elasticbeanstalk-service-role received Enhanced Health and Managed Updates policies."
            ),
            (
                "Step 4 — Packaging and Uploading to Amazon S3: Application source modules, templates, static assets, "
                "requirements.txt, the ASGI Procfile (running two Gunicorn UvicornWorker processes on port 8000), "
                "and .ebextensions/01_healthcheck.config (configuring /api/v1/health probes and 7-day CloudWatch "
                f"log streaming) were bundled into {version_label}.zip and uploaded to the regional Elastic Beanstalk "
                "S3 artifact bucket."
            ),
            (
                "Step 5 — Elastic Beanstalk Environment Creation & Troubleshooting: Initial environment creation "
                "encountered a solution-stack filter mismatch ('None') because AWS formats the stack label as "
                "'64bit Amazon Linux 2023 v4.16.0 running Python 3.12'. Correcting the JMESPath query and executing "
                f"'create-environment' launched {eb_env_name} (t3.micro, SingleInstance, EC2 {ec2_instance_id}) with "
                "AURORA_AUTH_MODE=iam, AURORA_HOST, and AURORA_SSLMODE=require injected as environment properties."
            ),
            (
                "Step 6 — Live Cloud Verification and Client Demonstration: Once Elastic Beanstalk reported Ready "
                f"and Enhanced Health OK, live verification was performed against {live_url}. Calling "
                f"{live_url}/api/v1/health confirmed live connectivity to Amazon Aurora PostgreSQL (IAM Auth) "
                "with sub-second query latency. Full end-to-end workflows—seeding the fleet, registering a new "
                "production server, injecting a Critical HTTP 503 spike that auto-opened a CRITICAL incident, "
                "inspecting the live SLA breach report, resolving the incident via the browser dashboard, and "
                "verifying live cURL and Swagger /docs responses—were captured directly against the live AWS URL "
                "(Figures 7–13)."
            ),
        ],
        "3_3_management": [
            (
                "AWS Elastic Beanstalk and Amazon RDS/Aurora provide integrated lifecycle management tools that "
                "substantially simplify ongoing operations compared with self-managed VMs (Amazon Web Services, 2026d):"
            ),
            (
                "Monitoring, Health Checks, and Logging: Enhanced Health Reporting continuously monitors HTTP status "
                "rates (2xx/4xx/5xx), Nginx request latency, and EC2 CPU/memory utilisation, querying /api/v1/health "
                "to verify live Aurora database reachability. Application stdout/stderr, Gunicorn worker logs, and "
                "Nginx access logs stream automatically to Amazon CloudWatch Logs with a 7-day retention policy "
                "(Figure 13), enabling rapid incident triage without SSH access."
            ),
            (
                "Updates, Rollbacks, and Underlying Server Access: Deploying a new release requires only uploading a "
                "new versioned ZIP bundle to S3 and invoking 'update-environment'; prior releases remain stored in "
                "Elastic Beanstalk Application Versions for single-click rollback. Operators can also inspect, "
                "reboot, or connect to the underlying Amazon Linux 2023 EC2 instance via AWS Systems Manager Session "
                "Manager or EC2 Instance Connect when low-level diagnostics are required."
            ),
            (
                "Scaling Architecture, Cost Control, and Honest Limitations: To minimise student cloud expenditure, "
                "ServerPulse Cloud currently runs as a SingleInstance t3.micro environment behind HTTP paired with "
                "Aurora Serverless v2 configured to auto-pause at 0.0 ACUs after 300 seconds of inactivity, and a "
                "repeatable teardown script (scripts/teardown_aws.sh) terminates all AWS resources cleanly after "
                "assessment confirmation. Three honest architectural limitations are acknowledged: (1) SingleInstance "
                "mode omits an Application Load Balancer and HTTPS TLS termination (production deployment would "
                "switch EnvironmentType to LoadBalanced across two Availability Zones with an ACM TLS certificate "
                "and auto-scaling triggers); (2) Aurora Express Configuration auto-pause introduces a ~10–20 second "
                "cold-resume latency on the first request after five minutes of inactivity (production SLA workloads "
                "would set MinCapacity >= 0.5 ACU and add a Multi-AZ read replica); and (3) API endpoints currently "
                "lack end-user OAuth2/JWT authentication, which would be added via Amazon Cognito before external "
                "multi-tenant exposure."
            ),
        ],
        "4_conclusion": [
            (
                "This report critically evaluated cloud computing fundamentals, service and deployment models, and "
                "the three hyperscale providers (AWS, Microsoft Azure, and Google Cloud Platform) before engineering, "
                "testing, and deploying ServerPulse Cloud—an original server fleet telemetry, SLA analytics, and "
                "automated incident management service. Hosted on AWS Elastic Beanstalk (Python 3.12 PaaS on Amazon "
                "Linux 2023) and backed by Amazon Aurora PostgreSQL 17.9 Serverless v2 with passwordless IAM database "
                "authentication, the live cloud deployment successfully validated end-to-end interaction between the "
                "RESTful web service, its browser Operations Dashboard client, Swagger UI, and cURL clients."
            ),
            (
                "Practical execution reinforced several critical lessons in cloud software engineering. First, "
                "combining PaaS compute orchestration with a serverless-scaling relational database achieves an "
                "effective balance between developer productivity, ACID relational integrity, and cost control. "
                "Second, real-world cloud constraints—such as AWS Free Plan Express Configuration rules and IAM "
                "token injection—demonstrate why empirical deployment verification and automated CLI scripts are "
                "indispensable. Third, while public cloud platforms eliminate hardware CAPEX and accelerate delivery, "
                "organisations must actively manage vendor lock-in, regional concentration risks, and shared security "
                "responsibilities through open standards (ANSI PostgreSQL, OpenAPI, and version-controlled GitHub "
                "workflows). Moving forward, transitioning the environment to Multi-AZ LoadBalanced HTTPS with "
                "Amazon Cognito authentication and Terraform Infrastructure as Code would readily elevate "
                "ServerPulse Cloud from an academic testbed to a resilient production platform."
            ),
        ],
    }
