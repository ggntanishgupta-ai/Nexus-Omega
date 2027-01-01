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


def test_specialist_generator_uses_shared_gemini_capable_adapter(monkeypatch):
    import asyncio
    import json
    from app import providers
    from app.recurrent_agent import MODULES, model_specialists

    monkeypatch.setattr(
        providers,
        "provider_config",
        lambda: {"configured": True, "provider": "Google Gemini API", "model": "gemini-test"},
    )

    async def fake_chat_completion(messages):
        assert messages[0]["role"] == "system"
        assert "exactly five objects" in messages[1]["content"]
        return json.dumps([
            {"module": module, "content": f"Draft from {module}"}
            for module in MODULES
        ])

    monkeypatch.setattr(providers, "chat_completion", fake_chat_completion)
    outputs, mode, note = asyncio.run(
        model_specialists("Test a planning task", "context", "world state", ["goal"])
    )
    assert mode == "configured_language_model"
    assert note == ""
    assert set(outputs) == set(MODULES)


def test_specialist_generator_falls_back_when_provider_unconfigured(monkeypatch):
    import asyncio
    from app import providers
    from app.recurrent_agent import model_specialists

    monkeypatch.setattr(providers, "provider_config", lambda: {"configured": False})

    async def should_not_be_called(messages):
        raise AssertionError("Provider should not be called when no model is configured")

    monkeypatch.setattr(providers, "chat_completion", should_not_be_called)
    outputs, mode, note = asyncio.run(
        model_specialists("Test a planning task", "", "No world state", [])
    )
    assert outputs is None
    assert mode == "rule_based_fallback"
    assert "No language model configured" in note


def test_specialist_generator_rejects_malformed_model_output(monkeypatch):
    import asyncio
    from app import providers
    from app.recurrent_agent import model_specialists

    monkeypatch.setattr(providers, "provider_config", lambda: {"configured": True})

    async def malformed_chat_completion(messages):
        return "This is not JSON"

    monkeypatch.setattr(providers, "chat_completion", malformed_chat_completion)
    outputs, mode, note = asyncio.run(
        model_specialists("Test a planning task", "", "No world state", [])
    )
    assert outputs is None
    assert mode == "rule_based_fallback"
    assert note == "JSONDecodeError"


def test_browser_local_chat_is_saved_without_server_inference():
    import uuid
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    conversation_id = "local-test-" + uuid.uuid4().hex
    response = client.post(
        "/api/chat/local",
        json={
            "conversation_id": conversation_id,
            "project_id": "default",
            "message": "Explain a simple test prompt.",
            "response": "This reply was generated locally in the browser.",
        },
    )
    assert response.status_code == 200
    assert response.json()["saved"] is True
    assert response.json()["inference"] == "browser_local"
    history = client.get("/api/conversations/" + conversation_id)
    assert history.status_code == 200
    assert [x["role"] for x in history.json()] == ["user", "assistant"]
    assert history.json()[1]["content"] == "This reply was generated locally in the browser."


def test_browser_local_specialists_feed_the_recurrent_attention_policy():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.recurrent_agent import MODULES

    client = TestClient(app)
    drafts = {module: f"On-device specialist draft for {module}." for module in MODULES}
    response = client.post(
        "/api/agent/cycle",
        json={
            "task": "Compare the five specialist proposals",
            "context": "Local browser model generated the drafts.",
            "specialist_outputs": drafts,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["generation_mode"] == "browser_local_language_model"
    assert len(body["all_specialist_outputs"]) == 5
    assert all(x["content"].startswith("On-device specialist draft") for x in body["all_specialist_outputs"])
