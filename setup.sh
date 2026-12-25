#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON_BIN="${PYTHON_BIN:-python3.14}"
if ! command -v "$PYTHON_BIN" >/dev/null; then
  echo "Python 3.14 is not on PATH. Set PYTHON_BIN to a compatible Python executable."
  exit 1
fi
if [ ! -x .venv/bin/python ]; then "$PYTHON_BIN" -m venv .venv; fi
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
if [ ! -f .env ]; then
  umask 077
  python -c "from secrets import token_hex; print('export DJANGO_SECRET_KEY=' + token_hex(32))" > .env
fi
chmod 600 .env
source .env
python manage.py migrate
python manage.py check
python -m pip check
echo "Setup complete. Run: source .venv/bin/activate && source .env && python manage.py runserver"
