"""Отслеживаемые активы: ключ команды -> (название, тикер Yahoo Finance)."""

ASSETS: dict[str, tuple[str, str]] = {
    "zec": ("Zcash", "ZEC-USD"),
    "tesla": ("Tesla", "TSLA"),
    "btc": ("Bitcoin", "BTC-USD"),
    "sp500": ("S&P 500", "^GSPC"),
    "gold": ("Gold", "GC=F"),
    "bp": ("BP", "BP"),
}

# Псевдонимы для удобства набора.
_ALIASES = {
    "tsla": "tesla",
    "gspc": "sp500",
    "spx": "sp500",
    "bitcoin": "btc",
    "xau": "gold",
}

_ASSET_KEYS = ", ".join(sorted(ASSETS))


def resolve_asset(query: str) -> tuple[str, str, str] | None:
    """Ищет актив по ключу, алиасу, тикеру или названию.

    Возвращает (key, name, ticker) или None, если актив не найден.
    """
    q = query.strip().lower()
    if not q:
        return None

    if q in ASSETS:
        name, ticker = ASSETS[q]
        return q, name, ticker

    alias = _ALIASES.get(q)
    if alias and alias in ASSETS:
        name, ticker = ASSETS[alias]
        return alias, name, ticker

    for key, (name, ticker) in ASSETS.items():
        if q in (name.lower(), ticker.lower()):
            return key, name, ticker

    for key, (name, ticker) in ASSETS.items():
        if key.startswith(q) or name.lower().startswith(q):
            return key, name, ticker

    return None


def asset_keys_hint() -> str:
    """Список допустимых ключей для сообщений об ошибке."""
    return _ASSET_KEYS
