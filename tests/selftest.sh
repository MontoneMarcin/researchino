#!/usr/bin/env bash
# End-to-end self-test. Proves an installation works: serves the three example pages locally,
# measures them, builds the fictional Nordwerk deck, and runs the render and evidence gates.
# Then checks that the evidence gate really does catch a hand-typed figure.
#
#   tests/selftest.sh          (uses .venv/bin/python if ./setup.sh has been run)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KIT_ALLOW_PLACEHOLDER_BRAND=1   # the self-test must pass before brand.json is filled in
PY="$ROOT/.venv/bin/python"; [ -x "$PY" ] || PY=python3
EX="$ROOT/examples/nordwerk"
"$ROOT/bin/install_agents.sh" --check || echo "   (warning only: the agents are not installed for Claude Code yet)"
echo "== 0/5 rule checks"; "$PY" "$ROOT/tests/test_kit.py" | tail -1 | sed 's/^/   /'
WORK="$(mktemp -d)"; trap 'kill $SRV 2>/dev/null || true' EXIT
cp -r "$EX" "$WORK/nordwerk"; D="$WORK/nordwerk"
cp "$D/evidence.seed.json" "$D/evidence.json"
head -c 2999000 /dev/urandom > "$D/site/big.bin"; head -c 900000 /dev/urandom > "$D/site/mid.bin"
(cd "$D/site" && exec "$PY" -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
sleep 1

echo "== 1/5 measure"; "$PY" "$ROOT/bin/measure.py" "$D" http://127.0.0.1:8765/index.html http://127.0.0.1:8765/shop.html http://127.0.0.1:8765/rival.html | grep -c "^ *m[0-9]" | xargs echo "   measurements recorded:"
echo "== 2/5 build";   "$PY" "$ROOT/bin/build.py" "$D" --offline | sed 's/^/   /'
HTML="$(ls "$D"/out/*.html)"
echo "== 3/5 render check";   "$PY" "$ROOT/bin/verify.py" "$HTML" | sed 's/^/   /'
echo "== 4/5 evidence check"; "$PY" "$ROOT/bin/check_evidence.py" "$D" | sed 's/^/   /'
echo "== 5/5 the evidence check must reject a typed figure"
sed -i.bak 's/"The parts shop exists and shows list prices to anyone./"The parts shop exists, converts 4.7 percent of visits and shows list prices to anyone./' "$D/deck.py"
"$PY" "$ROOT/bin/build.py" "$D" --offline >/dev/null
if "$PY" "$ROOT/bin/check_evidence.py" "$D" > "$WORK/neg.txt"; then echo "   FAIL: a typed figure got through"; exit 1; fi
grep "UNTRACED" "$WORK/neg.txt" | sed 's/^/   caught:/'
if "$PY" "$ROOT/bin/release.py" "$D" > "$WORK/rel.txt" 2>&1; then echo "   FAIL: release went through without sign-off"; exit 1; fi
echo "   release correctly refused (no fact-check, no sign-off)"
echo; echo "SELF-TEST PASSED   (work folder: $WORK)"
