"""Core telemetry evaluation, health scoring, and SLA compliance analytics engine."""

from dataclasses import dataclass

from app.config import settings
from app.models import Incident, MetricSnapshot, Server
from app.schemas import SlaReportOut, TelemetryCreate


MINUTES_PER_30_DAY_MONTH = 43200.0


@dataclass(frozen=True)
class EvaluationResult:
    evaluated_status: str  # HEALTHY | DEGRADED | CRITICAL
    health_score: float  # 0.0 - 100.0
    breaches: list[str]
    primary_metric: str | None
    primary_value: float | None
    incident_severity: str | None  # WARNING | CRITICAL | None


def evaluate_telemetry(payload: TelemetryCreate) -> EvaluationResult:
    """Evaluate a server heartbeat against threshold policies and compute a 0-100 health score."""
    breaches: list[str] = []
    severity_rank = 0  # 0=HEALTHY, 1=DEGRADED(WARNING), 2=CRITICAL
    primary_metric: str | None = None
    primary_value: float | None = None

    def record_breach(rank: int, metric: str, value: float, message: str) -> None:
        nonlocal severity_rank, primary_metric, primary_value
        breaches.append(message)
        if rank > severity_rank:
            severity_rank = rank
            primary_metric = metric
            primary_value = value

    # 1. HTTP availability check (highest operational priority)
    if payload.http_status >= 500:
        record_breach(2, "http_status", float(payload.http_status), f"HTTP 5xx error ({payload.http_status})")
    elif payload.http_status >= 400:
        record_breach(1, "http_status", float(payload.http_status), f"HTTP 4xx client error ({payload.http_status})")

    # 2. CPU utilisation check
    if payload.cpu_pct >= settings.cpu_crit_pct:
        record_breach(2, "cpu_pct", payload.cpu_pct, f"Critical CPU utilisation ({payload.cpu_pct:.1f}%)")
    elif payload.cpu_pct >= settings.cpu_warn_pct:
        record_breach(1, "cpu_pct", payload.cpu_pct, f"Elevated CPU utilisation ({payload.cpu_pct:.1f}%)")

    # 3. Memory utilisation check
    if payload.memory_pct >= settings.mem_crit_pct:
        record_breach(2, "memory_pct", payload.memory_pct, f"Critical memory pressure ({payload.memory_pct:.1f}%)")
    elif payload.memory_pct >= settings.mem_warn_pct:
        record_breach(1, "memory_pct", payload.memory_pct, f"High memory utilisation ({payload.memory_pct:.1f}%)")

    # 4. Disk utilisation check
    if payload.disk_pct >= settings.disk_crit_pct:
        record_breach(2, "disk_pct", payload.disk_pct, f"Critical disk saturation ({payload.disk_pct:.1f}%)")
    elif payload.disk_pct >= settings.disk_warn_pct:
        record_breach(1, "disk_pct", payload.disk_pct, f"High disk usage ({payload.disk_pct:.1f}%)")

    # 5. Response latency check
    if payload.latency_ms >= settings.latency_crit_ms:
        record_breach(2, "latency_ms", payload.latency_ms, f"Critical latency spike ({payload.latency_ms:.0f} ms)")
    elif payload.latency_ms >= settings.latency_warn_ms:
        record_breach(1, "latency_ms", payload.latency_ms, f"Elevated response latency ({payload.latency_ms:.0f} ms)")

    # Composite weighted penalty score (0-100)
    cpu_penalty = payload.cpu_pct * 0.30
    mem_penalty = payload.memory_pct * 0.25
    disk_penalty = payload.disk_pct * 0.15
    latency_ratio = min(payload.latency_ms / settings.latency_crit_ms, 1.0)
    latency_penalty = latency_ratio * 20.0
    http_penalty = 35.0 if payload.http_status >= 500 else (15.0 if payload.http_status >= 400 else 0.0)

    health_score = round(max(0.0, min(100.0, 100.0 - (cpu_penalty + mem_penalty + disk_penalty + latency_penalty + http_penalty))), 1)

    if severity_rank == 2:
        status = "CRITICAL"
        inc_severity = "CRITICAL"
    elif severity_rank == 1:
        status = "DEGRADED"
        inc_severity = "WARNING"
    else:
        status = "HEALTHY"
        inc_severity = None

    return EvaluationResult(
        evaluated_status=status,
        health_score=health_score,
        breaches=breaches,
        primary_metric=primary_metric,
        primary_value=primary_value,
        incident_severity=inc_severity,
    )


def calculate_sla_report(
    server: Server,
    snapshots: list[MetricSnapshot],
    incidents: list[Incident],
) -> SlaReportOut:
    """Compute observed SLA availability, monthly error budget, and aggregate metrics."""
    monthly_budget = round(MINUTES_PER_30_DAY_MONTH * (1.0 - (server.sla_target_pct / 100.0)), 2)
    total = len(snapshots)
    open_inc_count = sum(1 for inc in incidents if inc.status == "OPEN")

    if total == 0:
        return SlaReportOut(
            server_id=server.id,
            hostname=server.hostname,
            sla_target_pct=server.sla_target_pct,
            monthly_error_budget_minutes=monthly_budget,
            total_heartbeats=0,
            healthy_heartbeats=0,
            degraded_heartbeats=0,
            critical_heartbeats=0,
            observed_availability_pct=100.0,
            sla_compliance_status="INSUFFICIENT_DATA",
            avg_health_score=0.0,
            avg_cpu_pct=0.0,
            avg_memory_pct=0.0,
            avg_disk_pct=0.0,
            avg_latency_ms=0.0,
            peak_latency_ms=0.0,
            total_incidents=len(incidents),
            open_incidents=open_inc_count,
        )

    healthy = sum(1 for s in snapshots if s.evaluated_status == "HEALTHY")
    degraded = sum(1 for s in snapshots if s.evaluated_status == "DEGRADED")
    critical = sum(1 for s in snapshots if s.evaluated_status == "CRITICAL")

    # Availability counts non-CRITICAL heartbeats (HEALTHY + DEGRADED) as available service responses
    observed_availability = round(((healthy + degraded) / total) * 100.0, 3)

    if observed_availability < server.sla_target_pct:
        compliance = "BREACHED"
    elif degraded > 0 or open_inc_count > 0:
        compliance = "AT_RISK"
    else:
        compliance = "COMPLIANT"

    return SlaReportOut(
        server_id=server.id,
        hostname=server.hostname,
        sla_target_pct=server.sla_target_pct,
        monthly_error_budget_minutes=monthly_budget,
        total_heartbeats=total,
        healthy_heartbeats=healthy,
        degraded_heartbeats=degraded,
        critical_heartbeats=critical,
        observed_availability_pct=observed_availability,
        sla_compliance_status=compliance,
        avg_health_score=round(sum(s.health_score for s in snapshots) / total, 1),
        avg_cpu_pct=round(sum(s.cpu_pct for s in snapshots) / total, 1),
        avg_memory_pct=round(sum(s.memory_pct for s in snapshots) / total, 1),
        avg_disk_pct=round(sum(s.disk_pct for s in snapshots) / total, 1),
        avg_latency_ms=round(sum(s.latency_ms for s in snapshots) / total, 1),
        peak_latency_ms=round(max(s.latency_ms for s in snapshots), 1),
        total_incidents=len(incidents),
        open_incidents=open_inc_count,
    )
