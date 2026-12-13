"""Shared command-line helpers. Chinese output stays UTF-8 on Windows."""

from __future__ import annotations

import json
import sys
from typing import Optional


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            continue


def print_json(payload: object) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def fail(message: str, code: int = 2) -> None:
    sys.stderr.write(message.rstrip() + "\n")
    raise SystemExit(code)


def yes_no(value: Optional[str], label: str) -> bool:
    if value not in {"yes", "no"}:
        fail(f"{label} 只能是 yes 或 no。")
    return value == "yes"
