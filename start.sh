#!/usr/bin/env bash
#
# start.sh — start Chester: a gateway and Chester's own UI.
#
#   gateway  gateway.py (or gateway_team.py / gateway_code.py) — agent + WebChatChannel (SSE)
#   ui       ui.py — data, prompts, maps, tables, relations and a chat (127.0.0.1:8800)
#
# Since 2026-11-14 the UI is Chester's own (Phase UI, packages/chester-ui); the SelmaKit
# dashboard is still there with --dashboard. A gateway already running on its port is used
# as it is, not started twice, and Ctrl-C stops only what this script started.
#
# Usage:
#   ./start.sh               # agent gateway + UI, opens the browser
#   ./start.sh --code        # Chester-Code instead (also: --team)
#   ./start.sh --dashboard   # the SelmaKit dashboard instead of the UI (:8501)
#   ./start.sh --no-open     # do not open the browser
#
set -euo pipefail

cd "$(dirname "$0")"

KIND="agent"
FRONT="ui"
OPEN="true"
UI_PORT=8800
DASHBOARD_PORT="${CHESTER_DASHBOARD_PORT:-8501}"
for arg in "$@"; do
  case "$arg" in
    --code) KIND="code" ;;
    --team) KIND="team" ;;
    --dashboard) FRONT="dashboard" ;;
    --no-open) OPEN="false" ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
case "$KIND" in
  agent) GATEWAY="gateway.py" ;;
  team) GATEWAY="gateway_team.py" ;;
  code) GATEWAY="gateway_code.py" ;;
esac

# --- Ports and model endpoint from the config ----------------------------------
# The gateway port is the one the UI's chat looks for (chester/ui/chat.py).
read -r GW_PORT MODEL_URL < <(
  uv run python - <<PY
from chester.ui.chat import port
from chester.runtime.config import CONFIG_NAME, STATE_DIR
from selmakit.config import load_config
print(port("${KIND}"), load_config(STATE_DIR, config_name=CONFIG_NAME).model.effective_base_url)
PY
)
SERVER_URL="http://localhost:${GW_PORT}"

# `/models` answers on any OpenAI-compatible server — llama.cpp and Ollama alike.
if ! curl -sf -o /dev/null --max-time 2 "${MODEL_URL%/}/models"; then
  echo "⚠️  Der Modellserver scheint unter ${MODEL_URL} nicht erreichbar zu sein."
  echo "   Starte ihn (z. B. ~/Desktop/git/sh-llama.cpp/start.sh) — die Dienste laufen trotzdem an."
fi
FRONT_PORT=$([ "$FRONT" = "ui" ] && echo "$UI_PORT" || echo "$DASHBOARD_PORT")
if lsof -ti "tcp:${FRONT_PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "❌ Port ${FRONT_PORT} ist belegt — läuft die Oberfläche schon?" >&2
  exit 1
fi

# --- Stop what we started on exit ----------------------------------------------
PIDS=()
cleanup() {
  trap - INT TERM EXIT
  echo
  echo "⏹  Stoppe Chester…"
  for pid in "${PIDS[@]:-}"; do
    [ -n "${pid}" ] && kill "${pid}" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

# --- Gateway ---------------------------------------------------------------------
if lsof -ti "tcp:${GW_PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "🛰  Gateway (${KIND}) läuft schon auf :${GW_PORT} — wird mitbenutzt."
else
  echo "🛰  Gateway (${KIND}): ${SERVER_URL}"
  uv run "${GATEWAY}" &
  PIDS+=("$!")
fi

# --- Front end -------------------------------------------------------------------
if [ "$FRONT" = "ui" ]; then
  echo "🌍 Oberfläche: http://127.0.0.1:${UI_PORT}"
  if [ "$OPEN" = "true" ]; then
    uv run ui.py --port "${UI_PORT}" --open &
  else
    uv run ui.py --port "${UI_PORT}" &
  fi
  PIDS+=("$!")
else
  # The dashboard needs the gateway up before its first request.
  for _ in $(seq 1 40); do
    if curl -sf -o /dev/null --max-time 1 "${SERVER_URL}/docs"; then break; fi
    sleep 0.5
  done
  echo "🌍 Dashboard: http://localhost:${DASHBOARD_PORT}"
  CHESTER_GATEWAY_URL="${SERVER_URL}" CHESTER_AGENT="$([ "$KIND" = "agent" ] && echo "" || echo "$KIND")" \
    uv run streamlit run dashboard.py \
    --server.port "${DASHBOARD_PORT}" \
    --server.headless "$([ "$OPEN" = "true" ] && echo false || echo true)" \
    --browser.gatherUsageStats false &
  PIDS+=("$!")
fi

wait
