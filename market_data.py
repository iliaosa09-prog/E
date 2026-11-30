"""Загрузка данных Yahoo Finance и расчёты: канал тренда и приток/отток.

Тяжёлые операции (скачивание, полосы регрессии) выполняются через
asyncio.to_thread, чтобы не блокировать event loop бота.
"""

import asyncio
import html
from dataclasses import dataclass

import numpy as np
import pandas as pd
import yfinance as yf
from scipy import stats

HISTORY_PERIOD = "1mo"      # период истории
HISTORY_INTERVAL = "1h"     # свечи
CHANNEL_WINDOW = 50        # свечей для линейной регрессии канала
CHANNEL_SIGMA = 2.0        # ширина канала: ±2 стандартных отклонения
FLOW_HOURS = 24            # окно расчёта притока/оттока


class DataError(Exception):
    """Данные недоступны: пустой DataFrame, тикер не найден, мало свечей."""


@dataclass
class AnalysisResult:
    """Результат анализа одного актива."""

    name: str
    ticker: str
    price: float
    change_24h_pct: float | None
    buy_pct: float | None      # приток, % от общего объёма
    sell_pct: float | None     # отток, % от общего объёма
    df: pd.DataFrame           # последние CHANNEL_WINDOW свечей (для графика)
    center: np.ndarray         # центральная линия тренда
    upper: np.ndarray          # верхняя граница канала (+2 сигмы)
    lower: np.ndarray          # нижняя граница канала (-2 сигмы)


# --- Загрузка данных ---------------------------------------------------------


def _download_sync(ticker: str, period: str, interval: str) -> pd.DataFrame | None:
    df = yf.download(
        ticker,
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False,
        threads=False,
    )
    if df is None or df.empty:
        return None
    # Новые версии yfinance возвращают MultiIndex-колонки даже для одного тикера.
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


async def fetch_history(
    ticker: str,
    period: str = HISTORY_PERIOD,
    interval: str = HISTORY_INTERVAL,
) -> pd.DataFrame:
    """Асинхронно скачивает свечи; raise DataError при пустом результате."""
    df = await asyncio.to_thread(_download_sync, ticker, period, interval)
    if df is None:
        raise DataError(
            f"Yahoo Finance не вернул данных по тикеру {ticker} "
            "(тикер не найден или рынок недоступен)."
        )
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    if len(df) < CHANNEL_WINDOW:
        raise DataError(
            f"по тикеру {ticker} слишком мало свечей: {len(df)} < {CHANNEL_WINDOW}."
        )
    return df


# --- Расчёты ------------------------------------------------------------------


def compute_channel(
    df: pd.DataFrame,
    window: int = CHANNEL_WINDOW,
    sigma: float = CHANNEL_SIGMA,
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    """Линейная регрессия последних `window` закрытий + границы ±sigma сигм.

    Возвращает (tail_df, center, upper, lower).
    """
    tail = df.tail(window)
    y = tail["Close"].to_numpy(dtype=float)
    x = np.arange(len(y), dtype=float)

    reg = stats.linregress(x, y)  # scipy: slope, intercept, r и т.д.
    center = reg.intercept + reg.slope * x

    resid = y - center
    std = float(np.std(resid))

    upper = center + sigma * std
    lower = center - sigma * std
    return tail, center, upper, lower


def compute_order_flow(df: pd.DataFrame, hours: int = FLOW_HOURS) -> tuple[float | None, float | None]:
    """Приблизительный приток/отток за последние `hours` свечей (1h-свечи).

    Buy_Volume  = Volume * ((Close - Low) / (High - Low))
    Sell_Volume = Volume - Buy_Volume
    Возвращает (buy_pct, sell_pct) от общего объёма; (None, None), если
    объёмов нет вовсе (например, индекс без данных по объёму).
    """
    tail = df.tail(hours)
    buy = 0.0
    sell = 0.0
    for high, low, close, vol in zip(
        tail["High"].to_numpy(dtype=float),
        tail["Low"].to_numpy(dtype=float),
        tail["Close"].to_numpy(dtype=float),
        tail["Volume"].to_numpy(dtype=float) if "Volume" in tail else np.zeros(len(tail)),
    ):
        if not np.isfinite(vol) or vol <= 0:
            continue  # свеча без объёма не влияет
        rng = high - low
        ratio = ((close - low) / rng) if rng > 0 else 0.5  # doji: считаем нейтральной
        buy += vol * ratio
        sell += vol * (1.0 - ratio)

    total = buy + sell
    if total <= 0:
        return None, None
    return 100.0 * buy / total, 100.0 * sell / total


def compute_change_pct(df: pd.DataFrame, hours: int = FLOW_HOURS) -> float | None:
    """Изменение цены за последние ~24 часа (24 свечи по 1 часу)."""
    closes = df["Close"].to_numpy(dtype=float)
    if len(closes) < 2:
        return None
    prev = closes[-(hours + 1)] if len(closes) > hours else closes[0]
    return (closes[-1] / prev - 1.0) * 100.0


# --- Сборка отчёта ------------------------------------------------------------


async def get_analysis(
    name: str,
    ticker: str,
    period: str = HISTORY_PERIOD,
    interval: str = HISTORY_INTERVAL,
) -> AnalysisResult:
    """Полный анализ актива: скачать данные и посчитать все метрики."""
    df = await fetch_history(ticker, period, interval)
    tail, center, upper, lower = await asyncio.to_thread(compute_channel, df)
    buy_pct, sell_pct = await asyncio.to_thread(compute_order_flow, df)
    change = await asyncio.to_thread(compute_change_pct, df)
    price = float(df["Close"].to_numpy(dtype=float)[-1])
    return AnalysisResult(
        name=name,
        ticker=ticker,
        price=price,
        change_24h_pct=change,
        buy_pct=buy_pct,
        sell_pct=sell_pct,
        df=tail,
        center=center,
        upper=upper,
        lower=lower,
    )


def format_report(res: AnalysisResult) -> str:
    """Текстовое сообщение (HTML) по результату анализа."""
    change = "н/д" if res.change_24h_pct is None else f"{res.change_24h_pct:+.2f}%"
    if res.buy_pct is None:
        flow = "н/д (нет данных об объёмах)"
    else:
        flow = f"приток {res.buy_pct:.1f}% / отток {res.sell_pct:.1f}%"

    name = html.escape(res.name)  # "S&P 500" -> "S&amp;P 500" для корректного HTML
    ticker = html.escape(res.ticker)
    return (
        f"<b>{name} ({ticker})</b>\n"
        f"Цена: <b>${res.price:,.2f}</b>\n"
        f"Изменение за 24ч: {change}\n"
        f"Приток/отток (24ч): {flow}"
    )
