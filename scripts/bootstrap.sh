#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Создан .env из шаблона. Заполни ключи."
fi

# shellcheck disable=SC1091
source .venv/bin/activate
if ! pip install -r requirements.txt; then
  echo "Не удалось скачать зависимости. Проверь интернет и повтори: make bootstrap"
  exit 1
fi

echo "Готово. Используй:"
echo "  make backend   # запуск API + мини-приложение"
echo "  make bot       # запуск telegram-бота"
