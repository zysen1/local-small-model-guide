"""行为测试。不下载模型，不连接 Ollama。"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from local_guide.catalog import tier_for_gb
from local_guide.decide import Scenario, decide
from local_guide.estimate import (
    EstimateError,
    kv_cache_bytes,
    render_qwen4_refusal,
    render_weight,
    weight_gb,
)
from local_guide.hardware import (
    parse_meminfo,
    parse_nvidia_smi_csv,
    parse_sysctl_memsize,
    ram_from_texts,
    windows_ram_bytes,
)
from local_guide.ollama_api import OllamaError, chat_payload, post_chat, render_dry_run, tokens_per_second
from local_guide.recommend import recommend
from local_guide.samples import SampleError, load_samples
from local_guide.scoring import general_messages, score_output, specialist_messages


class HardwareParseTest(unittest.TestCase):
    def test_meminfo(self) -> None:
        text = "MemFree: 1 kB\nMemTotal: 16384000 kB\n"
        self.assertEqual(parse_meminfo(text), 16384000 * 1024)

    def test_sysctl(self) -> None:
        self.assertEqual(parse_sysctl_memsize("17179869184\n"), 17179869184)

    def test_nvidia_csv_and_quoted_name(self) -> None:
        text = 'NVIDIA GeForce RTX 4090, 24564\n"NVIDIA RTX 6000 Ada, Rev", 49140\n'
        gpus = parse_nvidia_smi_csv(text)
        self.assertEqual(gpus[0].name, "NVIDIA GeForce RTX 4090")
        self.assertEqual(gpus[0].memory_mib, 24564)
        self.assertEqual(gpus[1].memory_mib, 49140)

    def test_linux_and_darwin_texts(self) -> None:
        amount, source = ram_from_texts("Linux", "MemTotal: 1024 kB\n", None)
        self.assertEqual(amount, 1024 * 1024)
        self.assertIn("meminfo", source)
        amount, source = ram_from_texts("Darwin", None, "2048")
        self.assertEqual(amount, 2048)
        self.assertIn("sysctl", source)

    def test_windows_helper_is_inert_off_windows(self) -> None:
        if sys.platform == "win32":
            self.skipTest("这个断言只约束非 Windows 环境")
        self.assertIsNone(windows_ram_bytes())


class EstimateTest(unittest.TestCase):
    def test_q4_weight_is_half_a_byte_per_param(self) -> None:
        self.assertEqual(weight_gb(7, "q4"), 3.5)
        self.assertEqual(weight_gb(35, "q4"), 17.5)

    def test_qwen4_sketch_does_not_replace_the_ollama_package(self) -> None:
        text = render_weight(35, "q4", qwen4_main=True)
        self.assertIn("17.5 GB", text)
        self.assertIn("36–37GB", text)
        self.assertIn("21–25", text)
        self.assertIn("不是下载体积", text)

    def test_kv_formula(self) -> None:
        amount = kv_cache_bytes(32, 8, 128, 4096, 2)
        self.assertEqual(amount, 512 * 1024 * 1024)

    def test_qwen4_kv_is_refused(self) -> None:
        text = render_qwen4_refusal()
        self.assertIn("假层数", text)
        self.assertIn("层数", text)
        self.assertIn("36–37GB", text)

    def test_bad_quant(self) -> None:
        with self.assertRaises(EstimateError):
            weight_gb(7, "q3")


class RecommendTest(unittest.TestCase):
    def test_tier_boundaries(self) -> None:
        self.assertEqual(tier_for_gb(7.9).key, "below-8")
        self.assertEqual(tier_for_gb(8).key, "8")
        self.assertEqual(tier_for_gb(9.9).key, "8")
        self.assertEqual(tier_for_gb(10).key, "10-12")
        self.assertEqual(tier_for_gb(15.9).key, "10-12")
        self.assertEqual(tier_for_gb(16).key, "16")
        self.assertEqual(tier_for_gb(20).key, "20-24")
        self.assertEqual(tier_for_gb(47.9).key, "20-24")
        self.assertEqual(tier_for_gb(48).key, "48")

    def test_small_card_does_not_push_qwen4(self) -> None:
        text = recommend(8, "vram", "测试卡")["advice"]
        self.assertIn("先不要下", text)
        self.assertIn("ollama run medgemma", text)
        self.assertNotIn("一条命令", text)

    def test_24gb_splits_ollama_and_unsloth(self) -> None:
        result = recommend(24, "vram", "测试卡")
        self.assertEqual(result["tier"], "20-24")
        self.assertIn("36–37GB", result["advice"])
        self.assertIn("Unsloth", result["advice"])
        self.assertIn("ollama run qwen4", result["advice"])
        self.assertIn("官方没有说手机可以跑", result["advice"])

    def test_ram_only_is_labeled(self) -> None:
        result = recommend(32, "ram-only", "只有内存")
        self.assertIn("不是显存", result["caution"])


class DecideTest(unittest.TestCase):
    def test_open_ended_goes_to_cloud(self) -> None:
        decision = decide(
            Scenario("构思", False, True, False, False, "rare", 0, False, False, "general")
        )
        self.assertEqual(decision.action, "cloud-general")
        self.assertIsNone(decision.command)

    def test_sensitive_open_ended_stays_local(self) -> None:
        decision = decide(
            Scenario("机密草稿", False, True, True, False, "rare", 0, False, False, "general")
        )
        self.assertEqual(decision.action, "local-draft")
        self.assertEqual(decision.command, "ollama run qwen2.5:7b")

    def test_medical_specialist_before_finetune(self) -> None:
        decision = decide(
            Scenario("病历", True, False, True, True, "often", 5, True, False, "medical")
        )
        self.assertEqual(decision.action, "try-specialist")
        self.assertEqual(decision.command, "ollama run medgemma")
        self.assertTrue(any("诊疗" in item for item in decision.do_not))

    def test_finetune_only_after_the_ladder(self) -> None:
        decision = decide(
            Scenario("客服", True, False, True, False, "often", 30, True, True, "customer")
        )
        self.assertEqual(decision.action, "consider-finetune")
        self.assertTrue(any("8 美元" in item for item in decision.do_not))

    def test_few_samples_block_finetune(self) -> None:
        decision = decide(
            Scenario("客服", True, False, False, False, "often", 3, True, True, "customer")
        )
        self.assertEqual(decision.action, "collect-samples")

    def test_unclear_task(self) -> None:
        decision = decide(
            Scenario("空白", False, False, False, False, "rare", 0, False, False, "general")
        )
        self.assertEqual(decision.action, "clarify-task")

    def test_legal_has_no_invented_command(self) -> None:
        decision = decide(
            Scenario("法律", True, False, False, False, "often", 12, True, False, "legal_zh")
        )
        self.assertEqual(decision.action, "try-specialist")
        self.assertIsNone(decision.command)


class ScoreTest(unittest.TestCase):
    def test_explanation_fails_format_even_if_the_word_is_present(self) -> None:
        labels = ["退款", "物流", "账号", "其他"]
        chatty = score_output("我觉得这是物流问题。", labels, "物流")
        self.assertFalse(chatty["format_ok"])
        self.assertFalse(chatty["correct"])
        exact = score_output("物流。", labels, "物流")
        self.assertTrue(exact["format_ok"])
        self.assertTrue(exact["correct"])

    def test_prompts_share_labels_and_differ_in_constraint(self) -> None:
        general = general_messages("快递没更新", ["物流", "其他"])
        special = specialist_messages("快递没更新", ["物流", "其他"])
        self.assertEqual(len(general), 1)
        self.assertEqual(special[0]["role"], "system")
        self.assertIn("物流", general[0]["content"])
        self.assertIn("不要解释", special[0]["content"])

    def test_default_samples_validate(self) -> None:
        samples = load_samples(ROOT / "examples" / "support_samples.json")
        self.assertEqual(len(samples.cases), 4)
        self.assertIn("不是行业基准", samples.disclaimer)

    def test_reject_unknown_expected(self) -> None:
        path = ROOT / "examples" / "support_samples.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["cases"][0]["expected"] = "不存在"
        bad = ROOT / "tests" / "_bad_samples.json"
        bad.write_text(json.dumps(raw), encoding="utf-8")
        try:
            with self.assertRaises(SampleError):
                load_samples(bad)
        finally:
            bad.unlink(missing_ok=True)


class OllamaClientTest(unittest.TestCase):
    def test_dry_run_has_no_network_shape(self) -> None:
        text = render_dry_run(
            "http://127.0.0.1:11434",
            "qwen2.5:7b",
            [{"role": "user", "content": "用三句话介绍你自己。"}],
        )
        self.assertIn("没有连接 Ollama", text)
        self.assertIn("/api/chat", text)
        self.assertIn("qwen2.5:7b", text)
        self.assertNotIn("qwen4:" + "7b", text)
        payload = chat_payload("qwen2.5:7b", [{"role": "user", "content": "hi"}])
        self.assertEqual(set(payload), {"model", "messages", "stream"})
        self.assertFalse(payload["stream"])

    def test_connection_error_is_explicit(self) -> None:
        def opener(*_args, **_kwargs):
            raise urllib.error.URLError("refused")

        with self.assertRaises(OllamaError) as caught:
            post_chat("http://127.0.0.1:11434", "qwen2.5:7b", [{"role": "user", "content": "hi"}], 1, opener)
        self.assertIn("连不上", str(caught.exception))

    def test_tokens_per_second_needs_both_fields(self) -> None:
        self.assertIsNone(tokens_per_second({"eval_count": 10}))
        self.assertAlmostEqual(tokens_per_second({"eval_count": 10, "eval_duration": 2_000_000_000}), 5.0)


class CliTest(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_offline_entry_exits_zero(self) -> None:
        completed = self.run_script("scripts/run_offline.py")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("离线检查", completed.stdout)
        self.assertIn("不是一颗 3B 小模型", completed.stdout)
        self.assertIn("假回复", completed.stdout)

    def test_estimate_and_recommend_and_dry_chat(self) -> None:
        estimate = self.run_script("scripts/estimate_memory.py", "--params-b", "35", "--quant", "q4", "--qwen4-main")
        self.assertEqual(estimate.returncode, 0, estimate.stderr)
        self.assertIn("36–37GB", estimate.stdout)
        recommend_out = self.run_script("scripts/recommend_model.py", "--vram-gb", "12")
        self.assertEqual(recommend_out.returncode, 0, recommend_out.stderr)
        self.assertIn("qwen2.5-coder:7b", recommend_out.stdout)
        chat = self.run_script("scripts/chat_ollama.py", "--dry-run", "--preset", "hello")
        self.assertEqual(chat.returncode, 0, chat.stderr)
        self.assertIn("用三句话介绍你自己", chat.stdout)
        refused = self.run_script("scripts/estimate_memory.py", "--qwen4-kv")
        self.assertEqual(refused.returncode, 0, refused.stderr)
        self.assertIn("不", refused.stdout)


class ConstraintTest(unittest.TestCase):
    def test_repo_does_not_invent_a_qwen4_7b_command(self) -> None:
        banned = "qwen4:" + "7b"
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if any(part in {".git", "__pycache__", ".venv"} for part in path.parts):
                continue
            if path.suffix not in {".py", ".md", ".json", ".txt"}:
                continue
            text = path.read_text(encoding="utf-8")
            if banned in text.lower():
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [])

    def test_handbook_keeps_the_boundaries(self) -> None:
        handbook = (ROOT / "docs" / "HANDBOOK.md").read_text(encoding="utf-8")
        for phrase in (
            "Qwen4-Max",
            "只能走接口",
            "Qwen4-35B-A3B",
            "不是一颗 3B 的小模型",
            "ollama run qwen4",
            "36–37GB",
            "官方没有说 Qwen4 能在手机上跑",
            "Unsloth",
            "先求通",
        ):
            self.assertIn(phrase, handbook, phrase)
        self.assertNotIn("字节跳动", handbook)
        self.assertNotIn("ByteDance", handbook)


if __name__ == "__main__":
    unittest.main()
