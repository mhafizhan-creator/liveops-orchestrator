#!/bin/sh
# LiveOps QuickStart — POSIX-compliant, idempotent entrypoint.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WEBHOOKS_DIR="/tmp/webhooks/liveops-local"
PIDFILE="${WEBHOOKS_DIR}/uvicorn.pid"
PORT=8001
WORKERS=${CPU:-4}

mkdir -p "${WEBHOOKS_DIR}" || true

if [ -f "$PIDFILE" ]; then
    pid=$(cat "$PIDFILE" 2>/dev/null || echo "") && :
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
        echo "LiveOps already running as PID $pid."
        exit 0
    fi
fi

export PYTHONPATH="${SCRIPT_DIR}/src:${PYTHONPATH}"

if [ ! -f "${WEBHOOKS_DIR}/urls.jsonc" ]; then
    cat > "${WEBHOOKS_DIR}/urls.jsonc" <<'JSONC'
{"discord":"https://discord.com/api/webhooks/1234567890/abc","slack":"https://hooks.slack.com/services/T00/B00/xyz","telegram":"","email":""}
JSONC
fi

uvicorn liveops.webhook_app:app --host 127.0.0.1 --port "$PORT" --workers "$WORKERS" > "${WEBHOOKS_DIR}/out.log" 2>&1 &
echo "$!" > "$PIDFILE"

echo "✅ LiveOps running at http://127.0.0.1:$PORT (PID $(cat $PIDFILE))"
echo "🔗 Webhook URLs in ${WEBHOOKS_DIR}/urls.jsonc or run: cat ${WEBHOOKS_DIR}/urls.jsonc | jq ."
