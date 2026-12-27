from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_global_workspace_selects_and_broadcasts_candidate():
    response = client.post("/api/cognition/workspace", json={"candidates": [
        {"module": "memory", "content": "Stored context", "salience": 0.2, "relevance": 0.2, "uncertainty": 0.1, "confidence": 0.2},
        {"module": "reasoning", "content": "High priority reasoning result", "salience": 0.9, "relevance": 0.9, "uncertainty": 0.8, "confidence": 0.8}
    ]})
    assert response.status_code == 200
    assert response.json()["winner"]["module"] == "reasoning"
    assert "self_monitor" in response.json()["broadcast_targets"]


def test_goal_prediction_and_belief_records():
    goal = client.post("/api/cognition/goals", json={"goal": "Improve evidence-grounded cross-domain reasoning", "priority": 0.8})
    assert goal.status_code == 200
    prediction = client.post("/api/cognition/predictions", json={
        "prediction": "Adding evidence improves graph review quality",
        "expected": "Human reviewers identify fewer unsupported links",
        "confidence": 0.7
    })
    assert prediction.status_code == 200
    outcome = client.post(f"/api/cognition/predictions/{prediction.json()['id']}/outcome", json={
        "observed": "Small evaluation sample showed mixed results",
        "error_score": 0.55
    })
    assert outcome.status_code == 200
    belief = client.post("/api/cognition/beliefs", json={
        "claim": "This candidate relationship is supported by the uploaded note",
        "confidence": 0.4,
        "evidence": "Document paragraph 2; requires independent verification"
    })
    assert belief.status_code == 200
