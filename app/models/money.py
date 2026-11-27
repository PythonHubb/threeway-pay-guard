"""Money stored as whole kuruş (1 TL = 100 kuruş) so there are never rounding errors."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_UP, Decimal, InvalidOperation

from app.exceptions import ValidationError

MAX_AMOUNT = Decimal("1000000000000")  # 1 trillion TL: far above any real bill, far below SQLite's limit


@dataclass(frozen=True, order=True)
class Money:
    """An immutable amount of Turkish lira.

    frozen=True means a Money object can never change after it is created (immutable),
    so it is safe to share between objects. Maths returns a new Money object.
    """

    kurus: int

    def __post_init__(self) -> None:
        if not isinstance(self.kurus, int) or isinstance(self.kurus, bool):
            raise ValidationError("Money must be a whole number of kuruş.")

    @classmethod
    def parse(cls, text: str | int | float | Decimal) -> "Money":
        """Turn user input like "53.50" into Money. Rejects negatives and more than 2 decimals."""
        try:
            value = Decimal(str(text).strip().replace(",", ""))
        except (InvalidOperation, ValueError):
            raise ValidationError(f"'{text}' is not a valid amount. Use a number like 53.50.") from None
        if not value.is_finite():
            raise ValidationError(f"'{text}' is not a valid amount.")
        if value < 0:
            raise ValidationError("Amounts cannot be negative.")
        if value > MAX_AMOUNT:  # checked first: quantize() itself fails on huge numbers
            raise ValidationError(f"Amount is too large (max {MAX_AMOUNT:,} TL).")
        if value != value.quantize(Decimal("0.01")):
            raise ValidationError("Amounts can have at most 2 decimals (kuruş).")
        return cls(int(value * 100))

    @classmethod
    def zero(cls) -> "Money":
        return cls(0)

    def __add__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.kurus + other.kurus)

    def __sub__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.kurus - other.kurus)

    def times(self, quantity: int) -> "Money":
        """Price × quantity, e.g. 50.00 TL × 100 boxes."""
        return Money(self.kurus * quantity)

    def percent_above(self, reference: "Money", exact: bool = False) -> Decimal:
        """How many percent this amount is above `reference` (negative if below).

        exact=True is for comparing with limits. Otherwise it is rounded to 2 decimals for display,
        away from zero, so 2.004% shows as 2.01% and never looks equal to a 2% limit.
        Example: Money(5350).percent_above(Money(5000)) == Decimal("7.00")
        """
        if reference.kurus == 0:
            return Decimal("0") if self.kurus == 0 else Decimal("100")
        diff = Decimal(self.kurus - reference.kurus) * 100 / Decimal(reference.kurus)
        return diff if exact else diff.quantize(Decimal("0.01"), ROUND_UP)

    def to_decimal(self) -> Decimal:
        return Decimal(self.kurus) / 100

    def __str__(self) -> str:
        sign = "-" if self.kurus < 0 else ""
        lira, kurus = divmod(abs(self.kurus), 100)
        return f"{sign}{lira:,}.{kurus:02d} TL"
