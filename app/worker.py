from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import orjson
import typer
from rich.console import Console

from app.tasks import run_task

cli = typer.Typer(no_args_is_help=True)
console = Console()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_jobs(path: Path) -> list[dict[str, Any]]:
    if not path.exists() or path.stat().st_size == 0:
        return []

    jobs: list[dict[str, Any]] = []
    with path.open("rb") as f:
        for line_no, line in enumerate(f, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                job = orjson.loads(stripped)
            except Exception as exc:
                jobs.append({
                    "id": f"parse-error-line-{line_no}",
                    "task": "__parse_error__",
                    "_parse_error": str(exc),
                    "_raw": stripped.decode("utf-8", errors="replace"),
                })
                continue
            jobs.append(job)
    return jobs


def append_result(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as f:
        f.write(orjson.dumps(record, option=orjson.OPT_APPEND_NEWLINE))


def load_done_ids(result_file: Path) -> set[str]:
    done: set[str] = set()
    if not result_file.exists():
        return done
    with result_file.open("rb") as f:
        for line in f:
            try:
                record = orjson.loads(line)
                job_id = record.get("id")
                if job_id:
                    done.add(str(job_id))
            except Exception:
                continue
    return done


def process_one(job: dict[str, Any], job_id: str, result_file: Path) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": job_id,
        "task": job.get("task"),
        "started_at": utc_now(),
        "status": "ok",
    }

    try:
        if job.get("task") == "__parse_error__":
            raise ValueError(job.get("_parse_error", "parse error"))
        record["result"] = run_task(job)
    except Exception as exc:
        record["status"] = "error"
        record["error"] = {
            "type": exc.__class__.__name__,
            "message": str(exc),
        }
    finally:
        record["finished_at"] = utc_now()
        append_result(result_file, record)
        console.log(f"{record['status'].upper()} {job_id} {record.get('task')}")
        if record["status"] == "error":
            error = record.get("error", {})
            console.log(f"ERROR DETAIL {error.get('type')}: {error.get('message')}")

    return record


def process_jobs(job_file: Path, result_file: Path) -> int:
    jobs = read_jobs(job_file)
    if not jobs:
        console.log(f"No jobs found at {job_file}")
        return 0

    done_ids = load_done_ids(result_file)
    processed = 0

    for index, job in enumerate(jobs):
        job_id = str(job.get("id") or f"job-{index}")
        if job_id in done_ids:
            continue
        process_one(job, job_id, result_file)
        processed += 1

    return processed


def env_job() -> dict[str, Any]:
    job: dict[str, Any] = {
        "id": os.getenv("VANITY_JOB_ID", f"vanity-{utc_now()}"),
        "task": "vanity_onion",
        "count": int(os.getenv("VANITY_COUNT", "1")),
        "threads": os.getenv("VANITY_THREADS") or os.getenv("CPU_WORKERS", "auto"),
        "out_dir": os.getenv("VANITY_OUT_DIR", "/workspace/out"),
    }

    prefix = os.getenv("VANITY_PREFIX")
    prefixes = os.getenv("VANITY_PREFIXES")
    prefix_file = os.getenv("VANITY_PREFIX_FILE")

    if prefix:
        job["prefix"] = prefix
    if prefixes:
        job["prefixes"] = [item.strip() for item in prefixes.split(",") if item.strip()]
    if prefix_file:
        job["prefix_file"] = prefix_file

    return job


@cli.command("run-vanity")
def run_vanity(
    result_file: Path = typer.Option(Path(os.getenv("RESULT_FILE", "/workspace/results/results.jsonl"))),
) -> None:
    job = env_job()
    console.log(f"Starting vanity search job={job['id']}")
    record = process_one(job, str(job["id"]), result_file)
    if record["status"] != "ok":
        raise typer.Exit(code=1)


@cli.command("run-once")
def run_once(
    job_file: Path = typer.Option(Path(os.getenv("JOB_FILE", "/workspace/jobs/jobs.jsonl"))),
    result_file: Path = typer.Option(Path(os.getenv("RESULT_FILE", "/workspace/results/results.jsonl"))),
) -> None:
    count = process_jobs(job_file, result_file)
    console.log(f"Processed {count} new jobs")


@cli.command("watch")
def watch(
    job_file: Path = typer.Option(Path(os.getenv("JOB_FILE", "/workspace/jobs/jobs.jsonl"))),
    result_file: Path = typer.Option(Path(os.getenv("RESULT_FILE", "/workspace/results/results.jsonl"))),
    poll_seconds: int = typer.Option(int(os.getenv("POLL_SECONDS", "10"))),
) -> None:
    console.log(f"Watching {job_file}; writing {result_file}")
    while True:
        process_jobs(job_file, result_file)
        time.sleep(poll_seconds)


if __name__ == "__main__":
    cli()
