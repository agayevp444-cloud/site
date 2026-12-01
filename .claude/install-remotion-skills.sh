#!/usr/bin/env bash
# Installs the official Remotion skills (github.com/remotion-dev/skills) into
# .claude/skills/ for local use. They are not committed (the repo ships no
# license file), so this runs on demand and from the SessionStart hook.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dest="$root/.claude/skills"
[ -f "$dest/remotion-best-practices/SKILL.md" ] && exit 0
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/remotion-dev/skills "$tmp/remotion" >/dev/null 2>&1 || exit 0
for s in remotion-best-practices remotion-create remotion-captions remotion-render remotion-markup remotion-multimedia remotion-studio remotion-elements; do
  [ -d "$tmp/remotion/skills/$s" ] && cp -r "$tmp/remotion/skills/$s" "$dest/"
done
echo "Remotion skills installed in .claude/skills/"
