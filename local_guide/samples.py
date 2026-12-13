"""Load the tiny labeled set a reader can replace with their own cases."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

MAX_CASES = 100


@dataclass(frozen=True)
class Case:
    id: str
    text: str
    expected: str


@dataclass(frozen=True)
class SampleSet:
    task: str
    disclaimer: str
    labels: List[str]
    cases: List[Case]
    source: str


class SampleError(ValueError):
    """The sample file is not usable as a small labeled set."""


def load_samples(path: Path) -> SampleSet:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SampleError(f"读不到样本文件 {path}：{exc}") from exc
    except json.JSONDecodeError as exc:
        raise SampleError(f"样本文件不是 JSON：{path}") from exc
    if not isinstance(raw, dict):
        raise SampleError("样本文件的顶层要是一个对象。")
    labels = raw.get("labels")
    cases = raw.get("cases")
    task = raw.get("task")
    disclaimer = raw.get("disclaimer")
    if not isinstance(task, str) or not task.strip():
        raise SampleError("缺少 task。")
    if not isinstance(disclaimer, str) or not disclaimer.strip():
        raise SampleError("缺少 disclaimer。教学样本必须写明它不是行业基准。")
    if not isinstance(labels, list) or not labels or not all(isinstance(item, str) and item for item in labels):
        raise SampleError("labels 要是非空的字符串列表。")
    if len(set(labels)) != len(labels):
        raise SampleError("labels 里有重复。")
    if not isinstance(cases, list) or not cases:
        raise SampleError("cases 至少要有一条。")
    if len(cases) > MAX_CASES:
        raise SampleError(f"这个脚本只做小样本，最多 {MAX_CASES} 条。")
    parsed: List[Case] = []
    seen = set()
    for index, item in enumerate(cases, start=1):
        if not isinstance(item, dict):
            raise SampleError(f"第 {index} 条不是对象。")
        case_id = str(item.get("id", "")).strip()
        text = item.get("text")
        expected = item.get("expected")
        if not case_id:
            raise SampleError(f"第 {index} 条缺少 id。")
        if case_id in seen:
            raise SampleError(f"重复的 id：{case_id}")
        seen.add(case_id)
        if not isinstance(text, str) or not text.strip():
            raise SampleError(f"{case_id} 缺少 text。")
        if expected not in labels:
            raise SampleError(f"{case_id} 的 expected 不在 labels 里。")
        parsed.append(Case(id=case_id, text=text.strip(), expected=expected))
    return SampleSet(
        task=task.strip(),
        disclaimer=disclaimer.strip(),
        labels=list(labels),
        cases=parsed,
        source=str(path),
    )


def load_canned(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SampleError(f"读不到对照回复 {path}：{exc}") from exc
    except json.JSONDecodeError as exc:
        raise SampleError(f"对照回复不是 JSON：{path}") from exc
    if not isinstance(raw, dict):
        raise SampleError("对照回复的顶层要是对象。")
    disclaimer = raw.get("disclaimer")
    by_case = raw.get("by_case")
    if not isinstance(disclaimer, str) or not disclaimer.strip():
        raise SampleError("对照回复缺少 disclaimer。必须写明这不是模型跑出来的结果。")
    if not isinstance(by_case, dict):
        raise SampleError("对照回复缺少 by_case。")
    return {"disclaimer": disclaimer.strip(), "by_case": by_case}


def canned_reply(by_case: Dict[str, dict], case_id: str, style: str) -> str:
    item = by_case.get(case_id)
    if not isinstance(item, dict) or style not in item or not isinstance(item[style], str):
        raise SampleError(f"对照回复缺少 {case_id} 的 {style}。")
    return item[style]
