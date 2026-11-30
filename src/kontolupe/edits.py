"""Your own changes on top of rules.toml, kept in edits.json next to the CSVs (or only in memory, online).

Precedence, strongest first: a single payment's category, then a merchant's category,
then the first matching rule. Merchant renames apply to every payment to that merchant.
"""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass, field, fields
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
    not_fixed: list[str] = field(default_factory=list)            # recurring payments that aren't fixed costs to you
    fixed: dict[str, dict] = field(default_factory=dict)          # fixed costs you changed or added: id -> {"name", ...}
    ignored: list[str] = field(default_factory=list)              # suggestions on the Transactions page you turned down

    @classmethod
    def load(cls, path: Path | None) -> "Edits":
        if path is None or not path.exists():
            return cls(path)
        raw = json.loads(path.read_text(encoding="utf-8") or "{}")
        return cls(path, **{f.name: raw[f.name] for f in fields(cls) if f.name != "path" and f.name in raw})

    def save(self) -> None:
        if self.path is None:
            return
        payload = {f.name: getattr(self, f.name) for f in fields(self) if f.name != "path"}
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def change_fixed(self, idents: list[str], table: dict, rhythms: dict[str, str], day: int) -> bool:
        """Take in what was done to the fixed-costs table: `table` holds its edited, added and deleted rows,
        `idents` says which fixed cost each row is, `rhythms` maps the rhythms as shown to as stored.
        A new row counts once it has a name and an amount. Says whether anything changed."""
        added = [row for row in table.get("added_rows", []) if row.get("name") and row.get("amount")]
        if not (table.get("edited_rows") or table.get("deleted_rows") or added):
            return False
        for index, change in table.get("edited_rows", {}).items():
            entry = self.fixed.setdefault(idents[int(index)], {})
            if change.get("name"):
                entry["name"] = change["name"].strip()
            if change.get("category"):
                entry["category"] = stored(change["category"])
            if change.get("rhythm") in rhythms:
                entry["cadence"] = rhythms[change["rhythm"]]
            if change.get("amount") is not None:
                entry["amount"] = float(change["amount"])
        for row in added:
            self.fixed[f"manual:{secrets.token_hex(4)}"] = {
                "name": row["name"].strip(), "amount": float(row["amount"]), "cadence": rhythms.get(row.get("rhythm"), "monthly"),
                "category": stored(row.get("category") or "Uncategorised"), "day": day}
        for index in table.get("deleted_rows", []):
            ident = idents[int(index)]
            if ident.startswith("manual:"):
                self.fixed.pop(ident, None)  # one you added: gone
            elif ident not in self.not_fixed:
                self.not_fixed.append(ident)  # a detected one: left out, and can be taken back
        return True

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
