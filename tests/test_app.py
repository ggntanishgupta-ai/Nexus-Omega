import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from app.main import app, expand_queries, make_report

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_bootstrap_has_three_pillars():
    response = client.get("/api/bootstrap")
    assert response.status_code == 200
    data = response.json()
    assert "self_model" in data
    assert "runs" in data
    assert "concepts" in data
    assert "memories" in data


def test_followup_queries_are_derived_from_titles():
    queries = expand_queries("How do neural networks learn?", [
        {"title": "Neural networks and adaptive learning systems"},
        {"title": "Adaptive systems for learning and control"},
    ])
    assert queries
    assert all("How do neural networks learn?" in query for query in queries)


def test_report_discloses_search_trail_and_limits():
    report = make_report("test objective", [], ["test objective", "follow-up query"], 2)
    assert "2 retrieval cycle(s)" in report
    assert "follow-up query" in report
    assert "not a systematic review" in report


def test_concepts_can_be_connected_with_evidence():
    first = client.post("/api/concepts", json={"label": "Test concept alpha", "domain": "test"})
    second = client.post("/api/concepts", json={"label": "Test concept beta", "domain": "test"})
    assert first.status_code == 200
    assert second.status_code == 200
    edge = client.post("/api/edges", json={
        "source_id": first.json()["id"],
        "target_id": second.json()["id"],
        "relation": "may_inform",
        "evidence": "Test-only evidence note",
        "confidence": 0.6,
    })
    assert edge.status_code == 200
    assert edge.json()["relation"] == "may_inform"


def test_research_runs_bounded_cycles(monkeypatch):
    import app.main as main

    calls = []

    async def fake_search(query):
        calls.append(query)
        return [{
            "title": "Adaptive neural networks for learning systems",
            "url": "https://example.org/paper",
            "provider": "test",
            "published": "2025",
            "abstract": "A test abstract.",
        }]

    monkeypatch.setattr(main, "provider_search", fake_search)
    response = client.post("/api/research", json={
        "objective": "How do adaptive neural systems learn?",
        "max_cycles": 2,
    })
    assert response.status_code == 200
    result = response.json()
    assert result["completed_cycles"] == 2
    assert len(calls) == 2
    assert result["status"] == "completed"


def test_workspace_backup_contains_core_tables():
    response = client.get("/api/backup")
    assert response.status_code == 200
    data = response.json()
    assert data["format"] == "nexus-omega-backup"
    assert {"projects", "research_runs", "concepts", "edges", "memories"}.issubset(data["tables"])


def test_consciousness_introspection_records_measured_state():
    response = client.post("/api/consciousness/introspect", json={})
    assert response.status_code == 200
    data = response.json()
    assert data["measured_counts"]["messages"] >= 1
    assert "not subjective experience" in data["epistemic_note"]
    bootstrap = client.get("/api/bootstrap").json()
    assert any(item["id"] == data["id"] for item in bootstrap["self_observations"])


def test_consciousness_experiment_lifecycle():
    created = client.post("/api/consciousness/experiments", json={
        "question": "Does persistent context improve task consistency?",
        "hypothesis": "A persistent context store will improve consistency on repeated benchmark tasks.",
        "method": "Run the same fixed benchmark with and without stored context, then compare scored outputs.",
        "expected_observation": "The persistent-context condition may score higher.",
    })
    assert created.status_code == 200
    experiment_id = created.json()["id"]
    updated = client.patch(f"/api/consciousness/experiments/{experiment_id}", json={
        "status": "inconclusive", "result": "No benchmark data collected yet.",
        "interpretation": "No conclusion can be drawn.",
    })
    assert updated.status_code == 200
    assert updated.json()["status"] == "inconclusive"


def test_text_document_upload_is_persisted_and_listed():
    response = client.post("/api/documents", files={"file": ("research-note.txt", "neural systems connect biology and computing", "text/plain")})
    assert response.status_code == 200
    data = client.get("/api/bootstrap").json()
    assert any(item["filename"] == "research-note.txt" for item in data["documents"])

def test_cross_domain_connection_suggestions_are_explainable():
    client.post("/api/concepts", json={"label": "Adaptive networks", "domain": "biology", "summary": "distributed adaptive networks"})
    client.post("/api/concepts", json={"label": "Adaptive computing", "domain": "computer science", "summary": "adaptive networks in computing"})
    response = client.post("/api/connections/suggest", json={})
    assert response.status_code == 200
    assert response.json()["method"].startswith("Lexical overlap")
