"""REST API endpoints for ServerPulse Cloud."""

import socket
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import check_db_health, get_db
from app.engine import calculate_sla_report, evaluate_telemetry
from app.models import Incident, MetricSnapshot, Server, utc_now
from app.schemas import (
    FleetSummaryOut,
    HealthOut,
    IncidentOut,
    IncidentResolveRequest,
    MetricSnapshotOut,
    ServerCreate,
    ServerDetailOut,
    ServerOut,
    SlaReportOut,
    TelemetryCreate,
    TelemetryIngestResponse,
)

router = APIRouter(prefix="/api/v1", tags=["ServerPulse API v1"])


def _incident_to_schema(inc: Incident, hostname: str | None = None) -> IncidentOut:
    return IncidentOut(
        id=inc.id,
        server_id=inc.server_id,
        server_hostname=hostname or (inc.server.hostname if inc.server else None),
        severity=inc.severity,
        status=inc.status,
        title=inc.title,
        trigger_metric=inc.trigger_metric,
        trigger_value=inc.trigger_value,
        resolution_note=inc.resolution_note,
        opened_at=inc.opened_at,
        resolved_at=inc.resolved_at,
    )


@router.get("/health", response_model=HealthOut, summary="Service and Aurora database health check")
def health_check(db: Session = Depends(get_db)) -> HealthOut:
    ok, latency_ms, engine_label = check_db_health(db)
    server_count = db.scalar(select(func.count(Server.id))) if ok else 0
    return HealthOut(
        status="ok" if ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        database_connected=ok,
        database_engine=engine_label,
        database_latency_ms=latency_ms,
        host_name=socket.gethostname(),
        registered_servers=int(server_count or 0),
        timestamp_utc=datetime.now(timezone.utc),
    )


@router.post(
    "/servers",
    response_model=ServerOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new server in the fleet",
)
def register_server(payload: ServerCreate, db: Session = Depends(get_db)) -> ServerOut:
    server = Server(
        hostname=payload.hostname.strip().lower(),
        ip_address=payload.ip_address.strip(),
        region=payload.region.strip().lower(),
        os_name=payload.os_name.strip(),
        environment=payload.environment,
        vcpu_count=payload.vcpu_count,
        memory_gb=payload.memory_gb,
        disk_gb=payload.disk_gb,
        sla_target_pct=payload.sla_target_pct,
        status="UNKNOWN",
    )
    db.add(server)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Server with hostname '{server.hostname}' is already registered.",
        )
    db.refresh(server)
    return ServerOut.model_validate(server)


@router.get("/servers", response_model=list[ServerOut], summary="List all registered servers")
def list_servers(
    environment: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    region: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ServerOut]:
    stmt = select(Server).order_by(Server.id.asc())
    if environment:
        stmt = stmt.where(Server.environment == environment.lower())
    if status_filter:
        stmt = stmt.where(Server.status == status_filter.upper())
    if region:
        stmt = stmt.where(Server.region == region.lower())
    rows = db.scalars(stmt).all()
    return [ServerOut.model_validate(r) for r in rows]


@router.get("/servers/{server_id}", response_model=ServerDetailOut, summary="Inspect a server, recent metrics, and open incidents")
def get_server_detail(server_id: int, db: Session = Depends(get_db)) -> ServerDetailOut:
    server = db.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found.")

    snapshots = db.scalars(
        select(MetricSnapshot)
        .where(MetricSnapshot.server_id == server_id)
        .order_by(MetricSnapshot.recorded_at.desc(), MetricSnapshot.id.desc())
        .limit(20)
    ).all()
    open_incidents = db.scalars(
        select(Incident)
        .where(Incident.server_id == server_id, Incident.status == "OPEN")
        .order_by(Incident.opened_at.desc())
    ).all()

    return ServerDetailOut(
        server=ServerOut.model_validate(server),
        recent_snapshots=[MetricSnapshotOut.model_validate(s) for s in snapshots],
        open_incidents=[_incident_to_schema(inc, server.hostname) for inc in open_incidents],
    )


@router.delete("/servers/{server_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Decommission a server and cascade its records")
def delete_server(server_id: int, db: Session = Depends(get_db)) -> None:
    server = db.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found.")
    db.delete(server)
    db.commit()


@router.post(
    "/servers/{server_id}/telemetry",
    response_model=TelemetryIngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a server telemetry heartbeat and evaluate alert policies",
)
def ingest_telemetry(
    server_id: int,
    payload: TelemetryCreate,
    db: Session = Depends(get_db),
) -> TelemetryIngestResponse:
    server = db.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found.")

    now = utc_now()
    evaluation = evaluate_telemetry(payload)

    snapshot = MetricSnapshot(
        server_id=server.id,
        cpu_pct=payload.cpu_pct,
        memory_pct=payload.memory_pct,
        disk_pct=payload.disk_pct,
        latency_ms=payload.latency_ms,
        http_status=payload.http_status,
        evaluated_status=evaluation.evaluated_status,
        health_score=evaluation.health_score,
        recorded_at=now,
    )
    db.add(snapshot)
    server.status = evaluation.evaluated_status
    server.last_heartbeat_at = now

    open_incident = db.scalars(
        select(Incident)
        .where(Incident.server_id == server.id, Incident.status == "OPEN")
        .order_by(Incident.opened_at.desc())
        .limit(1)
    ).first()

    incident_action = "none"
    active_incident_obj: Incident | None = open_incident

    if evaluation.incident_severity is not None:
        title = "; ".join(evaluation.breaches[:2])
        if open_incident is None:
            new_inc = Incident(
                server_id=server.id,
                severity=evaluation.incident_severity,
                status="OPEN",
                title=title,
                trigger_metric=evaluation.primary_metric or "unknown",
                trigger_value=evaluation.primary_value or 0.0,
                opened_at=now,
            )
            db.add(new_inc)
            active_incident_obj = new_inc
            incident_action = "opened"
        elif open_incident.severity == "WARNING" and evaluation.incident_severity == "CRITICAL":
            open_incident.severity = "CRITICAL"
            open_incident.title = title
            open_incident.trigger_metric = evaluation.primary_metric or open_incident.trigger_metric
            open_incident.trigger_value = evaluation.primary_value or open_incident.trigger_value
            active_incident_obj = open_incident
            incident_action = "escalated"
        else:
            incident_action = "persisted"
    elif open_incident is not None and payload.auto_resolve:
        open_incident.status = "RESOLVED"
        open_incident.resolved_at = now
        open_incident.resolution_note = "Auto-resolved upon healthy telemetry heartbeat."
        active_incident_obj = None
        incident_action = "auto_resolved"

    db.commit()
    db.refresh(snapshot)
    if active_incident_obj is not None:
        db.refresh(active_incident_obj)

    return TelemetryIngestResponse(
        server_id=server.id,
        hostname=server.hostname,
        evaluated_status=evaluation.evaluated_status,
        health_score=evaluation.health_score,
        breaches=evaluation.breaches,
        snapshot=MetricSnapshotOut.model_validate(snapshot),
        incident_action=incident_action,
        active_incident=_incident_to_schema(active_incident_obj, server.hostname) if active_incident_obj else None,
    )


@router.get("/servers/{server_id}/sla", response_model=SlaReportOut, summary="Compute SLA availability and performance report for a server")
def get_server_sla(server_id: int, db: Session = Depends(get_db)) -> SlaReportOut:
    server = db.get(Server, server_id)
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Server not found.")

    snapshots = db.scalars(select(MetricSnapshot).where(MetricSnapshot.server_id == server_id)).all()
    incidents = db.scalars(select(Incident).where(Incident.server_id == server_id)).all()
    return calculate_sla_report(server, list(snapshots), list(incidents))


@router.get("/incidents", response_model=list[IncidentOut], summary="List server incidents")
def list_incidents(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[IncidentOut]:
    stmt = select(Incident).order_by(Incident.opened_at.desc(), Incident.id.desc())
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter.upper())
    if severity:
        stmt = stmt.where(Incident.severity == severity.upper())
    incidents = db.scalars(stmt).all()
    return [_incident_to_schema(inc) for inc in incidents]


@router.patch("/incidents/{incident_id}/resolve", response_model=IncidentOut, summary="Manually resolve an open incident")
def resolve_incident(
    incident_id: int,
    payload: IncidentResolveRequest,
    db: Session = Depends(get_db),
) -> IncidentOut:
    inc = db.get(Incident, incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    if inc.status == "RESOLVED":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Incident is already resolved.")

    inc.status = "RESOLVED"
    inc.resolution_note = payload.resolution_note.strip()
    inc.resolved_at = utc_now()
    db.commit()
    db.refresh(inc)
    return _incident_to_schema(inc)


@router.get("/fleet/summary", response_model=FleetSummaryOut, summary="Aggregate fleet-wide health and SLA metrics")
def fleet_summary(db: Session = Depends(get_db)) -> FleetSummaryOut:
    servers = db.scalars(select(Server)).all()
    incidents = db.scalars(select(Incident)).all()
    total_heartbeats = int(db.scalar(select(func.count(MetricSnapshot.id))) or 0)
    avg_score = db.scalar(select(func.avg(MetricSnapshot.health_score)))

    compliant_count = 0
    evaluated_servers = 0
    for srv in servers:
        srv_snaps = db.scalars(select(MetricSnapshot).where(MetricSnapshot.server_id == srv.id)).all()
        srv_incs = [i for i in incidents if i.server_id == srv.id]
        report = calculate_sla_report(srv, list(srv_snaps), srv_incs)
        if report.sla_compliance_status != "INSUFFICIENT_DATA":
            evaluated_servers += 1
            if report.sla_compliance_status == "COMPLIANT":
                compliant_count += 1

    compliance_rate = round((compliant_count / evaluated_servers) * 100.0, 1) if evaluated_servers else 100.0

    return FleetSummaryOut(
        total_servers=len(servers),
        healthy_servers=sum(1 for s in servers if s.status == "HEALTHY"),
        degraded_servers=sum(1 for s in servers if s.status == "DEGRADED"),
        critical_servers=sum(1 for s in servers if s.status == "CRITICAL"),
        unknown_servers=sum(1 for s in servers if s.status == "UNKNOWN"),
        open_incidents=sum(1 for i in incidents if i.status == "OPEN"),
        resolved_incidents=sum(1 for i in incidents if i.status == "RESOLVED"),
        total_heartbeats=total_heartbeats,
        average_health_score=round(float(avg_score), 1) if avg_score is not None else 0.0,
        sla_compliant_servers=compliant_count,
        sla_compliance_rate_pct=compliance_rate,
    )


@router.post("/demo/seed", summary="Seed realistic demonstration cloud servers and telemetry (idempotent)")
def seed_demo_fleet(db: Session = Depends(get_db)) -> dict[str, int | str]:
    existing = int(db.scalar(select(func.count(Server.id))) or 0)
    if existing > 0:
        return {"message": "Fleet already contains registered servers.", "servers_created": 0, "total_servers": existing}

    demo_servers = [
        ServerCreate(
            hostname="web-prod-syd-01",
            ip_address="10.0.1.14",
            region="ap-southeast-2",
            os_name="Amazon Linux 2023",
            environment="production",
            vcpu_count=4,
            memory_gb=16.0,
            disk_gb=100.0,
            sla_target_pct=99.95,
        ),
        ServerCreate(
            hostname="api-prod-syd-02",
            ip_address="10.0.1.28",
            region="ap-southeast-2",
            os_name="Ubuntu 24.04 LTS",
            environment="production",
            vcpu_count=8,
            memory_gb=32.0,
            disk_gb=250.0,
            sla_target_pct=99.99,
        ),
        ServerCreate(
            hostname="worker-stg-syd-01",
            ip_address="10.0.2.19",
            region="ap-southeast-2",
            os_name="Amazon Linux 2023",
            environment="staging",
            vcpu_count=2,
            memory_gb=8.0,
            disk_gb=80.0,
            sla_target_pct=99.5,
        ),
        ServerCreate(
            hostname="edge-prod-lon-01",
            ip_address="10.1.4.42",
            region="eu-west-2",
            os_name="Debian 12",
            environment="production",
            vcpu_count=4,
            memory_gb=16.0,
            disk_gb=120.0,
            sla_target_pct=99.9,
        ),
    ]

    created = []
    for spec in demo_servers:
        srv = register_server(spec, db)
        created.append(srv)

    # Seed realistic initial telemetry heartbeats
    telemetry_plan = [
        (created[0].id, TelemetryCreate(cpu_pct=34.2, memory_pct=52.0, disk_pct=41.5, latency_ms=92.0, http_status=200)),
        (created[0].id, TelemetryCreate(cpu_pct=38.6, memory_pct=54.4, disk_pct=41.6, latency_ms=105.0, http_status=200)),
        (created[1].id, TelemetryCreate(cpu_pct=44.0, memory_pct=63.5, disk_pct=58.0, latency_ms=138.0, http_status=200)),
        (created[1].id, TelemetryCreate(cpu_pct=81.4, memory_pct=78.0, disk_pct=58.2, latency_ms=640.0, http_status=200)),
        (created[2].id, TelemetryCreate(cpu_pct=27.5, memory_pct=46.0, disk_pct=36.0, latency_ms=84.0, http_status=200)),
        (created[3].id, TelemetryCreate(cpu_pct=51.0, memory_pct=60.5, disk_pct=49.0, latency_ms=145.0, http_status=200)),
    ]
    for srv_id, payload in telemetry_plan:
        ingest_telemetry(srv_id, payload, db)

    return {
        "message": "Seeded demonstration fleet with telemetry and SLA baselines.",
        "servers_created": len(created),
        "total_servers": len(created),
    }
