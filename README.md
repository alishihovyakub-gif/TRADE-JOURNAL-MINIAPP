# Trade Journal Mini App (Bybit + Telegram)

Мини-приложение ведет дневник спотовых сделок Bybit автоматически:
- вход/выход
- токен
- количество
- цена входа/выхода
- сумма в USDT
- комиссия
- прибыль/убыток (USDT и %)
- продолжительность сделки
- средний профит/лосс

## Локальный запуск (на ноутбуке)

```bash
cd /Users/alishikhov.yakub/trade-journal-miniapp
make bootstrap
make backend
```

Во втором терминале:

```bash
cd /Users/alishikhov.yakub/trade-journal-miniapp
make bot
```

## Деплой на Railway (24/7)

Нужно создать **2 сервиса** из одного репозитория:
1. `journal-api` (Web Service)
2. `journal-bot` (Worker Service)

### 1) Подготовка репозитория

1. Создай репозиторий на GitHub.
2. Залей проект в GitHub.

```bash
cd /Users/alishikhov.yakub/trade-journal-miniapp
git init
git add .
git commit -m "initial railway deploy"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

### 2) Railway: сервис `journal-api`

1. В Railway: `New Project` -> `Deploy from GitHub repo`.
2. Выбери репозиторий.
3. Тип сервиса: `Web Service`.
4. `Start Command`:

```bash
bash scripts/run_backend_railway.sh
```

5. Добавь переменные окружения в сервис:
- `BYBIT_API_KEY=...`
- `BYBIT_API_SECRET=...`
- `BYBIT_TESTNET=false`
- `DB_PATH=/data/trade_journal.db`

6. Добавь Volume:
- Mount path: `/data`

7. После деплоя возьми публичный URL сервиса, например:
`https://journal-api-production.up.railway.app`

### 3) Railway: сервис `journal-bot`

1. В том же проекте Railway: `New` -> `Service from GitHub repo`.
2. Выбери тот же репозиторий.
3. Тип сервиса: `Worker`.
4. `Start Command`:

```bash
bash scripts/run_bot_railway.sh
```

5. Переменные окружения для `journal-bot`:
- `TELEGRAM_BOT_TOKEN=...`
- `MINIAPP_URL=https://journal-api-production.up.railway.app/app`

### 4) Проверка

1. Открой в браузере:
- `https://<API_URL>/api/health`
- `https://<API_URL>/app`

2. В Telegram напиши боту `/start`.
3. Нажми `Open Trade Journal`.
4. Нажми `Sync Bybit`.

## Где что лежит

- API: `backend/main.py`
- Bybit API: `backend/bybit_api.py`
- Расчет дневника: `backend/journal.py`
- База SQLite: `backend/database.py`
- UI: `frontend/index.html`, `frontend/app.js`, `frontend/styles.css`
- Telegram-бот: `bot/bot.py`
- Скрипты: `scripts/run_backend_railway.sh`, `scripts/run_bot_railway.sh`

## Важно по безопасности

- Никогда не отправляй логины/пароли в чат.
- Не коммить `.env` в GitHub.
- Если секреты где-то засветились, перевыпусти ключи/токены.
