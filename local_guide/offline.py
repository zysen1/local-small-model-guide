"""Run every step that does not need a GPU or a downloaded model."""

from __future__ import annotations

from local_guide.compare import default_canned_path, default_sample_path, render_plan, score_canned
from local_guide.decide import DEMOS, decide, render_decision
from local_guide.hardware import detect, render_report
from local_guide.ollama_api import render_dry_run
from local_guide.recommend import recommend_for_report, render_recommendation
from local_guide.samples import load_canned, load_samples
from local_guide.scoring import specialist_messages


def run_offline_report() -> str:
    report = detect()
    recommendation = recommend_for_report(report)
    samples = load_samples(default_sample_path())
    canned = load_canned(default_canned_path())
    first = samples.cases[0]
    dry = render_dry_run(
        "http://127.0.0.1:11434",
        "qwen2.5:7b",
        specialist_messages(first.text, samples.labels),
    )
    parts = [
        "离线检查：不下载模型，不要求显卡。对话只打印请求，不发送。",
        "口径：开源能本地跑的是 Qwen4-35B-A3B，不是一颗 3B 小模型。Ollama 默认包大约 36–37GB。云端旗舰 Qwen4-Max 只能走接口。",
        "",
        render_report(report).rstrip(),
        "",
        "—— 按硬件套经验表 ——",
        "",
        render_recommendation(recommendation).rstrip(),
        "",
        "—— 四条业务示例 ——",
        "",
    ]
    for scenario in DEMOS:
        parts.append(render_decision(scenario, decide(scenario)).rstrip())
        parts.append("")
    parts.extend(
        [
            "—— 小样本：两种用法 ——",
            "",
            render_plan(samples).rstrip(),
            "",
            score_canned(samples, canned).rstrip(),
            "",
            "—— 若本机已经有 Ollama，分类请求长这样 ——",
            "",
            dry.rstrip(),
            "",
            "真正发送请运行：python scripts/chat_ollama.py --preset classify-support",
            "前提是本机 Ollama 已启动，并且已经拉取 qwen2.5:7b。",
        ]
    )
    return "\n".join(parts) + "\n"
