"""python -m local_guide  →  不依赖模型的那一整路。"""

from __future__ import annotations

import sys

from local_guide.cli_util import configure_stdio
from local_guide.offline import run_offline_report


def main() -> None:
    configure_stdio()
    sys.stdout.write(run_offline_report())


if __name__ == "__main__":
    main()
