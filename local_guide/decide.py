"""用业务事实决定下一步：云端、本地通用、换专精模型，还是先别微调。

规则和手册第 7–11 节是同一套。输出是下一步动作，不是准确率预测。
「10 条样本」沿用教程里的动手门槛，不是某个论文的最少训练量。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import List, Optional

from local_guide.facts import (
    CMD_CODER_7B,
    CMD_MEDGEMMA,
    CMD_QWEN25_7B,
    CMD_TRANSLATEGEMMA,
    PRACTICE_SAMPLE_COUNT,
)

DOMAINS = (
    "general",
    "medical",
    "translation",
    "legal_zh",
    "code",
    "tools",
    "customer",
)


@dataclass(frozen=True)
class Scenario:
    name: str
    narrow: bool
    open_ended: bool
    sensitive: bool
    offline: bool
    repeats: str
    labeled_pairs: int
    have_metric: bool
    prompt_still_fails: bool
    domain: str

    def validate(self) -> None:
        if self.repeats not in {"rare", "often"}:
            raise ValueError("repeats 只能是 rare（偶尔）或 often（频繁）。")
        if self.labeled_pairs < 0:
            raise ValueError("已有的成对样本数不能是负数。")
        if self.domain not in DOMAINS:
            known = "、".join(DOMAINS)
            raise ValueError(f"domain 只能是 {known}。")


@dataclass(frozen=True)
class Decision:
    action: str
    headline: str
    reasons: List[str]
    command: Optional[str]
    do_not: List[str]

    def to_dict(self) -> dict:
        return asdict(self)


def _specialist(domain: str) -> tuple[Optional[str], str]:
    if domain == "medical":
        return (
            CMD_MEDGEMMA,
            "MedGemma 是医疗方向的研究起点，不是诊疗器械。模型输出不能当作诊断。",
        )
    if domain == "translation":
        return (
            CMD_TRANSLATEGEMMA,
            "TranslateGemma 专精翻译。官方说 4B 接近更大的 12B 基线，不是「超过谷歌闭源翻译产品」。",
        )
    if domain == "code":
        return (
            CMD_CODER_7B,
            "本地先跑 7B。官方说和 GPT-4o 有竞争力的是同系列 32B，不要把 32B 的分数安到 7B 上。",
        )
    if domain == "legal_zh":
        return (
            None,
            "InternLM2-Law-7B 可以在项目仓库找到权重。笔记写明 Ollama 官方库通常没有同名条目，这里不编运行命令。LawBench 分数是项目方自报。",
        )
    if domain == "tools":
        return (
            None,
            "xLAM-1B 专精函数调用，模型卡提供 GGUF。笔记没有给出核对过的 ollama run 命令。它不是通用聊天模型。",
        )
    if domain == "customer":
        return (
            None,
            "Checkr 和 Observe.AI 说明窄分类里专精模型可以更准、更快、更便宜，但那是企业案例，没有一条给你复现的官方 Ollama 命令。你自己的类别，先用本地通用模型打分。",
        )
    return CMD_QWEN25_7B, "先用通用中文 Instruct 把链路跑通。"


def decide(scenario: Scenario) -> Decision:
    scenario.validate()
    n = PRACTICE_SAMPLE_COUNT
    command, specialist_note = _specialist(scenario.domain)
    stay = []
    if scenario.sensitive:
        stay.append("数据不能出机器。Qwen4-Max 只能走接口，原文会离开你的电脑，不适合作为这一步。")
    if scenario.offline:
        stay.append("你要求离线。云端模型在断网时不可用。")

    if not scenario.narrow and not scenario.open_ended:
        return Decision(
            action="clarify-task",
            headline="先把任务写成一句：输入是什么，怎样算合格。",
            reasons=[
                "现在既不像开放推理，也没有收成一件反复做的事。工具无法替你选模型。",
                "写得出来，再回到这个脚本。写不出来，先不要买卡，也不要微调。",
            ],
            command=None,
            do_not=["不要为了「先有一个本地 AI」去下载最大的包。"],
        )

    if scenario.open_ended and not scenario.narrow:
        if scenario.sensitive or scenario.offline:
            return Decision(
                action="local-draft",
                headline="数据必须留在本地。用本地通用模型出草稿，人来收口。",
                reasons=stay
                + [
                    "这是开放题，不是窄任务。本地小模型的优势在位置和专精，不在智商上限。",
                    "草稿可以本地打，最终判断留给人。不要把开放推理的质量预期设成云端旗舰。",
                ],
                command=CMD_QWEN25_7B,
                do_not=[
                    "不要微调一颗模型来「学会思考一切」。",
                    "不要下载 Qwen4 的默认包来替代把任务说清楚。",
                ],
            )
        return Decision(
            action="cloud-general",
            headline="这是开放题，而且数据可以离开本机。用云端通用大模型把题想清楚。",
            reasons=[
                "任务不窄，调用形态也不固定。专精小模型没有施展的那件「一件事」。",
                "云端旗舰换来的是上限，付的是费用、网络和数据出域。这笔账在开放题上往往成立。",
            ],
            command=None,
            do_not=[
                "不要为了开放题先买显卡。",
                "Qwen4-Max 只能走接口，本机拉取不到这颗旗舰。",
            ],
        )

    # 下面都是窄任务。微调相关的出口要先于「先换模型」，避免成片的错误被一句命令盖住。
    if scenario.prompt_still_fails and not scenario.have_metric:
        return Decision(
            action="define-metric",
            headline="提示词已经压不住错误，但你还没有对错标准。先定义怎样算对。",
            reasons=[
                "没有标准，微调只是把不确定自动化。你无法知道新权重是变好了还是记住了训练集。",
                specialist_note,
            ],
            command=None,
            do_not=["不要在说不清对错的时候开始微调。"],
        )

    if (
        scenario.prompt_still_fails
        and scenario.have_metric
        and scenario.labeled_pairs >= n
        and scenario.repeats == "often"
    ):
        return Decision(
            action="consider-finetune",
            headline="值得单列一次小规模微调试验，并用没参与训练的样本验收。",
            reasons=[
                "任务窄，调用勤，错误在换了提示之后仍然成片出现，而且你手里有对错标准。",
                f"成对样本至少 {scenario.labeled_pairs} 条，过了教程里的 {n} 条动手门槛。这不是「够训练」的证明，只说明你已经能看出模式。",
                "留出一份不参与训练的样本。验收不过，就停，不要把试验权重拿去接客户。",
                specialist_note,
            ]
            + stay,
            command=command if scenario.domain in {"medical", "translation", "code"} else CMD_QWEN25_7B,
            do_not=[
                "本仓库不提供微调脚本，也不报一个魔法样本数。",
                "Predibase 写的平均不到 8 美元是他们平台上的自报，不是你的报价。",
            ],
        )

    if scenario.prompt_still_fails and scenario.have_metric and scenario.labeled_pairs < n:
        return Decision(
            action="collect-samples",
            headline=f"错误已经成片，但成对样本还不到 {n} 条。先补样本，不要微调。",
            reasons=[
                f"教程里的 {n} 条是「拿真实问题来考」的门槛，不是训练集大小。现在只有 {scenario.labeled_pairs} 条。",
                "样本要覆盖你真正会遇到的说法，并留下以后不参与训练的那几条。",
                specialist_note,
            ],
            command=command,
            do_not=["不要用个位数样本微调后宣称超过通用大模型。"],
        )

    if scenario.prompt_still_fails and scenario.have_metric and scenario.repeats != "often":
        return Decision(
            action="fix-by-hand",
            headline="错误还在，但调用不勤。继续用现在的模型，人把剩下的改掉。",
            reasons=[
                "微调的成本要靠重复调用摊薄。偶尔才跑一次的任务，改提示词和人工校对更划算。",
                specialist_note,
            ],
            command=command or CMD_QWEN25_7B,
            do_not=["不要为了低频任务准备训练流水线。"],
        )

    if scenario.domain in {"medical", "translation", "code", "legal_zh", "tools"}:
        reasons = [
            "任务是窄的。先换这个方向上已经存在的专精模型，用你自己的样本打分。",
            specialist_note,
            "专精的第一步也可以是提示词：把输出收成固定格式。权重是下一步，不是第一步。",
        ]
        if scenario.labeled_pairs < n:
            reasons.append(
                f"你现在有 {scenario.labeled_pairs} 条成对样本，够开始打分，不够用来决定微调。"
            )
        reasons.extend(stay)
        do_not = ["先不要微调。现成的专精权重和更严的输出格式都还没试完。"]
        if scenario.domain == "medical":
            do_not.append("不要用输出结果指导诊疗。")
        return Decision(
            action="try-specialist",
            headline="先换专精模型或专精用法，用你自己的样本看对错和延迟。",
            reasons=reasons,
            command=command,
            do_not=do_not,
        )

    reasons = [
        "任务窄，但清单里没有一颗可以替你下载的现成模型。先用本地通用 Instruct，把输出收成固定标签或固定字段。",
        specialist_note,
    ]
    if scenario.labeled_pairs < n:
        reasons.append(
            f"再用至少 {n} 条真实样本给它打分。{n} 这个数来自教程的练习门槛。"
        )
    reasons.extend(stay)
    return Decision(
        action="local-general",
        headline="先求通：本地通用 Instruct，加上你自己的评分样本。",
        reasons=reasons,
        command=CMD_QWEN25_7B,
        do_not=["通了以后再决定要不要换更大的模型。不要把顺序倒过来。"],
    )


DEMOS: List[Scenario] = [
    Scenario(
        name="开放题：构思一个新功能，数据可以上云",
        narrow=False,
        open_ended=True,
        sensitive=False,
        offline=False,
        repeats="rare",
        labeled_pairs=0,
        have_metric=False,
        prompt_still_fails=False,
        domain="general",
    ),
    Scenario(
        name="窄任务：病历相关文本留在本地",
        narrow=True,
        open_ended=False,
        sensitive=True,
        offline=True,
        repeats="often",
        labeled_pairs=5,
        have_metric=True,
        prompt_still_fails=False,
        domain="medical",
    ),
    Scenario(
        name="窄任务：客服原因分类，提示词已经压不住",
        narrow=True,
        open_ended=False,
        sensitive=True,
        offline=False,
        repeats="often",
        labeled_pairs=30,
        have_metric=True,
        prompt_still_fails=True,
        domain="customer",
    ),
    Scenario(
        name="还没说清要模型做什么",
        narrow=False,
        open_ended=False,
        sensitive=False,
        offline=False,
        repeats="rare",
        labeled_pairs=0,
        have_metric=False,
        prompt_still_fails=False,
        domain="general",
    ),
]


def render_decision(scenario: Scenario, decision: Decision) -> str:
    lines = [f"场景：{scenario.name}", f"下一步：{decision.headline}", "原因："]
    for reason in decision.reasons:
        lines.append(f"  - {reason}")
    if decision.command:
        lines.append(f"可核对的命令：{decision.command}")
    else:
        lines.append("可核对的命令：这一步没有可以推荐的 ollama run。")
    lines.append("先不要：")
    for item in decision.do_not:
        lines.append(f"  - {item}")
    return "\n".join(lines) + "\n"
