"""Sections 1, 2 (40-mark Critical Review), and 5 (24 Harvard References) for the COMP637 Report."""

REPORT_META = {
    "title": "Design, Development, and Deployment of ServerPulse Cloud: A Cloud-Native Server Telemetry, SLA Analytics, and Incident Management Service on AWS Elastic Beanstalk and Amazon Aurora",
    "module": "Cloud Computing Development (COMP637)",
    "student_name": "Kushal Timalsena",
    "student_id": "c7576188",
    "year": "2026/27",
    "github_url": "https://github.com/Kusal069/serverpulse-cloud",
}

SECTION_1_INTRO = [
    (
        "Modern digital enterprises depend on continuous visibility into distributed server fleets to maintain "
        "service availability and uphold contractual Service Level Agreements (SLAs). Traditional on-premises "
        "monitoring stacks demand upfront hardware capital, manual database patching, and complex capacity "
        "planning that scales poorly under bursty telemetry workloads (Armbrust et al., 2010). To demonstrate "
        "practical cloud software engineering principles, this report documents the critical evaluation, "
        "architectural design, development, and cloud deployment of ServerPulse Cloud—an original, cloud-native "
        "server fleet monitoring, SLA availability analytics, and automated incident management service."
    ),
    (
        "The system is hosted on Amazon Web Services (AWS) in the Asia Pacific (Sydney) region (ap-southeast-2), "
        "combining the Platform as a Service (PaaS) compute model through AWS Elastic Beanstalk (64-bit Amazon "
        "Linux 2023 running Python 3.12 on managed EC2 infrastructure) with a fully managed relational database "
        "layer powered by Amazon Aurora PostgreSQL 17.9 Serverless v2 (Express Configuration). Passwordless "
        "AWS Identity and Access Management (IAM) database authentication eliminates static credentials on the "
        "compute tier, while Amazon CloudWatch and Amazon S3 provide centralised log aggregation and versioned "
        "deployment storage."
    ),
    (
        "Implemented with FastAPI, Pydantic v2, SQLAlchemy 2.0, and Gunicorn with Uvicorn ASGI workers, "
        "ServerPulse Cloud exposes a documented RESTful API (/api/v1/*) accompanied by an interactive browser-based "
        "Operations Dashboard client and OpenAPI 3.1 Swagger interface (/docs). Operators register servers, ingest "
        "real-time CPU, memory, disk, latency, and HTTP heartbeats, trigger ACID-transactional incident opening, "
        "escalation, and auto-resolution, and compute live monthly SLA error budgets. Source code and milestone "
        "commits are version-controlled on GitHub (https://github.com/Kusal069/serverpulse-cloud). Following a "
        "critical review of cloud computing models and major providers, this report details the software "
        "specification, implementation, testing, live AWS deployment, and operational management of the service."
    ),
]

SECTION_2_1_DEFINITION = [
    (
        "Cloud computing represents the industrialisation of computing as a metered utility, comparable to "
        "electricity or telecommunications (Buyya et al., 2009). Early academic literature struggled with over "
        "twenty competing industry definitions that conflated cloud platforms with volunteer grid computing and "
        "conventional web hosting (Vaquero et al., 2009). Consensus subsequently coalesced around the National "
        "Institute of Standards and Technology (NIST) Special Publication 800-145, which defines cloud computing "
        "as a model for enabling ubiquitous, convenient, on-demand network access to a shared pool of configurable "
        "computing resources—including networks, servers, storage, applications, and services—that can be rapidly "
        "provisioned and released with minimal management effort or service provider interaction (Mell and Grance, 2011)."
    ),
    (
        "NIST identifies five essential characteristics that distinguish genuine cloud platforms from legacy "
        "outsourced hosting: on-demand self-service, allowing automated resource provisioning without human "
        "intervention; broad network access across heterogeneous client platforms via standard HTTP/TLS protocols; "
        "resource pooling through multi-tenant virtualisation; rapid elasticity, enabling outward and inward "
        "capacity scaling aligned with workload demand; and measured service, whereby metering systems monitor "
        "and bill granular consumption (Mell and Grance, 2011; Marinescu, 2022). Together, these properties "
        "shift organisations from fixed upfront capital expenditure (CAPEX) to variable operational expenditure "
        "(OPEX), lowering market entry barriers for software teams (Marston et al., 2011)."
    ),
    (
        "Despite its authority, the NIST framework warrants critical scrutiny when evaluated against contemporary "
        "production realities. First, rapid elasticity is frequently marketed as effectively infinite, yet real-world "
        "deployments encounter regional capacity quotas, virtual machine boot latencies, and database connection-pool "
        "saturation during sudden traffic spikes (Armbrust et al., 2010; Zhang, Cheng and Boutaba, 2010). Second, "
        "multi-tenant resource pooling introduces 'noisy neighbour' performance variance and side-channel security "
        "concerns that cannot be entirely abstracted away by hypervisors (Marinescu, 2022). Third, the NIST "
        "definition omits operational governance boundaries; in practice, cloud security follows a Shared "
        "Responsibility Model in which providers secure physical infrastructure and hypervisors ('security of the "
        "cloud'), while customers remain fully liable for IAM policies, encryption configuration, and application "
        "code ('security in the cloud') (Amazon Web Services, 2026f). Therefore, cloud adoption must be evaluated "
        "not as an automatic guarantee of resilience or cost reduction, but as an architectural trade-off requiring "
        "disciplined engineering."
    ),
]

SECTION_2_2_SERVICE_MODELS = [
    (
        "Cloud platforms stratify operational responsibility across four primary service models: Infrastructure as "
        "a Service (IaaS), Platform as a Service (PaaS), Software as a Service (SaaS), and Function as a Service "
        "(FaaS). Selecting the appropriate abstraction layer directly determines engineering velocity, security "
        "surface, cost predictability, and portability (Zhang, Cheng and Boutaba, 2010; Marinescu, 2022)."
    ),
    (
        "Infrastructure as a Service (IaaS)—exemplified by Amazon EC2, Azure Virtual Machines, and Google Compute "
        "Engine—delivers virtualised compute, block storage, and software-defined networking while leaving operating "
        "system patching, runtime installation, reverse-proxy hardening, and failover scripting to the consumer "
        "(Mell and Grance, 2011). IaaS maximises control and avoids runtime lock-in, making it suitable for legacy "
        "lift-and-shift workloads or custom kernel tuning. However, for a small engineering team building a web "
        "API, managing raw Linux VMs creates recurring operational toil and increases misconfiguration risk "
        "(Armbrust et al., 2010). Consequently, pure IaaS was rejected for ServerPulse Cloud because the operational "
        "overhead outweighs any benefit of manual OS administration."
    ),
    (
        "Platform as a Service (PaaS)—such as AWS Elastic Beanstalk, Microsoft Azure App Service, and Google App "
        "Engine—abstracts server provisioning, OS patching, web-server orchestration, health monitoring, and "
        "versioned rollouts while allowing developers full control over application code and relational schemas "
        "(Marston et al., 2011). PaaS significantly accelerates delivery and reduces operational risk, though it "
        "introduces moderate platform coupling through vendor-specific configuration files and runtime constraints "
        "(Opara-Martins, Sahandi and Tian, 2016). For ServerPulse Cloud, PaaS offers the optimal equilibrium: "
        "AWS Elastic Beanstalk automates Amazon Linux 2023 patching, Nginx reverse proxying, and CloudWatch log "
        "streaming while still exposing the underlying EC2 instance for server-level inspection."
    ),
    (
        "Software as a Service (SaaS) delivers complete end-user applications over the web (for example, Datadog "
        "or New Relic in the monitoring domain) where the vendor controls the entire stack (Mell and Grance, 2011). "
        "While SaaS minimises setup time, it prevents custom domain logic and fails the assessment objective of "
        "engineering and deploying an original cloud service. Function as a Service (FaaS)—represented by AWS "
        "Lambda and Azure Functions—advances abstraction further into event-driven, millisecond-billed execution "
        "(Baldini et al., 2017; Jonas et al., 2019). Although FaaS eliminates idle compute charges, it suffers "
        "from cold-start latency, stateless connection-pooling complexity against relational PostgreSQL databases, "
        "and heightened vendor lock-in via proprietary event triggers (Jonas et al., 2019). Furthermore, FaaS-only "
        "architectures obscure underlying server management concepts. Therefore, combining a PaaS application tier "
        "(Elastic Beanstalk) with a serverless-scaling relational database (Amazon Aurora Serverless v2) captures "
        "consumption-based database elasticity without incurring FaaS cold-start or connection-storm penalties."
    ),
]

SERVICE_MODEL_TABLE = [
    ["Service Model", "Consumer Manages", "Key Advantages", "Key Trade-offs", "Suitability for ServerPulse Cloud"],
    ["IaaS (e.g., EC2, Azure VM)", "OS, runtime, middleware, app, data", "Full kernel/OS control; lowest vendor lock-in", "High patching and configuration overhead", "Rejected: unnecessary OS maintenance burden"],
    ["PaaS (e.g., Elastic Beanstalk)", "Application code, data, env config", "Managed patching, health checks, rapid rollouts", "Moderate coupling to deployment descriptors", "Selected: optimal balance of control and automation"],
    ["SaaS (e.g., Datadog, M365)", "User configuration and data only", "Zero infrastructure setup; immediate use", "No custom backend architecture or code control", "Rejected: ServerPulse Cloud is itself the SaaS output"],
    ["FaaS (e.g., AWS Lambda)", "Stateless function code and triggers", "Scale-to-zero billing; automatic concurrency", "Cold starts; relational DB connection exhaustion", "Rejected for compute; serverless scaling used in Aurora"],
]

SECTION_2_3_DEPLOYMENT_MODELS = [
    (
        "NIST categorises cloud infrastructure into four deployment models—public, private, community, and hybrid—"
        "defined by ownership, tenancy boundaries, and operational governance (Mell and Grance, 2011). Evaluating "
        "these topologies requires balancing security isolation, regulatory compliance, capital cost, and geographic "
        "reach (Marston et al., 2011)."
    ),
    (
        "In a public cloud, infrastructure is owned and operated by a hyperscale provider (such as AWS, Microsoft, "
        "or Google) and provisioned on a multi-tenant, pay-as-you-go basis over the public internet. Public clouds "
        "deliver unmatched economies of scale, global region footprints, and instant access to advanced managed "
        "services such as Amazon Aurora Serverless v2, yet they expose consumers to shared-infrastructure outages, "
        "data-residency governance requirements, and egress pricing lock-in (Armbrust et al., 2010; Opara-Martins, "
        "Sahandi and Tian, 2016). Conversely, a private cloud dedicates physical infrastructure exclusively to a "
        "single organisation, either on-premises or hosted externally. While private clouds provide deterministic "
        "isolation and strict regulatory control for defence or core banking workloads, they require substantial "
        "CAPEX, specialised engineering teams, and over-provisioned capacity to handle peak demand (Zhang, Cheng "
        "and Boutaba, 2010)."
    ),
    (
        "A community cloud shares infrastructure across multiple organisations with aligned compliance mandates "
        "(such as university research consortia or healthcare networks), amortising costs while retaining stricter "
        "governance than public clouds, though multi-party cost allocation and governance disputes frequently slow "
        "adoption (Marinescu, 2022). Finally, a hybrid cloud federates private and public environments via "
        "encrypted network links so sensitive datasets remain on-premises while burst compute runs in the public "
        "cloud; however, hybrid architectures significantly increase network latency, identity federation complexity, "
        "and operational cost. For ServerPulse Cloud—an academic and portfolio monitoring platform with no "
        "on-premises hardware and modest budgetary constraints—a public cloud deployment is demonstrably superior. "
        "Deploying inside AWS's Sydney region (ap-southeast-2) eliminates upfront hardware expenditure while "
        "securing database access through TLS 1.3 and passwordless IAM authentication."
    ),
]

SECTION_2_4_PROVIDERS = [
    (
        "The global public cloud market is dominated by three hyperscale providers: Amazon Web Services (AWS), "
        "Microsoft Azure, and Google Cloud Platform (GCP). A rigorous provider evaluation must look beyond "
        "marketing claims to compare core compute/database services, transparent regional pricing, contractual "
        "SLAs, lock-in exposure, and empirical outage histories (Opara-Martins, Sahandi and Tian, 2016)."
    ),
    (
        "Amazon Web Services offers the broadest service portfolio and deepest operational maturity, spanning "
        "Amazon EC2 (IaaS), AWS Elastic Beanstalk (PaaS), AWS Lambda (FaaS), and Amazon Aurora (cloud-native "
        "relational database). Architecturally, Amazon Aurora decouples compute from a distributed, log-structured "
        "storage volume replicated six ways across three Availability Zones, delivering substantially higher write "
        "throughput and faster crash recovery than traditional single-node relational databases (Verbitski et al., "
        "2017). In ap-southeast-2 (Sydney), an on-demand EC2 t3.micro Linux instance costs approximately USD 0.0132 "
        "per hour (~USD 9.64/month), while Aurora Serverless v2 bills per Aurora Capacity Unit (ACU) starting at "
        "USD 0.102/ACU-hour with scale-to-zero auto-pause and Free Plan Express Configuration support up to 4 ACUs "
        "and 1 GiB storage (Amazon Web Services, 2026e; 2026a). AWS guarantees 99.99% monthly uptime for Multi-AZ "
        "EC2 and Multi-AZ Aurora clusters (99.5% for single-instance EC2 and 99.9% for single-AZ Aurora), whereas "
        "Elastic Beanstalk inherits the SLAs of its underlying resources (Amazon Web Services, 2026b; 2026c). "
        "Critically, however, AWS exhibits steep IAM complexity, proprietary Aurora storage coupling, and notable "
        "concentration risk in legacy regions—evidenced by the October 2025 us-east-1 disruption caused by an "
        "automated DynamoDB DNS race condition that impacted downstream compute services for over 14 hours."
    ),
    (
        "Microsoft Azure excels in enterprise hybrid integration, Active Directory/Entra ID identity federation, "
        "and .NET ecosystems. Its PaaS flagship, Azure App Service (Basic B1 Linux: 1 vCore, 1.75 GB RAM), costs "
        "approximately USD 0.018 per hour (~USD 13.14/month) with a 99.95% SLA on paid tiers (no SLA on Free/Shared "
        "tiers), while Azure SQL Database guarantees 99.99% standard uptime and up to 99.995% for zone-redundant "
        "tiers (Microsoft Azure, 2026a; 2026b). Azure's principal weaknesses include higher baseline PaaS entry "
        "costs compared with AWS t3.micro and recurring control-plane and edge-routing regressions, such as the "
        "January 2025 East US 2 outage and the October 2025 Azure Front Door global metadata incident (~8.5 hours)."
    ),
    (
        "Google Cloud Platform differentiates through network engineering, Kubernetes leadership (GKE), and "
        "competitive compute pricing. A Compute Engine e2-micro instance costs roughly USD 0.0084/hour in US "
        "regions (with an Always Free US quota), while Cloud Run and App Engine guarantee 99.95% uptime and Cloud "
        "SQL Enterprise Plus with High Availability guarantees 99.99% (single-zone Cloud SQL carries no SLA) "
        "(Google Cloud, 2026a; 2026b). However, GCP offers no Always Free managed relational database tier "
        "(db-f1-micro starts near USD 0.015/hour plus SSD storage) and has a narrower enterprise ecosystem outside "
        "analytics and container orchestration; it also suffered a June 2025 global configuration disruption and a "
        "June 2026 third-party facility fire affecting regional connectivity in India. Therefore, while all three "
        "hyperscalers are viable, AWS offers the strongest combination of Free Plan serverless PostgreSQL "
        "(Aurora Express Configuration), transparent EC2-backed PaaS management, and Asia-Pacific regional "
        "proximity."
    ),
]

PROVIDER_COMPARISON_TABLE = [
    ["Dimension", "Amazon Web Services (AWS)", "Microsoft Azure", "Google Cloud Platform (GCP)"],
    ["Core PaaS / Compute", "Elastic Beanstalk (EC2), ECS, Lambda", "App Service, Container Apps, Functions", "App Engine, Cloud Run, Compute Engine"],
    ["Managed Relational DB", "Amazon Aurora (PG/MySQL), RDS", "Azure SQL Database, Flexible PG", "Cloud SQL, AlloyDB"],
    ["Entry Compute Price (Dec 2026)", "EC2 t3.micro: ~$0.0132/hr (Sydney)", "App Service B1 Linux: ~$0.018/hr (~$13.14/mo)", "GCE e2-micro: ~$0.0084/hr (US Always Free)"],
    ["Managed DB Entry / Free Tier", "Aurora Serverless v2 Express: 0–4 ACU auto-pause (Free Plan); $0.102/ACU-hr paid", "Azure SQL Free Offer (limited vCore/mo); paid tiers higher", "No Always Free Cloud SQL; db-f1-micro ~$0.015/hr + SSD"],
    ["Compute & DB Uptime SLAs", "EC2 Multi-AZ 99.99% (Single 99.5%); Aurora Multi-AZ 99.99% (Single-AZ 99.9%)", "App Service 99.95% (paid); VM Multi-Zone 99.99%; Azure SQL 99.99%–99.995%", "App Engine / Cloud Run 99.95%; Cloud SQL HA 99.95%–99.99% (Single-zone: none)"],
    ["Notable Outages (2025–2026)", "Oct 2025 us-east-1 DynamoDB DNS race condition (~14.5 hrs)", "Jan 2025 East US 2 outage; Oct 2025 Azure Front Door bug (~8.5 hrs)", "Jun 2025 global config incident (~3 hrs); Jun 2026 Delhi facility fire"],
    ["Primary Lock-In Risk", "Aurora proprietary storage & IAM policies", "Entra ID & proprietary PaaS bindings", "Proprietary Cloud Run / Spanner APIs"],
]

SECTION_2_5_JUSTIFICATION = [
    (
        "Based on the comparative evaluation above, ServerPulse Cloud was architected on Amazon Web Services "
        "(ap-southeast-2, Sydney) using AWS Elastic Beanstalk (PaaS) for compute and Amazon Aurora PostgreSQL "
        "17.9 Serverless v2 (Express Configuration) for relational persistence. Selecting ap-southeast-2 avoids "
        "the historical congestion and blast-radius concentration observed in us-east-1 while providing low network "
        "latency for Asia-Pacific users. Elastic Beanstalk was chosen over raw EC2 (IaaS) to automate Amazon "
        "Linux 2023 patching, Nginx reverse proxying, CloudWatch log streaming, and S3-backed version rollbacks, "
        "while preserving visibility into the underlying EC2 server for operational management (Amazon Web "
        "Services, 2026d)."
    ),
    (
        "Amazon Aurora PostgreSQL was selected over flat-file object storage or NoSQL alternatives because server "
        "telemetry monitoring requires strict referential integrity across three related entities (servers, "
        "metric_snapshots, and incidents) and ACID transactions when simultaneously recording heartbeats and "
        "opening, escalating, or auto-resolving incidents (Verbitski et al., 2017). Express Configuration enables "
        "Serverless v2 scaling from 0.0 to 4.0 ACUs with a 300-second auto-pause window and mandatory IAM "
        "database authentication, eliminating both idle compute waste and static database passwords on the EC2 "
        "instance (Amazon Web Services, 2026g). The primary trade-offs—accepted explicitly and documented for "
        "transparency—are a brief cold-wakeup latency (~10–20 seconds) on the first query after an auto-pause "
        "period and partial coupling to AWS's rds-db:connect IAM token flow, mitigated by keeping all SQL schema "
        "and query logic standard ANSI PostgreSQL via SQLAlchemy 2.0 (Opara-Martins, Sahandi and Tian, 2016)."
    ),
    (
        "For the software stack, Python 3.12 with FastAPI and Pydantic v2 was selected over heavier enterprise "
        "frameworks (such as Java Spring Boot or legacy SOAP/WCF stacks used in module tutorials) because FastAPI "
        "combines high-throughput asynchronous request handling (ASGI via Gunicorn/Uvicorn), strict type-checked "
        "JSON schema validation, and automatic OpenAPI 3.1 Swagger generation in minimal code (FastAPI, 2026; "
        "Fielding, 2000). A dependency-free HTML5/CSS3/JavaScript browser client was built alongside the API "
        "to demonstrate authentic client-to-service REST interaction without introducing heavy frontend build "
        "toolchains, while Git and GitHub (Kusal069/serverpulse-cloud) enforce reproducible version control."
    ),
]

REFERENCES_HARVARD = [
    "Amazon Web Services (2026a) Amazon Aurora User Guide: Working with Aurora PostgreSQL and Serverless v2. Available at: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.AuroraPostgreSQL.html (Accessed: 27 December 2026).",
    "Amazon Web Services (2026b) Amazon Compute Service Level Agreement. Available at: https://aws.amazon.com/compute/sla/ (Accessed: 27 December 2026).",
    "Amazon Web Services (2026c) Amazon RDS and Amazon Aurora Service Level Agreement. Available at: https://aws.amazon.com/rds/sla/ (Accessed: 27 December 2026).",
    "Amazon Web Services (2026d) AWS Elastic Beanstalk Developer Guide: Deploying Python Applications. Available at: https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/create-deploy-python-apps.html (Accessed: 27 December 2026).",
    "Amazon Web Services (2026e) Amazon EC2 On-Demand Pricing and Amazon Aurora Pricing. Available at: https://aws.amazon.com/rds/aurora/pricing/ (Accessed: 27 December 2026).",
    "Amazon Web Services (2026f) Shared Responsibility Model. Available at: https://aws.amazon.com/compliance/shared-responsibility-model/ (Accessed: 27 December 2026).",
    "Amazon Web Services (2026g) IAM Database Authentication for MariaDB, MySQL, and PostgreSQL. Available at: https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/UsingWithRDS.IAMDBAuth.html (Accessed: 27 December 2026).",
    "Armbrust, M., Fox, A., Griffith, R., Joseph, A.D., Katz, R., Konwinski, A., Lee, G., Patterson, D., Rabkin, A., Stoica, I. and Zaharia, M. (2010) 'A view of cloud computing', Communications of the ACM, 53(4), pp. 50–58. doi: 10.1145/1721654.1721672.",
    "Baldini, I., Castro, P., Chang, K., Cheng, P., Fink, S., Ishakian, V., Mitchell, N., Muthusamy, V., Rabbah, R., Slominski, A. and Suter, P. (2017) 'Serverless computing: current trends and open problems', in Chaudhary, S., Somani, G. and Buyya, R. (eds.) Research Advances in Cloud Computing. Singapore: Springer, pp. 1–20. doi: 10.1007/978-981-10-5026-8_1.",
    "Buyya, R., Yeo, C.S., Venugopal, S., Broberg, J. and Brandic, I. (2009) 'Cloud computing and emerging IT platforms: Vision, hype, and reality for delivering computing as the 5th utility', Future Generation Computer Systems, 25(6), pp. 599–616. doi: 10.1016/j.future.2008.12.001.",
    "FastAPI (2026) FastAPI Framework Documentation. Available at: https://fastapi.tiangolo.com/ (Accessed: 27 December 2026).",
    "Fielding, R.T. (2000) Architectural Styles and the Design of Network-based Software Architectures. PhD thesis. University of California, Irvine.",
    "Google Cloud (2026a) Service Level Agreements: Compute Engine, App Engine, Cloud Run, and Cloud SQL. Available at: https://cloud.google.com/terms/sla (Accessed: 27 December 2026).",
    "Google Cloud (2026b) Google Cloud Pricing: Compute Engine and Cloud SQL. Available at: https://cloud.google.com/sql/pricing (Accessed: 27 December 2026).",
    "Jonas, E., Schleier-Smith, J., Sreekanti, V., Tsai, C.C., Khandelwal, A., Pu, Q., Shankar, V., Carreira, J., Krauth, K., Yadwadkar, N., Gonzalez, J.E., Popa, R.A., Stoica, I. and Patterson, D.A. (2019) Cloud Programming Simplified: A Berkeley View on Serverless Computing. Technical Report UCB/EECS-2019-3. University of California, Berkeley.",
    "Marinescu, D.C. (2022) Cloud Computing: Theory and Practice. 3rd edn. Cambridge, MA: Morgan Kaufmann.",
    "Marston, S., Li, Z., Bandyopadhyay, S., Zhang, J. and Ghalsasi, A. (2011) 'Cloud computing — The business perspective', Decision Support Systems, 51(1), pp. 176–189. doi: 10.1016/j.dss.2010.12.006.",
    "Mell, P. and Grance, T. (2011) The NIST Definition of Cloud Computing. NIST Special Publication 800-145. Gaithersburg, MD: National Institute of Standards and Technology. doi: 10.6028/NIST.SP.800-145.",
    "Microsoft Azure (2026a) Service Level Agreements (SLA) Summary for Online Services. Available at: https://www.microsoft.com/licensing/docs/view/Service-Level-Agreements-SLA-for-Online-Services (Accessed: 27 December 2026).",
    "Microsoft Azure (2026b) App Service Pricing — Linux Plans. Available at: https://azure.microsoft.com/en-us/pricing/details/app-service/linux/ (Accessed: 27 December 2026).",
    "Opara-Martins, J., Sahandi, R. and Tian, F. (2016) 'Critical analysis of vendor lock-in and its impact on cloud computing migration: a business perspective', Journal of Cloud Computing, 5(4), pp. 1–18. doi: 10.1186/s13677-016-0054-z.",
    "Vaquero, L.M., Rodero-Merino, L., Caceres, J. and Lindner, M. (2009) 'A break in the clouds: towards a cloud definition', ACM SIGCOMM Computer Communication Review, 39(1), pp. 50–55. doi: 10.1145/1496091.1496100.",
    "Verbitski, A., Gupta, A., Saha, D., Brahmadesam, M., Gupta, K., Mittal, R., Krishnamurthy, S., Maurice, S., Kharatishvili, T. and Bao, X. (2017) 'Amazon Aurora: Design considerations for high throughput cloud-native relational databases', in Proceedings of the 2017 ACM International Conference on Management of Data (SIGMOD '17). Chicago, IL, 14–19 May. New York: ACM, pp. 1041–1052. doi: 10.1145/3035918.3056101.",
    "Zhang, Q., Cheng, L. and Boutaba, R. (2010) 'Cloud computing: state-of-the-art and research challenges', Journal of Internet Services and Applications, 1(1), pp. 7–18. doi: 10.1007/s13174-010-0007-6.",
]
