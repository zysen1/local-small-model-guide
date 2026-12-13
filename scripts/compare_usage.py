#!/usr/bin/env python3
"""用同一小样本对比「通用聊天式提示」和「只准输出标签的专精用法」。

默认不连接模型，用仓库里写好的假回复演示打分器。
加上 --ollama 才向本机 Ollama 发请求，并记录延迟。

    python scripts/compare_usage.py
    python scripts/compare_usage.py --samples examples/support_samples.json --no-canned
    python scripts/compare_usage.py --ollama --general-model qwen2.5:7b --specialist-model qwen2.5:7b
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, fail
from local_guide.compare import (
    default_canned_path,
    default_sample_path,
    render_plan,
    run_ollama,
    score_canned,
)
from local_guide.ollama_api import OllamaError
from local_guide.samples import SampleError, load_canned, load_samples


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="小样本对比两种用法。默认不下载、不请求模型。")
    parser.add_argument("--samples", type=Path, default=default_sample_path())
    parser.add_argument("--canned", type=Path, default=None, help="假回复文件。默认只配对仓库自带样本")
    parser.add_argument("--no-canned", action="store_true", help="只打印提示和打分方法，不演示假回复")
    parser.add_argument("--ollama", action="store_true", help="向本机 Ollama 发送。没有服务就会失败")
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--general-model", default="qwen2.5:7b")
    parser.add_argument("--specialist-model", default="qwen2.5:7b")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    try:
        samples = load_samples(args.samples)
    except SampleError as exc:
        fail(str(exc))

    sys.stdout.write(render_plan(samples))
    sys.stdout.write("\n")

    use_canned = not args.no_canned and not args.ollama
    if args.canned is not None:
        use_canned = not args.no_canned
    if use_canned:
        canned_path = args.canned
        if canned_path is None:
            if args.samples.resolve() != default_sample_path().resolve():
                sys.stdout.write("这是你自己的样本，没有默认假回复。加上 --canned，或改用 --ollama。\n")
                return
            canned_path = default_canned_path()
        try:
            canned = load_canned(canned_path)
            sys.stdout.write(score_canned(samples, canned))
        except SampleError as exc:
            fail(str(exc))

    if not args.ollama:
        sys.stdout.write(
            "\n没有请求模型。本机已经拉取模型时，加上 --ollama 才会测延迟。\n"
            "两颗模型名字相同时，比的是提示词，不是两颗权重。\n"
        )
        return

    try:
        sys.stdout.write(
            run_ollama(
                samples,
                host=args.host,
                general_model=args.general_model,
                specialist_model=args.specialist_model,
                timeout=args.timeout,
            )
        )
    except OllamaError as exc:
        fail(str(exc))


if __name__ == "__main__":
    main()
