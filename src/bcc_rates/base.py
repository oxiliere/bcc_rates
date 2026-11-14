from typing import List
from decimal import Decimal
from dataclasses import dataclass
from abc import ABC, abstractmethod
from dinero.types import Currency
from dinero import currencies, Dinero
from .exceptions import InvalidCurrency

# ISO 4217 currencies missing from dinero's built-in catalog.
# Both XAF and XDR have no minor unit (exponent 0).
EXTRA_CURRENCIES: dict[str, Currency] = {
    "XAF": {"code": "XAF", "base": 10, "exponent": 0},
    "XDR": {"code": "XDR", "base": 10, "exponent": 0},
}


def _to_decimal(value: int | float | str | Decimal) -> Decimal:
    """Normalize a numeric value to Decimal for precise arithmetic."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


@dataclass(slots=True)
class SourceValue:
    currency: str
    amount: int | float | str | Decimal


class CurrencyMixin:
    """Mixin class providing currency validation functionality."""

    def get_currency(self, currency: str) -> Currency:
        currency = currency.upper()

        if hasattr(currencies, currency):
            return getattr(currencies, currency)

        if currency in EXTRA_CURRENCIES:
            return EXTRA_CURRENCIES[currency]

        raise InvalidCurrency(f"Invalid currency: {currency}")


class AbstractBankSource(ABC, CurrencyMixin):

    @abstractmethod
    def get_value(self, cur: str) -> SourceValue:
        pass

    @abstractmethod
    def get_values(self, curs: List[str] | None = None) -> List[SourceValue]:
        pass

    @abstractmethod
    def sync(self, cache=False) -> List[SourceValue]:
        pass

    def to(self, base: Dinero, to_cur: str | Currency) -> Dinero:
        currency: Currency = (
            self.get_currency(to_cur) if isinstance(to_cur, str) else to_cur
        )
        src = base.code
        dst = currency.get("code")

        if src == dst:
            return base

        if base.amount == 0:
            return Dinero(0, currency)

        src_value = self.get_value(src)
        dst_value = self.get_value(dst)

        dst_rate = _to_decimal(dst_value.amount)
        dst_amount = (
            _to_decimal(src_value.amount) * _to_decimal(base.amount) / dst_rate
            if dst_rate > 0
            else Decimal(0)
        )

        return Dinero(dst_amount, currency)


class AbstractAsyncBankSource(ABC, CurrencyMixin):

    @abstractmethod
    async def get_value(self, cur: str) -> SourceValue:
        pass

    @abstractmethod
    async def get_values(
        self, curs: List[str] | None = None
    ) -> List[SourceValue]:
        pass

    @abstractmethod
    async def sync(self, cache=False) -> List[SourceValue]:
        pass

    async def to(self, base: Dinero, to_cur: str | Currency) -> Dinero:
        currency: Currency = (
            self.get_currency(to_cur) if isinstance(to_cur, str) else to_cur
        )
        src = base.code
        dst = currency.get("code")

        if src == dst:
            return base

        if base.amount == 0:
            return Dinero(0, currency)

        src_value = await self.get_value(src)
        dst_value = await self.get_value(dst)

        dst_rate = _to_decimal(dst_value.amount)
        dst_amount = (
            _to_decimal(src_value.amount) * _to_decimal(base.amount) / dst_rate
            if dst_rate > 0
            else Decimal(0)
        )

        return Dinero(dst_amount, currency)
