#!/usr/bin/env bash
# Start VektorStudio locally. Creates a local virtualenv on first use.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PYTHONUNBUFFERED=1

PID_FILE="$ROOT/.vektorstudio.pid"

pid_alive() {
  [[ "${1:-}" =~ ^[0-9]+$ ]] && kill -0 "$1" 2>/dev/null
}

if [[ -f "$PID_FILE" ]]; then
  OLD_PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if pid_alive "$OLD_PID"; then
    if [[ ! -d /proc || "$(readlink "/proc/$OLD_PID/cwd" 2>/dev/null || true)" == "$ROOT" ]]; then
      echo "VektorStudio is already running (PID $OLD_PID)."
      echo "To stop it, run: ./stop.sh"
      exit 1
    fi
  fi
  rm -f "$PID_FILE"
fi

if [[ -z "${POTRACE_BIN:-}" && ! -x vendor/potrace/bin/potrace ]] && ! command -v potrace >/dev/null 2>&1; then
  ./scripts/build-potrace.sh
fi

if [[ ! -x .venv/bin/python ]]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
  .venv/bin/pip install --quiet --upgrade pip
  .venv/bin/pip install --quiet -r requirements.txt
fi

rm -f "$PID_FILE" && (set -C; printf '%s\n' "$$" > "$PID_FILE")
CHILD=0

cleanup() {
  rm -f "$PID_FILE"
}

stop() {
  trap - INT TERM
  if [[ "$CHILD" -gt 0 ]]; then
    kill "$CHILD" 2>/dev/null || true
    wait "$CHILD" 2>/dev/null || true
  fi
  cleanup
  exit 0
}

trap stop INT TERM

.venv/bin/python wsgi.py &
CHILD=$!

STATUS=0
wait "$CHILD" || STATUS=$?
cleanup
exit "$STATUS"
