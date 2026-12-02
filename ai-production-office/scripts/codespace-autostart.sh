#!/usr/bin/env bash
# Codespaces lifecycle hook (postStart + postAttach): keeps the studio running without a terminal.
# - Does nothing if the studio already answers, or if another launcher is still working.
# - Otherwise starts it in the background and retries if it stops.
# - Everything is logged to ai-production-office/studio-log.txt, which the owner can open
#   from the file list with a tap (the phone browser cannot type into the terminal).
cd "$(dirname "$0")/.." || exit 0
LOG="$PWD/studio-log.txt"
LOCK=/tmp/ilham-autostart.pid

if curl -fs -o /dev/null http://localhost:8000/api/health; then
  exit 0
fi
if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then
  exit 0
fi

url="http://localhost:8000"
if [ -n "${CODESPACE_NAME:-}" ] && [ -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]; then
  url="https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
fi
{
  echo ""
  echo "👉 Studiyanın ünvanı (\"Application startup complete\" yazısından sonra açın):"
  echo "   $url"
} >>"$LOG"

nohup setsid bash -c '
  echo $$ > '"$LOCK"'
  for attempt in 1 2 3; do
    echo ""
    echo "════ $(date "+%H:%M:%S") — İLHAM Studio işə salınır (cəhd $attempt) ════"
    ./start.sh --cloud </dev/null
    echo "════ $(date "+%H:%M:%S") — studiya dayandı (çıxış kodu $?) ════"
    sleep 5
  done
  echo "Studiya 3 cəhddən sonra da işə düşmədi. Bu faylın ekran şəklini göndərin."
' >>"$LOG" 2>&1 </dev/null &
exit 0
