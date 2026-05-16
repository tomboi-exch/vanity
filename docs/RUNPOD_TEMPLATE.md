# RunPod Template Fields

Use the RunPod **Create new template** form with these values.

## General

```text
Name: runpod-vanity-onion-template
Type: Pod
Compute type: CPU
Container image: ghcr.io/tomboi-exch/runpod-vanity-onion-template:cpu
Container disk: 5-10 GB
```

Use a Network Volume mounted at:

```text
/workspace
```

No HTTP ports are required. No TCP ports are required unless you explicitly want
SSH or another debug service.

## Quick single-prefix env

```text
RUN_MODE=vanity
WORKSPACE=/workspace
VANITY_PREFIX=dread222
VANITY_COUNT=1
CPU_WORKERS=auto
VANITY_OUT_DIR=/workspace/out
RESULT_FILE=/workspace/results/results.jsonl
```

## Multiple prefixes

```text
RUN_MODE=vanity
VANITY_PREFIXES=dread222,dread333,vault777
CPU_WORKERS=auto
```

## JSONL jobs

```text
RUN_MODE=once
WORKSPACE=/workspace
JOB_FILE=/workspace/jobs/jobs.jsonl
RESULT_FILE=/workspace/results/results.jsonl
FAIL_ON_NO_JOBS=0
```

Use `RUN_MODE=worker` and `POLL_SECONDS=10` if you want the pod to keep polling
the same job file.

## Optional S3 sync

```text
S3_SYNC_IN=1
S3_SYNC_OUT=1
RUNPOD_VOLUME_ID=<network-volume-id>
RUNPOD_S3_REGION=<datacenter-id>
RUNPOD_S3_ENDPOINT=https://s3api-<datacenter-id-lowercase>.runpod.io/
AWS_ACCESS_KEY_ID={{ RUNPOD_SECRET_runpod_s3_access_key }}
AWS_SECRET_ACCESS_KEY={{ RUNPOD_SECRET_runpod_s3_secret }}
AWS_RETRY_MODE=standard
AWS_MAX_ATTEMPTS=10
S3_INPUT_PREFIX=jobs
S3_OUTPUT_PREFIX=
```

Keep real credentials in RunPod Secrets, not in template text files or GitHub.

## Readiness checks inside pod

```bash
mkp224o -h
ls -lah /workspace
python -m app.worker run-vanity
cat /workspace/results/results.jsonl
find /workspace/out -maxdepth 2 -type f -name hostname -print
```
