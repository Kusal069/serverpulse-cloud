"""Relational schema for ServerPulse Cloud (Amazon Aurora PostgreSQL)."""

from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Server(Base):
    """Registered cloud or on-premises server monitored by ServerPulse Cloud."""

    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hostname: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False)
    region: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    os_name: Mapped[str] = mapped_column(String(80), nullable=False)
    environment: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    vcpu_count: Mapped[int] = mapped_column(Integer, nullable=False)
    memory_gb: Mapped[float] = mapped_column(Float, nullable=False)
    disk_gb: Mapped[float] = mapped_column(Float, nullable=False)
    sla_target_pct: Mapped[float] = mapped_column(Float, nullable=False, default=99.9)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="UNKNOWN", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    snapshots: Mapped[list["MetricSnapshot"]] = relationship(
        back_populates="server",
        cascade="all, delete-orphan",
        order_by="desc(MetricSnapshot.recorded_at)",
    )
    incidents: Mapped[list["Incident"]] = relationship(
        back_populates="server",
        cascade="all, delete-orphan",
        order_by="desc(Incident.opened_at)",
    )


class MetricSnapshot(Base):
    """Time-series server telemetry heartbeat record."""

    __tablename__ = "metric_snapshots"
    __table_args__ = (Index("ix_snapshots_server_recorded", "server_id", "recorded_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    server_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cpu_pct: Mapped[float] = mapped_column(Float, nullable=False)
    memory_pct: Mapped[float] = mapped_column(Float, nullable=False)
    disk_pct: Mapped[float] = mapped_column(Float, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    evaluated_status: Mapped[str] = mapped_column(String(20), nullable=False)
    health_score: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    server: Mapped[Server] = relationship(back_populates="snapshots")


class Incident(Base):
    """Automated server health alert and resolution lifecycle record."""

    __tablename__ = "incidents"
    __table_args__ = (Index("ix_incidents_server_status", "server_id", "status"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    server_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="OPEN", index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    trigger_metric: Mapped[str] = mapped_column(String(40), nullable=False)
    trigger_value: Mapped[float] = mapped_column(Float, nullable=False)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    server: Mapped[Server] = relationship(back_populates="incidents")
