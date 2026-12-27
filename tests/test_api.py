"""End-to-end REST API integration tests for ServerPulse Cloud."""


SAMPLE_SERVER = {
    "hostname": "web-prod-syd-01",
    "ip_address": "10.0.1.14",
    "region": "ap-southeast-2",
    "os_name": "Amazon Linux 2023",
    "environment": "production",
    "vcpu_count": 4,
    "memory_gb": 16.0,
    "disk_gb": 100.0,
    "sla_target_pct": 99.95,
}


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database_connected"] is True
    assert body["registered_servers"] == 0


def test_dashboard_html_served(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "ServerPulse Cloud" in resp.text
    assert "/static/app.js" in resp.text


def test_register_server_and_duplicate_conflict(client):
    r1 = client.post("/api/v1/servers", json=SAMPLE_SERVER)
    assert r1.status_code == 201
    created = r1.json()
    assert created["hostname"] == "web-prod-syd-01"
    assert created["status"] == "UNKNOWN"

    # Duplicate hostname must fail with 409 Conflict
    r2 = client.post("/api/v1/servers", json=SAMPLE_SERVER)
    assert r2.status_code == 409


def test_validation_error_out_of_range_cpu(client):
    srv = client.post("/api/v1/servers", json=SAMPLE_SERVER).json()
    bad_telemetry = {
        "cpu_pct": 145.0,
        "memory_pct": 50.0,
        "disk_pct": 40.0,
        "latency_ms": 100.0,
        "http_status": 200,
    }
    resp = client.post(f"/api/v1/servers/{srv['id']}/telemetry", json=bad_telemetry)
    assert resp.status_code == 422


def test_telemetry_incident_lifecycle_open_escalate_auto_resolve(client):
    srv = client.post("/api/v1/servers", json=SAMPLE_SERVER).json()
    sid = srv["id"]

    # 1. Warning telemetry opens a WARNING incident
    r_warn = client.post(
        f"/api/v1/servers/{sid}/telemetry",
        json={"cpu_pct": 80.5, "memory_pct": 60.0, "disk_pct": 50.0, "latency_ms": 600.0, "http_status": 200},
    )
    assert r_warn.status_code == 201
    b_warn = r_warn.json()
    assert b_warn["evaluated_status"] == "DEGRADED"
    assert b_warn["incident_action"] == "opened"
    assert b_warn["active_incident"]["severity"] == "WARNING"

    # 2. Critical telemetry escalates the same open incident to CRITICAL
    r_crit = client.post(
        f"/api/v1/servers/{sid}/telemetry",
        json={"cpu_pct": 95.0, "memory_pct": 93.0, "disk_pct": 52.0, "latency_ms": 1900.0, "http_status": 503},
    )
    assert r_crit.status_code == 201
    b_crit = r_crit.json()
    assert b_crit["evaluated_status"] == "CRITICAL"
    assert b_crit["incident_action"] == "escalated"
    assert b_crit["active_incident"]["severity"] == "CRITICAL"

    # 3. Healthy telemetry auto-resolves the open incident
    r_ok = client.post(
        f"/api/v1/servers/{sid}/telemetry",
        json={"cpu_pct": 30.0, "memory_pct": 45.0, "disk_pct": 52.0, "latency_ms": 95.0, "http_status": 200, "auto_resolve": True},
    )
    assert r_ok.status_code == 201
    b_ok = r_ok.json()
    assert b_ok["evaluated_status"] == "HEALTHY"
    assert b_ok["incident_action"] == "auto_resolved"
    assert b_ok["active_incident"] is None

    # Verify SLA report reflects the historical critical breach
    r_sla = client.get(f"/api/v1/servers/{sid}/sla")
    assert r_sla.status_code == 200
    sla = r_sla.json()
    assert sla["total_heartbeats"] == 3
    assert sla["critical_heartbeats"] == 1
    assert sla["sla_compliance_status"] == "BREACHED"


def test_manual_incident_resolution_and_double_resolve_conflict(client):
    srv = client.post("/api/v1/servers", json=SAMPLE_SERVER).json()
    r = client.post(
        f"/api/v1/servers/{srv['id']}/telemetry",
        json={"cpu_pct": 96.0, "memory_pct": 70.0, "disk_pct": 50.0, "latency_ms": 200.0, "http_status": 200},
    )
    inc_id = r.json()["active_incident"]["id"]

    r_res = client.patch(
        f"/api/v1/incidents/{inc_id}/resolve",
        json={"resolution_note": "Restarted runaway background worker"},
    )
    assert r_res.status_code == 200
    assert r_res.json()["status"] == "RESOLVED"

    # Resolving again returns 409 Conflict
    r_dup = client.patch(
        f"/api/v1/incidents/{inc_id}/resolve",
        json={"resolution_note": "Duplicate attempt"},
    )
    assert r_dup.status_code == 409


def test_seed_demo_fleet_and_summary(client):
    r1 = client.post("/api/v1/demo/seed")
    assert r1.status_code == 200
    assert r1.json()["servers_created"] == 4

    # Idempotent second call
    r2 = client.post("/api/v1/demo/seed")
    assert r2.status_code == 200
    assert r2.json()["servers_created"] == 0

    summary = client.get("/api/v1/fleet/summary").json()
    assert summary["total_servers"] == 4
    assert summary["total_heartbeats"] == 6
    assert summary["open_incidents"] == 1


def test_filter_and_delete_server_cascades(client):
    client.post("/api/v1/demo/seed")
    prod = client.get("/api/v1/servers?environment=production").json()
    assert len(prod) == 3

    target_id = prod[0]["id"]
    detail = client.get(f"/api/v1/servers/{target_id}")
    assert detail.status_code == 200
    assert len(detail.json()["recent_snapshots"]) >= 1

    del_resp = client.delete(f"/api/v1/servers/{target_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/api/v1/servers/{target_id}").status_code == 404


def test_not_found_endpoints(client):
    assert client.get("/api/v1/servers/9999").status_code == 404
    assert client.get("/api/v1/servers/9999/sla").status_code == 404
    assert client.post(
        "/api/v1/servers/9999/telemetry",
        json={"cpu_pct": 10, "memory_pct": 10, "disk_pct": 10, "latency_ms": 50, "http_status": 200},
    ).status_code == 404
