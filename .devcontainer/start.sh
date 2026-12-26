#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p /tmp/statecraft

start_service() {
  local port=$1 log=/tmp/statecraft/$2.log
  shift 2
  if (: > "/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    return
  fi
  nohup "$@" > "$log" 2>&1 < /dev/null &
  local pid=$!
  for ((attempt=0; attempt<120; attempt++)); do
    if ! kill -0 "$pid" 2>/dev/null; then
      tail -n 30 "$log" >&2
      return 1
    fi
    if (: > "/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
      return
    fi
    sleep 1
  done
  echo "Timed out waiting for port $port. See $log" >&2
  return 1
}

# Let the browser open only once the game server can accept connections.
start_service 8432 server python -m diplomacy.server.run
start_service 3000 web npm --prefix diplomacy/web start -- --host 0.0.0.0

# One local bot client per container. External clients can take its place.
if [[ ${STATECRAFT_BOTS:-1} == 1 ]]; then
  nohup flock -n /tmp/statecraft/bots.lock python -m diplomacy.server.bots \
    >> /tmp/statecraft/bots.log 2>&1 < /dev/null &
fi
