# RunPod Network Volume and S3 Model

RunPod exposes the same persistent Network Volume in two ways.

## Inside a pod

The volume is mounted as a filesystem:

```text
/workspace
```

This template uses:

```text
/workspace/jobs/jobs.jsonl
/workspace/results/results.jsonl
/workspace/out/
```

Generated onion key bundles are written under `/workspace/out`.

## Outside a pod

The same volume is available through the RunPod S3-compatible API:

```text
s3://<network-volume-id>/jobs/jobs.jsonl
s3://<network-volume-id>/results/results.jsonl
s3://<network-volume-id>/out/
```

The endpoint depends on the datacenter:

```text
https://s3api-<datacenter-id-lowercase>.runpod.io/
```

## Sync behavior

At container start:

```text
S3_SYNC_IN=1
```

downloads `S3_INPUT_PREFIX` into `S3_INPUT_DIR`, defaulting to:

```text
jobs -> /workspace/jobs
```

After the worker exits:

```text
S3_SYNC_OUT=1
```

uploads `S3_OUTPUT_DIR` to `S3_OUTPUT_PREFIX`, defaulting to:

```text
/workspace -> bucket root
```

For long-running `RUN_MODE=worker`, prefer reading and writing directly on the
mounted `/workspace` volume. Sync-out only runs after the worker process exits.

## Secret handling

Use RunPod Secrets for:

```text
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
```

Never commit real S3 keys or generated `hs_ed25519_secret_key` files.
