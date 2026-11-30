from pathlib import Path

import pandas as pd

from kontolupe.categorize import categorize, load_rules

RULES = load_rules(Path(__file__).parents[1] / "src/kontolupe/rules.toml")


def sort(*rows):
    data = pd.DataFrame(rows, columns=["counterparty", "purpose", "amount"])
    return list(categorize(data, RULES)["category"])


def test_income_rules_come_before_spending_rules():
    # a hospital pays a salary; the same hospital charging you is health spending
    assert sort(("Klinikum Lindenhof", "Gehalt November", 3200.0), ("Klinikum Lindenhof", "Rechnung", -80.0)) == \
        ["Salary", "Health"]
    assert sort(("Finanzamt Musterstadt", "Lohnsteuer Erstattung", 412.0)) == ["Refunds"]


def test_investments_count_as_saved_and_transfers_stay_transfers():
    assert sort(("Trade Republic Bank GmbH", "Einzahlung", -500.0), ("ING", "ETF-Sparplan MSCI World", -200.0),
                ("Tagesgeld Alex", "Umbuchung Sparplan", -300.0)) == ["Investments", "Investments", "Transfers"]
    assert {"Transfers", "Investments"} <= set(RULES.excluded)
