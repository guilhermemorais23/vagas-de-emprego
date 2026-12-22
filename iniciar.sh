#!/bin/sh
# Instala o que faltar, monta a tela e sobe o sistema.
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r backend/requirements.txt
(cd frontend && npm install --no-fund --no-audit && npm run build)
cd backend
exec ../.venv/bin/python iniciar.py
