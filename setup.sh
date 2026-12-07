#!/usr/bin/env bash
# One-time setup on a new machine. Creates .venv/, installs Playwright with Chromium, then runs
# the self-test. Needs Python 3.9+ and about 400 MB for the browser.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
command -v python3 >/dev/null || { echo "Python 3.9+ is required"; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || { echo "Python 3.9+ is required"; exit 1; }
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m playwright install chromium
bin/install_agents.sh
echo
echo "Installed. Running the self-test (about three minutes)..."
tests/selftest.sh
echo
echo "Ready. Open this folder in Claude Code and ask for a deck, or see README.md."
