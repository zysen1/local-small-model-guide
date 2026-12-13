#!/usr/bin/env python3
"""把不依赖模型的检查串起来：本机、分档、业务示例、小样本打分、请求预览。

    python scripts/run_offline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio
from local_guide.offline import run_offline_report


def main() -> None:
    configure_stdio()
    sys.stdout.write(run_offline_report())


if __name__ == "__main__":
    main()
