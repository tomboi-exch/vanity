from __future__ import annotations

import os
from pathlib import Path

import boto3
import typer
from botocore.config import Config
from rich.console import Console

cli = typer.Typer(no_args_is_help=True)
console = Console()


def env_required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required env var: {name}")
    return value


def client():
    endpoint = env_required("RUNPOD_S3_ENDPOINT")
    region = os.getenv("RUNPOD_S3_REGION") or os.getenv("RUNPOD_DC_ID") or "auto"
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=region,
        aws_access_key_id=env_required("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=env_required("AWS_SECRET_ACCESS_KEY"),
        config=Config(
            retries={
                "max_attempts": int(os.getenv("AWS_MAX_ATTEMPTS", "10")),
                "mode": os.getenv("AWS_RETRY_MODE", "standard"),
            }
        ),
    )


def download_prefix(bucket: str, prefix: str, dest: Path) -> int:
    s3 = client()
    clean_prefix = prefix.strip("/")
    dest.mkdir(parents=True, exist_ok=True)
    paginator = s3.get_paginator("list_objects_v2")
    count = 0
    for page in paginator.paginate(Bucket=bucket, Prefix=clean_prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if key.endswith("/"):
                continue
            rel = Path(key).relative_to(clean_prefix) if clean_prefix else Path(key)
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            console.log(f"download s3://{bucket}/{key} -> {target}")
            s3.download_file(bucket, key, str(target))
            count += 1
    return count


def upload_dir(bucket: str, src: Path, prefix: str) -> int:
    s3 = client()
    count = 0
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(src).as_posix()
        key = f"{prefix.strip('/')}/{rel}" if prefix.strip("/") else rel
        console.log(f"upload {path} -> s3://{bucket}/{key}")
        s3.upload_file(str(path), bucket, key)
        count += 1
    return count


@cli.command("pull")
def pull() -> None:
    bucket = env_required("RUNPOD_VOLUME_ID")
    remote = os.getenv("S3_INPUT_PREFIX", "jobs")
    local = Path(os.getenv("S3_INPUT_DIR", "/workspace/jobs"))
    count = download_prefix(bucket, remote, local)
    console.log(f"pulled {count} files")


@cli.command("push")
def push() -> None:
    bucket = env_required("RUNPOD_VOLUME_ID")
    local = Path(os.getenv("S3_OUTPUT_DIR", "/workspace"))
    remote = os.getenv("S3_OUTPUT_PREFIX", "")
    count = upload_dir(bucket, local, remote)
    console.log(f"pushed {count} files")


if __name__ == "__main__":
    cli()
