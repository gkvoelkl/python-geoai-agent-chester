#!/usr/bin/env bash
#
# start_ui.sh — start Chester's own UI (Phase UI) together with a gateway for its chat.
#
#   gateway  gateway.py / gateway_team.py / gateway_code.py — the agent the chat talks to
#   ui       ui.py — data, prompts, maps, tables and their relations (127.0.0.1:8800)
#
# The UI needs no gateway to show the cache; the chat does. A gateway that already runs on
# its port is used as it is, not started twice. Ctrl-C stops what this script started.
# The SelmaKit dashboard (./start.sh) stays as it is.
#
# Usage:
#   ./start_ui.sh              # agent gateway + UI, opens the browser
#   ./start_ui.sh --code       # Chester-Code instead (also: --team)
#   ./start_ui.sh --no-open    # do not open the browser
#
set -euo pipefail

cd "$(dirname "$0")"

KIND="agent"
OPEN_FLAG="--open"
UI_PORT=8800
for arg in "$@"; do
  case "$arg" in
    --code) KIND="code" ;;
    --team) KIND="team" ;;
    --no-open) OPEN_FLAG="" ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
case "$KIND" in
  agent) GATEWAY="gateway.py" ;;
  team) GATEWAY="gateway_team.py" ;;
  code) GATEWAY="gateway_code.py" ;;
esac

# The same port the UI's chat will look for (chester/ui/chat.py reads the config).
GW_PORT=$(uv run python -c "from chester.ui.chat import port; print(port('${KIND}'))")

if lsof -ti ":${UI_PORT}" >/dev/null 2>&1; then
  echo "❌ Port ${UI_PORT} ist belegt — läuft die Oberfläche schon? (uv run ui.py --port …)" >&2
  exit 1
fi

PIDS=()
cleanup() {
  trap - INT TERM EXIT
  echo
  echo "⏹  Stoppe…"
  for pid in "${PIDS[@]:-}"; do
    [ -n "${pid}" ] && kill "${pid}" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

if lsof -ti ":${GW_PORT}" >/dev/null 2>&1; then
  echo "🛰  Gateway (${KIND}) läuft schon auf :${GW_PORT} — wird mitbenutzt."
else
  echo "🛰  Gateway (${KIND}): http://localhost:${GW_PORT}"
  uv run "${GATEWAY}" &
  PIDS+=("$!")
fi

echo "🌍 Oberfläche:     http://127.0.0.1:${UI_PORT}"
# shellcheck disable=SC2086  # OPEN_FLAG is empty or one word on purpose
uv run ui.py --port "${UI_PORT}" ${OPEN_FLAG} &
PIDS+=("$!")

wait
