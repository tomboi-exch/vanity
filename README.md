# RunPod Vanity Onion CPU Template

CPU-first RunPod template for generating Tor v3 vanity `.onion` service keys with
[`mkp224o`](https://github.com/cathugger/mkp224o).

The image is designed for 8-character prefix searches on CPU pods. It writes the
generated `hostname`, `hs_ed25519_public_key`, and `hs_ed25519_secret_key` files
to a persistent RunPod Network Volume mounted at `/workspace`.

## Modes

### Quick RunPod mode

Use this when you want a single search from RunPod template environment variables:

```text
RUN_MODE=vanity
VANITY_PREFIX=dread222
VANITY_COUNT=1
CPU_WORKERS=auto
WORKSPACE=/workspace
VANITY_OUT_DIR=/workspace/out
RESULT_FILE=/workspace/results/results.jsonl
```

For several acceptable prefixes, use comma-separated values:

```text
VANITY_PREFIXES=dread222,dread333,vault777
```

Or put one prefix per line in a file on the volume and use:

```text
VANITY_PREFIX_FILE=/workspace/jobs/prefixes.txt
```

### JSONL worker mode

Use this when jobs are uploaded to `/workspace/jobs/jobs.jsonl`:

```text
RUN_MODE=once
JOB_FILE=/workspace/jobs/jobs.jsonl
RESULT_FILE=/workspace/results/results.jsonl
```

Each line is one job:

```json
{"id":"estimate-dread222","task":"vanity_estimate","prefix":"dread222","keys_per_second":50000000}
{"id":"dread222-once","task":"vanity_onion","prefix":"dread222","count":1,"threads":"auto","out_dir":"/workspace/out"}
{"id":"brand-batch","task":"vanity_onion","prefixes":["dread222","dread333","vault777"],"count":1,"threads":"auto","out_dir":"/workspace/out"}
```

Use `RUN_MODE=worker` to keep polling the job file.

## Local test

```bash
docker build -t runpod-vanity-onion:local .
mkdir -p workspace/jobs workspace/results workspace/out

docker run --rm \
  -v "$PWD/workspace:/workspace" \
  -e RUN_MODE=vanity \
  -e VANITY_PREFIX=test \
  -e CPU_WORKERS=4 \
  runpod-vanity-onion:local
```

Results appear under:

```text
workspace/out/<generated-onion>/
workspace/results/results.jsonl
```

## RunPod template

After GitHub Actions publishes the image, use:

```text
Container image: ghcr.io/tomboi-exch/runpod-vanity-onion-template:cpu
Compute type: CPU
Container disk: 5-10 GB
Volume mount path: /workspace
HTTP ports: none
TCP ports: none, unless you want SSH
```

Recommended CPU pod:

```text
32 vCPU
4-8 GB RAM
20 GB persistent Network Volume
High-frequency dedicated CPU if available
```

## S3-compatible Network Volume access

Inside the pod, the RunPod Network Volume is a normal filesystem at `/workspace`.
Outside the pod, the same volume can be accessed through the RunPod S3-compatible
API as `s3://<network-volume-id>/...`.

Optional env for sync:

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

Do not put real S3 keys in the Docker image or repository. Use RunPod Secrets.

## Prefix rules

Tor v3 onion names use this alphabet:

```text
a-z and 2-7
```

Invalid characters: `0`, `1`, `8`, `9`, uppercase letters, punctuation.

An 8-character fixed prefix has a search space of `32^8`, about
1.1 trillion candidates. Multiple acceptable prefixes divide the expected time.

## Security

The generated `hs_ed25519_secret_key` controls the onion address. Treat it as a
private key:

```bash
chmod -R go-rwx /workspace/out
tar -czf vanity-onion-keybundle.tar.gz -C /workspace out
chmod 600 vanity-onion-keybundle.tar.gz
```

Do not commit generated key directories. For high-value onion addresses, prefer a
trusted local generation strategy instead of cloud generation.

## Published image

The GitHub workflow publishes:

```text
ghcr.io/tomboi-exch/runpod-vanity-onion-template:cpu
ghcr.io/tomboi-exch/runpod-vanity-onion-template:sha-<commit>
```
