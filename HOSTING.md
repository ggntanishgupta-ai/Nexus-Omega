# NEXUS Cloud self-hosting

NEXUS Cloud is the control plane and container packaging for the NEXUS Omega research workspace. GitHub stores source code; a separate host must run the container.

## Requirements
- Docker Engine and Docker Compose v2 on a computer/server you control.
- Persistent disk for the `nexus_data` volume.
- A private access key.
- Optional model provider. Model inference may have separate quotas or costs.

## Start
1. Copy `.env.example` to `.env` on the host.
2. Set a long random `NEXUS_ACCESS_KEY`. Never commit `.env`.
3. Optionally set OpenAI-compatible endpoint values or Ollama values. Keep provider keys in host secrets.
4. Run `docker compose up -d --build`.
5. Open `http://HOST:8000` for NEXUS Omega and `http://HOST:8000/cloud` for NEXUS Cloud.
6. Check `docker compose ps` and `docker compose logs -f nexus`.

## Data and backup
The named volume `nexus_data` stores SQLite continuity data. Export a JSON snapshot from Activity or `/api/backup`; keep backups separately. The JSON backup does not include provider secrets or model weights.

## Security
- Do not expose port 8000 directly to the public internet without HTTPS/reverse-proxy protection and a strong access key.
- Keep `.env` private; rotate compromised keys.
- Restrict host access and keep Docker and the operating system updated.
- SQLite suits a small single-instance deployment, not a high-availability multi-node cluster.

## Limits
This package does not supply compute, a domain, model weights, or an AI API. Free hosting availability and persistence depend on the host's terms and quotas. Functional self-model and cognitive experiments are research instrumentation, not evidence of subjective consciousness.
