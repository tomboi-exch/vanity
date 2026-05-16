#!/usr/bin/env bash
set -Eeuo pipefail

log() {
  printf '[%s] %s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" "$*"
}

WORKSPACE="${WORKSPACE:-/workspace}"
RUN_MODE="${RUN_MODE:-vanity}"
JOB_FILE="${JOB_FILE:-$WORKSPACE/jobs/jobs.jsonl}"
RESULT_FILE="${RESULT_FILE:-$WORKSPACE/results/results.jsonl}"
POLL_SECONDS="${POLL_SECONDS:-10}"
FAIL_ON_NO_JOBS="${FAIL_ON_NO_JOBS:-0}"
VANITY_OUT_DIR="${VANITY_OUT_DIR:-$WORKSPACE/out}"

mkdir -p "$WORKSPACE/jobs" "$WORKSPACE/results" "$WORKSPACE/logs" "$WORKSPACE/tmp" "$VANITY_OUT_DIR"

log "workspace=$WORKSPACE"
log "run_mode=$RUN_MODE"
log "job_file=$JOB_FILE"
log "result_file=$RESULT_FILE"
log "vanity_out_dir=$VANITY_OUT_DIR"

if [[ "${S3_SYNC_IN:-0}" == "1" ]]; then
  log "S3_SYNC_IN=1: pulling files from RunPod S3-compatible storage"
  python -m app.storage pull
fi

case "$RUN_MODE" in
  vanity)
    python -m app.worker run-vanity
    ;;
  once)
    if [[ ! -s "$JOB_FILE" && "$FAIL_ON_NO_JOBS" != "1" ]]; then
      log "No jobs found at $JOB_FILE. Exiting cleanly."
      exit 0
    fi
    python -m app.worker run-once \
      --job-file "$JOB_FILE" \
      --result-file "$RESULT_FILE"
    ;;
  worker)
    python -m app.worker watch \
      --job-file "$JOB_FILE" \
      --result-file "$RESULT_FILE" \
      --poll-seconds "$POLL_SECONDS"
    ;;
  sleep)
    log "RUN_MODE=sleep: container will stay alive for debugging"
    exec sleep infinity
    ;;
  *)
    log "Unknown RUN_MODE=$RUN_MODE"
    exit 64
    ;;
esac

if [[ "${S3_SYNC_OUT:-0}" == "1" ]]; then
  log "S3_SYNC_OUT=1: pushing files to RunPod S3-compatible storage"
  python -m app.storage push
fi
