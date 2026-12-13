"""Call a local Ollama, or print the request and stop.

The only fields this client sends are model, messages, and stream.
Those are the documented /api/chat fields. Nothing else is invented.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable, List, Optional

DEFAULT_HOST = "http://127.0.0.1:11434"
Opener = Callable[..., object]


class OllamaError(RuntimeError):
    """The local server did not answer, or answered with an error."""


def chat_payload(model: str, messages: List[dict]) -> dict:
    if not model.strip():
        raise OllamaError("模型名是空的。")
    if not messages:
        raise OllamaError("消息是空的。")
    for message in messages:
        if message.get("role") not in {"system", "user", "assistant"}:
            raise OllamaError("消息角色只能是 system、user 或 assistant。")
        if "content" not in message:
            raise OllamaError("每条消息都要有 content。")
    return {"model": model, "messages": messages, "stream": False}


def endpoint(host: str) -> str:
    return host.rstrip("/") + "/api/chat"


def render_dry_run(host: str, model: str, messages: List[dict]) -> str:
    payload = chat_payload(model, messages)
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return (
        "没有连接 Ollama。下面是将会发送的请求。\n"
        f"POST {endpoint(host)}\n"
        f"{body}\n"
    )


def tokens_per_second(payload: dict) -> Optional[float]:
    """Use eval_count and eval_duration when Ollama includes them.

    eval_duration is nanoseconds in the public API. If either field is
    missing, return None instead of guessing a speed.
    """
    count = payload.get("eval_count")
    duration = payload.get("eval_duration")
    if not isinstance(count, (int, float)) or not isinstance(duration, (int, float)):
        return None
    if count <= 0 or duration <= 0:
        return None
    return float(count) / (float(duration) / 1_000_000_000)


def assistant_text(payload: dict) -> str:
    message = payload.get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    return ""


def post_chat(
    host: str,
    model: str,
    messages: List[dict],
    timeout: float,
    opener: Opener = urllib.request.urlopen,
) -> dict:
    payload = chat_payload(model, messages)
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        endpoint(host),
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with opener(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise OllamaError(f"Ollama 返回 HTTP {exc.code}。{detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise OllamaError(
            "连不上本机 Ollama。先安装并打开它，确认模型已经拉取。"
            f"不需要模型时，给脚本加 --dry-run。细节：{exc}"
        ) from exc
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise OllamaError("Ollama 的响应不是 JSON。") from exc
    if not isinstance(parsed, dict):
        raise OllamaError("Ollama 的响应不是对象。")
    return parsed
