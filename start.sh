#!/usr/bin/env bash
#
# start.sh — start Chester: one or more gateways and Chester's own UI.
#
#   gateway  gateway.py / gateway_team.py / gateway_code.py — agent + WebChatChannel (SSE)
#   ui       ui.py — data, prompts, maps, tables, relations and a chat (127.0.0.1:8800)
#
# Since 2026-11-14 the UI is Chester's own (Phase UI, packages/chester-ui); the SelmaKit
# dashboard is still there with --dashboard. Since 2026-11-15 several gateways can be
# started at once, so the chat can switch between agent and coder after a prompt. Anything
# already running on its port — a gateway or the UI — is used as it is, not started twice;
# Ctrl-C stops only what this script started.
#
# Usage:
#   ./start.sh                  # agent gateway + UI, opens the browser
#   ./start.sh --code           # Chester-Code instead of the agent (also: --team)
#   ./start.sh --agent --code   # both, to switch between them in the chat
#   ./start.sh --dashboard      # the SelmaKit dashboard instead of the UI (:8501)
#   ./start.sh --no-open        # do not open the browser
#
set -euo pipefail

cd "$(dirname "$0")"

KINDS=()
FRONT="ui"
OPEN="true"
UI_PORT=8800
DASHBOARD_PORT="${CHESTER_DASHBOARD_PORT:-8501}"
for arg in "$@"; do
  case "$arg" in
    --agent) KINDS+=("agent") ;;
    --code) KINDS+=("code") ;;
    --team) KINDS+=("team") ;;
    --dashboard) FRONT="dashboard" ;;
    --no-open) OPEN="false" ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
[ "${#KINDS[@]}" -eq 0 ] && KINDS=("agent")

gateway_of() {
  case "$1" in
    agent) echo "gateway.py" ;;
    team) echo "gateway_team.py" ;;
    code) echo "gateway_code.py" ;;
  esac
}

listening() { lsof -ti "tcp:$1" -sTCP:LISTEN >/dev/null 2>&1; }

# --- Ports and model endpoint from the config ----------------------------------
# The gateway ports are the ones the UI's chat looks for (chester/ui/chat.py).
read -r PORT_AGENT PORT_TEAM PORT_CODE MODEL_URL < <(
  uv run python - <<'PY'
from chester.ui.chat import port
from chester.runtime.config import CONFIG_NAME, STATE_DIR
from selmakit.config import load_config
print(port("agent"), port("team"), port("code"),
      load_config(STATE_DIR, config_name=CONFIG_NAME).model.effective_base_url)
PY
)
port_of() {
  case "$1" in
    agent) echo "$PORT_AGENT" ;;
    team) echo "$PORT_TEAM" ;;
    code) echo "$PORT_CODE" ;;
  esac
}

# `/models` answers on any OpenAI-compatible server — llama.cpp and Ollama alike.
if ! curl -sf -o /dev/null --max-time 2 "${MODEL_URL%/}/models"; then
  echo "⚠️  Der Modellserver scheint unter ${MODEL_URL} nicht erreichbar zu sein."
  echo "   Starte ihn (z. B. ~/Desktop/git/sh-llama.cpp/start.sh) — die Dienste laufen trotzdem an."
fi

# --- Stop what we started on exit ----------------------------------------------
PIDS=()
cleanup() {
  trap - INT TERM EXIT
  [ "${#PIDS[@]}" -eq 0 ] && return
  echo
  echo "⏹  Stoppe, was dieses Skript gestartet hat…"
  for pid in "${PIDS[@]}"; do
    kill "${pid}" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

# --- Gateways --------------------------------------------------------------------
for kind in "${KINDS[@]}"; do
  gw_port=$(port_of "$kind")
  if listening "$gw_port"; then
    echo "🛰  Gateway (${kind}) läuft schon auf :${gw_port} — wird mitbenutzt."
  else
    echo "🛰  Gateway (${kind}): http://localhost:${gw_port}"
    uv run "$(gateway_of "$kind")" &
    PIDS+=("$!")
  fi
done

# --- Front end -------------------------------------------------------------------
if [ "$FRONT" = "ui" ]; then
  UI_URL="http://127.0.0.1:${UI_PORT}"
  if listening "$UI_PORT"; then
    echo "🌍 Oberfläche läuft schon: ${UI_URL} — wird mitbenutzt."
    [ "$OPEN" = "true" ] && uv run python -m webbrowser -t "$UI_URL" >/dev/null 2>&1
  else
    echo "🌍 Oberfläche: ${UI_URL}"
    if [ "$OPEN" = "true" ]; then
      uv run ui.py --port "${UI_PORT}" --open &
    else
      uv run ui.py --port "${UI_PORT}" &
    fi
    PIDS+=("$!")
  fi
else
  if listening "$DASHBOARD_PORT"; then
    echo "❌ Port ${DASHBOARD_PORT} ist belegt — läuft das Dashboard schon?" >&2
    exit 1
  fi
  # The dashboard talks to one gateway — the first one named — and needs it up first.
  SERVER_URL="http://localhost:$(port_of "${KINDS[0]}")"
  for _ in $(seq 1 40); do
    if curl -sf -o /dev/null --max-time 1 "${SERVER_URL}/docs"; then break; fi
    sleep 0.5
  done
  echo "🌍 Dashboard: http://localhost:${DASHBOARD_PORT}"
  CHESTER_GATEWAY_URL="${SERVER_URL}" \
    CHESTER_AGENT="$([ "${KINDS[0]}" = "agent" ] && echo "" || echo "${KINDS[0]}")" \
    uv run streamlit run dashboard.py \
    --server.port "${DASHBOARD_PORT}" \
    --server.headless "$([ "$OPEN" = "true" ] && echo false || echo true)" \
    --browser.gatherUsageStats false &
  PIDS+=("$!")
fi

if [ "${#PIDS[@]}" -eq 0 ]; then
  echo "Alles lief schon — nichts gestartet."
  exit 0
fi
wait
