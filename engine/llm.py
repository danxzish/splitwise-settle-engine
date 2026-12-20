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


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL") or "gemini-flash-latest"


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
    for attempt in range(max_retries):
        try:
            resp = client.models.generate_content(model=model_name(), contents=user, config=cfg)
            out = json.loads(resp.text) if schema is not None else resp.text
            if use_cache:
                path.write_text(json.dumps(out, ensure_ascii=False))
            return out
        except Exception as e:  # noqa: BLE001  (rate limits, transient JSON errors)
            last = e
            print(f"  gemini error (try {attempt + 1}): {str(e)[:300]}", flush=True)
            time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError(f"Gemini call failed after {max_retries} tries: {last}")
