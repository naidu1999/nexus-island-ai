import os, tempfile, pytest
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    d = tempfile.mkdtemp()
    os.environ["NEXUS_DATA_DIR"] = d
    # reload module fresh
    import importlib, sys
    # remove cached
    for m in list(sys.modules):
        if m.startswith("app."):
            del sys.modules[m]
    import app.main as mainmod
    importlib.reload(mainmod)
    client = TestClient(mainmod.app)
    client.__enter__()
    return client

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_permissions_default_false(client):
    r = client.get("/permissions")
    assert r.status_code == 200
    assert all(v is False for v in r.json()["permissions"].values())

def test_permission_set_and_get(client):
    r = client.post("/permissions", json={"id": "screen-capture", "value": True})
    assert r.status_code == 200
    assert r.json()["permissions"]["screen-capture"] is True
    r2 = client.get("/permissions")
    assert r2.json()["permissions"]["screen-capture"] is True

def test_permission_unknown(client):
    r = client.post("/permissions", json={"id": "nope", "value": True})
    assert r.status_code == 400

def test_emergency_stop_blocks_chat(client):
    client.post("/emergency/stop")
    r = client.post("/chat", json={"message": "hi", "provider": "openai", "model": "gpt-4o-mini"})
    assert r.status_code == 423

def test_emergency_stop_blocks_screen(client):
    client.post("/permissions", json={"id": "screen-capture", "value": True})
    client.post("/emergency/stop")
    r = client.get("/screen/capture")
    assert r.status_code == 423

def test_resume_allows_chat(client):
    client.post("/emergency/stop")
    client.post("/emergency/resume")
    r = client.post("/chat", json={"message": "hi", "provider": "openai", "model": "gpt-4o-mini"})
    assert r.status_code == 200

def test_audit_log_written(client):
    client.post("/permissions", json={"id": "microphone", "value": True})
    r = client.get("/audit")
    assert r.status_code == 200
    assert any(e["action"] == "permission-change" for e in r.json()["entries"])

def test_plan_endpoint(client):
    r = client.post("/plan", json={"instruction": "open chrome and search jobs"})
    assert r.status_code == 200
    assert len(r.json()["steps"]) >= 1

def test_risk_classify(client):
    r = client.get("/risk/classify", params={"action": "delete file"})
    assert r.json()["risk"] == "high"
    r2 = client.get("/risk/classify", params={"action": "search"})
    assert r2.json()["risk"] == "low"

def test_agent_run_respects_emergency(client):
    client.post("/emergency/stop")
    r = client.post("/agent/run", json={"instruction": "search jobs"})
    assert r.status_code == 423

def test_memory_tasks(client):
    client.post("/emergency/resume")
    client.post("/chat", json={"message": "hi", "provider": "openai", "model": "m"})
    r = client.get("/memory/tasks")
    assert r.status_code == 200
    assert len(r.json()["tasks"]) >= 1

def test_denied_permission_blocks_automation(client):
    r = client.post("/automation/click", json={"x": 1, "y": 1})
    assert r.status_code == 403
