#!/usr/bin/env bash
# Stop a locally running VektorStudio instance.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
PID_FILE="$ROOT/.vektorstudio.pid"

pid_alive() {
  [[ "${1:-}" =~ ^[0-9]+$ ]] && kill -0 "$1" 2>/dev/null
}

find_instance_pids() {
  if [[ -d /proc ]]; then
    while read -r pid; do
      [[ "$pid" =~ ^[0-9]+$ ]] || continue
      if [[ "$(readlink "/proc/$pid/cwd" 2>/dev/null || true)" == "$ROOT" ]]; then
        echo "$pid"
      fi
    done < <(pgrep -f '[.]venv/bin/python wsgi.py' 2>/dev/null || true)
  fi
}

PIDS=()
if [[ -f "$PID_FILE" ]]; then
  PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if pid_alive "$PID"; then
    if [[ -d /proc ]]; then
      if [[ "$(readlink "/proc/$PID/cwd" 2>/dev/null || true)" == "$ROOT" ]]; then
        PIDS+=("$PID")
      else
        rm -f "$PID_FILE"
      fi
    else
      CMD="$(ps -p "$PID" -o command= 2>/dev/null || true)"
      if [[ "$CMD" == *"wsgi.py"* || "$CMD" == *"run.sh"* ]]; then
        PIDS+=("$PID")
      else
        rm -f "$PID_FILE"
      fi
    fi
  else
    rm -f "$PID_FILE"
  fi
fi

if [[ ${#PIDS[@]} -eq 0 ]]; then
  while read -r pid; do
    [[ -n "$pid" ]] && PIDS+=("$pid")
  done < <(find_instance_pids)
fi

if [[ ${#PIDS[@]} -eq 0 ]]; then
  echo "VektorStudio is not running."
  rm -f "$PID_FILE"
  exit 0
fi

for pid in "${PIDS[@]}"; do
  echo "Stopping VektorStudio (PID $pid)..."
  kill "$pid" 2>/dev/null || true
done

for _ in $(seq 1 50); do
  alive=0
  for pid in "${PIDS[@]}"; do
    pid_alive "$pid" && alive=1
  done
  [[ "$alive" -eq 0 ]] && break
  sleep 0.1
done

for pid in "${PIDS[@]}"; do
  if pid_alive "$pid"; then
    echo "Force-killing PID $pid."
    kill -KILL "$pid" 2>/dev/null || true
  fi
done

rm -f "$PID_FILE"
echo "VektorStudio stopped."
