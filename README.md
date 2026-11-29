[README.md](https://github.com/user-attachments/files/35574935/README.md)
# Coin Tracker Bot

Telegram-бот на **aiogram 3** для отслеживания и анализа ключевых торговых монет.
Данные — из бесплатного API **CoinGecko** (ключ не нужен), хранение — **SQLite**
(aiosqlite), проверка алертов — фоновым циклом внутри процесса бота.

## Возможности

| Команда | Что делает | Пример |
|---|---|---|
| `/start`, `/help` | справка по командам | |
| `/price` | карточка монеты: цена, изменение 24ч, объём, диапазон + кнопка графика | `/price BTC` |
| `/top` | топ монет по капитализации (объём, капитализация) | `/top 15` |
| `/alert_add` (псевдоним `/watch`) | алерт на пробой уровня, проверяется фоном | `/alert_add BTC below 60000` |
| `/alerts` | активные алерты | |
| `/alert_del` | удалить алерт по номеру | `/alert_del 12` |
| `/check` | проверить алерты, не дожидаясь цикла | |
| `/pf_add` | добавить/обновить позицию (цена покупки опциональна) | `/pf_add BTC 0.5 62000` |
| `/pf` | сводка портфеля: стоимость и PnL | |
| `/pf_del` | удалить позицию | `/pf_del BTC` |
| `/ta` | теханализ: RSI(14), SMA(20)/EMA(20), SMA(50), волатильность, вердикт | `/ta BTC 30` |
| `/chart` | PNG-график цены с линией SMA(20) | `/chart BTC 7` |

Монету можно задавать тикером (`BTC`), именем (`bitcoin`) или id CoinGecko
(`the-open-network`).

## Структура проекта

```
coin-tracker-bot/
├── bot.py                  # точка входа: диспетчер, DI, polling
├── requirements.txt
├── .env.example            # шаблон конфигурации
└── app/
    ├── config.py           # конфиг из .env
    ├── db/
    │   ├── database.py     # aiosqlite: соединение и схема
    │   └── repo.py         # функции над users / alerts / portfolio
    ├── handlers/
    │   ├── common.py       # /start, /help
    │   ├── market.py       # /price, /top
    │   ├── alerts.py       # /alert_add, /alerts, /alert_del, /check
    │   ├── portfolio.py    # /pf_add, /pf, /pf_del
    │   ├── ta.py           # /ta
    │   └── charts.py       # /chart + callback кнопки
    ├── services/
    │   ├── coingecko.py    # клиент API: TTL-кэш, 429, resolve тикеров
    │   ├── analytics.py    # RSI, SMA, EMA, волатильность (чистый Python)
    │   ├── charts.py       # PNG через matplotlib (Agg)
    │   └── watcher.py      # фоновый цикл проверки алертов
    └── utils/
        └── format.py       # форматирование цен и чисел
```

## Установка и запуск

1. Python 3.10+.
2. Распакуйте проект и перейдите в папку:
   ```bash
   cd coin-tracker-bot
   ```
3. Виртуальное окружение и зависимости:
   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Создайте бота у [@BotFather](https://t.me/BotFather): команда `/newbot`,
   получите токен вида `1234567890:AA...`.
5. Конфигурация:
   ```bash
   cp .env.example .env
   ```
   Откройте `.env` и вставьте токен в `BOT_TOKEN`.
6. Запуск:
   ```bash
   python bot.py
   ```

База `data/bot.db` создаётся автоматически при первом запуске.

## Конфигурация (.env)

| Переменная | По умолчанию | Описание |
|---|---|---|
| `BOT_TOKEN` | — | токен от @BotFather (обязательно) |
| `DB_PATH` | `data/bot.db` | путь к SQLite |
| `COINGECKO_API_URL` | `https://api.coingecko.com/api/v3` | базовый URL API |
| `COINGECKO_API_KEY` | — | необязательный demo-ключ CoinGecko |
| `CHECK_INTERVAL_SEC` | `60` | интервал фоновой проверки алертов |
| `TOP_SIZE` | `10` | размер топа по умолчанию для /top |

## Как это устроено

- **DI через workflow_data.** Объекты `db`, `market`, `watcher`, `cfg`
  кладутся в `dp[...]` в `bot.py` и попадают в хендлеры по имени аргумента —
  ничего глобального тащить не нужно.
- **Кэш запросов CoinGecko.** Цены кэшируются на 45 с, топ — на 2 мин,
  графики — на 3 мин, поиск — на час. Ответ 429 обрабатывается ожиданием
  `Retry-After` и одной повторной попыткой.
- **Алерты.** Цикл `AlertWatcher` раз в `CHECK_INTERVAL_SEC` берёт активные
  алерты, одним запросом `/simple/price` получает цены по всем монетам,
  рассылает уведомления и деактивирует сработавшие. Бот может писать только
  тем, кто нажимал /start.
- **Портфель.** Хранится в SQLite, цена покупки опциональна: с ней считается
  PnL в долларах и процентах.
- **Теханализ.** Индикаторы считаются без pandas — чистые функции в
  `app/services/analytics.py`, их удобно покрывать тестами.

## Ограничения бесплатного CoinGecko

Публичный API ограничен примерно 10–30 запросами в минуту. Кэш в клиенте
спроектирован под это, но если у вас много пользователей:

- увеличьте `CHECK_INTERVAL_SEC`;
- заведите бесплатный demo-ключ на coingecko.com и укажите его в
  `COINGECKO_API_KEY`;
- или переключите `coingecko.py` на Binance API (цены и свечи без лимитов).

## Идеи для развития

- WebSocket-поток Binance для алертов в реальном времени вместо опроса;
- утренний дайджест: ежедневная сводка по портфелю в заданное время;
- перенос БД на PostgreSQL (asyncpg) при нескольких инстансах;
- FSM-сценарии (aiogram Dialog/FSM) вместо команд с аргументами;
- подписки на «топ gainers/losers» за 24ч.
