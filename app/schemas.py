"""Pydantic v2 request and response schemas for ServerPulse Cloud."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


EnvironmentType = Literal["production", "staging", "development"]
ServerStatusType = Literal["HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN"]
IncidentSeverityType = Literal["WARNING", "CRITICAL"]
IncidentStatusType = Literal["OPEN", "RESOLVED"]


class ServerCreate(BaseModel):
    hostname: str = Field(
        ...,
        min_length=3,
        max_length=120,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9.-]{1,118}[a-zA-Z0-9]$",
        examples=["web-prod-syd-01"],
    )
    ip_address: str = Field(..., min_length=7, max_length=64, examples=["10.0.1.24"])
    region: str = Field(..., min_length=2, max_length=40, examples=["ap-southeast-2"])
    os_name: str = Field(..., min_length=2, max_length=80, examples=["Amazon Linux 2023"])
    environment: EnvironmentType = "production"
    vcpu_count: int = Field(..., ge=1, le=192, examples=[4])
    memory_gb: float = Field(..., gt=0.25, le=4096.0, examples=[16.0])
    disk_gb: float = Field(..., gt=5.0, le=65536.0, examples=[100.0])
    sla_target_pct: float = Field(default=99.9, ge=90.0, le=99.999, examples=[99.95])


class ServerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hostname: str
    ip_address: str
    region: str
    os_name: str
    environment: str
    vcpu_count: int
    memory_gb: float
    disk_gb: float
    sla_target_pct: float
    status: str
    created_at: datetime
    last_heartbeat_at: datetime | None


class TelemetryCreate(BaseModel):
    cpu_pct: float = Field(..., ge=0.0, le=100.0, examples=[42.5])
    memory_pct: float = Field(..., ge=0.0, le=100.0, examples=[61.0])
    disk_pct: float = Field(..., ge=0.0, le=100.0, examples=[55.2])
    latency_ms: float = Field(..., ge=0.0, le=60000.0, examples=[118.4])
    http_status: int = Field(default=200, ge=100, le=599, examples=[200])
    auto_resolve: bool = Field(
        default=True,
        description="Automatically resolve open incidents when server returns to HEALTHY",
    )


class MetricSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    server_id: int
    cpu_pct: float
    memory_pct: float
    disk_pct: float
    latency_ms: float
    http_status: int
    evaluated_status: str
    health_score: float
    recorded_at: datetime


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    server_id: int
    server_hostname: str | None = None
    severity: str
    status: str
    title: str
    trigger_metric: str
    trigger_value: float
    resolution_note: str | None
    opened_at: datetime
    resolved_at: datetime | None


class IncidentResolveRequest(BaseModel):
    resolution_note: str = Field(..., min_length=3, max_length=500, examples=["Scaled worker pool and cleared queue"])


class TelemetryIngestResponse(BaseModel):
    server_id: int
    hostname: str
    evaluated_status: str
    health_score: float
    breaches: list[str]
    snapshot: MetricSnapshotOut
    incident_action: str
    active_incident: IncidentOut | None = None


class ServerDetailOut(BaseModel):
    server: ServerOut
    recent_snapshots: list[MetricSnapshotOut]
    open_incidents: list[IncidentOut]


class SlaReportOut(BaseModel):
    server_id: int
    hostname: str
    sla_target_pct: float
    monthly_error_budget_minutes: float
    total_heartbeats: int
    healthy_heartbeats: int
    degraded_heartbeats: int
    critical_heartbeats: int
    observed_availability_pct: float
    sla_compliance_status: Literal["COMPLIANT", "AT_RISK", "BREACHED", "INSUFFICIENT_DATA"]
    avg_health_score: float
    avg_cpu_pct: float
    avg_memory_pct: float
    avg_disk_pct: float
    avg_latency_ms: float
    peak_latency_ms: float
    total_incidents: int
    open_incidents: int


class FleetSummaryOut(BaseModel):
    total_servers: int
    healthy_servers: int
    degraded_servers: int
    critical_servers: int
    unknown_servers: int
    open_incidents: int
    resolved_incidents: int
    total_heartbeats: int
    average_health_score: float
    sla_compliant_servers: int
    sla_compliance_rate_pct: float


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    database_connected: bool
    database_engine: str
    database_latency_ms: float
    host_name: str
    registered_servers: int
    timestamp_utc: datetime
