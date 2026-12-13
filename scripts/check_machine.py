#!/usr/bin/env python3
"""检查本机系统、内存、独立显卡、磁盘和 Ollama 是否在。

不下载模型。没有 nvidia-smi 时照样成功，并说明内存不是显存。

    python scripts/check_machine.py
    python scripts/check_machine.py --json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, print_json
from local_guide.hardware import detect, render_report, suggested_budget


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="检查跑本地模型前能看到的本机事实。")
    parser.add_argument("--json", action="store_true", help="打印 JSON，给 recommend_model.py --from-json 用")
    args = parser.parse_args()
    report = detect()
    if args.json:
        payload = report.to_dict()
        payload["suggested_budget"] = suggested_budget(report)
        print_json(payload)
        return
    sys.stdout.write(render_report(report))


if __name__ == "__main__":
    main()
