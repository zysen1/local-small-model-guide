"""读取本机愿意告诉你的那些事实：系统、内存、独立显卡、磁盘、Ollama。

读不到显卡是正常结果。Apple 芯片没有独立显存读数，预算是统一内存。
Windows 和 Mac 的取值代码在这里，当前这台 Linux 环境只会走到 Linux 分支。
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Callable, List, Optional, Sequence

Runner = Callable[..., subprocess.CompletedProcess]


@dataclass
class GpuInfo:
    name: str
    memory_mib: Optional[int]
    source: str


@dataclass
class MachineReport:
    os: str
    arch: str
    python: str
    ram_bytes: Optional[int]
    ram_source: str
    apple_silicon: bool
    unified_memory: bool
    gpus: List[GpuInfo] = field(default_factory=list)
    gpu_note: str = ""
    disk_free_bytes: Optional[int] = None
    disk_path: str = ""
    models_dir: Optional[str] = None
    models_dir_free_bytes: Optional[int] = None
    ollama_bin: Optional[str] = None
    ollama_version: Optional[str] = None
    ollama_api_version: Optional[str] = None
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def parse_meminfo(text: str) -> Optional[int]:
    """Parse Linux /proc/meminfo. Returns bytes, or None if MemTotal is absent."""
    for line in text.splitlines():
        if not line.startswith("MemTotal:"):
            continue
        parts = line.split()
        if len(parts) < 2:
            return None
        return int(parts[1]) * 1024
    return None


def parse_sysctl_memsize(text: str) -> Optional[int]:
    """Parse `sysctl -n hw.memsize`. The file is a single integer, in bytes."""
    stripped = text.strip()
    if not stripped:
        return None
    return int(stripped)


def parse_nvidia_smi_csv(text: str) -> List[GpuInfo]:
    """Parse `nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits`."""
    gpus: List[GpuInfo] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        lowered = line.lower()
        if "memory.total" in lowered and "name" in lowered:
            continue
        name, rest = _split_csv_name(line)
        if name is None:
            continue
        memory: Optional[int] = None
        rest = rest.strip()
        if rest and rest.upper() not in {"[N/A]", "N/A", "[NOT SUPPORTED]"}:
            token = rest.split()[0].replace(",", "")
            try:
                memory = int(float(token))
            except ValueError:
                memory = None
        gpus.append(GpuInfo(name=name, memory_mib=memory, source="nvidia-smi"))
    return gpus


def _split_csv_name(line: str) -> tuple[Optional[str], str]:
    if line.startswith('"'):
        end = line.find('"', 1)
        if end < 0:
            return None, ""
        name = line[1:end].strip()
        rest = line[end + 1 :].lstrip(" ,")
        return name, rest
    if "," not in line:
        return None, ""
    name, rest = line.split(",", 1)
    return name.strip(), rest


def windows_ram_bytes() -> Optional[int]:
    """Total physical memory via GlobalMemoryStatusEx. Windows only."""
    if sys.platform != "win32":
        return None
    import ctypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return int(status.ullTotalPhys)


def ram_from_texts(
    system: str, meminfo_text: Optional[str], sysctl_text: Optional[str]
) -> tuple[Optional[int], str]:
    if system == "Linux":
        if meminfo_text is None:
            return None, "没有读到 /proc/meminfo"
        try:
            amount = parse_meminfo(meminfo_text)
        except ValueError:
            return None, "/proc/meminfo 里的 MemTotal 无法解析"
        if amount is None:
            return None, "/proc/meminfo 里没有 MemTotal"
        return amount, "/proc/meminfo MemTotal"
    if system == "Darwin":
        if sysctl_text is None:
            return None, "没有读到 sysctl hw.memsize"
        try:
            amount = parse_sysctl_memsize(sysctl_text)
        except ValueError:
            return None, "sysctl hw.memsize 无法解析"
        if amount is None:
            return None, "sysctl hw.memsize 为空"
        return amount, "sysctl hw.memsize"
    if system == "Windows":
        return None, "Windows 内存由 GlobalMemoryStatusEx 另读"
    return None, "未识别的系统"


def suggested_budget(report: MachineReport) -> dict:
    """Pick the number the experience table should be compared with.

    Discrete GPU: VRAM. Apple Silicon: unified memory. Otherwise RAM is only
    an upper-bound hint, and the recommendation says so.
    """
    usable = [gpu for gpu in report.gpus if gpu.memory_mib]
    if usable:
        best = max(usable, key=lambda gpu: gpu.memory_mib or 0)
        return {
            "gb": (best.memory_mib or 0) / 1024,
            "kind": "vram",
            "detail": best.name,
        }
    if report.unified_memory and report.ram_bytes:
        return {
            "gb": report.ram_bytes / (1024**3),
            "kind": "unified",
            "detail": "Apple 芯片统一内存",
        }
    if report.ram_bytes:
        return {
            "gb": report.ram_bytes / (1024**3),
            "kind": "ram-only",
            "detail": "只有内存读数",
        }
    return {"gb": None, "kind": "unknown", "detail": "没有可用数字"}


def _run_text(run: Runner, args: Sequence[str], timeout: float) -> Optional[str]:
    try:
        completed = run(
            list(args),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return (completed.stdout or "").strip()


def probe_ollama_version(host: str = "http://127.0.0.1:11434", timeout: float = 0.4) -> Optional[str]:
    url = host.rstrip("/") + "/api/version"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return None
    version = payload.get("version")
    if not version:
        return None
    return str(version)


def detect(
    run: Runner = subprocess.run,
    environ: Optional[dict] = None,
    probe_timeout: float = 0.4,
) -> MachineReport:
    env = os.environ if environ is None else environ
    system = platform.system()
    arch = platform.machine()
    apple = system == "Darwin" and arch.lower() in {"arm64", "aarch64"}
    warnings: List[str] = []

    meminfo_text = None
    sysctl_text = None
    ram_bytes: Optional[int]
    ram_source: str
    if system == "Linux":
        try:
            with open("/proc/meminfo", encoding="utf-8") as handle:
                meminfo_text = handle.read()
        except OSError as exc:
            warnings.append(f"读不到 /proc/meminfo：{exc}")
        ram_bytes, ram_source = ram_from_texts(system, meminfo_text, None)
    elif system == "Darwin":
        sysctl_text = _run_text(run, ["sysctl", "-n", "hw.memsize"], timeout=5)
        ram_bytes, ram_source = ram_from_texts(system, None, sysctl_text)
        if ram_bytes is None:
            warnings.append(ram_source)
    elif system == "Windows":
        ram_bytes = windows_ram_bytes()
        ram_source = "GlobalMemoryStatusEx ullTotalPhys"
        if ram_bytes is None:
            warnings.append("没有读到 Windows 物理内存")
    else:
        ram_bytes, ram_source = None, "未识别的系统"
        warnings.append(ram_source)

    gpus: List[GpuInfo] = []
    gpu_note = ""
    nvidia = shutil.which("nvidia-smi")
    if nvidia:
        try:
            completed = run(
                [nvidia, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            gpu_note = f"找到了 nvidia-smi，但没有跑完：{exc}"
        else:
            if completed.returncode == 0:
                gpus = parse_nvidia_smi_csv(completed.stdout or "")
                if gpus:
                    gpu_note = "独立显卡的显存来自 nvidia-smi。推荐时以显存为准。"
                else:
                    gpu_note = "nvidia-smi 有输出，但没有解析出显卡行。"
            else:
                err = (completed.stderr or completed.stdout or "").strip()
                gpu_note = "nvidia-smi 退出未成功。" + (f" {err}" if err else "")
    elif apple:
        gpu_note = (
            "这是 Apple 芯片。CPU 和 GPU 共用统一内存，脚本不把系统内存误报成一张独立显卡。"
            "对照显存表时用统一内存的总量，并给系统和其它软件留出一份。"
        )
    else:
        gpu_note = (
            "没有找到 nvidia-smi，也不是 Apple 芯片。脚本只报告内存。"
            "内存不是显存。没有独立显存读数时，不要按内存数字认定模型装得下。"
        )

    disk_path = str(os.path.expanduser("~"))
    disk_free: Optional[int]
    try:
        disk_free = shutil.disk_usage(disk_path).free
    except OSError as exc:
        disk_free = None
        warnings.append(f"读不到主目录磁盘空间：{exc}")

    models_dir = env.get("OLLAMA_MODELS") or None
    models_free: Optional[int] = None
    if models_dir:
        try:
            models_free = shutil.disk_usage(models_dir).free
        except OSError as exc:
            warnings.append(f"OLLAMA_MODELS 指向的目录读不到：{exc}")

    ollama_bin = shutil.which("ollama")
    ollama_version = None
    if ollama_bin:
        version_text = _run_text(run, [ollama_bin, "--version"], timeout=5)
        ollama_version = version_text.splitlines()[0] if version_text else "已找到程序，没有版本输出"
    else:
        warnings.append("没有在 PATH 里找到 ollama。安装见手册第 6 节。")

    api_version = probe_ollama_version(timeout=probe_timeout)
    if ollama_bin and api_version is None:
        warnings.append("本机有 ollama 命令，但 127.0.0.1:11434 没有响应。打开 Ollama 应用或先运行一次它。")

    return MachineReport(
        os=system,
        arch=arch,
        python=platform.python_version(),
        ram_bytes=ram_bytes,
        ram_source=ram_source,
        apple_silicon=apple,
        unified_memory=apple,
        gpus=gpus,
        gpu_note=gpu_note,
        disk_free_bytes=disk_free,
        disk_path=disk_path,
        models_dir=models_dir,
        models_dir_free_bytes=models_free,
        ollama_bin=ollama_bin,
        ollama_version=ollama_version,
        ollama_api_version=api_version,
        warnings=warnings,
    )


def format_bytes(amount: Optional[int]) -> str:
    if amount is None:
        return "未知"
    gib = amount / (1024**3)
    return f"{gib:.1f} GiB（{amount} 字节）"


def render_report(report: MachineReport) -> str:
    lines = [
        "本机情况",
        f"系统：{report.os} / {report.arch}，Python {report.python}",
        f"内存：{format_bytes(report.ram_bytes)}，来源 {report.ram_source}",
        f"显卡：{report.gpu_note}",
    ]
    if report.gpus:
        for gpu in report.gpus:
            mem = "未知" if gpu.memory_mib is None else f"{gpu.memory_mib} MiB（约 {gpu.memory_mib / 1024:.1f} GiB）"
            lines.append(f"  - {gpu.name}，显存 {mem}")
    lines.append(f"主目录剩余空间：{format_bytes(report.disk_free_bytes)}（{report.disk_path}）")
    if report.models_dir:
        lines.append(
            f"OLLAMA_MODELS：{report.models_dir}，剩余 {format_bytes(report.models_dir_free_bytes)}"
        )
    else:
        lines.append("OLLAMA_MODELS：未设置。模型默认放在 Ollama 自己的目录，系统盘紧张时再改。")
    if report.ollama_bin:
        lines.append(f"Ollama 程序：{report.ollama_bin}")
        lines.append(f"Ollama 版本：{report.ollama_version or '未知'}")
    else:
        lines.append("Ollama 程序：未安装或不在 PATH 里")
    if report.ollama_api_version:
        lines.append(f"Ollama 服务：127.0.0.1:11434 在响应，版本 {report.ollama_api_version}")
    else:
        lines.append("Ollama 服务：127.0.0.1:11434 没有响应。检查环境和推荐模型不需要它。")
    budget = suggested_budget(report)
    if budget["gb"] is None:
        lines.append("拿去套显存表的数字：没有。请用 recommend_model.py --vram-gb 手动填。")
    else:
        lines.append(
            f"拿去套显存表的数字：{budget['gb']:.1f} GiB（{budget['kind']}，{budget['detail']}）"
        )
    if report.warnings:
        lines.append("提醒：")
        for item in report.warnings:
            lines.append(f"  - {item}")
    return "\n".join(lines) + "\n"
