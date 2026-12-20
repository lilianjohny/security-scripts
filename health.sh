#!/bin/bash
set -euo pipefail

LOGFILE="$HOME/training/health.log"

log() {
  echo "$(date '+%Y-%m-%d %H:%M:%S') $1" | tee -a "$LOGFILE"
}

check_disk() {
  local limit="$1"
  local used
  used=$(df / | tail -1 | awk '{print $5}' | tr -d '%')
  if (( used > limit )); then
    log "WARNING: disk is ${used}% full (limit ${limit}%)"
  else
    log "OK: disk is ${used}% full (limit ${limit}%)"
  fi
}

check_memory() {
  local limit="$1"
  local used
  used=$(free | awk '/Mem:/ {printf "%d", $3/$2*100}')
  if (( used > limit )); then
    log "WARNING: memory is ${used}% used (limit ${limit}%)"
  else
    log "OK: memory is ${used}% used (limit ${limit}%)"
  fi
}

check_disk 80
check_memory 90
