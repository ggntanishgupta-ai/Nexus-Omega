from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_recurrent_cycle_and_feedback_learning():
    r=client.post("/api/agent/cycle",json={"task":"Investigate whether memory improves prediction quality","context":"Use only evidence from experiments."})
    assert r.status_code==200
    body=r.json()
    assert len(body["all_specialist_outputs"])==5
    assert body["workspace_winner"]["module"] in {"reasoning","memory","world_model","planning","metacognition"}
    before=client.get("/api/agent/learning/status").json()
    fb=client.post("/api/agent/feedback/"+body["cycle_id"],json={"reward":1.0,"notes":"The selected module helped solve the task."})
    assert fb.status_code==200
    after=client.get("/api/agent/learning/status").json()
    assert after["feedback_events"]==before["feedback_events"]+1
    assert fb.json()["updated_weight"]>fb.json()["previous_weight"]

def test_benchmark_is_explicitly_limited():
    r=client.get("/api/agent/learning/benchmark")
    assert r.status_code==200
    assert r.json()["sample_size"]==5
    assert "not" in r.json()["warning"].lower()

def test_consciousness_indicator_report_never_claims_consciousness():
    r=client.get("/api/agent/consciousness/indicators")
    assert r.status_code==200
    assert r.json()["result"].startswith("INCONCLUSIVE")
    assert "cannot establish" in r.json()["scientific_limit"]


def test_task_affinity_allows_different_specialists_to_win():
    memory = client.post("/api/agent/cycle", json={"task": "Remember and retrieve previous project history"})
    planning = client.post("/api/agent/cycle", json={"task": "Create a detailed plan and sequence the next steps"})
    assert memory.status_code == 200
    assert planning.status_code == 200
    assert memory.json()["workspace_winner"]["module"] == "memory"
    assert planning.json()["workspace_winner"]["module"] == "planning"
