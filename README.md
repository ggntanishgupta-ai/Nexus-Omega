# NEXUS Omega

An experimental, locally hosted research and knowledge-workbench prototype focused on three pillars:

1. **Functional self-model and introspection** — track measurable system state, capabilities, limitations, activity, and experiment outcomes. This is not evidence of subjective consciousness.
2. **Continuity** — persistent SQLite memory, activity history, and workspace checkpoints. Continuous uptime depends on the host machine and is not guaranteed.
3. **Cross-domain knowledge connections** — source-backed concepts and relationships with provenance and confidence metadata.

## Prototype features

- Chat interface with optional local Ollama model integration.
- Research metadata discovery using Crossref, OpenAlex, and arXiv.
- Research reports, concept graph, project memory, and experiment tracking.
- Self-monitoring snapshots, checkpoints, and workspace JSON export.
- Responsive browser interface for desktop and mobile.

## Requirements

- Python 3.10+
- Dependencies in `requirements.txt`
- Optional: Ollama and a locally installed model for LLM-powered chat and synthesis.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Tests

```bash
pytest -q
```

## Important limitations

This project implements software introspection and research workflows, not consciousness. Research discovery is bounded and evidence quality must be checked. It does not autonomously establish scientific novelty, train a frontier model, or guarantee 24/7 execution. Keep it local unless you add authentication, HTTPS, and deployment hardening.

See [CHANGELOG.md](CHANGELOG.md) for version history.
