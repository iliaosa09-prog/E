"""Фоновый автопостинг: каждые POST_INTERVAL_HOURS шлёт отчёты по всем
активам в канал CHANNEL_ID (задаётся в .env).

Цикл запускается через asyncio.create_task из main.py и не блокирует
обработку команд бота.
"""

import asyncio
import logging

from aiogram import Bot

from assets import ASSETS
from config import CHANNEL_ID, POST_INTERVAL_HOURS
from handlers import send_trend_report

logger = logging.getLogger(__name__)

_STARTUP_DELAY_SEC = 15       # дать боту подняться перед первым постом
_ASSET_PAUSE_SEC = 3         # пауза между активами (лимиты Telegram)


async def autopost_loop(bot: Bot) -> None:
    """Бесконечный цикл публикаций; завершается только при остановке бота."""
    if CHANNEL_ID is None:
        logger.warning(
            "Автопостинг отключён: CHANNEL_ID не задан в .env "
            "(бот работает только по командам)."
        )
        return

    logger.info(
        "Автопостинг включён: канал %s, каждые %s ч.", CHANNEL_ID, POST_INTERVAL_HOURS
    )
    await asyncio.sleep(_STARTUP_DELAY_SEC)

    while True:
        logger.info("Автопостинг: цикл по %s активам.", len(ASSETS))
        for key in ASSETS:
            try:
                await send_trend_report(bot, CHANNEL_ID, key)
            except Exception:  # noqa: BLE001 — цикл живёт дальше
                logger.exception("Автопостинг: сбой по активу %s.", key)
            await asyncio.sleep(_ASSET_PAUSE_SEC)
        await asyncio.sleep(POST_INTERVAL_HOURS * 3600.0)
