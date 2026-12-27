"""Provider adapters for NEXUS Omega.

Keeps model-provider transport and error handling outside the FastAPI routes.
Credentials are read only from server-side environment variables.
"""
from __future__ import annotations

import os
import httpx

def provider_config() -> dict:
    """Return a safe provider summary without exposing credentials."""
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    base_url = os.getenv("NEXUS_LLM_BASE_URL", "").rstrip("/")
    model = os.getenv("NEXUS_LLM_MODEL", "")
    ollama_model = os.getenv("OLLAMA_MODEL", "")
    if gemini_key:
        return {"provider": "Google Gemini API", "model": gemini_model, "configured": True}
    if base_url and model:
        return {"provider": "OpenAI-compatible endpoint", "model": model, "configured": True}
    if ollama_model:
        return {"provider": "Ollama", "model": ollama_model, "configured": True}
    return {"provider": "none", "model": None, "configured": False}

async def chat_completion(messages: list[dict]) -> str | None:
    """Send chat messages to the configured provider; return None if unconfigured.

    Provider errors are converted into user-safe diagnostic text. Secrets are
    never included in returned messages or logs.
    """
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    base_url = os.getenv("NEXUS_LLM_BASE_URL", "").rstrip("/")
    model = os.getenv("NEXUS_LLM_MODEL", "")
    api_key = os.getenv("NEXUS_LLM_API_KEY", "")
    ollama_model = os.getenv("OLLAMA_MODEL", "")
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            if gemini_key:
                system_text = "\\n\\n".join(
                    str(item.get("content", "")) for item in messages
                    if item.get("role") == "system"
                )
                contents = []
                for item in messages:
                    role = item.get("role")
                    if role == "system":
                        continue
                    contents.append({
                        "role": "model" if role == "assistant" else "user",
                        "parts": [{"text": str(item.get("content", ""))}],
                    })
                if not contents:
                    return "Add a user message before requesting a model response."
                payload = {
                    "contents": contents,
                    "generationConfig": {"temperature": 0.35, "maxOutputTokens": 2048},
                }
                if system_text:
                    payload["systemInstruction"] = {"parts": [{"text": system_text}]}
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent",
                    headers={"x-goog-api-key": gemini_key},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                answer = "\\n".join(
                    part.get("text", "") for part in parts if part.get("text")
                )
                if not answer:
                    raise RuntimeError("Provider returned no text.")
                return answer
            if base_url and model:
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                response = await client.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json={"model": model, "messages": messages, "stream": False},
                )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
            if ollama_model:
                response = await client.post(
                    f"{ollama_base}/api/chat",
                    json={"model": ollama_model, "stream": False, "messages": messages},
                )
                response.raise_for_status()
                return response.json().get("message", {}).get("content")
            return None
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        if code in (401, 403):
            return f"AI provider authentication or access failed (HTTP {code}). Check the server-side secret and model access."
        if code == 429:
            return "AI provider rate limit reached (HTTP 429). Wait for the provider quota to reset."
        return f"AI provider request failed (HTTP {code}). Check provider status and configuration."
    except Exception as exc:
        return f"AI provider connection failed ({type(exc).__name__}). Check network access and provider configuration."
