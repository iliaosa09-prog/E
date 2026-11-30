"""Команды бота: /start, /trend <asset>, /all_trends."""

import asyncio
import html
import logging

from aiogram import Bot, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message

from assets import ASSETS, asset_keys_hint, resolve_asset
from services.chart_generator import render_channel_chart
from services.market_data import DataError, format_report, get_analysis

logger = logging.getLogger(__name__)
router = Router(name="commands")


async def send_trend_report(bot: Bot, chat_id: int, key: str) -> bool:
    """Строит и отправляет график + текст по активу.

    Общая для команд и автопостинга. Возвращает True при успехе.
    Ошибки данных (DataError) превращаются в сообщение, не ломая бот.
    """
    name, ticker = ASSETS[key]
    try:
        res = await get_analysis(name, ticker)
    except DataError as exc:
        logger.warning("Нет данных по %s (%s): %s", name, ticker, exc)
        await bot.send_message(chat_id, f"Не удалось получить данные по <b>{html.escape(name)}</b>: {exc}")
        return False

    chart_bytes = await render_channel_chart(res)
    photo = BufferedInputFile(chart_bytes, filename=f"{key}_trend.png")
    await bot.send_photo(chat_id, photo=photo, caption=format_report(res))
    return True


def _assets_list_html() -> str:
    return "\n".join(
        f"• <code>{key}</code> — {name} (<code>{ticker}</code>)"
        for key, (name, ticker) in ASSETS.items()
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Приветствие со списком отслеживаемых активов."""
    await message.answer(
        "Привет! Я анализирую рынки: строю каналы тренда по свечам и "
        "считаю приток/отток средств.\n\n"
        "<b>Отслеживаемые активы:</b>\n"
        f"{_assets_list_html()}\n\n"
        "<b>Команды:</b>\n"
        "/trend &lt;актив&gt; — график и отчёт по активу (например, <code>/trend btc</code>)\n"
        "/all_trends — отчёты по всем активам подряд"
    )


@router.message(Command("trend"))
async def cmd_trend(message: Message) -> None:
    """График + отчёт по одному активу."""
    parts = (message.text or "").split()
    if len(parts) < 2:
        await message.answer(
            "Использование: <code>/trend &lt;актив&gt;</code>, например <code>/trend btc</code>.\n"
            f"Доступные активы: <code>{asset_keys_hint()}</code> (можно и тикер: <code>ZEC-USD</code>)."
        )
        return

    found = resolve_asset(parts[1])
    if not found:
        await message.answer(
            f"Актив <b>{html.escape(parts[1])}</b> не найден.\n"
            f"Доступные активы: <code>{asset_keys_hint()}</code>."
        )
        return

    key = found[0]
    try:
        ok = await send_trend_report(message.bot, message.chat.id, key)
    except Exception:  # noqa: BLE001 — бот не должен падать на графике
        logger.exception("Ошибка построения отчёта /trend %s", key)
        await message.answer(
            f"Ошибка при построении отчёта по <b>{html.escape(found[1])}</b>. "
            "Попробуйте ещё раз через минуту."
        )
        return


@router.message(Command("all_trends"))
async def cmd_all_trends(message: Message) -> None:
    """Отчёты по всем активам подряд (с паузами, чтобы не упереться в лимиты)."""
    await message.answer(f"Готовлю отчёты по всем {len(ASSETS)} активам — займёт до минуты...")
    sent = 0
    for key in ASSETS:
        try:
            ok = await send_trend_report(message.bot, message.chat.id, key)
            sent += int(ok)
        except Exception:  # noqa: BLE001 — один сбой не должен рвать цикл
            logger.exception("all_trends: сбой по активу %s", key)
        await asyncio.sleep(2)  # антифлуд
    await message.answer(f"Готово: отчёты отправлены по {sent} из {len(ASSETS)} активов.")
