"""手册和脚本共用的、已经核对过的常量。

检索日：2026-12-13。出处见 docs/SOURCES.md。
这里只放笔记里出现过的数字和命令，方便推荐语和估算共用同一套口径。
"""

from __future__ import annotations

# Qwen4-35B-A3B。模型卡与 HF Blog 的口径并列，不合并成一个「更好听」的数字。
QWEN4_MAIN_PARAMS_B = 35
QWEN4_ACTIVE_CARD_B = 3
QWEN4_ACTIVE_BLOG_B = 3.8
QWEN4_NGRAM_B = 20
QWEN4_MTP_B = 2
QWEN4_TOTAL_BLOG_B = 56
QWEN4_CONTEXT_TOKENS = 1_048_576

# Ollama 库页面标注的是下载包体积，不是 Unsloth 那条量化路径的内存占用。
OLLAMA_QWEN4_PACKAGE = "大约 36–37GB"
OLLAMA_QWEN4_Q4KM_TAG = "qwen4:35b-a3b-q4_K_M"
OLLAMA_QWEN4_Q4KM_SIZE = "约 37GB"
OLLAMA_QWEN4_BF16_TAG = "bf16"
OLLAMA_QWEN4_BF16_SIZE = "约 114GB"

# Unsloth 指南里的硬件表，不是 Ollama 默认包。
UNSLOTH_4BIT_BUDGET = "约 21–25 GB（RAM+VRAM 或统一内存）"
UNSLOTH_24GB_START = "UD-IQ4_XS"

# 教程里已经写过、本仓库继续沿用的 Ollama 命令。不要另造标签。
CMD_QWEN25_7B = "ollama run qwen2.5:7b"
CMD_LLAMA32 = "ollama run llama3.2"
CMD_QWEN4 = "ollama run qwen4"
CMD_MEDGEMMA = "ollama run medgemma"
CMD_TRANSLATEGEMMA = "ollama run translategemma"
CMD_CODER_7B = "ollama run qwen2.5-coder:7b"

# 动手门槛：沿用教程「先拿 10 个真实问题来考」，不是论文给出的最少训练样本。
PRACTICE_SAMPLE_COUNT = 10

QWEN4_SKETCH_NOTE = (
    "35B 是主参数。模型卡还另写了约 20B 的 n-gram embedding 和约 2B 的 MTP；"
    "HF Blog 把主参数、激活口径和 PLE 加在一起写成大约 56B。"
    "只拿 35B 乘每参数字节，会把体积低估。"
    f"Ollama 官方库默认包页面标注{OLLAMA_QWEN4_PACKAGE}；"
    f"Unsloth 写的 4-bit {UNSLOTH_4BIT_BUDGET}，是把 n-gram 表放到磁盘的另一条路径。"
    "这两个数不要相加，也不要互相替代。"
)
