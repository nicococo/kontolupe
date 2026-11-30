"""Assign categories and readable merchant names using rules.toml."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .i18n import category, merchant

LEGAL_FORMS = re.compile(
    r"\b(gmbh|ag|se|kg|ab|b\.?\s?v\.?|e\.?\s?v\.?|s\.?\s?a\.?\s?r\.?\s?l\.?|s\.?c\.?a\.?|ltd|inc|mbh|& co\.?)(?=\W|$)",
    re.IGNORECASE,
)


@dataclass
class Rule:
    category: str
    pattern: re.Pattern
    merchant: str | None = None
    direction: str | None = None


@dataclass
class Rules:
    spending: list[str]
    income: list[str]
    excluded: list[str]
    rules: list[Rule] = field(default_factory=list)


def load_rules(path: Path) -> Rules:
    """The rules, with category and merchant names in the reader's language."""
    config = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    rules = [
        Rule(
            category=category(r["category"]),
            pattern=re.compile(r["match"], re.IGNORECASE),
            merchant=merchant(r["merchant"]) if r.get("merchant") else None,
            direction=r.get("direction"),
        )
        for r in config.get("rule", [])
    ]
    spending = [category(c) for c in config.get("spending", [])]
    income = [category(c) for c in config.get("income", [])]
    for fallback, bucket in ((category("Uncategorised"), spending), (category("Other income"), income)):
        if fallback not in bucket:
            bucket.append(fallback)
    return Rules(spending, income, [category(c) for c in config.get("excluded", [])], rules)


def clean_merchant(name: str) -> str:
    """'kleinanzeigen.de.GmbH/Berlin' -> 'Kleinanzeigen.de', 'AMAZON EU S.A R.L.' -> 'Amazon Eu'."""
    name = name.split("/")[0]
    if " " not in name and name.count(".") >= 2:  # card terminals: 'Hallenbad.Musterstadt.Ka'
        name = name.replace(".", " ")
    name = LEGAL_FORMS.sub("", name.replace(".", ". ")).replace(". ", ".")
    name = re.sub(r"[\s,.\-]+$", "", re.sub(r"\s+", " ", name)).strip(" ,.-")
    if name.isupper() or name.islower():
        name = name.title()
    return name or "Unknown"


def categorize(data: pd.DataFrame, rules: Rules) -> pd.DataFrame:
    data = data.copy()
    haystack = (data["counterparty"] + " | " + data["purpose"]).tolist()
    categories, merchants = [], []
    for text, amount, counterparty in zip(haystack, data["amount"], data["counterparty"]):
        direction = "in" if amount >= 0 else "out"
        hit = next(
            (r for r in rules.rules
             if (r.direction in (None, direction)) and r.pattern.search(text)),
            None,
        )
        if hit:
            categories.append(hit.category)
            merchants.append(hit.merchant or clean_merchant(counterparty))
        else:
            categories.append(category("Other income") if direction == "in" else category("Uncategorised"))
            merchants.append(clean_merchant(counterparty))
    data["category"] = categories
    data["merchant"] = merchants

    # A positive amount in a spending category (a refund) lowers that category's spending.
    data["kind"] = "spending"
    data.loc[data["category"].isin(rules.income), "kind"] = "income"
    data.loc[data["category"].isin(rules.excluded), "kind"] = "excluded"
    return data
