"""估算权重大概占多少，以及在你提供结构参数时上下文缓存占多少。

权重公式是教学用的数量级：参数量（十亿）× 每参数字节 = 十进制 GB。
它不含 KV cache、运行时、GGUF 打包和 Qwen4 的 n-gram 表。
Qwen4 的层数、头数不在已核对笔记里，脚本不会替你填。
"""

from __future__ import annotations

from local_guide.facts import (
    QWEN4_MAIN_PARAMS_B,
    QWEN4_MTP_B,
    QWEN4_NGRAM_B,
    QWEN4_SKETCH_NOTE,
    QWEN4_TOTAL_BLOG_B,
)

# 每参数字节。Q4 按 4/8=0.5 计算，不含 GGUF 分组缩放的那一点额外开销。
QUANT_BYTES = {
    "fp16": 2.0,
    "bf16": 2.0,
    "q8": 1.0,
    "q4": 0.5,
}


class EstimateError(ValueError):
    """The user asked for an estimate the script refuses to invent."""


def weight_gb(params_b: float, quant: str) -> float:
    """Decimal gigabytes of weights only. 1 GB = 10^9 bytes."""
    if params_b <= 0:
        raise EstimateError("参数量要用正数，单位是十亿（B）。")
    key = quant.lower()
    if key not in QUANT_BYTES:
        known = "、".join(sorted(QUANT_BYTES))
        raise EstimateError(f"量化只能是 {known}。收到的是 {quant!r}。")
    return params_b * QUANT_BYTES[key]


def to_gib(decimal_gb: float) -> float:
    """Convert decimal GB (1e9 bytes) to GiB (1024^3 bytes)."""
    return decimal_gb * 1_000_000_000 / (1024**3)


def kv_cache_bytes(
    layers: int,
    kv_heads: int,
    head_dim: int,
    context: int,
    bytes_per_elem: int,
) -> int:
    """Bytes for key and value caches.

    2 × layers × kv_heads × head_dim × context × bytes_per_elem.
    Every factor must be supplied by the caller. This is not a model card.
    """
    values = {
        "层数": layers,
        "KV 头数": kv_heads,
        "头维度": head_dim,
        "上下文 token 数": context,
        "每元素字节": bytes_per_elem,
    }
    for name, value in values.items():
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise EstimateError(f"{name}要是正整数。")
    if bytes_per_elem not in {1, 2, 4}:
        raise EstimateError("每元素字节只接受 1、2 或 4。")
    return 2 * layers * kv_heads * head_dim * context * bytes_per_elem


def fmt_number(value: float) -> str:
    rounded = round(value)
    if abs(value - rounded) < 1e-9:
        return str(int(rounded))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def render_weight(params_b: float, quant: str, qwen4_main: bool = False) -> str:
    gb = weight_gb(params_b, quant)
    gib = to_gib(gb)
    lines = [
        f"权重估算：{fmt_number(params_b)}B × {fmt_number(QUANT_BYTES[quant.lower()])} 字节/参数",
        f"= {fmt_number(gb)} GB（十进制，1 GB = 10^9 字节）",
        f"≈ {gib:.2f} GiB（1 GiB = 1024^3 字节）",
        "这一行只算权重比特。不含上下文缓存、框架开销、分词器和 GGUF 元数据。",
    ]
    if qwen4_main:
        extra = QWEN4_MAIN_PARAMS_B + QWEN4_NGRAM_B + QWEN4_MTP_B
        extra_gb = weight_gb(extra, quant)
        blog_gb = weight_gb(QWEN4_TOTAL_BLOG_B, quant)
        lines.extend(
            [
                "",
                "你标了这是 Qwen4 的主参数。下面把笔记里的另外两块也按同一量化乘出来，仍然只是草图：",
                f"模型卡三块相加：{QWEN4_MAIN_PARAMS_B}+{QWEN4_NGRAM_B}+{QWEN4_MTP_B}"
                f" = {extra}B → {fmt_number(extra_gb)} GB",
                f"HF Blog 的约 {fmt_number(QWEN4_TOTAL_BLOG_B)}B 总参数 → {fmt_number(blog_gb)} GB",
                QWEN4_SKETCH_NOTE,
                "草图不是下载体积。以 Ollama 页面和拉取时显示的大小为准。",
            ]
        )
    return "\n".join(lines) + "\n"


def render_kv(
    layers: int,
    kv_heads: int,
    head_dim: int,
    context: int,
    bytes_per_elem: int,
) -> str:
    amount = kv_cache_bytes(layers, kv_heads, head_dim, context, bytes_per_elem)
    decimal_gb = amount / 1_000_000_000
    gib = amount / (1024**3)
    return (
        "上下文缓存估算（K 和 V 两份）：\n"
        f"2 × {layers} 层 × {kv_heads} 个 KV 头 × {head_dim} 头维度 "
        f"× {context} token × {bytes_per_elem} 字节\n"
        f"= {amount} 字节 ≈ {decimal_gb:.3f} GB（十进制）≈ {gib:.3f} GiB\n"
        "这些结构数字是你填的，不是本仓库替某个模型查到的。\n"
        "已核对笔记没有摘 Qwen4 的层数和头数，所以这里不会默认填 Qwen4。\n"
        "上下文加长时，这一项大致按比例涨；激活参数小，不代表长上下文免费。\n"
    )


def render_qwen4_refusal() -> str:
    return (
        "不能凭空估算 Qwen4 的上下文缓存。\n"
        "缓存取决于层数、KV 头数和头维度。2026-12-13 的核对笔记没有摘这些结构数字，"
        "脚本不补一个看起来很具体的假层数。\n"
        "权重侧请用 --params-b 35 --quant q4 --qwen4-main，并阅读它打印的口径警告。\n"
        + QWEN4_SKETCH_NOTE
        + "\n"
    )

