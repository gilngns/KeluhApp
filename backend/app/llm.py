from __future__ import annotations

import json
import logging
import urllib.request

from .config import settings

log = logging.getLogger("echomirror.llm")


def post_ollama(path: str, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(
        settings.ollama_url.rstrip("/") + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL dari config lokal)
        return json.loads(resp.read().decode())


def cloud_active() -> bool:
    return settings.llm_provider in ("awan", "auto") and bool(settings.cloud_key) and bool(settings.cloud_url) and bool(settings.cloud_model)


def _cloud(messages: list[dict], *, model: str, temperature: float, max_tokens: int,
          top_p: float | None, json_mode: bool, timeout: float) -> str:
    body: dict = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if top_p is not None:
        body["top_p"] = top_p
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if "claude" in model.lower():
        body["thinking"] = {"type": "disabled"}
    req = urllib.request.Request(
        settings.cloud_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + settings.cloud_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL dari config)
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def chat(messages: list[dict], *, local_model: str, temperature: float, max_tokens: int, local_timeout: float,
          top_p: float | None = None, seed: int | None = None, num_ctx: int | None = None,
          repeat_penalty: float | None = None, format_schema: dict | None = None,
          cloud_model_id: str | None = None, cloud_deadline: float | None = None) -> str:
    if cloud_active():
        try:
            text = _cloud(messages, model=cloud_model_id or settings.cloud_model, temperature=temperature, max_tokens=max_tokens,
                         top_p=top_p, json_mode=format_schema is not None, timeout=cloud_deadline or settings.cloud_timeout)
            if text and text.strip():
                return text
            log.warning("Model awan balik kosong, pakai model lokal")
        except Exception as exc:  # noqa: BLE001 - jatuh ke lokal; isi cerita tidak dicatat
            log.warning("Model awan gagal (%s), pakai model lokal", type(exc).__name__)

    opts: dict = {"temperature": temperature, "num_predict": max_tokens}
    if top_p is not None:
        opts["top_p"] = top_p
    if seed is not None:
        opts["seed"] = seed
    if num_ctx is not None:
        opts["num_ctx"] = num_ctx
    if repeat_penalty is not None:
        opts["repeat_penalty"] = repeat_penalty
    payload: dict = {"model": local_model, "stream": False, "keep_alive": settings.ollama_keep_alive,
                     "messages": messages, "options": opts}
    if format_schema is not None:
        payload["format"] = format_schema
    data = post_ollama("/api/chat", payload, local_timeout)
    return data.get("message", {}).get("content", "")
