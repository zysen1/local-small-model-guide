#!/usr/bin/env python3
"""判断下一步该用云端、本地通用、专精模型，还是先别微调。

不预测准确率。无参数时演示四条示例。

    python scripts/decide_scenario.py
    python scripts/decide_scenario.py --narrow yes --open-ended no --sensitive yes \\
        --offline yes --repeats often --labeled-pairs 5 --have-metric yes \\
        --domain medical --name "病历留在本地"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.cli_util import configure_stdio, fail, print_json, yes_no
from local_guide.decide import DEMOS, DOMAINS, Decision, Scenario, decide, render_decision


def scenario_from_args(args: argparse.Namespace) -> Scenario:
    missing = [
        label
        for label, value in (
            ("--narrow", args.narrow),
            ("--open-ended", args.open_ended),
            ("--sensitive", args.sensitive),
            ("--offline", args.offline),
            ("--repeats", args.repeats),
            ("--labeled-pairs", args.labeled_pairs),
            ("--have-metric", args.have_metric),
            ("--domain", args.domain),
        )
        if value is None
    ]
    if missing:
        fail("判断你自己的场景时，这些参数都要给：" + "、".join(missing))
    try:
        scenario = Scenario(
            name=args.name or "你描述的场景",
            narrow=yes_no(args.narrow, "--narrow"),
            open_ended=yes_no(args.open_ended, "--open-ended"),
            sensitive=yes_no(args.sensitive, "--sensitive"),
            offline=yes_no(args.offline, "--offline"),
            repeats=args.repeats,
            labeled_pairs=args.labeled_pairs,
            have_metric=yes_no(args.have_metric, "--have-metric"),
            prompt_still_fails=yes_no(args.prompt_still_fails, "--prompt-still-fails"),
            domain=args.domain,
        )
        scenario.validate()
    except ValueError as exc:
        fail(str(exc))
    return scenario


def emit(scenario: Scenario, decision: Decision, as_json: bool) -> None:
    if as_json:
        payload = {"scenario": scenario.name, "decision": decision.to_dict()}
        print_json(payload)
        return
    sys.stdout.write(render_decision(scenario, decision))


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="按业务事实选择下一步，不编造成绩。")
    parser.add_argument("--demo", action="store_true", help="演示内置示例。不带其它参数时也会演示")
    parser.add_argument("--name", default="")
    parser.add_argument("--narrow", choices=["yes", "no"])
    parser.add_argument("--open-ended", choices=["yes", "no"])
    parser.add_argument("--sensitive", choices=["yes", "no"])
    parser.add_argument("--offline", choices=["yes", "no"])
    parser.add_argument("--repeats", choices=["rare", "often"])
    parser.add_argument("--labeled-pairs", type=int)
    parser.add_argument("--have-metric", choices=["yes", "no"])
    parser.add_argument("--prompt-still-fails", choices=["yes", "no"], default="no")
    parser.add_argument("--domain", choices=DOMAINS)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    own = any(
        value is not None
        for value in (
            args.narrow,
            args.open_ended,
            args.sensitive,
            args.offline,
            args.repeats,
            args.labeled_pairs,
            args.have_metric,
            args.domain,
        )
    )
    if args.demo or not own:
        if not args.json:
            sys.stdout.write("没有传入完整的业务参数。下面用四条示例演示规则。\n\n")
        for scenario in DEMOS:
            emit(scenario, decide(scenario), args.json)
            if not args.json:
                sys.stdout.write("\n")
        if not own:
            sys.stdout.write(
                "判断你自己的事时，补上 --narrow --open-ended --sensitive --offline "
                "--repeats --labeled-pairs --have-metric --domain。\n"
                "domain 可以是：" + "、".join(DOMAINS) + "。\n"
                "10 条样本是教程里的练习门槛，不是训练集大小。\n"
            )
        return

    scenario = scenario_from_args(args)
    emit(scenario, decide(scenario), args.json)


if __name__ == "__main__":
    main()
