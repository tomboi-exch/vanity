from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable


TaskFn = Callable[[dict[str, Any]], dict[str, Any]]

ONION_PREFIX_RE = re.compile(r"^[a-z2-7]+$")
DEFAULT_SEARCH_SPACE_ALPHABET = 32


def cpu_workers(value: Any = None) -> int:
    raw = str(value or os.getenv("CPU_WORKERS", "auto")).strip().lower()
    if raw in {"", "auto"}:
        return max(1, os.cpu_count() or 1)
    workers = int(raw)
    if workers < 1:
        raise ValueError("threads must be >= 1")
    return workers


def validate_prefix(prefix: str) -> str:
    normalized = prefix.strip().lower()
    if not normalized:
        raise ValueError("prefix cannot be empty")
    if not ONION_PREFIX_RE.fullmatch(normalized):
        raise ValueError("prefix must use only v3 onion characters: a-z and 2-7")
    if len(normalized) > 56:
        raise ValueError("prefix cannot be longer than a v3 onion address")
    return normalized


def collect_prefixes(job: dict[str, Any]) -> list[str]:
    prefixes: list[str] = []

    raw_prefix = job.get("prefix")
    if raw_prefix:
        if not isinstance(raw_prefix, str):
            raise ValueError("prefix must be a string")
        prefixes.append(validate_prefix(raw_prefix))

    raw_prefixes = job.get("prefixes")
    if raw_prefixes:
        if not isinstance(raw_prefixes, list):
            raise ValueError("prefixes must be a list of strings")
        prefixes.extend(validate_prefix(str(prefix)) for prefix in raw_prefixes)

    prefix_file = job.get("prefix_file")
    if prefix_file:
        path = Path(str(prefix_file))
        if not path.is_file():
            raise FileNotFoundError(str(path))
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                prefixes.append(validate_prefix(stripped))

    unique = list(dict.fromkeys(prefixes))
    if not unique:
        raise ValueError("provide prefix, prefixes, or prefix_file")
    return unique


def find_hostnames(out_dir: Path) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for hostname_path in sorted(out_dir.rglob("hostname")):
        try:
            hostname = hostname_path.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            hostname = hostname_path.read_text(errors="replace").strip()
        found.append({
            "hostname": hostname,
            "directory": str(hostname_path.parent),
            "secret_key": str(hostname_path.parent / "hs_ed25519_secret_key"),
            "public_key": str(hostname_path.parent / "hs_ed25519_public_key"),
        })
    return found


def write_prefix_file(prefixes: list[str]) -> Path:
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False)
    with handle:
        for prefix in prefixes:
            handle.write(f"{prefix}\n")
    return Path(handle.name)


def vanity_onion(job: dict[str, Any]) -> dict[str, Any]:
    mkp224o = shutil.which(str(job.get("mkp224o_path") or "mkp224o"))
    if not mkp224o:
        raise RuntimeError("mkp224o binary not found in PATH")

    prefixes = collect_prefixes(job)
    count = int(job.get("count", os.getenv("VANITY_COUNT", "1")))
    if count < 1:
        raise ValueError("count must be >= 1")

    threads = cpu_workers(job.get("threads"))
    out_dir = Path(str(job.get("out_dir") or os.getenv("VANITY_OUT_DIR", "/workspace/out")))
    out_dir.mkdir(parents=True, exist_ok=True)

    command = [mkp224o, "-d", str(out_dir), "-n", str(count), "-t", str(threads)]
    temp_file: Path | None = None
    try:
        if len(prefixes) == 1:
            command.append(prefixes[0])
        else:
            temp_file = write_prefix_file(prefixes)
            command.extend(["-f", str(temp_file)])

        proc = subprocess.run(command, check=False)
        result = {
            "prefixes": prefixes,
            "count": count,
            "threads": threads,
            "out_dir": str(out_dir),
            "exit_code": proc.returncode,
            "found": find_hostnames(out_dir),
        }
        if proc.returncode != 0:
            raise RuntimeError(f"mkp224o exited with code {proc.returncode}")
        return result
    finally:
        if temp_file:
            temp_file.unlink(missing_ok=True)


def vanity_estimate(job: dict[str, Any]) -> dict[str, Any]:
    prefixes = collect_prefixes(job)
    speed = float(job.get("keys_per_second", job.get("speed", 50_000_000)))
    if speed <= 0:
        raise ValueError("keys_per_second must be > 0")

    best_length = min(len(prefix) for prefix in prefixes)
    equivalent_targets = sum(DEFAULT_SEARCH_SPACE_ALPHABET ** (best_length - len(prefix)) for prefix in prefixes)
    mean_seconds = (DEFAULT_SEARCH_SPACE_ALPHABET ** best_length) / (speed * equivalent_targets)

    return {
        "prefixes": prefixes,
        "keys_per_second": speed,
        "mean_hours": round(mean_seconds / 3600, 4),
        "median_hours": round(math.log(2) * mean_seconds / 3600, 4),
        "p95_hours": round(-math.log(0.05) * mean_seconds / 3600, 4),
    }


TASKS: dict[str, TaskFn] = {
    "vanity_onion": vanity_onion,
    "vanity_estimate": vanity_estimate,
}


def run_task(job: dict[str, Any]) -> dict[str, Any]:
    task_name = job.get("task")
    if task_name not in TASKS:
        raise ValueError(f"Unknown task: {task_name!r}. Available: {sorted(TASKS)}")
    return TASKS[task_name](job)
