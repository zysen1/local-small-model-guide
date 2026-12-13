# 本地部署小模型

抖音「大森如是说」配套仓库。视频里部署只讲一两句，**判断和步骤在手册里，能跑的检查在代码里。**

更新日期：2026-12-13。

普通人的顺序：**先求通，再求强。** 通，是今晚在自己的电脑上完成一次真实对话。强，是选一件窄任务，用专精模型或更严的用法，把质量、延迟、成本和数据位置算清楚。

## 先打开这两处

- 手册：[docs/HANDBOOK.md](docs/HANDBOOK.md)  
  为什么本地和云端不同、参数和激活参数、量化、显存怎么估、Ollama 和 LM Studio 怎么选、Qwen4 的真实门槛、什么时候该用专精小模型、什么时候不该用、怎么判断要不要微调。
- 出处：[docs/SOURCES.md](docs/SOURCES.md)  
  数字和命令以这一天核对过的页面为准。厂商自报的分数在手册里会标明。

## 代码怎么跑

需要 Python 3.9 或更高。没有第三方包，不用 `pip install`。在仓库根目录执行。Windows 上如果没有 `python`，把命令里的 `python` 换成 `py`。Linux 上如果没有 `python`，改用 `python3`。

没有显卡、没有下载任何模型，也可以先跑：

```bash
python scripts/run_offline.py
```

它会检查本机内存和显卡、按经验表给一档建议、演示四条业务判断、用教学样本把「通用聊法」和「只准输出标签」打分，并打印一条不会发送的 Ollama 请求。

自测：

```bash
python -m unittest discover -s tests -v
```

| 你想做的事 | 命令 |
|---|---|
| 看本机内存、显卡、磁盘、Ollama 在不在 | `python scripts/check_machine.py` |
| 按显存要一档模型和命令 | `python scripts/recommend_model.py --vram-gb 8` |
| 看 7B / 35B 量化后权重大约多重 | `python scripts/estimate_memory.py --params-b 7 --quant q4` |
| 看 Qwen4 主参数估算为什么不能当成下载体积 | `python scripts/estimate_memory.py --params-b 35 --quant q4 --qwen4-main` |
| 判断该用云端、本地、专精还是先别微调 | `python scripts/decide_scenario.py` |
| 用四条客服样本对比两种用法 | `python scripts/compare_usage.py` |
| 只打印「第一句对话」的请求 | `python scripts/chat_ollama.py --dry-run --preset hello` |

本机已经装好 Ollama，并且跑过下面的第一条模型之后，去掉 `--dry-run` 才会真正对话。说明都在手册第 14 节。

## 今晚三件事

1. 装 [Ollama](https://ollama.com/download)。不想用终端就装 [LM Studio](https://lmstudio.ai/)。不要两个一起狂下模型。
2. 跑通第一句：

```bash
ollama run qwen2.5:7b
```

下载大约四个 G 量级，以实际显示为准。然后问：`用三句话介绍你自己。` 机器更紧就用 `ollama run llama3.2`。

3. 按你的行业，从手册第 10 节挑一个专精模型试一次。显存和磁盘都够，再考虑 Qwen4。

安装点击、模型目录、报错表、显存分档，都在手册第 6 节和第 13 节，这里不缩成另一份容易抄错的副本。

## 听完视频最容易弄混的四处

- 云端旗舰 **Qwen4-Max** 只能走接口，不能装进电脑。
- 开源能本地跑的是 **Qwen4-35B-A3B**。它不是一颗 3B 的小模型。大约 3B 是每个 token 的激活量，主参数在 35B 这一档，旁边还有一块很大的 n-gram 表。
- 本地命令是 `ollama run qwen4`。Ollama 官方库默认包大约 **36–37GB**。Unsloth 写的 4-bit 大约 21–25GB 内存是另一条路径，两个数不要混用。
- 官方没有说 Qwen4 能在手机上跑。检索日也没有核对到可以拉取的 Qwen4 7B 稠密标签，不要自己拼命令。

## 代码一览

| 路径 | 作用 |
|---|---|
| `scripts/run_offline.py` | 把不依赖模型的检查串起来 |
| `scripts/check_machine.py` | 本机环境 |
| `scripts/recommend_model.py` | 按硬件套经验显存表 |
| `scripts/estimate_memory.py` | 权重估算；缓存只在你提供结构数字时才算 |
| `scripts/decide_scenario.py` | 业务上的下一步 |
| `scripts/compare_usage.py` | 小样本对比两种用法；可选测延迟 |
| `scripts/chat_ollama.py` | 本地对话或一条分类请求 |
| `local_guide/` | 上面这些脚本共用的逻辑 |
| `examples/support_samples.json` | 四条可替换的教学样本 |
| `tests/` | 不下载模型也能跑的测试 |

`requirements.txt` 里写了依赖范围：标准库即可。可选的 Ollama 由你自己安装。
