"""显存对照表和可以推荐的命令。

分档沿用口播和原 README 的经验表，不是本仓库测出来的显存占用。
命令只保留笔记里核对过的那几条。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from local_guide.facts import (
    CMD_CODER_7B,
    CMD_LLAMA32,
    CMD_MEDGEMMA,
    CMD_QWEN25_7B,
    CMD_QWEN4,
    CMD_TRANSLATEGEMMA,
    OLLAMA_QWEN4_BF16_SIZE,
    OLLAMA_QWEN4_BF16_TAG,
    OLLAMA_QWEN4_PACKAGE,
    OLLAMA_QWEN4_Q4KM_SIZE,
    OLLAMA_QWEN4_Q4KM_TAG,
    UNSLOTH_24GB_START,
    UNSLOTH_4BIT_BUDGET,
)


@dataclass(frozen=True)
class Tier:
    key: str
    min_gb: float
    max_gb: float
    title: str
    advice: str
    commands: List[str]


def _qwen4_hold() -> str:
    return (
        f"Qwen4 的 Ollama 默认包{OLLAMA_QWEN4_PACKAGE}，这一档先不要下。"
        "开源能本地跑的是 Qwen4-35B-A3B，不是一颗 3B 小模型。"
        "检索日没有核对到可拉取的 Qwen4 7B 稠密标签，不要自己拼命令。"
    )


def _qwen4_possible() -> str:
    return (
        "这一档才开始碰 Qwen4-35B-A3B，而且要分清两条路。"
        f"Ollama 默认命令是 `{CMD_QWEN4}`，默认包{OLLAMA_QWEN4_PACKAGE}，"
        f"页面上还有 `{OLLAMA_QWEN4_Q4KM_TAG}`（{OLLAMA_QWEN4_Q4KM_SIZE}）。"
        f"名为 `{OLLAMA_QWEN4_BF16_TAG}` 的标签体积{OLLAMA_QWEN4_BF16_SIZE}，不要手滑下这个。"
        f"Unsloth 的指南写 4-bit {UNSLOTH_4BIT_BUDGET}，并建议 24GB 设备从 {UNSLOTH_24GB_START} 起；"
        "那是把 n-gram 表放到硬盘的路径，不是 Ollama 默认包的体积。"
        "官方说量化后一张显卡可以跑，官方没有说手机可以跑。"
    )


TIERS: List[Tier] = [
    Tier(
        key="below-8",
        min_gb=0,
        max_gb=8,
        title="不到对照表的 8G 档",
        advice=(
            "经验表从 8G 左右写起。机器更紧时，先换更小的模型把「能对话」这条链路跑通："
            f"`{CMD_LLAMA32}`。这个标签的体积本仓库没有另行核实，以下载时显示的为准。"
            + _qwen4_hold()
        ),
        commands=[CMD_LLAMA32],
    ),
    Tier(
        key="8",
        min_gb=8,
        max_gb=10,
        title="8G 左右",
        advice=(
            "先跑 3B 到 7B 的量化模型。医疗文本和影像的研究起点可以试 "
            f"`{CMD_MEDGEMMA}`，翻译可以试 `{CMD_TRANSLATEGEMMA}`。"
            "笔记里这两颗 4B 在 Ollama 页面大约是 3.3GB 量级，以你打开页面时的数字为准。"
            f"通用中文起步仍是 `{CMD_QWEN25_7B}`，大约四个 G 量级，以实际为准。"
            "7B 在 8G 上要把上下文留短，上下文一长，显存会被缓存顶满。"
            "MedGemma 是研究模型，不是诊疗器械。"
            + _qwen4_hold()
        ),
        commands=[CMD_MEDGEMMA, CMD_TRANSLATEGEMMA, CMD_QWEN25_7B],
    ),
    Tier(
        key="10-12",
        min_gb=10,
        max_gb=16,
        title="10–12G",
        advice=(
            "这一档适合 7B 到 8B。代码用 "
            f"`{CMD_CODER_7B}`（笔记里的 Ollama 体积约 4.7GB）。"
            "中文法律 InternLM2-Law-7B 也在这个尺寸，但笔记写明 Ollama 官方库通常没有同名条目，不要编一条运行命令。"
            "若你的数字已经接近 16G，可以看下一档的 14B，边缘档位仍建议先选更小的、把上下文留短。"
            "和 GPT-4o 对标的是 Qwen2.5-Coder 32B，不要把 32B 的分数安到 7B 上。"
            + _qwen4_hold()
        ),
        commands=[CMD_CODER_7B, CMD_QWEN25_7B],
    ),
    Tier(
        key="16",
        min_gb=16,
        max_gb=20,
        title="16G",
        advice=(
            "经验表写这一档可以看 14B，以及出图（原教程提到 SDXL / Flux 这一类）。"
            "本仓库没有新增出图命令，出图软件的安装以其官方文档为准。"
            "14B 的具体标签请在 Ollama 或 LM Studio 里按名字核对体积后再下。"
            + _qwen4_hold()
        ),
        commands=[CMD_QWEN25_7B],
    ),
    Tier(
        key="20-24",
        min_gb=20,
        max_gb=48,
        title="20–24G",
        advice=(
            "经验表写这一档可以看 32B 的 4-bit。"
            + _qwen4_possible()
            + "新手量化优先 Q4。先确认磁盘放得下默认包，再谈顺不顺。"
        ),
        commands=[CMD_QWEN4, CMD_CODER_7B],
    ),
    Tier(
        key="48",
        min_gb=48,
        max_gb=float("inf"),
        title="48G",
        advice=(
            "经验表写这一档可以看 70B 的 4-bit。70B 的具体标签以模型页体积为准，这里不编一个标签名。"
            + _qwen4_possible()
            + "显存更宽裕，不改变默认包的磁盘体积，也不把 Qwen4-Max 变成可本地部署的模型。Qwen4-Max 只能走接口。"
        ),
        commands=[CMD_QWEN4],
    ),
]

FOOTER = (
    "分档是经验表，不是实验室测量。实际还取决于量化、上下文长度、是否多模态、"
    "系统和其他程序占掉多少。卡在两档边缘时，选更小的模型。"
    "同尺寸优先选会回答问题的 Instruct 或 Chat，不选只会续写的 Base。"
    "量化先理解成减少每个参数占用的位数；新手优先 Q4，位数更高更接近原版，也更吃显存。"
)


def tier_for_gb(budget_gb: float) -> Tier:
    if budget_gb < 0:
        raise ValueError("预算不能是负数。")
    for tier in TIERS:
        if tier.min_gb <= budget_gb < tier.max_gb:
            return tier
    return TIERS[-1]


def find_tier(key: str) -> Optional[Tier]:
    for tier in TIERS:
        if tier.key == key:
            return tier
    return None
