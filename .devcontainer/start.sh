#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p /tmp/statecraft
if ! (echo > /dev/tcp/127.0.0.1/8432) 2>/dev/null; then
  nohup python -m diplomacy.server.run > /tmp/statecraft/server.log 2>&1 < /dev/null &
fi
if ! (echo > /dev/tcp/127.0.0.1/3000) 2>/dev/null; then
  nohup npm --prefix diplomacy/web start -- --host 0.0.0.0 > /tmp/statecraft/web.log 2>&1 < /dev/null &
fi
