"""Your own changes on top of rules.toml, kept in edits.json next to the CSVs (or only in memory, online).

Precedence, strongest first: a single payment's category, then a merchant's category,
then the first matching rule. Merchant renames apply to every payment to that merchant.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .categorize import Rules
from .i18n import category as shown, stored


@dataclass
class Edits:
    path: Path | None                                             # None: kept in memory only
    categories: list[str] = field(default_factory=list)           # categories you added
    merchants: dict[str, dict] = field(default_factory=dict)      # merchant -> {"name", "category"}
    transactions: dict[str, dict] = field(default_factory=dict)   # payment id -> {"category"}
    dismissed: list[str] = field(default_factory=list)            # anomalies you marked as fine
    fire: dict = field(default_factory=dict)                      # the FIRE page's inputs: invested, withdrawal, return

    @classmethod
    def load(cls, path: Path | None) -> "Edits":
        if path is None or not path.exists():
            return cls(path)
        raw = json.loads(path.read_text(encoding="utf-8") or "{}")
        return cls(path, raw.get("categories", []), raw.get("merchants", {}), raw.get("transactions", {}),
                   raw.get("dismissed", []), raw.get("fire", {}))

    def save(self) -> None:
        if self.path is None:
            return
        payload = {"categories": self.categories, "merchants": self.merchants, "transactions": self.transactions,
                   "dismissed": self.dismissed, "fire": self.fire}
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def set_transaction_category(self, tx_id: str, category: str, rule_category: str) -> None:
        if category == rule_category:  # back to what the rules say: forget the override
            self.transactions.pop(tx_id, None)
        else:
            self.transactions[tx_id] = {"category": stored(category)}

    def set_merchant(self, merchant: str, *, name: str | None = None, category: str | None = None) -> None:
        entry = self.merchants.setdefault(merchant, {})
        if name is not None:
            if name.strip() and name.strip() != merchant:
                entry["name"] = name.strip()
            else:
                entry.pop("name", None)
        if category is not None:
            entry["category"] = stored(category)
        if not entry:
            self.merchants.pop(merchant, None)

    def set_dismissed(self, anomaly_id: str, dismissed: bool) -> None:
        if dismissed and anomaly_id not in self.dismissed:
            self.dismissed.append(anomaly_id)
        elif not dismissed and anomaly_id in self.dismissed:
            self.dismissed.remove(anomaly_id)

    def add_category(self, name: str, rules: Rules) -> bool:
        name = name.strip()
        if not name or name in all_categories(rules, self):
            return False
        self.categories.append(name)
        return True


def all_categories(rules: Rules, edits: Edits | None = None) -> list[str]:
    extra = edits.categories if edits else []
    return rules.spending + [c for c in extra if c not in rules.spending] + rules.income + rules.excluded


def apply(data: pd.DataFrame, rules: Rules, edits: Edits) -> pd.DataFrame:
    """Layer your edits over the rule-based categories and names."""
    data = data.copy()
    data["rule_category"] = data["category"]
    data["merchant_key"] = data["merchant"]

    for merchant, entry in edits.merchants.items():
        mask = data["merchant_key"] == merchant
        if "category" in entry:
            data.loc[mask, "category"] = shown(entry["category"])
        if "name" in entry:
            data.loc[mask, "merchant"] = entry["name"]
    data["merchant_category"] = data["category"]

    for tx_id, entry in edits.transactions.items():
        if "category" in entry:
            data.loc[data["id"] == tx_id, "category"] = shown(entry["category"])

    data["edited"] = data["category"] != data["rule_category"]
    data["kind"] = "spending"  # your own categories count as spending
    data.loc[data["category"].isin(rules.income), "kind"] = "income"
    data.loc[data["category"].isin(rules.excluded), "kind"] = "excluded"
    return data
