"""Score a classifier reply on a tiny labeled set.

A reply that adds an explanation fails the format check even if the right
word appears somewhere in it. That is the controllability difference between
a general chat reply and a specialist instruction. It is not a leaderboard.
"""

from __future__ import annotations

from typing import List


def normalize_label(output: str) -> str:
    text = output.strip()
    text = text.strip("\"'“”「」")
    text = text.strip()
    while text and text[-1] in "。．.！!？?、,，;；:：":
        text = text[:-1].rstrip()
    return text


def score_output(output: str, labels: List[str], expected: str) -> dict:
    if expected not in labels:
        raise ValueError("标准答案不在标签列表里。")
    predicted = normalize_label(output)
    format_ok = predicted in labels
    return {
        "format_ok": format_ok,
        "correct": format_ok and predicted == expected,
        "predicted": predicted if format_ok else None,
        "expected": expected,
        "raw": output,
    }


def summarize(rows: List[dict]) -> dict:
    total = len(rows)
    if total == 0:
        return {"total": 0, "format_ok": 0, "correct": 0}
    return {
        "total": total,
        "format_ok": sum(1 for row in rows if row["format_ok"]),
        "correct": sum(1 for row in rows if row["correct"]),
    }


def general_messages(text: str, labels: List[str]) -> List[dict]:
    joined = "、".join(labels)
    return [
        {
            "role": "user",
            "content": (
                f"请判断下面这句话属于哪一类：{joined}。\n"
                f"用户原话：{text}"
            ),
        }
    ]


def specialist_messages(text: str, labels: List[str]) -> List[dict]:
    joined = "、".join(labels)
    return [
        {
            "role": "system",
            "content": (
                "你只做分类。只能输出下列标签之一，不要解释，不要补充。"
                f"可选标签：{joined}。"
            ),
        },
        {"role": "user", "content": text},
    ]

