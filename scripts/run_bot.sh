#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
  echo "Сначала выполни: make bootstrap"
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python bot/bot.py
