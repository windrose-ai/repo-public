"""Currency handling for the books.

Each source line keeps one currency. CNY page totals sum per-line conversions.
A missing rate leaves the CNY amount empty. Rates in force are the three below.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

FEN = Decimal("0.01")
CNY = "CNY"

FX_AS_OF = "2026-12-04"
FX_SOURCE = "PBoC/CFETS mid"
FX_RATES: dict[str, Decimal] = {
    "USD": Decimal("6.7050"),
    "EUR": Decimal("7.2255"),
    "AUD": Decimal("4.4241"),
}


class MixedCurrencyError(ValueError):
    """Raised when original amounts in different currencies are added together."""


def as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError(value)
    if isinstance(value, int):
        return Decimal(value)
    text = str(value).strip().replace(",", "")
    if not text:
        raise ValueError("empty amount")
    return Decimal(text)


def to_fen(amount: Decimal) -> int:
    quantized = amount.quantize(FEN, rounding=ROUND_HALF_UP)
    return int((quantized * 100).to_integral_value(rounding=ROUND_HALF_UP))


def fen_to_yuan(fen: int) -> Decimal:
    return (Decimal(fen) / Decimal(100)).quantize(FEN)


def exact_text(amount: Decimal) -> str:
    return format(amount, "f")


def convert_to_cny_fen(amount: Decimal, currency: str) -> tuple[int | None, str | None]:
    """Return (cny fen, rate text). Fen is None when no rate is in force."""
    code = currency.strip().upper()
    if code == CNY:
        return to_fen(amount), None
    rate = FX_RATES.get(code)
    if rate is None:
        return None, None
    return to_fen(amount * rate), exact_text(rate)


def add_same_currency(parts: list[tuple[str, Decimal]]) -> tuple[str, Decimal]:
    """Add original amounts. Every part must already be the same currency."""
    if not parts:
        raise ValueError("nothing to add")
    currencies = {currency.strip().upper() for currency, _ in parts}
    if len(currencies) != 1:
        raise MixedCurrencyError(
            "original amounts in different currencies stay unadded; "
            "convert each line with the rate in force, then sum CNY fen"
        )
    currency = next(iter(currencies))
    total = sum((amount for _, amount in parts), Decimal(0))
    return currency, total
