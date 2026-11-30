"""English and German. English is written in the code and is the key; German comes from de.py.

    t("Spent")                                  -> "Ausgegeben" in German
    t("{n} files", n=3)                         -> placeholders are filled after translating
    tn(n, "{n} payment", "{n} payments")        -> singular or plural, then translated

The language is set once per script run (set_language) and kept in a context variable, so two
visitors of the online version can each read their own language at the same time.
"""

from __future__ import annotations

import re
from contextvars import ContextVar
from datetime import date

from .de import CATEGORIES, DE

LANGUAGES = {"en": "English", "de": "Deutsch"}
_lang: ContextVar[str] = ContextVar("lang", default="en")


def set_language(lang: str) -> None:
    _lang.set(lang if lang in LANGUAGES else "en")


def language() -> str:
    return _lang.get()


def german() -> bool:
    return _lang.get() == "de"


MISSING: set[str] = set()  # German asked for but not in DE; the tests check it stays empty


def t(text: str, **values) -> str:
    if german() and text not in DE:
        MISSING.add(text)
    out = DE.get(text, text) if german() else text
    out = out.format(**values) if values else out
    # "am 12. Okt." ending a sentence would otherwise end in two full stops
    return re.sub(r"(?<=[a-zä])\.\.(?!\.)", ".", out) if german() else out


def tn(count: int, one: str, many: str, **values) -> str:
    return t(one if count == 1 else many, n=count, **values)


# --- categories: stored in English (rules.toml, edits.json), shown in the reader's language

_TO_ENGLISH = {de: en for en, de in CATEGORIES.items()}


def category(name: str) -> str:
    """A category as shown: 'Groceries' -> 'Lebensmittel' in German; your own categories stay as they are."""
    if german():
        return CATEGORIES.get(name, name)
    return _TO_ENGLISH.get(name, name)


def merchant(name: str) -> str:
    """A merchant name from rules.toml ('Rent' -> 'Miete'). Only ever English to German: 'Kindergeld' stays."""
    return CATEGORIES.get(name, name) if german() else name


def stored(name: str) -> str:
    """A category as saved: always the English name for the built-in ones, so edits work in both languages."""
    return _TO_ENGLISH.get(name, name)


# --- dates

MONTHS_DE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
             "November", "Dezember"]
MONTHS_SHORT_DE = ["Jan.", "Feb.", "März", "Apr.", "Mai", "Juni", "Juli", "Aug.", "Sept.", "Okt.", "Nov.", "Dez."]
WEEKDAYS = {"en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "de": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]}


def day(d: date, year: bool = False) -> str:
    """'3 Nov' / '3 Nov 2026', in German '3. Nov.' / '3. Nov. 2026'."""
    if german():
        return f"{d.day}. {MONTHS_SHORT_DE[d.month - 1]}" + (f" {d.year}" if year else "")
    return f"{d.day} {d:%b}" + (f" {d.year}" if year else "")


def day_number(d: date) -> str:
    """Just the day, for '3 and 4 Nov': '3' / '3.'."""
    return f"{d.day}." if german() else str(d.day)


def weekday_day(d: date) -> str:
    """'Mon 3 Nov' / 'Mo 3. Nov.'."""
    return f"{WEEKDAYS[language()][d.weekday()]} {day(d)}"


def month(d: date) -> str:
    """'November 2026'."""
    return f"{MONTHS_DE[d.month - 1]} {d.year}" if german() else f"{d:%B %Y}"


def month_short(d: date) -> str:
    """'Nov 2026' / 'Nov. 2026'."""
    return f"{MONTHS_SHORT_DE[d.month - 1]} {d.year}" if german() else f"{d:%b %Y}"


def month_name(d: date, short: bool = False) -> str:
    if german():
        return (MONTHS_SHORT_DE if short else MONTHS_DE)[d.month - 1]
    return f"{d:%b}" if short else f"{d:%B}"


def span(start: date, end: date) -> str:
    """'3 – 9 Nov 2026'-style ranges, with the year once when both ends share it."""
    if start.year == end.year:
        return f"{day(start)} – {day(end, year=True)}"
    return f"{day(start, year=True)} – {day(end, year=True)}"


def d3(kind: str) -> str:
    """Date formats for Plotly axes and hovers. Plotly only knows English month names, so German uses numbers."""
    formats = {
        "day": ("%-d %b", "%-d.%-m."),
        "weekday_day": ("%a %-d %b", "%-d.%-m."),
        "weekday_short": ("%a %-d", "%-d.%-m."),
        "day_year": ("%a %-d %b %Y", "%-d.%-m.%Y"),
        "month_year": ("%b %Y", "%m/%Y"),
    }[kind]
    return formats[1] if german() else formats[0]


def number(value: float, decimals: int = 0) -> str:
    """'1,234.5', in German '1.234,5'."""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "\u2009").replace(".", ",").replace("\u2009", ".") if german() else text


def pct(value: float, decimals: int = 0) -> str:
    """'12%', in German '12 %'."""
    text = f"{abs(value) * 100:.{decimals}f}"
    text = ("−" if value < 0 and float(text) > 0 else "") + text  # the same minus as amounts
    return f"{text.replace('.', ',')} %" if german() else f"{text}%"
