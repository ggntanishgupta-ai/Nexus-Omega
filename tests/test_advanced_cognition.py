from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)

def test_world_model_observation_updates_belief():
    r=client.post("/api/cognitive/world/variables",json={"name":"ambient_temperature","value":20,"confidence":0.5})
    assert r.status_code==200
    obs=client.post("/api/cognitive/world/observe",json={"variable":"ambient_temperature","value":24,"reliability":0.8,"source":"test_sensor"})
    assert obs.status_code==200
    assert obs.json()["updated_value"] > 20
    assert obs.json()["updated_confidence"] > 0.5

def test_action_selection_accounts_for_risk_and_information():
    r=client.post("/api/cognitive/actions/select",json={"actions":[
      {"description":"Act immediately","predicted_outcome":"fast result","epistemic_value":0.1,"pragmatic_value":0.8,"risk":0.9},
      {"description":"Gather more evidence","predicted_outcome":"reduce uncertainty","epistemic_value":0.9,"pragmatic_value":0.6,"risk":0.1}
    ]})
    assert r.status_code==200
    assert r.json()["selected_action"]["description"]=="Gather more evidence"

def test_integration_metrics_and_self_monitor():
    r=client.post("/api/cognitive/integration/evaluate",json={"modules":["memory","planning","reasoning","monitor"],"links":[["memory","planning"],["planning","reasoning"],["reasoning","monitor"]]})
    assert r.status_code==200
    assert r.json()["metrics"]["component_count"]==1
    snap=client.post("/api/cognitive/self-monitor/snapshot",json={"uncertainty":0.9,"pending_predictions":2,"recent_errors":4})
    assert snap.status_code==200
    assert len(snap.json()["alerts"])==3
