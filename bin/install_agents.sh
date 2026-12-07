#!/usr/bin/env bash
# Copy agents/ (the copies you edit and commit) into .claude/agents/ (where Claude Code looks).
# Run after editing an agent. setup.sh runs it once; tests/selftest.sh fails if the two differ.
#   bin/install_agents.sh          install
#   bin/install_agents.sh --check  report drift, change nothing, exit 1 if any
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ "${1:-}" = "--check" ]; then
  bad=0
  for f in "$ROOT"/agents/*.md; do
    cmp -s "$f" "$ROOT/.claude/agents/$(basename "$f")" || { echo "not installed or out of date: $(basename "$f")"; bad=1; }
  done
  [ $bad -eq 0 ] && echo "agents installed and current" || echo "run bin/install_agents.sh"
  exit $bad
fi
mkdir -p "$ROOT/.claude/agents"
cp "$ROOT"/agents/*.md "$ROOT/.claude/agents/"
echo "installed: $(ls "$ROOT"/agents/*.md | xargs -n1 basename | tr '\n' ' ')"
