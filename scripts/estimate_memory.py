#!/usr/bin/env python3
"""估算权重体积；在你提供层数和头数时估算上下文缓存。

Qwen4 的层数不在核对笔记里，脚本拒绝替你编一个。

    python scripts/estimate_memory.py --params-b 7 --quant q4
    python scripts/estimate_memory.py --params-b 35 --quant q4 --qwen4-main
    python scripts/estimate_memory.py --kv-layers 32 --kv-heads 8 --head-dim 128 --context 4096
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, fail
from local_guide.estimate import EstimateError, render_kv, render_qwen4_refusal, render_weight


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="按公式估算权重和上下文缓存，不冒充实测显存。")
    parser.add_argument("--params-b", type=float, help="参数量，单位十亿。例如 7 或 35")
    parser.add_argument("--quant", default="q4", help="fp16、bf16、q8 或 q4。默认 q4")
    parser.add_argument(
        "--qwen4-main",
        action="store_true",
        help="声明 --params-b 只是 Qwen4 主参数，并打印 n-gram / Ollama / Unsloth 的口径差别",
    )
    parser.add_argument("--qwen4-kv", action="store_true", help="想估算 Qwen4 上下文缓存时使用；脚本会拒绝并说明原因")
    parser.add_argument("--kv-layers", type=int)
    parser.add_argument("--kv-heads", type=int)
    parser.add_argument("--head-dim", type=int)
    parser.add_argument("--context", type=int)
    parser.add_argument("--bytes-per-elem", type=int, default=2, help="缓存每个元素的字节数，默认 2")
    args = parser.parse_args()

    kv_flags = [args.kv_layers, args.kv_heads, args.head_dim, args.context]
    kv_requested = any(value is not None for value in kv_flags)
    if kv_requested and any(value is None for value in kv_flags):
        fail("估算缓存要同时给出 --kv-layers --kv-heads --head-dim --context。缺一个就不会替你假设。")
    if args.params_b is None and not kv_requested and not args.qwen4_kv:
        fail("至少做一件事：--params-b，或四个 KV 参数，或 --qwen4-kv。")

    try:
        if args.qwen4_kv:
            sys.stdout.write(render_qwen4_refusal())
        if args.params_b is not None:
            sys.stdout.write(render_weight(args.params_b, args.quant, qwen4_main=args.qwen4_main))
        if kv_requested:
            sys.stdout.write(
                render_kv(
                    args.kv_layers,
                    args.kv_heads,
                    args.head_dim,
                    args.context,
                    args.bytes_per_elem,
                )
            )
    except EstimateError as exc:
        fail(str(exc))


if __name__ == "__main__":
    main()
