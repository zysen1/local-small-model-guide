# 本地部署小模型保姆级教程（普通人向）

> 对应抖音口播：本地部署小模型，普通人到底该怎么做。  
> 更新日期：2026-12-13（Asia/Shanghai）

你把这个仓库打开，按顺序做就行。目标不是追最大的模型，是**今晚先跑通第一句对话**，再按显存和行业换专精模型。

---

## 目录

1. [先搞清：云端 vs 本地](#1-先搞清云端-vs-本地)
2. [选工具：Ollama 或 LM Studio](#2-选工具ollama-或-lm-studio)
3. [安装 Ollama（Windows / Mac）](#3-安装-ollamawindows--mac)
4. [跑通第一个模型](#4-跑通第一个模型)
5. [（可选）套一层 Open WebUI](#5-可选套一层-open-webui)
6. [Qwen4：能本地跑什么](#6-qwen4能本地跑什么)
7. [量化、Instruct vs Base](#7-量化instruct-vs-base)
8. [显存对照表](#8-显存对照表)
9. [专精小模型清单（可直接试）](#9-专精小模型清单可直接试)
10. [显存不够时：先租再买](#10-显存不够时先租再买)
11. [常见报错](#11-常见报错)
12. [许可证提醒](#12-许可证提醒)
13. [今晚三件事](#13-今晚三件事)

---

## 1. 先搞清：云端 vs 本地

| | 云端模型 | 本地模型 |
|---|---|---|
| 模型跑在哪 | 别人的机房 | 你自己的电脑 |
| 断网 | 通常不能用 | 可以继续聊 |
| 适合 | 最强推理、随用随走 | 隐私、离线、大批量、不想被额度卡住 |
| 不适合 | 把敏感数据长期往外丢 | 硬刚最强云端的极限难题 |

心态摆正：本地的第一目标是**通**，不是一上来七十 B。

---

## 2. 选工具：Ollama 或 LM Studio

普通人只记两个名字。

| 工具 | 适合谁 | 特点 |
|---|---|---|
| **LM Studio** | 爱点按钮、少敲命令 | 图形界面搜模型、下载、聊天 |
| **Ollama** | 想一条命令拉起，以后接代码 / 知识库 / 自动化 | 命令行简单，扩展更好 |

建议：

- 带新手、后面要接工具链 → **默认走 Ollama**
- 纯害怕终端 → 先 LM Studio，原理一样
- **别两个一起狂下模型**，磁盘会炸

下载：

- Ollama：https://ollama.com/download
- LM Studio：https://lmstudio.ai/

---

## 3. 安装 Ollama（Windows / Mac）

### Windows

1. 打开 https://ollama.com/download ，选 Windows，下载安装包。
2. 双击安装，一路 Install。
3. 装完后看托盘：出现羊驼（Ollama）图标，说明后台已经在跑。

### Mac

1. 打开 https://ollama.com/download ，选 macOS，下载 `.dmg`。
2. 拖进「应用程序」。
3. 打开 Ollama，按提示允许命令行（CLI）链接。

### 验证安装

打开终端（Windows 可用 PowerShell 或 Windows Terminal），输入：

```bash
ollama --version
```

能输出版本号，安装就成功了。

### 模型别塞爆 C 盘 / 系统盘

模型文件很大。系统盘紧张的，装完尽快把模型存放路径改到其他盘：

- Ollama 文档与社区常见做法：设置环境变量 `OLLAMA_MODELS` 指向你的大容量目录，然后重启 Ollama。
- 具体菜单路径随版本可能变化；改完再 `ollama list` 确认。

---

## 4. 跑通第一个模型

中文场景，先跑这个（小、稳、够用）：

```bash
ollama run qwen2.5:7b
```

- 第一次会自动下载（大约四个 G 量级，以实际为准）。
- 下完直接进对话。先问一句：`用三句话介绍你自己。`
- 它能正常用中文回你，**链路就通了**。

机器更吃紧，先换更小的：

```bash
ollama run llama3.2
```

通了以后，把你日常会问的 **10 个真实问题**拿出来考它。写周报的丢周报素材，写代码的丢真实需求。半小时比看一百篇评测都准。

常用命令：

```bash
ollama list          # 看本地已有模型
ollama ps            # 看正在跑的模型
ollama stop MODEL    # 停掉某个模型
ollama rm MODEL      # 删除模型省空间
```

---

## 5. （可选）套一层 Open WebUI

命令行能聊之后，再考虑浏览器界面。

Open WebUI 可以：

- 浏览器里聊天
- 更方便挂知识库、管对话

安装方式随你环境选 Docker 或官方文档推荐方式：  
https://github.com/open-webui/open-webui

原则：**界面是锦上添花。先保证 `ollama run` 能聊，再装界面。**

---

## 6. Qwen4：能本地跑什么

> 核实日：2026-12-13。以 Hugging Face / Ollama / 阿里云文档为准。

### 先分清两个「Qwen4」

| 名字 | 是什么 | 能不能本地 |
|---|---|---|
| **Qwen4-Max** | 云端旗舰（报道常见规格：约 2.4T 总参数 / 约 71B 激活，1M 上下文） | **不能**。仅 API（阿里云百炼 / Qwen Cloud 等），官方材料写明不支持私有化部署与调优 |
| **Qwen4-35B-A3B** | Qwen4 系**首个开源权重** MoE | **能**。Apache-2.0 |

### 开源这颗的关键数字（官方模型卡 / HF Blog）

- 总参数约 **35B**，每 token 激活约 **3B**（HF Blog 亦写约 3.8B active）
- 另有大规模 **n-gram / PLE** 表（可放到磁盘，省显存）
- 原生上下文约 **1,048,576** token
- 原生多模态：文本 / 图像 / 视频 → 文本
- 思考档位：`xhigh` / `high`（默认）/ `low` / `off`

参考：

- https://huggingface.co/blog/qwen4
- https://huggingface.co/Qwen/Qwen4-35B-A3B
- https://ollama.com/library/qwen4

### Ollama 怎么跑（已核实官方库命令）

```bash
ollama run qwen4
```

等价标签示例：`qwen4:latest`、`qwen4:35b-a3b`。

注意：

- Ollama 页面标注默认包大约 **36GB–37GB**（不是「几个 G 的玩具模型」）。
- 若你机器只有 8G/12G 显存，**先别硬冲 Qwen4**；继续用 `qwen2.5:7b` 或专精 4B/7B。
- 社区（如 Unsloth）有把 n-gram 表放到 SSD、让 **24GB 档**更友好的量化路径；那是另一条工具链，体积与 Ollama 默认包不一定相同。详见：https://unsloth.ai/docs/models/qwen4-how-to-run-and-fine-tune

### 还没有的东西（避免踩坑）

- 检索日**没有**核实到开源的 `Qwen4-7B` 稠密小模型可 `ollama run`。
- 不要从非官方镜像站乱下「Qwen4-7B 神奇量化」——先认 HF `Qwen/` 命名空间与 Ollama 官方库。

---

## 7. 量化、Instruct vs Base

### Instruct / Chat vs Base

| 类型 | 表现 | 怎么选 |
|---|---|---|
| **Instruct / Chat** | 会按问答、助手方式回复 | **新手默认选这个** |
| **Base** | 更偏续写、补全 | 除非你知道自己在做什么，否则别下 |

### 量化是什么

可以把它理解成：**给模型压缩画质**——体积变小，智力通常只掉一点点。

下载页常见 `Q4` / `Q5` / `Q8`：

- 数字越大 → 越接近原版 → 也越吃显存
- **新手优先 Q4** 一档

MoE 名字里的 `A3B`、`A10B`：多半表示**每次激活**大约 3B / 10B。总参数可以看着很大，真正算力更接近「小模型」，所以消费级卡反而更友好——Qwen4-35B-A3B 就是这个思路。

---

## 8. 显存对照表

> 经验表，不是实验室精密测量。实际还和上下文长度、量化、是否多模态有关。

| 显存（大约） | 建议先跑什么 |
|---|---|
| **8G 左右** | 3B–7B 量化；医疗 **MedGemma 4B**、翻译 **TranslateGemma 4B** 可碰 |
| **10–12G** | 7B–8B；法律向 7B、代码 `qwen2.5-coder:7b`；顺便可玩 SD 出图 |
| **16G** | 14B；SDXL / Flux 出图 |
| **20–24G** | 32B 的 4-bit；入门视频；**Qwen4-35B-A3B** 在合适量化 / Unsloth 路径下有机会 |
| **48G** | 70B 的 4-bit |

口诀：**按显存选模型，别按心情选。**

---

## 9. 专精小模型清单（可直接试）

小模型真正厉害的地方，不是「也能聊天」，是**只干一件事，干到极致**。下面都是有公开出处的方向（数字详见配套研究笔记）。

| 领域 | 模型 | 本地怎么碰 | 一句话 |
|---|---|---|---|
| 医疗 | MedGemma 4B | `ollama run medgemma` | Google 开源；MedQA 64.4%，官方称属 <8B 开源里前列 |
| 翻译 | TranslateGemma 4B | `ollama run translategemma` | 55 语言；官方称 4B 接近更大 12B 基线 |
| 代码 | Qwen2.5-Coder 7B | `ollama run qwen2.5-coder:7b` | 专精代码；同系列 32B 官方对标 GPT-4o 量级（别把 32B 分数安到 7B） |
| 中文法律 | InternLM2-Law-7B | HF 权重（非 Ollama 官方同名） | 项目方 LawBench 自报高于 GPT-4 |
| 工具调用 | Salesforce xLAM-1B | HF / GGUF | BFCL 上 1B 级也能打，适合端侧 Agent |
| 通用中文起步 | Qwen2.5 7B | `ollama run qwen2.5:7b` | 先求通 |
| 下一代本地 MoE | Qwen4-35B-A3B | `ollama run qwen4` | 激活约 3B，1M 上下文；默认包体积大，看显存 |

企业侧真实业务案例（不一定能一条命令复现，但说明「专精小模型能赚钱」）：

- **Checkr**：微调 Llama-2-7B 做背景调查难例分类，相对 GPT-4 更快更准更便宜（Predibase 博客公开表）
- **Observe.AI**：联络中心专用模型，Call Reason 人工评估 80% vs GPT-3.5 的 60%

---

## 10. 显存不够时：先租再买

正确顺序：

1. 用现有机器把**场景**跑通（或租一天算力跑通）
2. 确认模型真的解决你的问题
3. 再决定买二手还是买新

查二手显卡行情、按显存分档看能跑什么、按天租 GPU 时，可以用 **器灵 Soulmate**：  
https://qlsoulmate.com/

它提供二手显卡分档与参考价、GPU 按天租赁，以及一些部署方案入口。工具而已，先帮你少踩坑。  
**买二手一定看检测报告，别只看便宜。**

---

## 11. 常见报错

| 现象 | 常见原因 | 怎么办 |
|---|---|---|
| `ollama` 命令找不到 | 没重启终端；Mac 没允许 CLI | 重开终端；回 Ollama 应用按提示勾选命令行 |
| 下载卡死 / 极慢 | 网络或镜像问题 | 换网络；先换更小模型把链路跑通 |
| 回复极慢 | 模型太大；显存被占满后掉到 CPU | 降到 7B；关掉占显存的大程序；换更小量化 |
| 显存爆了 / 直接退出 | 模型或上下文太大 | 更小尺寸或更小量化；缩短上下文 |
| 还没跑通就买卡 | 顺序反了 | 先通场景，再买硬件——否则卡只会吃灰 |
| 模型会聊但行业不行 | 你还在用通用模型 | 换成该领域的专精模型（见第 9 节） |

---

## 12. 许可证提醒

商用前，**看一眼模型许可证**：

- Apache-2.0 / MIT：相对友好，仍要自己读全文
- 部分「Research / 非商用」条款：能玩不能直接上商业产品
- 企业客户数据、医疗法律等场景：除了许可证，还有行业合规

本仓库只教部署与选型，**不构成法律意见**。

---

## 13. 今晚三件事

1. 装好 Ollama（或 LM Studio）
2. 跑通 `qwen2.5:7b`（或你机器能带动的更小模型）
3. 按你的行业，从第 9 节挑一个专精模型试一次；显存够再碰 `qwen4`

通了，你就已经超过绝大多数只收藏教程、从不动手的人。

普通人本地部署的正确姿势：**用最小成本，把一个专精的小模型，搬进你自己的地盘。**

---

## 参考链接（精简）

- Ollama：https://ollama.com/
- LM Studio：https://lmstudio.ai/
- Open WebUI：https://github.com/open-webui/open-webui
- Qwen4 HF Blog：https://huggingface.co/blog/qwen4
- Qwen4-35B-A3B：https://huggingface.co/Qwen/Qwen4-35B-A3B
- Ollama Qwen4：https://ollama.com/library/qwen4
- MedGemma：https://ollama.com/library/medgemma
- TranslateGemma：https://ollama.com/library/translategemma
- 器灵 Soulmate：https://qlsoulmate.com/

案例数字和出处见 [docs/SOURCES.md](docs/SOURCES.md)。
