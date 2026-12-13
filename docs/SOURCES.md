# 来源与核实说明

本文件对应抖音「本地部署小模型」配套仓库。手册 [HANDBOOK.md](HANDBOOK.md) 里的型号、命令、体积和分数，都应能在下面找到链接。

数字以检索日 **2026-12-13** 打开的页面和当日整理的笔记为准。发布或对外转述前，请再点开链接复核一次。平台博客、厂商论文、机构转引的预测，在手册正文里会另行标明，不当成独立复现。

## Qwen4

- HF Blog（2026-12-04）：https://huggingface.co/blog/qwen4
- 模型卡：https://huggingface.co/Qwen/Qwen4-35B-A3B
- 官方发布帖（经 fxtwitter 读取原文，2026-12-04）：https://x.com/Alibaba_Qwen/status/2128672205282435077
- Qwen 开发者号同日帖：https://x.com/QwenDevs/status/2128676358192857276
- Ollama：https://ollama.com/library/qwen4
- Unsloth 本地指南（非阿里官方，2026-12-08 更新）：https://unsloth.ai/docs/models/qwen4-how-to-run-and-fine-tune
- Qwen4-Max 文档：https://www.alibabacloud.com/help/en/model-studio/qwen4-max
- Qwen Code 周报（Max 接入，写 11 月 16 日正式版）：https://qwenlm.github.io/qwen-code-docs/zh/blog/updates/weekly-update-2026-11-19/
- 规格报道与科普（2.4T / 约 71B 激活等，以百炼页面为准）：https://www.marktechpost.com/2026/11/16/alibaba-qwen4-max-release/ ；https://developer.aliyun.com/article/1793987
- 社区手机实验（不是官方能力）：https://github.com/ThinkOffApp/tensorfold-iphone

手册采用的口径：默认命令 `ollama run qwen4`；默认包大约 36–37GB；`qwen4:35b-a3b-q4_K_M` 约 37GB；`bf16` 约 114GB。Unsloth 的 4-bit 约 21–25GB 与默认包分开写。DeepSWE 61.8 与 Terminal-Bench 21.2 是 Unsloth 自述。

## Qwen 端侧这条线

- Qwen3 本地工具建议：https://github.com/QwenLM/Qwen3 ；https://qwenlm.github.io/blog/qwen3/
- Qwen3.5 小模型系列，2026-03-02 官方帖：https://x.com/Alibaba_Qwen/status/2028460046510965160
- Qwen3.5 README 发布记录：https://github.com/QwenLM/Qwen3.5
- Qwen Intelligence / 荣耀（发布会报道，91.8% 为厂商口径）：https://itpromag.com/2026/09/24/qwen-intelligence-ai/ ；https://inews.hket.com/article/4199530/
- 微软 Foundry Local 跑 Qwen3.8-27B（说明中等尺寸已进本地编码，不是 Qwen4 的安装步骤）：https://devblogs.microsoft.com/foundry/foundry-local-agentic-coding-qwen3-8-27b/

## 端侧成果与需求

- 中国信通院《端侧智能产业发展报告（2026年）》，2026 年 10 月。其中 Gartner（AI PC 占比 31.0% → 54.7%）和 IDC（2026 年中国新一代 AI 手机约 53%）都是报告转引的预测。
- 苹果第三代端侧基础模型：https://machinelearning.apple.com/research/introducing-third-generation-of-apple-foundation-models
- Gemini Nano：https://research.google/blog/accelerating-gemini-nano-models-on-pixel-with-frozen-multi-token-prediction/
- Chrome 内置模型的系统要求与离线说明：https://developer.chrome.com/docs/ai/built-in ；https://developer.chrome.com/docs/ai/prompt-api?hl=en ；https://developer.chrome.com/docs/ai/built-in/overview?hl=en
- 淘宝 MNN-Pocket-0.3B：https://huggingface.co/taobao-mnn/MNN-Pocket-0.3B/blob/main/README-cn.md
- 微信 WePocketModel：https://github.com/tencent/wepocketmodel ；https://tencent.github.io/WePocketModel/
- 面壁进入三星折叠屏的报道：https://www.ithome.com/0/980/730.htm
- 科大讯飞车载端侧（行业媒体转述）：https://www.tynfd.cn/ctot/202610/592076.html
- 小米 AI 眼镜 Pro（未写明具体模型）：https://finance.sina.com.cn/tech/roll/2026-12-11/doc-inkcspqf5284625.shtml
- 小模型与端侧大模型的工作定义：https://arxiv.org/abs/2506.02153 ；https://research.nvidia.com/labs/lpr/slm-agents ；https://developer.nvidia.com/blog/how-small-language-models-are-key-to-scalable-agentic-ai/

## 专精案例

- MedGemma：https://research.google/blog/medgemma-our-most-capable-open-models-for-health-ai-development/ ；https://ollama.com/library/medgemma
- TranslateGemma：https://blog.google/innovation-and-ai/technology/developers-tools/translategemma/ ；https://ollama.com/library/translategemma
- InternLM-Law：https://github.com/InternLM/InternLM-Law ；https://arxiv.org/abs/2406.14887
- Checkr / Predibase：https://predibase.com/blog/how-checkr-streamlines-background-checks-with-fine-tuned-small-language
- xLAM-1B：https://huggingface.co/Salesforce/xLAM-1b-fc-r ；https://arxiv.org/abs/2406.18518
- Qwen2.5-Coder：https://qwenlm.github.io/blog/qwen2.5-coder-family/ ；https://ollama.com/library/qwen2.5-coder
- Observe.AI：https://www.observe.ai/blog/large-language-models-for-contact-centers
- LoRA Land（平台自测）：https://predibase.com/blog/lora-land-fine-tuned-open-source-llms-that-outperform-gpt-4
- Parsed 医疗文书（厂商自报）：https://parsed.com/research/fine-tuning-small-open-source-llms-to-outperform-large-closed-source-models-by-60-on-specialized-tasks
- Knowunity / distil labs（平台案例）：https://www.distillabs.ai/blog/the-pattern-we-keep-seeing-in-edtech-smaller-models-better-decisions/
- Phi-3：https://ar5iv.labs.arxiv.org/html/2404.14219
- BioMistral：https://arxiv.org/abs/2402.10373
- SaulLM-7B：https://arxiv.org/abs/2403.03883

## 工具

- Ollama 下载：https://ollama.com/download
- Ollama 本地接口使用 `POST /api/chat`，字段只发送 `model`、`messages`、`stream`。速度只在响应自带 `eval_count` 与 `eval_duration` 时换算。
- LM Studio：https://lmstudio.ai/
- Open WebUI：https://github.com/open-webui/open-webui
- 器灵 Soulmate（可选的二手显卡筛选和按天租卡，手册只轻提，不写价格）：https://qlsoulmate.com/

## 教程里继续沿用、但没有在笔记中另测体积的命令

- `ollama run qwen2.5:7b`：原教程写大约四个 G 量级，以实际为准。
- `ollama run llama3.2`：机器更紧时用来先把链路跑通。体积以下载时显示的为准。

## 核对过、手册正文没有展开的线索

- 闲鱼客户端里被拆出的小模型报道，伴随静默下载争议。正文不把它当成成果来讲。
- vivo 关于 30B MoE 端侧模型的访谈写明仍在工程验证、整套能力约到 2028 年前后。正文不当成已经落地的成果。
- 70B 量级的金融、医疗模型，和无法核对客户身份的制造业宣传稿，不用来支撑「小模型打赢大模型」。
- 个人社交账号上的端侧速度自述，不用来支撑教程步骤。

未核对到的命令不写进手册，也不写进脚本。其中包含任何自行拼接的 Qwen4 7B 运行标签。
