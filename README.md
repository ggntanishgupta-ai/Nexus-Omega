# NEXUS Omega

**Try the no-key browser AI:** [Open NEXUS Omega AI](https://ggntanishgupta-ai.github.io/Nexus-Omega/). It runs a compact open model on compatible devices without an API key or NEXUS inference server. First use downloads model files; see [Browser AI notes](BROWSER_AI.md).

**NEXUS Omega 0.8.0** is an open-source, local-first research workspace. It combines scholarly metadata retrieval, optional local-model chat, project memory, an evidence-labelled concept graph, and a transparent functional self-model.

## Experimental cognitive architecture (0.8.1)

- **Recurrent agent loop:** five specialist processes submit proposals to a shared workspace; the selected episode is persisted for later feedback.
- **Model-backed specialists:** when Ollama or an OpenAI-compatible model is configured, the model generates specialist proposals; otherwise a clearly labelled rule-based fallback is used.
- **Bounded self-improvement:** explicit human feedback adjusts transparent module-routing weights within fixed limits. It does not rewrite code or fine-tune model weights.
- **Evaluation:** a small synthetic routing benchmark checks the specialist selector, not general intelligence or consciousness.

- **Global workspace:** the existing specialist-candidate competition and persistent broadcast history remain available.
- **Active-inference-inspired world model:** persistent variables, confidence-weighted observation updates, and transparent epistemic/pragmatic/risk action ranking.
- **Integration and self-monitoring:** module-graph connectivity metrics and timestamped process-state snapshots with uncertainty/error alerts. These are engineering proxies, not IIT Phi or proof of awareness.

## Internal module boundaries\n\n- `app/main.py` owns FastAPI routes, request validation and application lifecycle.\n- `app/providers.py` owns server-side model-provider selection and chat transport for Gemini, OpenAI-compatible endpoints and Ollama. Provider summaries never expose credentials.\n- `app/recurrent_agent.py` owns the recurrent specialist cycle and bounded feedback-based routing adaptation.\n- `training/` contains reproducible offline fitting tools for the routing policy; it does not fine-tune foundation-model weights.\n\n## Core architecture

5. **Experimental cognitive architecture** — an inspectable global-workspace competition/broadcast mechanism, persistent goals, prediction/outcome tracking, provisional beliefs and a metacognitive dashboard. These mechanisms are inspired by cognitive science and are not evidence of subjective consciousness.
6. **Federated open research** — searches Crossref, OpenAlex, Semantic Scholar, Europe PMC and arXiv in parallel, deduplicates records and reports provider availability. This is broad open scholarly coverage, not every publisher or subscription database.
7. **Knowledge discovery** — extracts candidate terms from uploaded documents with corpus TF-IDF and proposes statistically similar cross-domain concept links. It is an explainable lexical baseline, not semantic understanding; people review links before saving them.

## Core architecture

1. **Functional self-model** — records capabilities, limitations, current focus and measured activity. This is an inspectable software model; it is not evidence of subjective consciousness.
2. **Consciousness research engine** — records introspection snapshots from observable database state and lets researchers define falsifiable experiments. It does not measure qualia, feelings or subjective awareness.
2. **Continuity** — SQLite persists conversations, project memories, research runs, concepts, relationships and audit events. Manual checkpoints capture current run state. If the process stops during a synchronous retrieval request, the run is marked `interrupted` at the next startup rather than falsely shown as active.
3. **Connected knowledge** — concepts can be linked with typed relationships, confidence and evidence notes. The graph is explicit and user-curated; it does not pretend that every association is scientifically validated.
4. **Research loop** — searches Crossref, OpenAlex and arXiv. Follow-up queries are generated transparently from recurring terms in retrieved paper titles. Each cycle and query is recorded. If a local Ollama model is configured, it can add a synthesis grounded in the returned records.

## Features

- Refreshed responsive research workspace UI for mobile and desktop browsers
- Upload and persist TXT, Markdown, CSV and JSON research notes (1 MB per file); uploaded text is included in configured local-model chat context
- Explainable cross-domain connection suggestions; uploaded-document terms are extracted and compared with corpus TF-IDF, with human review required
- Federated search across five open scholarly indexes: Crossref, OpenAlex, Semantic Scholar, Europe PMC and arXiv
- Experimental global workspace with transparent candidate scoring and broadcast history
- Persistent world-state variables with reliability-weighted observation updates
- Expected-free-energy-inspired action ranking balancing information value, usefulness and risk
- Integration graph metrics and structured process self-monitoring snapshots
- Recurrent five-specialist cognitive loop with persistent episodes
- Optional model-generated specialist reasoning through configured Ollama or OpenAI-compatible providers
- Feedback-driven bounded module-routing adaptation and synthetic routing checks
- Recurrent five-specialist cognitive cycle with persistent episode history
- Human-feedback-driven routing adaptation with bounded, inspectable weights
- Synthetic routing benchmark and learning-status dashboard
- Persistent research goals, prediction/outcome tracking, prediction-error signals and provisional evidence-linked beliefs
- Chat history stored in SQLite
- Optional local Ollama chat; project memories and recent source records are included as context
- Public scholarly metadata retrieval without a paid API key
- Bounded, iterative retrieval (1–5 cycles) with a visible search trail
- Deduplicated source cards and Markdown research export
- Visual concept graph with labelled relationships, confidence and evidence notes
- Export the complete local workspace as a portable JSON backup
- Persistent project notes that are supplied as context to configured local-model chat
- Self-model dashboard, measured reflection, audit events and manual checkpoints
- Consciousness research engine: timestamped introspection snapshots of measurable software state
- Experiment registry for testable cognitive-architecture hypotheses, methods, results and interpretations
- Separate experiment lifecycle states: planned, running, completed, inconclusive and abandoned
- Basic API and research-helper tests

## Run locally

Requirements: Python 3.11+

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The SQLite database is created in `data/nexus.db` by default. Set `NEXUS_DB` to choose another path.

## Enable AI chat and synthesis (optional)

The project does **not** bundle a language model or use a paid API. To enable actual model responses, install and run [Ollama](https://ollama.com/) on a compatible computer and pull a model suitable for its hardware. Then set:

```bash
OLLAMA_MODEL=gemma3:4b
OLLAMA_BASE_URL=http://localhost:11434
```

Restart the server after setting the environment variables. If no model is configured, chat saves messages and explains that model inference is unavailable; research, memory, concept graph and checkpoints still work. The local model's quality and speed depend on the selected model and hardware.

## Tests

```bash
pytest -q
```

The tests cover health, bootstrap data, query expansion, evidence-labelled concept links, cross-domain suggestion generation, text-document upload, research-cycle bounds, portable backup export, introspection records and experiment lifecycle updates. They are not a full security, load or provider-integration certification.

## Important boundaries

- This is a research-agent prototype, not AGI or a verified conscious system. It implements functional mechanisms inspired by Global Workspace Theory, active inference and metacognition; no implementation or benchmark here establishes subjective experience.
- Retrieval cycles are bounded HTTP searches, not independent scientific reasoning or proof of discovery.
- Abstract-based synthesis is not a systematic review. Always inspect original papers, methods, data and limitations.
- It does not fine-tune or train a foundation model, guarantee 24/7 uptime, or verify that an idea is novel to humanity.
- Research requests run synchronously in the web process; this release does not include a durable background worker or automatic job resumption. A workspace backup can be downloaded from Activity & Checkpoints.
- Authentication is optional for local development and must be configured appropriately before public exposure. Do not expose an unprotected development server to the public internet.
- No model weights or Android APK are included. This ZIP is source code. An Android phone alone may not comfortably run the backend and a local model.
- Keep high-risk biomedical or chemical topics to safe literature review and computational analysis, with qualified oversight for any real-world work.

## License

MIT. See `LICENSE`.


## Deployment note (Render optional)

1. Open the repository's Render Blueprint deployment page and connect this GitHub repository.
2. Render reads `render.yaml`, creates a free Python web service and generates a private `NEXUS_ACCESS_KEY`.
3. After the first deploy, open the service's Environment page, copy the generated `NEXUS_ACCESS_KEY`, then open the service URL and enter it at the NEXUS unlock screen.
4. Optional hosted AI: configure an OpenAI-compatible provider's base URL, model name and API key as `NEXUS_LLM_BASE_URL`, `NEXUS_LLM_MODEL` and `NEXUS_LLM_API_KEY`. Never put a provider key in GitHub source code. Without these settings, scholarly search and workspace features work, but model chat remains unavailable unless local Ollama is reachable.

**Free-tier limitations:** Render free services sleep after 15 minutes without traffic and use an ephemeral filesystem. The SQLite workspace can be erased on sleep/restart/redeploy. Export a workspace backup regularly; this is a preview deployment, not reliable long-term continuity or production hosting. A configured language-model API may have separate limits or charges; choose a genuinely free plan and check its terms before adding a key. The app is not a conscious system; its self-model is measurable software introspection.


## Hybrid browser + cloud client

The GitHub Pages browser client now supports an optional connection to the protected FastAPI backend. The connection is opt-in, uses HTTPS, stores the access key in the current browser session only, and falls back to local WebLLM inference when the cloud request fails and a local model is loaded.

- Public browser origin allowed by the backend: `https://ggntanishgupta-ai.github.io`
- Cloud chat uses a per-browser conversation ID and the existing protected `/api/chat` endpoint.
- Keep `NEXUS_ACCESS_KEY` in Render's secret environment; never copy it into repository files.
- Configure a model provider separately using Render environment secrets. Without an AI provider or reachable Ollama model, the cloud backend can store messages but cannot generate model replies.
- The browser interface and FastAPI backend deploy independently: GitHub Pages serves the static browser client; Render runs the API backend.
