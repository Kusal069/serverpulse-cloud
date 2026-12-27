"""Unit tests for the telemetry evaluation and SLA calculation engine."""

from app.engine import calculate_sla_report, evaluate_telemetry
from app.models import Incident, MetricSnapshot, Server
from app.schemas import TelemetryCreate


def test_evaluate_healthy_telemetry():
    payload = TelemetryCreate(cpu_pct=30.0, memory_pct=45.0, disk_pct=40.0, latency_ms=100.0, http_status=200)
    res = evaluate_telemetry(payload)
    assert res.evaluated_status == "HEALTHY"
    assert res.incident_severity is None
    assert res.breaches == []
    assert 70.0 <= res.health_score <= 100.0


def test_evaluate_degraded_warning_telemetry():
    payload = TelemetryCreate(cpu_pct=82.0, memory_pct=60.0, disk_pct=50.0, latency_ms=650.0, http_status=200)
    res = evaluate_telemetry(payload)
    assert res.evaluated_status == "DEGRADED"
    assert res.incident_severity == "WARNING"
    assert len(res.breaches) == 2
    assert res.primary_metric == "cpu_pct"


def test_evaluate_critical_http_503_and_cpu():
    payload = TelemetryCreate(cpu_pct=96.0, memory_pct=94.0, disk_pct=70.0, latency_ms=2200.0, http_status=503)
    res = evaluate_telemetry(payload)
    assert res.evaluated_status == "CRITICAL"
    assert res.incident_severity == "CRITICAL"
    assert res.primary_metric == "http_status"
    assert res.health_score < 20.0


def test_calculate_sla_report_error_budget_and_breach():
    srv = Server(
        id=1,
        hostname="api-prod-01",
        ip_address="10.0.0.10",
        region="ap-southeast-2",
        os_name="Amazon Linux 2023",
        environment="production",
        vcpu_count=4,
        memory_gb=16.0,
        disk_gb=100.0,
        sla_target_pct=99.9,
        status="CRITICAL",
    )
    snapshots = [
        MetricSnapshot(server_id=1, cpu_pct=35, memory_pct=50, disk_pct=40, latency_ms=100, http_status=200, evaluated_status="HEALTHY", health_score=75.0),
        MetricSnapshot(server_id=1, cpu_pct=40, memory_pct=52, disk_pct=40, latency_ms=120, http_status=200, evaluated_status="HEALTHY", health_score=72.0),
        MetricSnapshot(server_id=1, cpu_pct=95, memory_pct=93, disk_pct=40, latency_ms=1900, http_status=503, evaluated_status="CRITICAL", health_score=8.0),
    ]
    incidents = [
        Incident(server_id=1, severity="CRITICAL", status="OPEN", title="HTTP 503", trigger_metric="http_status", trigger_value=503.0),
    ]
    report = calculate_sla_report(srv, snapshots, incidents)
    assert report.monthly_error_budget_minutes == 43.2
    assert report.observed_availability_pct == 66.667
    assert report.sla_compliance_status == "BREACHED"
    assert report.peak_latency_ms == 1900.0
    assert report.open_incidents == 1


def test_calculate_sla_insufficient_data():
    srv = Server(
        id=2,
        hostname="empty-01",
        ip_address="10.0.0.11",
        region="us-east-1",
        os_name="Ubuntu 24.04",
        environment="staging",
        vcpu_count=2,
        memory_gb=8.0,
        disk_gb=50.0,
        sla_target_pct=99.95,
        status="UNKNOWN",
    )
    report = calculate_sla_report(srv, [], [])
    assert report.sla_compliance_status == "INSUFFICIENT_DATA"
    assert report.monthly_error_budget_minutes == 21.6
