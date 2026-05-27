from __future__ import annotations

import httpx

from app.config import settings


def generate_text(prompt: str, system: str | None = None, provider: str | None = None) -> str | None:
    selected = settings.effective_provider(provider)

    if selected == "openai":
        return _openai_responses(prompt=prompt, system=system)

    if selected == "gemini":
        return _gemini_generate(prompt=prompt, system=system)

    if selected == "ollama":
        return _ollama_chat(prompt=prompt, system=system)

    return None


def _openai_responses(prompt: str, system: str | None = None) -> str | None:
    if not settings.openai_api_key:
        return None

    try:
        from openai import OpenAI
    except Exception as exc:
        print(f"[OpenAI import error] {exc}")
        return None

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.responses.create(
            model=settings.openai_model,
            instructions=system or "",
            input=prompt,
            temperature=0.2,
        )
        text = getattr(response, "output_text", None)
        return str(text).strip() if text else None
    except Exception as exc:
        print(f"[OpenAI error] {exc}")
        return None


def _gemini_generate(prompt: str, system: str | None = None) -> str | None:
    if not settings.gemini_api_key:
        return None

    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        print(f"[Gemini import error] {exc}")
        return None

    try:
        client = genai.Client(api_key=settings.gemini_api_key)
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            temperature=0.2,
        )
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        )
        text = getattr(response, "text", None)
        return str(text).strip() if text else None
    except Exception as exc:
        print(f"[Gemini error] {exc}")
        return None


def _ollama_chat(prompt: str, system: str | None = None) -> str | None:
    messages: list[dict[str, str]] = []

    if system:
        messages.append({"role": "system", "content": system})

    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 8192,
        },
    }

    try:
        with httpx.Client(timeout=settings.ollama_timeout) as client:
            response = client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "").strip() or None
    except Exception as exc:
        print(f"[Ollama error] {exc}")
        return None
