from pathlib import Path

import pandas as pd

from kontolupe.categorize import Rules
from kontolupe.edits import Edits, all_categories, apply

RULES = Rules(spending=["Groceries", "Shopping", "Uncategorised"], income=["Salary", "Other income"], excluded=["Transfers"])


def payments():
    return pd.DataFrame({
        "id": ["a", "b", "c"],
        "amount": [-20.0, -35.0, 500.0],
        "merchant": ["Tibber Deutschland", "Tibber Deutschland", "Alex"],
        "category": ["Uncategorised", "Uncategorised", "Other income"],
    })


def test_rename_and_merchant_category_apply_to_every_payment(tmp_path: Path):
    edits = Edits(tmp_path / "edits.json")
    edits.add_category("Energy", RULES)
    edits.set_merchant("Tibber Deutschland", name="Tibber", category="Energy")
    data = apply(payments(), RULES, edits)

    tibber = data[data["merchant_key"] == "Tibber Deutschland"]
    assert set(tibber["merchant"]) == {"Tibber"}
    assert set(tibber["category"]) == {"Energy"}
    assert set(tibber["kind"]) == {"spending"}


def test_single_payment_beats_merchant_and_can_become_excluded(tmp_path: Path):
    edits = Edits(tmp_path / "edits.json")
    edits.set_merchant("Tibber Deutschland", category="Shopping")
    edits.set_transaction_category("b", "Transfers", rule_category="Uncategorised")
    edits.set_transaction_category("c", "Salary", rule_category="Other income")
    data = apply(payments(), RULES, edits).set_index("id")

    assert data.loc["a", "category"] == "Shopping"
    assert (data.loc["b", "category"], data.loc["b", "kind"]) == ("Transfers", "excluded")
    assert (data.loc["c", "category"], data.loc["c", "kind"]) == ("Salary", "income")


def test_edits_round_trip_and_reverting_forgets_the_override(tmp_path: Path):
    path = tmp_path / "edits.json"
    edits = Edits(path)
    edits.set_transaction_category("a", "Groceries", rule_category="Uncategorised")
    edits.set_merchant("Alex", name="Alex (flatmate)")
    edits.save()

    loaded = Edits.load(path)
    assert loaded.transactions == {"a": {"category": "Groceries"}}
    assert loaded.merchants == {"Alex": {"name": "Alex (flatmate)"}}

    loaded.set_transaction_category("a", "Uncategorised", rule_category="Uncategorised")
    loaded.set_merchant("Alex", name="Alex")
    assert loaded.transactions == {} and loaded.merchants == {}


def test_added_categories_are_offered_once():
    edits = Edits(Path("unused.json"))
    assert edits.add_category("Holidays", RULES)
    assert not edits.add_category("Holidays", RULES)
    assert not edits.add_category("Groceries", RULES)
    assert "Holidays" in all_categories(RULES, edits)


def test_anomalies_marked_as_fine_are_remembered(tmp_path: Path):
    path = tmp_path / "edits.json"
    edits = Edits(path)
    edits.set_dismissed("twice:abc-0", True)
    edits.set_dismissed("twice:abc-0", True)
    edits.save()
    loaded = Edits.load(path)
    assert loaded.dismissed == ["twice:abc-0"]
    loaded.set_dismissed("twice:abc-0", False)
    assert loaded.dismissed == []


def test_changes_to_the_fixed_costs_table(tmp_path: Path):
    edits = Edits(tmp_path / "edits.json")
    edits.fixed["manual:old"] = {"name": "Old gym", "amount": 30.0, "cadence": "monthly", "category": "Leisure"}
    idents = ["Landlord|Housing", "Streamer|Subscriptions", "manual:old"]
    rhythms = {"monatlich": "monthly", "jährlich": "yearly"}  # as shown -> as stored
    assert not edits.change_fixed(idents, {"added_rows": [{"name": "Half typed"}]}, rhythms, 25)  # not complete yet
    assert edits.change_fixed(idents, {
        "edited_rows": {"0": {"amount": 1100.0, "rhythm": "monatlich"}},
        "added_rows": [{"name": " Cleaner ", "amount": 200.0, "rhythm": "monatlich"}],
        "deleted_rows": [1, 2],
    }, rhythms, 25)
    assert edits.fixed["Landlord|Housing"] == {"amount": 1100.0, "cadence": "monthly"}
    assert edits.not_fixed == ["Streamer|Subscriptions"]           # detected: left out, can come back
    assert "manual:old" not in edits.fixed                         # yours: deleted
    (cleaner,) = [e for i, e in edits.fixed.items() if i.startswith("manual:")]
    assert cleaner == {"name": "Cleaner", "amount": 200.0, "cadence": "monthly", "category": "Uncategorised", "day": 25}
