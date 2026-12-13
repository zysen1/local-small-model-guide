#!/usr/bin/env python3
"""向本机 Ollama 发一次对话，或只打印请求。

    python scripts/chat_ollama.py --dry-run --preset hello
    python scripts/chat_ollama.py --dry-run --preset classify-support
    python scripts/chat_ollama.py --preset hello

真正发送需要本机 Ollama 已启动，且对应模型已经拉取。默认模型是 qwen2.5:7b。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, fail, print_json
from local_guide.facts import CMD_QWEN25_7B
from local_guide.ollama_api import (
    DEFAULT_HOST,
    OllamaError,
    assistant_text,
    post_chat,
    render_dry_run,
    tokens_per_second,
)
from local_guide.samples import SampleError, load_samples
from local_guide.scoring import specialist_messages


def messages_for(args: argparse.Namespace) -> list:
    if args.preset == "hello":
        return [{"role": "user", "content": "用三句话介绍你自己。"}]
    if args.preset == "classify-support":
        try:
            samples = load_samples(ROOT / "examples" / "support_samples.json")
        except SampleError as exc:
            fail(str(exc))
        case = samples.cases[0]
        return specialist_messages(case.text, samples.labels)
    if not args.prompt:
        fail("请提供 --prompt，或使用 --preset hello / --preset classify-support。")
    messages = []
    if args.system:
        messages.append({"role": "system", "content": args.system})
    messages.append({"role": "user", "content": args.prompt})
    return messages


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="调用本机 Ollama，或只打印请求。")
    parser.add_argument("--model", default="qwen2.5:7b", help=f"默认与教程第一条一致：{CMD_QWEN25_7B}")
    parser.add_argument("--prompt", default="", help="用户这句话")
    parser.add_argument("--system", default="", help="可选的系统提示，用来把任务收窄")
    parser.add_argument("--preset", choices=["hello", "classify-support"], help="内置的第一句对话，或一条客服分类")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--dry-run", action="store_true", help="只打印请求，不连接")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    messages = messages_for(args)
    if args.dry_run:
        text = render_dry_run(args.host, args.model, messages)
        if args.json:
            print_json({"dry_run": True, "host": args.host, "model": args.model, "messages": messages})
            return
        sys.stdout.write(text)
        return

    try:
        payload = post_chat(args.host, args.model, messages, timeout=args.timeout)
    except OllamaError as exc:
        sys.stderr.write(str(exc) + "\n\n")
        sys.stderr.write(render_dry_run(args.host, args.model, messages))
        raise SystemExit(2)
    text = assistant_text(payload)
    speed = tokens_per_second(payload)
    if args.json:
        print_json(
            {
                "model": args.model,
                "content": text,
                "tokens_per_second": speed,
            }
        )
        return
    sys.stdout.write(text.rstrip() + "\n")
    if speed is None:
        sys.stdout.write("响应里没有 eval_count 和 eval_duration，不换算 tokens/s。\n")
    else:
        sys.stdout.write(f"生成速度约 {speed:.2f} tokens/s（由响应字段换算，不是实验室基准）。\n")


if __name__ == "__main__":
    main()
