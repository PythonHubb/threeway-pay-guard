"""Printing helpers for the terminal. Colors are used only when the output is a real terminal."""
from __future__ import annotations

import os
import sys

_COLORS = {"PAY": "32", "READY_TO_PAY": "32", "PAID": "32", "SENT": "32", "REJECTED": "31", "RECHECK": "35",
           "PENDING": "36", "INFO": "36",
           "ASK_MANAGER": "33", "NEEDS_APPROVAL": "33", "NOT_CONFIGURED": "33",
           "HOLD": "31", "ON_HOLD": "31", "FAILED": "31", "RECEIVED": "36"}


def _use_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def badge(value: str) -> str:
    text = value.replace("_", " ")
    code = _COLORS.get(value)
    return f"\033[1;{code}m{text}\033[0m" if code and _use_color() else text


def title(text: str) -> None:
    print(f"\n{text}\n{'─' * len(text)}")


def table(headers: list[str], rows: list[list], right: set[int] | None = None) -> None:
    """Print a simple aligned table. `right` = column indexes aligned to the right (numbers)."""
    right = right or set()
    cells = [[str(c) for c in headers]] + [[str(c) for c in r] for r in rows]
    widths = [max(len(_plain(row[i])) for row in cells) for i in range(len(headers))]

    def fmt(row: list[str]) -> str:
        out = []
        for i, c in enumerate(row):
            pad = " " * (widths[i] - len(_plain(c)))
            out.append(pad + c if i in right else c + pad)
        return "  ".join(out)

    print(fmt(cells[0]))
    print("  ".join("-" * w for w in widths))
    for row in cells[1:]:
        print(fmt(row))
    if not rows:
        print("(nothing to show)")


def _plain(text: str) -> str:
    import re
    return re.sub(r"\033\[[0-9;]*m", "", text)
