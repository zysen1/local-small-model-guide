"""把一个预算数字放进经验分档，并说明这个数字是显存、统一内存还是只有内存。"""

from __future__ import annotations

from typing import Optional

from local_guide.catalog import FOOTER, tier_for_gb
from local_guide.hardware import MachineReport, suggested_budget

KIND_TITLES = {
    "vram": "按独立显存",
    "unified": "按 Apple 统一内存",
    "ram-only": "只有内存读数，不能当成显存",
    "manual": "按你手动填的数字",
}


def recommend(budget_gb: Optional[float], kind: str, detail: str = "") -> dict:
    if kind not in KIND_TITLES:
        raise ValueError(f"未知的预算类型：{kind}")
    if budget_gb is None:
        return {
            "ok": False,
            "kind": kind,
            "detail": detail,
            "message": "没有可用的预算数字。先运行 check_machine.py，或用 --vram-gb / --ram-gb 填一个数。",
        }
    tier = tier_for_gb(budget_gb)
    caution = None
    if kind == "ram-only":
        caution = (
            "这次套表用的是内存，不是显存。它只能告诉你连内存都落在哪一档。"
            "独立显卡请改用 --vram-gb。准备只用 CPU 跑很小的模型时，内存才是主预算，而且会慢。"
        )
    elif kind == "unified":
        caution = (
            "统一内存要分给系统和正在开的软件。数字贴在档位边缘时，按更小的一档来。"
        )
    return {
        "ok": True,
        "budget_gb": round(budget_gb, 2),
        "kind": kind,
        "kind_title": KIND_TITLES[kind],
        "detail": detail,
        "tier": tier.key,
        "title": tier.title,
        "advice": tier.advice,
        "commands": list(tier.commands),
        "footer": FOOTER,
        "caution": caution,
    }


def recommend_for_report(report: MachineReport) -> dict:
    budget = suggested_budget(report)
    return recommend(budget["gb"], budget["kind"], budget["detail"])


def _wrap_sentences(text: str) -> str:
    parts = [part.strip() for part in text.split("。") if part.strip()]
    if not parts:
        return text
    body = "。\n".join(parts)
    if text.endswith("。"):
        body += "。"
    return body


def render_recommendation(result: dict) -> str:
    if not result.get("ok"):
        return result["message"] + "\n"
    lines = [
        f"{result['kind_title']}：{result['budget_gb']} GiB"
        + (f"（{result['detail']}）" if result.get("detail") else ""),
        f"落到经验表的「{result['title']}」。",
        "",
        _wrap_sentences(result["advice"]),
        "",
        "可以核对的命令：",
    ]
    for command in result["commands"]:
        lines.append(f"  {command}")
    if result.get("caution"):
        lines.extend(["", _wrap_sentences(result["caution"])])
    lines.extend(["", _wrap_sentences(result["footer"])])
    return "\n".join(lines) + "\n"
