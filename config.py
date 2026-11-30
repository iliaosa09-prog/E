"""Конфигурация бота: токен, канал автопостинга, интервал публикаций.

Токен читается из .env; если файла нет — используется резервная копия,
прописанная прямо в коде ниже (по просьбе владельца бота).
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Резервная копия токена бота — вставлена напрямую в код.
FALLBACK_BOT_TOKEN = "8893745296:AAE0owyOrvGamiVJ18Az2bKRDldeZUqh3NQ"

load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN") or FALLBACK_BOT_TOKEN
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# --- Канал автопостинга ------------------------------------------------------
_channel_raw = (os.getenv("CHANNEL_ID") or "").strip()
if not _channel_raw:
    CHANNEL_ID: int | str | None = None  # автопостинг отключён
elif _channel_raw.startswith("@"):
    CHANNEL_ID = _channel_raw  # публичный канал по @username
elif _channel_raw.lstrip("-").isdigit():
    CHANNEL_ID = int(_channel_raw)  # числовой ID (частные каналы: -100...)
else:
    raise RuntimeError(
        "CHANNEL_ID задан некорректно: ожидается число (-1001234567890) "
        f"или @username канала, получено: {_channel_raw!r}"
    )

# --- Интервал автопостинга ---------------------------------------------------
POST_INTERVAL_HOURS = float(os.getenv("POST_INTERVAL_HOURS", "6"))
if POST_INTERVAL_HOURS <= 0:
    raise RuntimeError("POST_INTERVAL_HOURS должен быть положительным числом часов.")

# --- Проверка формата токена -------------------------------------------------
if not re.fullmatch(r"\d{5,}:[\w-]{30,}", BOT_TOKEN):
    raise RuntimeError(
        "BOT_TOKEN выглядит некорректно. Формат: 123456789:AAE... "
        "Получите токен у @BotFather и вставьте в .env."
    )
