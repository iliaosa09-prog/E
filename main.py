"""Точка входа: сборка диспетчера, фоновый автопостинг, long polling.

Запуск: python main.py   (остановка — Ctrl+C)
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, ErrorEvent

from background import autopost_loop
from config import BOT_TOKEN, LOG_LEVEL
from handlers import router

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    logging.basicConfig(
        level=LOG_LEVEL.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )


async def main() -> None:
    setup_logging()

    # HTML-разметка по умолчанию для всех сообщений бота.
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    # Глобальный обработчик ошибок: бот не падает, логирует исключение.
    @dp.errors()
    async def on_error(event: ErrorEvent) -> bool:
        logger.exception("Ошибка при обработке апдейта %s", event.update.update_id)
        try:
            if event.update.message:
                await event.update.message.answer("Произошла ошибка. Попробуйте ещё раз.")
        except Exception:  # noqa: BLE001 — не падаем при неудачной отправке
            pass
        return True

    # Меню команд в интерфейсе Telegram.
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Список отслеживаемых активов"),
            BotCommand(command="trend", description="График по активу: /trend btc"),
            BotCommand(command="all_trends", description="Отчёты по всем активам"),
        ]
    )

    # Фоновый автопостинг в канал (если задан CHANNEL_ID в .env).
    bg_task = asyncio.create_task(autopost_loop(bot), name="autopost")

    # Обязательно: снять webhook и старые апдейты, иначе polling конфликтует.
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Бот запущен (long polling). Для остановки нажмите Ctrl+C.")
    try:
        await dp.start_polling(bot)
    finally:
        bg_task.cancel()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
