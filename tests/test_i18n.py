"""Every English text the app shows has a German translation, and the German keeps its placeholders."""

import ast
import string
from datetime import date
from pathlib import Path

import pytest

from kontolupe import i18n
from kontolupe.analysis import CADENCES, NOUNS
from kontolupe.anomalies import LABELS, TROUBLE
from kontolupe.de import CATEGORIES, DE

SOURCE = Path(__file__).parents[1] / "src" / "kontolupe"


def texts_in_code() -> set[str]:
    """The literal English passed to t(), _t() and tn() anywhere in the code."""
    found = set()
    for path in SOURCE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("t", "_t", "tn"):
                args = node.args[1:3] if node.func.id == "tn" else node.args[:1]
                found |= {a.value for a in args if isinstance(a, ast.Constant) and isinstance(a.value, str)}
            # text = ("one sentence" if ... else "another"), then t(text, ...)
            if (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "text"
                    and isinstance(node.value, ast.IfExp)):
                found |= {b.value for b in (node.value.body, node.value.orelse) if isinstance(b, ast.Constant)}
    return found


def texts_by_name() -> set[str]:
    """English that reaches t() through a variable: labels, cadences, period phrases, table headers, checks."""
    app = (SOURCE / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(app)
    listed = set()
    for node in ast.walk(tree):
        # the anomaly checks' (name, explanation) pairs and the fixed-costs table's column names
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "checks":
            listed |= {c.value for pair in node.value.elts for c in pair.elts}
        if isinstance(node, ast.comprehension) and isinstance(node.iter, ast.Tuple):
            listed |= {c.value for c in node.iter.elts if isinstance(c, ast.Constant) and isinstance(c.value, str)}
    phrases = {f"a typical {n}" for n in NOUNS} | {f"the {n} before" for n in NOUNS} \
        | {"previous month", "previous week", "previous period"}
    return listed | set(LABELS.values()) | {m for _, m in TROUBLE} | {name for name, _, _ in CADENCES} | phrases


def test_every_text_has_german():
    missing = sorted((texts_in_code() | texts_by_name()) - set(DE))
    assert not missing, "No German for:\n" + "\n".join(missing)


def test_german_keeps_the_placeholders():
    def fields(text: str) -> set[str]:
        return {name for _, name, _, _ in string.Formatter().parse(text) if name}

    wrong = [en for en, de in DE.items() if fields(en) != fields(de)]
    assert not wrong, wrong


def test_no_german_for_text_that_is_gone():
    unused = sorted(set(DE) - texts_in_code() - texts_by_name())
    assert not unused, "Unused German entries:\n" + "\n".join(unused)


@pytest.fixture
def german():
    i18n.set_language("de")
    yield
    i18n.set_language("en")


def test_german_dates_and_numbers(german):
    assert i18n.day(date(2026, 11, 3), year=True) == "3. Nov. 2026"
    assert i18n.month(date(2026, 3, 1)) == "März 2026"
    assert i18n.span(date(2026, 11, 3), date(2026, 11, 9)) == "3. Nov. – 9. Nov. 2026"
    assert i18n.pct(0.125, 1) == "12,5 %"
    assert i18n.number(1234.5, 1) == "1.234,5"
    assert i18n.tn(2, "{n} payment", "{n} payments") == "2 Zahlungen"


def test_categories_are_shown_in_german_but_stored_in_english(german):
    assert i18n.category("Groceries") == "Lebensmittel"
    assert i18n.stored("Lebensmittel") == "Groceries"
    assert i18n.category("My own") == "My own" and i18n.stored("My own") == "My own"
    assert len(set(CATEGORIES.values())) == len(CATEGORIES)
