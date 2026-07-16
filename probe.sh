#!/usr/bin/env bash
set -euo pipefail

LOG_FILE="${1:-/tmp/pi-modal-probe.log}"
nohup modal run .pi-modal-bootstrap/modal_pi_bootstrap.py::probe > "$LOG_FILE" 2>&1 &
PID=$!
echo "Started probe launcher PID: $PID"
echo "Log: $LOG_FILE"
echo "Watch with: tail -f $LOG_FILE"
