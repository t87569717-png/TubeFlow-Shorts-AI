from __future__ import annotations

import shutil
import shutil as _shutil
from pathlib import Path

import psutil


def system_diagnostics() -> dict:
    disk = psutil.disk_usage(str(Path.cwd()))
    memory = psutil.virtual_memory()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "cpu_count": psutil.cpu_count(logical=True),
        "memory_total_gb": round(memory.total / (1024**3), 1),
        "memory_available_gb": round(memory.available / (1024**3), 1),
        "memory_percent": memory.percent,
        "disk_total_gb": round(disk.total / (1024**3), 1),
        "disk_free_gb": round(disk.free / (1024**3), 1),
        "disk_percent": disk.percent,
        "ffmpeg": shutil.which("ffmpeg"),
        "ollama": shutil.which("ollama"),
    }
