#!/usr/bin/env bash
set -e

BACKEND_DIR="$(cd "$(dirname "$0")/backend" && pwd)"
VENV="$BACKEND_DIR/.venv/bin"
PID_FILE="$BACKEND_DIR/.server.pid"

FRONTEND_DIR="$(cd "$(dirname "$0")/frontend" && pwd)"
FRONTEND_PID="$FRONTEND_DIR/.server.pid"

usage() {
  echo "Usage: $0 {test|start|stop|restart}"
  echo ""
  echo "  test     Run the full pytest suite (privacy suite first)"
  echo "  start    Start backend + frontend in the background"
  echo "  stop     Stop backend + frontend"
  echo "  restart  Stop then start both"
  exit 1
}

cmd_test() {
  echo "==> Running privacy suite (CI blocker)..."
  cd "$BACKEND_DIR"
  "$VENV/pytest" tests/privacy/ -v

  echo ""
  echo "==> Running full test suite..."
  "$VENV/pytest" tests/ -v
}

cmd_start() {
  if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    echo "Backend already running (PID $(cat "$PID_FILE")). Use 'restart' to restart."
    exit 1
  fi

  cd "$BACKEND_DIR"
  echo "==> Starting backend at http://localhost:8000 ..."
  "$VENV/uvicorn" app.api.main:app --reload --host 0.0.0.0 --port 8000 &
  echo $! > "$PID_FILE"
  echo "    PID $(cat "$PID_FILE") — logs in backend/logs/app.log"

  echo "==> Starting frontend at http://localhost:5173 ..."
  cd "$FRONTEND_DIR"
  npm run dev &> /dev/null &
  echo $! > "$FRONTEND_PID"
  echo "    PID $(cat "$FRONTEND_PID")"
  echo "    Run './dev.sh stop' to shut down both"
}

_stop_one() {
  local label="$1" pid_file="$2"
  if [ ! -f "$pid_file" ]; then
    return 0
  fi
  local PID
  PID=$(cat "$pid_file")
  if kill -0 "$PID" 2>/dev/null; then
    echo "==> Stopping $label (PID $PID)..."
    kill "$PID"
    echo "    Stopped."
  else
    echo "$label process $PID not found. Removing stale PID file."
  fi
  rm "$pid_file"
}

cmd_stop() {
  local quiet="${1:-}"
  if [ ! -f "$PID_FILE" ] && [ ! -f "$FRONTEND_PID" ]; then
    [ "$quiet" != "--quiet" ] && echo "Nothing running." && exit 1 || return 0
  fi
  _stop_one "backend"  "$PID_FILE"
  _stop_one "frontend" "$FRONTEND_PID"
}

case "${1:-}" in
  test)    cmd_test ;;
  start)   cmd_start ;;
  stop)    cmd_stop ;;
  restart) cmd_stop --quiet; cmd_start ;;
  *)       usage ;;
esac
