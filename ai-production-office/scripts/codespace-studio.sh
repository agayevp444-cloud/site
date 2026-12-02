#!/usr/bin/env bash
# Codespaces: starts the studio, or shows its address if it is already running.
# Run it from the editor menu (Terminal → Run Task → "İLHAM Studio-nu işə sal") - no typing needed.
cd "$(dirname "$0")/.." || exit 1

url="http://localhost:8000"
if [ -n "${CODESPACE_NAME:-}" ] && [ -n "${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-}" ]; then
  url="https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
fi

if curl -fs -o /dev/null http://localhost:8000/api/health; then
  echo ""
  echo "✅ İLHAM Studio artıq işləyir."
  echo "👉 Açın: $url"
  echo ""
  exit 0
fi

echo "════════ Əvvəlki avtomatik başlatmanın jurnalı ════════"
tail -n 25 /tmp/ilham-studio.log 2>/dev/null || echo "(jurnal yoxdur — avtomatik başlatma işləməyib)"
echo "════════ Codespace quraşdırma jurnalının sonu ════════"
tail -n 25 /workspaces/.codespaces/.persistedshare/creation.log 2>/dev/null || echo "(quraşdırma jurnalı tapılmadı)"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "▶ Studiya indi işə salınır. 'Application startup complete' yazısından sonra bu ünvanı açın:"
echo "👉 $url"
echo ""
exec ./start.sh --cloud </dev/null
