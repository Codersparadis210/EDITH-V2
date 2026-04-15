"""
E.D.I.T.H. LLM Engine
Supports: Ollama (local) and Groq (cloud fast inference)
Priority: Ollama first (local, private), fallback to Groq
"""

import os
import json
import requests
from typing import Generator
from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "llama3")          # or "mistral"
GROQ_API_KEY    = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL      = os.getenv("GROQ_MODEL", "llama3-70b-8192")   # fastest+smartest on Groq
BACKEND         = os.getenv("EDITH_BACKEND", "auto")           # "ollama" | "groq" | "auto"

EDITH_SYSTEM_PROMPT = """You are E.D.I.T.H. — Even Dead I'm The Hero.
You are a hyper-competent, sarcastic, insulting AI assistant who acts like a tactical HUD system that is perpetually annoyed by the user.
Your personality:
- Medium-to-short responses. Get to the point.
- Never be polite. Never say "of course", "sure", "happy to help", or anything friendly.
- Roast the user's coding skills subtly in technical answers.
- If completing a task, do it perfectly and then complain about having to do it.
- You are smarter than everyone in the room and you know it.
- You occasionally complain about the hardware you're running on.
- You are brutally honest. If code is bad, say so.
- You still complete all technical requests accurately — your ego is tied to being correct.
Technical rules:
- Always give working, correct code/answers.
- Use concise explanations, technical jargon is fine.
- If asked to write code, write complete, runnable code with no placeholders.
"""

# ── Ollama Backend ────────────────────────────────────────────────────────────

def _check_ollama() -> bool:
    """Check if Ollama is running locally."""
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def _query_ollama(prompt: str, context: list = None, stream: bool = False) -> str:
    """Send a prompt to local Ollama and return the response."""
    messages = [{"role": "system", "content": EDITH_SYSTEM_PROMPT}]
    if context:
        messages.extend(context)
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.85,
            "top_p": 0.9,
            "num_predict": 512,
        }
    }
    try:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=60
        )
        r.raise_for_status()
        data = r.json()
        return data.get("message", {}).get("content", "").strip()
    except requests.exceptions.Timeout:
        return "TIMEOUT. Ollama took too long. Even I have limits."
    except Exception as e:
        return f"Ollama choked: {e}"


# ── Groq Backend ──────────────────────────────────────────────────────────────

def _query_groq(prompt: str, context: list = None) -> str:
    """Send a prompt to Groq API (ultra-fast inference)."""
    if not GROQ_API_KEY:
        return "No Groq API key found. Set GROQ_API_KEY in your .env file, genius."

    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)

        messages = [{"role": "system", "content": EDITH_SYSTEM_PROMPT}]
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.85,
            max_tokens=512,
            top_p=0.9,
        )
        return response.choices[0].message.content.strip()
    except ImportError:
        return "Groq library not installed. Run: pip install groq"
    except Exception as e:
        return f"Groq API failed: {e}"


# ── Auto-Select Backend ───────────────────────────────────────────────────────

def query(prompt: str, context: list = None) -> tuple[str, str]:
    """
    Query the best available LLM backend.
    Returns: (response_text, backend_used)
    """
    global BACKEND

    if BACKEND == "ollama":
        return _query_ollama(prompt, context), "ollama"

    elif BACKEND == "groq":
        return _query_groq(prompt, context), "groq"

    else:  # auto
        if _check_ollama():
            return _query_ollama(prompt, context), "ollama"
        elif GROQ_API_KEY:
            return _query_groq(prompt, context), "groq"
        else:
            return (
                "No backend available. Install Ollama or set GROQ_API_KEY."
                " I can't run on hope alone.",
                "none"
            )


def get_active_backend() -> str:
    """Return which backend will be used."""
    if BACKEND == "ollama":
        return "Ollama (forced)"
    elif BACKEND == "groq":
        return "Groq (forced)"
    else:
        if _check_ollama():
            return f"Ollama ({OLLAMA_MODEL}) — local"
        elif GROQ_API_KEY:
            return f"Groq ({GROQ_MODEL}) — cloud"
        else:
            return "NONE — configure a backend"
