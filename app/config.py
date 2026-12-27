"""Application configuration with Amazon Aurora PostgreSQL and local SQLite fallback."""

from urllib.parse import quote_plus
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ServerPulse Cloud"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Direct database URL (overrides Aurora components when explicitly set)
    database_url: str | None = None

    # Amazon Aurora PostgreSQL connection parameters (injected by AWS Elastic Beanstalk)
    aurora_host: str | None = None
    aurora_port: int = 5432
    aurora_db: str = "serverpulse"
    aurora_user: str | None = None
    aurora_password: str | None = None
    aurora_sslmode: str = "require"

    # Alerting threshold rules
    cpu_warn_pct: float = 75.0
    cpu_crit_pct: float = 90.0
    mem_warn_pct: float = 80.0
    mem_crit_pct: float = 92.0
    disk_warn_pct: float = 80.0
    disk_crit_pct: float = 95.0
    latency_warn_ms: float = 500.0
    latency_crit_ms: float = 1500.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.aurora_host and self.aurora_user and self.aurora_password:
            user = quote_plus(self.aurora_user)
            password = quote_plus(self.aurora_password)
            return (
                f"postgresql+psycopg2://{user}:{password}"
                f"@{self.aurora_host}:{self.aurora_port}/{self.aurora_db}"
                f"?sslmode={self.aurora_sslmode}"
            )
        return "sqlite:///./serverpulse_local.db"

    @property
    def database_engine_label(self) -> str:
        url = self.resolved_database_url
        if url.startswith("postgresql"):
            if self.aurora_host and "rds.amazonaws.com" in self.aurora_host:
                return "Amazon Aurora PostgreSQL"
            return "PostgreSQL"
        return "SQLite (Local Development)"


settings = Settings()
