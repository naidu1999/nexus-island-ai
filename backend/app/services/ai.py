import os
from typing import Optional

async def chat(provider: str, model: str, message: str) -> str:
    provider = (provider or "openai").lower()
    if provider == "openai":
        return await _openai(model, message)
    if provider == "ollama":
        return await _ollama(model, message)
    if provider == "gemini":
        return await _gemini(model, message)
    return f"[unknown provider: {provider}]"

async def _openai(model, message):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return "[OpenAI not configured: set OPENAI_API_KEY]"
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=key)
        r = await client.chat.completions.create(
            model=model or "gpt-4o-mini",
            messages=[{"role": "user", "content": message}],
        )
        return r.choices[0].message.content or ""
    except Exception as e:
        return f"[openai error: {e}]"

async def _ollama(model, message):
    import httpx
    try:
        async with httpx.AsyncClient(timeout=120) as c:
            r = await c.post("http://127.0.0.1:11434/api/chat", json={
                "model": model or "llama3.2", "stream": False,
                "messages": [{"role": "user", "content": message}],
            })
            r.raise_for_status()
            return r.json().get("message", {}).get("content", "")
    except Exception as e:
        return f"[ollama error: {e}]"

async def _gemini(model, message):
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        return "[Gemini not configured: set GEMINI_API_KEY]"
    try:
        import google.generativeai as genai
        genai.configure(api_key=key)
        m = genai.GenerativeModel(model or "gemini-1.5-flash")
        r = m.generate_content(message)
        return r.text or ""
    except Exception as e:
        return f"[gemini error: {e}]"
