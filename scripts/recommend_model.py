#!/usr/bin/env python3
"""按经验显存表推荐先跑哪一档模型和哪几条已核对的命令。

表本身不是测量值。Qwen4 默认包大约 36–37GB，和 Unsloth 的 21–25GB 路径分开说。

    python scripts/recommend_model.py --vram-gb 8
    python scripts/recommend_model.py --vram-gb 24
    python scripts/recommend_model.py --from-json machine.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, fail, print_json
from local_guide.hardware import GpuInfo, MachineReport
from local_guide.recommend import recommend, recommend_for_report, render_recommendation


def report_from_json(path: Path) -> MachineReport:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"读不到检查结果：{exc}")
    gpus = []
    for item in raw.get("gpus") or []:
        gpus.append(
            GpuInfo(
                name=str(item.get("name") or "gpu"),
                memory_mib=item.get("memory_mib"),
                source=str(item.get("source") or "json"),
            )
        )
    return MachineReport(
        os=str(raw.get("os") or ""),
        arch=str(raw.get("arch") or ""),
        python=str(raw.get("python") or ""),
        ram_bytes=raw.get("ram_bytes"),
        ram_source=str(raw.get("ram_source") or ""),
        apple_silicon=bool(raw.get("apple_silicon")),
        unified_memory=bool(raw.get("unified_memory")),
        gpus=gpus,
        gpu_note=str(raw.get("gpu_note") or ""),
    )


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="按显存或内存把机器放进经验分档。")
    parser.add_argument("--vram-gb", type=float, help="独立显卡显存，单位 GiB")
    parser.add_argument("--ram-gb", type=float, help="没有显卡读数时手动填的内存，单位 GiB")
    parser.add_argument("--unified", action="store_true", help="把 --ram-gb 当成 Apple 统一内存")
    parser.add_argument("--from-json", type=Path, help="check_machine.py --json 的输出文件")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    chosen = [args.vram_gb is not None, args.ram_gb is not None, args.from_json is not None]
    if sum(chosen) > 1:
        fail("一次只选一种输入：--vram-gb、--ram-gb 或 --from-json。")
    if args.unified and args.ram_gb is None:
        fail("--unified 要和 --ram-gb 一起用。")
    if not any(chosen):
        fail("请提供 --vram-gb、--ram-gb，或 --from-json。不确定显存时先跑 check_machine.py。")

    try:
        if args.from_json is not None:
            result = recommend_for_report(report_from_json(args.from_json))
        elif args.vram_gb is not None:
            result = recommend(args.vram_gb, "manual", "你填的显存")
            result["kind_title"] = "按你填的显存"
        else:
            kind = "unified" if args.unified else "ram-only"
            detail = "你填的统一内存" if args.unified else "你填的内存"
            result = recommend(args.ram_gb, kind, detail)
    except ValueError as exc:
        fail(str(exc))

    if args.json:
        print_json(result)
        return
    sys.stdout.write(render_recommendation(result))


if __name__ == "__main__":
    main()
