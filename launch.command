#!/bin/bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export NEXT_TELEMETRY_DISABLED=1

fail() {
  echo
  echo "CareerOS konnte nicht gestartet werden: $1"
  echo "Bitte kopiere die Fehlermeldung, wenn du Hilfe brauchst."
  read -r -p "Enter zum Beenden …" || true
  exit 1
}

echo "CareerOS – lokale Installation"
echo "Projektordner: $ROOT"
echo

command -v python3 >/dev/null 2>&1 || fail "Python 3.11 oder neuer fehlt. Installation: https://www.python.org/downloads/"
command -v node >/dev/null 2>&1 || fail "Node.js 20 oder neuer fehlt. Installation: https://nodejs.org/"

PYTHON_VERSION="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || fail "Gefunden wurde Python $PYTHON_VERSION. Benötigt wird Python 3.11 oder neuer."
NODE_VERSION="$(node -p 'process.versions.node')"
node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 20 ? 0 : 1)' || fail "Gefunden wurde Node.js $NODE_VERSION. Benötigt wird Node.js 20 oder neuer."

echo "Python $PYTHON_VERSION und Node.js $NODE_VERSION gefunden."
echo "Prüfe Backend-Abhängigkeiten …"
if [ ! -x backend/.venv/bin/python ]; then
  python3 -m venv backend/.venv || fail "Die Python-Umgebung konnte nicht erstellt werden."
fi
backend/.venv/bin/python -m pip install --upgrade pip || fail "pip konnte nicht aktualisiert werden."
backend/.venv/bin/python -m pip install --require-hashes -r backend/requirements.lock || fail "Python-Abhängigkeiten konnten nicht installiert werden."

echo
echo "Prüfe Frontend-Abhängigkeiten …"
LOCK_HASH="$(shasum -a 256 web/package-lock.json | awk '{print $1}')"
LOCK_STAMP="web/node_modules/.careeros-lock-hash"
if [ ! -d web/node_modules/next ] || [ ! -f "$LOCK_STAMP" ] || [ "$(cat "$LOCK_STAMP" 2>/dev/null || true)" != "$LOCK_HASH" ]; then
  (cd web && npm ci --no-audit --no-fund) || fail "Node.js-Abhängigkeiten konnten nicht installiert werden."
  printf '%s' "$LOCK_HASH" > "$LOCK_STAMP"
fi

echo
echo "Baue die CareerOS-Oberfläche …"
(cd web && npm run build) || fail "Der Frontend-Build ist fehlgeschlagen."

BACKEND_PID=""
FRONTEND_PID=""
cleanup() {
  echo
  echo "CareerOS wird beendet …"
  if [ -n "$FRONTEND_PID" ]; then kill "$FRONTEND_PID" 2>/dev/null || true; fi
  if [ -n "$BACKEND_PID" ]; then kill "$BACKEND_PID" 2>/dev/null || true; fi
  [ -z "$FRONTEND_PID" ] || wait "$FRONTEND_PID" 2>/dev/null || true
  [ -z "$BACKEND_PID" ] || wait "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starte lokale API …"
(cd backend && exec ../backend/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

echo "Warte auf lokale API …"
API_READY=0
for _ in {1..30}; do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then API_READY=1; break; fi
  if ! kill -0 "$BACKEND_PID" 2>/dev/null; then fail "Das Backend wurde unerwartet beendet."; fi
  sleep 1
done
[ "$API_READY" -eq 1 ] || fail "Die lokale API wurde nicht rechtzeitig erreichbar."

echo "Starte CareerOS-Dashboard …"
(cd web && exec node node_modules/next/dist/bin/next start --hostname 127.0.0.1) &
FRONTEND_PID=$!

echo "Warte auf Dashboard …"
UI_READY=0
for _ in {1..60}; do
  if curl -fsS http://127.0.0.1:3000 >/dev/null 2>&1; then UI_READY=1; break; fi
  if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then fail "Das Frontend wurde unerwartet beendet."; fi
  sleep 1
done
[ "$UI_READY" -eq 1 ] || fail "Das Dashboard wurde nicht rechtzeitig erreichbar."

if [ "${1:-}" != "--smoke-test" ]; then open http://127.0.0.1:3000; fi
echo
echo "CareerOS läuft unter http://127.0.0.1:3000"
echo "Die Dienste sind nur auf diesem Computer erreichbar."
if [ "${1:-}" = "--smoke-test" ]; then echo "Smoke-Test erfolgreich."; exit 0; fi
echo "Dieses Terminal geöffnet lassen. Mit Ctrl+C beenden."
wait "$FRONTEND_PID"
