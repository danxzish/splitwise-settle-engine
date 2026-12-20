"""Thin Gemini wrapper: structured JSON output, retries, on-disk cache.

Model is configurable with GEMINI_MODEL (default: gemini-flash-latest).
Temperature 0 so the same item codes the same way on re-runs.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "data" / "llm_cache"
CACHE.mkdir(parents=True, exist_ok=True)


def _key() -> str | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        try:
            import streamlit as st  # noqa: PLC0415
            key = st.secrets.get("GEMINI_API_KEY")
        except Exception:  # noqa: BLE001
            key = None
    return key


def available() -> bool:
    return bool(_key())


_RESOLVED: dict = {}
PREFERRED = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3-flash", "gemini-2.5-flash"]
# Free-tier daily quotas are per model, so when one model's daily quota is
# used up the run moves to the next one. Each coded item records its model.
FALLBACK = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-2.5-flash-lite"]
_EXHAUSTED: set = set()


def model_name() -> str:
    """GEMINI_MODEL if set, else the newest available Flash model for this key."""
    if os.environ.get("GEMINI_MODEL"):
        return os.environ["GEMINI_MODEL"]
    if "name" in _RESOLVED:
        return _RESOLVED["name"]
    name = PREFERRED[0]
    try:
        from google import genai  # noqa: PLC0415
        names = []
        for m in genai.Client(api_key=_key()).models.list():
            acts = getattr(m, "supported_actions", None) or []
            n = m.name.split("/")[-1]
            if "generateContent" in acts and "flash" in n and not any(
                    x in n for x in ("lite", "image", "tts", "live", "audio", "preview", "exp", "thinking")):
                names.append(n)
        ranked = [p for p in PREFERRED if p in names] or sorted(names, reverse=True)
        if ranked:
            name = ranked[0]
    except Exception as e:  # noqa: BLE001
        print("model discovery failed, using default:", e)
    _RESOLVED["name"] = name
    print("Gemini model:", name, flush=True)
    return name


def generate(system: str, user: str, schema=None, temperature: float = 0.0,
             use_cache: bool = True, max_retries: int = 4):
    """Return parsed JSON (dict) if schema given, else text."""
    from google import genai  # noqa: PLC0415
    from google.genai import types  # noqa: PLC0415

    h = hashlib.sha1(json.dumps([model_name(), system, user, str(schema), temperature]).encode()).hexdigest()
    path = CACHE / f"{h}.json"
    if use_cache and path.exists():
        return json.loads(path.read_text())

    client = genai.Client(api_key=_key())
    cfg = types.GenerateContentConfig(system_instruction=system, temperature=temperature)
    if schema is not None:
        cfg.response_mime_type = "application/json"
        cfg.response_schema = schema
    last = None
    attempt = 0
    while attempt < max_retries:
        model = model_name()
        try:
            resp = client.models.generate_content(model=model, contents=user, config=cfg)
            out = json.loads(resp.text) if schema is not None else resp.text
            if isinstance(out, dict):
                out["_model"] = model
            if use_cache:
                path.write_text(json.dumps(out, ensure_ascii=False))
            return out
        except Exception as e:  # noqa: BLE001  (rate limits, transient JSON errors)
            last = e
            msg = str(e)
            print(f"  gemini error ({model}, try {attempt + 1}): {msg[:200]}", flush=True)
            if ("PerDay" in msg or "per day" in msg.lower() or "NOT_FOUND" in msg) and not os.environ.get("GEMINI_MODEL"):
                _EXHAUSTED.add(model)
                nxt = [m for m in FALLBACK if m not in _EXHAUSTED]
                if not nxt:
                    break
                _RESOLVED["name"] = nxt[0]
                print("  switching model ->", nxt[0], flush=True)
                continue          # model switch doesn't count as a retry
            attempt += 1
            time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError(f"Gemini call failed: {last}")
