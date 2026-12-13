"""Compare a general prompt and a specialist prompt on the same small set.

Default path scores canned replies so it runs with no model and no GPU.
Passing --ollama sends both prompts to a local server and records latency.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import List, Optional

from local_guide.ollama_api import assistant_text, post_chat, tokens_per_second
from local_guide.samples import SampleSet, canned_reply
from local_guide.scoring import general_messages, score_output, specialist_messages, summarize

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SAMPLES = ROOT / "examples" / "support_samples.json"
DEFAULT_CANNED = ROOT / "examples" / "canned_outputs.json"


def render_plan(samples: SampleSet) -> str:
    lines = [
        f"任务：{samples.task}",
        f"说明：{samples.disclaimer}",
        f"标签：{'、'.join(samples.labels)}",
        f"样本：{samples.source}",
        "",
        "两边都看得到同一组标签。差别只在用法：",
        "  通用用法允许模型解释；专精用法要求只输出一个标签。",
        "这比的是可控性。它不是两颗模型的公开榜单，也不能换成准确率宣传。",
        "若要换一颗专精权重，请另做一次实验，并确认那颗模型就是为这件事训练的。",
        "",
        "将要发送的提示：",
    ]
    for case in samples.cases:
        lines.append(f"[{case.id}] 标准答案（只用于打分，不放进提示）：{case.expected}")
        lines.append("  通用：")
        lines.append("    " + general_messages(case.text, samples.labels)[0]["content"].replace("\n", "\n    "))
        spec = specialist_messages(case.text, samples.labels)
        lines.append("  专精系统提示：")
        lines.append("    " + spec[0]["content"])
        lines.append("  专精用户原话：")
        lines.append("    " + spec[1]["content"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def score_canned(samples: SampleSet, canned: dict) -> str:
    rows_general = []
    rows_special = []
    lines = [
        "下面用仓库写好的假回复演示打分器。",
        canned["disclaimer"],
        "",
    ]
    for case in samples.cases:
        general = canned_reply(canned["by_case"], case.id, "general")
        special = canned_reply(canned["by_case"], case.id, "specialist")
        g = score_output(general, samples.labels, case.expected)
        s = score_output(special, samples.labels, case.expected)
        rows_general.append(g)
        rows_special.append(s)
        lines.append(
            f"[{case.id}] 通用 格式{'通过' if g['format_ok'] else '不合格'}，"
            f"{'命中' if g['correct'] else '未命中'}。回复：{general}"
        )
        lines.append(
            f"[{case.id}] 专精 格式{'通过' if s['format_ok'] else '不合格'}，"
            f"{'命中' if s['correct'] else '未命中'}。回复：{special}"
        )
    gsum = summarize(rows_general)
    ssum = summarize(rows_special)
    lines.extend(
        [
            "",
            f"通用用法：{gsum['correct']}/{gsum['total']} 命中，{gsum['format_ok']}/{gsum['total']} 格式通过。",
            f"专精用法：{ssum['correct']}/{ssum['total']} 命中，{ssum['format_ok']}/{ssum['total']} 格式通过。",
            "这组数字只描述上面那些假回复，不是任何模型的成绩。",
        ]
    )
    return "\n".join(lines) + "\n"


def run_ollama(
    samples: SampleSet,
    host: str,
    general_model: str,
    specialist_model: str,
    timeout: float,
) -> str:
    """Send both usages to a local Ollama and report correctness plus latency."""
    lines = [
        f"通用模型：{general_model}",
        f"专精用法模型：{specialist_model}",
    ]
    if general_model == specialist_model:
        lines.append("两颗名字相同。这次比的是两种提示词，不是两颗权重。")
    lines.append("延迟是本机这一次的墙钟时间。换机器、换上下文，数字会变。")
    lines.append("")
    rows_general = []
    rows_special = []
    for case in samples.cases:
        for style, model, messages, bucket in (
            ("通用", general_model, general_messages(case.text, samples.labels), rows_general),
            (
                "专精",
                specialist_model,
                specialist_messages(case.text, samples.labels),
                rows_special,
            ),
        ):
            started = time.perf_counter()
            payload = post_chat(host, model, messages, timeout=timeout)
            elapsed = time.perf_counter() - started
            text = assistant_text(payload)
            scored = score_output(text, samples.labels, case.expected)
            bucket.append(scored)
            speed = tokens_per_second(payload)
            speed_text = "响应里没有 eval_count / eval_duration，不报 tokens/s" if speed is None else f"{speed:.2f} tokens/s（由响应字段换算）"
            lines.append(
                f"[{case.id}] {style} {elapsed:.2f}s，{speed_text}，"
                f"格式{'通过' if scored['format_ok'] else '不合格'}，"
                f"{'命中' if scored['correct'] else '未命中'}。"
            )
            lines.append(f"    回复：{text.strip()}")
    gsum = summarize(rows_general)
    ssum = summarize(rows_special)
    lines.extend(
        [
            "",
            f"通用用法：{gsum['correct']}/{gsum['total']} 命中，{gsum['format_ok']}/{gsum['total']} 格式通过。",
            f"专精用法：{ssum['correct']}/{ssum['total']} 命中，{ssum['format_ok']}/{ssum['total']} 格式通过。",
            "样本只有几条，这个比例不能写成「超过某颗大模型」。",
        ]
    )
    return "\n".join(lines) + "\n"


def default_sample_path() -> Path:
    return DEFAULT_SAMPLES


def default_canned_path() -> Path:
    return DEFAULT_CANNED
