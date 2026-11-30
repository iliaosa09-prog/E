"""Отрисовка графика канала тренда в PNG-байты (в памяти, через io.BytesIO).

Стиль: тёмная тема mplfinance, свечи + 3 наложенные линии:
центр канала (жёлтый пунктир), верхняя (красная), нижняя (зелёная).
"""

import asyncio
import io

import matplotlib

matplotlib.use("Agg")  # рендер без экрана

import matplotlib.pyplot as plt  # noqa: E402
import mplfinance as mpf  # noqa: E402

from services.market_data import AnalysisResult  # noqa: E402

_CENTER_COLOR = "#ffd60a"  # жёлтый
_UPPER_COLOR = "#ff5252"  # красный
_LOWER_COLOR = "#00e676"  # зелёный


def _render_sync(res: AnalysisResult) -> bytes:
    """Синхронный рендер (вызывается через asyncio.to_thread)."""
    df = res.df.copy()

    addplots = [
        mpf.make_addplot(res.center, color=_CENTER_COLOR, linestyle="--", width=1.4),
        mpf.make_addplot(res.upper, color=_UPPER_COLOR, width=1.1),
        mpf.make_addplot(res.lower, color=_LOWER_COLOR, width=1.1),
    ]

    title = f"{res.name} ({res.ticker}) - trend channel, 1h"

    fig, _axes = mpf.plot(
        df,
        type="candle",
        style="nightclouds",          # тёмная тема
        addplot=addplots,
        volume=False,
        title=title,
        returnfig=True,
        figratio=(16, 9),
        figscale=1.15,
    )

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


async def render_channel_chart(res: AnalysisResult) -> bytes:
    """Асинхронно строит PNG-график и возвращает его как bytes."""
    return await asyncio.to_thread(_render_sync, res)
