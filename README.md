# Finance Trend Bot — @Esportusdt_bot

Telegram-бот на aiogram 3.x: отслеживает 6 активов (Zcash, Tesla, Bitcoin,
S&P 500, Gold, BP), строит каналы тренда (линейная регрессия ±2 сигмы по
50 свечам 1h) и считает приток/отток средств за 24 часа. Данные — yfinance
(Yahoo Finance), без API-ключей. Токен бота уже прописан в .env и config.py.

## Структура

    finance-trend-bot/
    ├── requirements.txt   # зависимости
    ├── .env               # токен + настройки (заполнен)
    ├── .env.example       # шаблон
    ├── config.py          # чтение переменных окружения
    ├── assets.py          # список активов и алиасов
    ├── handlers.py        # /start, /trend, /all_trends
    ├── background.py      # цикл автопостинга в канал
    ├── main.py            # точка входа
    └── services/
        ├── market_data.py       # yfinance, регрессия, приток/отток
        └── chart_generator.py  # mplfinance, PNG в BytesIO

## Запуск (локально)

    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python main.py

Бот работает через long polling (webhook снимается автоматически).
Первый ответ /trend может занять 10-30 секунд — yfinance скачивает историю.

## Автопостинг в канал

1. Создайте канал, добавьте бота администратором.
2. Узнайте ID канала: перешлите любое сообщение канала боту @userinfobot
   (или @getidsbot) — получите числовой ID вида -100xxxxxxxxxx;
   для публичного канала достаточно @username.
3. Впишите в .env: CHANNEL_ID=-100xxxxxxxxxx (или @username).
4. Период публикаций: POST_INTERVAL_HOURS=6 (меняйте по вкусу).
5. Перезапустите бота — каждые N часов он пришлёт в канал 6 отчётов.

## Деплой на Bot-Hosting.net

1. Create Deployment → Python (blank).
2. Files → загрузить zip проекта → Extract (файлы в корень).
3. Startup → Entry File = main.py → Start (requirements.txt установится сам).
4. CHANNEL_ID при желании задать в переменных окружения панели.

## Команды бота

    /start            — список активов
    /trend btc        — график канала + цена, % за 24ч, приток/отток
    /trend zec        — так же для Zcash (ключи: zec, tesla, btc, sp500, gold, bp)
    /all_trends       — отчёты по всем 6 активам подряд

## Безопасность

- Токен лежит в .env и config.py открытым текстом (по просьбе владельца):
  репозиторий держите приватным, .env уже в .gitignore.
- Засветился токен — отзовите у @BotFather (Revoke) и обновите .env.
