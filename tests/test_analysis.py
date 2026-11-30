from datetime import date, timedelta

import pandas as pd
import pytest

from kontolupe import analysis as A


def frame(rows):
    data = pd.DataFrame(rows, columns=["date", "amount", "merchant", "category", "kind"])
    data["date"] = pd.to_datetime(data["date"])
    return data


def test_calendar_and_relative_periods():
    p = A.periods(date(2026, 11, 28))  # a Saturday
    assert (p["last_month"].start, p["last_month"].end) == (date(2026, 10, 1), date(2026, 10, 31))
    assert (p["last_week"].start, p["last_week"].end) == (date(2026, 11, 16), date(2026, 11, 22))
    assert (p["d30"].start, p["d30"].end) == (date(2026, 10, 30), date(2026, 11, 28))
    assert (p["d7"].start, p["d7"].end) == (date(2026, 11, 22), date(2026, 11, 28))
    assert p["this_week"].start == date(2026, 11, 23)


def test_shift_is_calendar_aware():
    p = A.periods(date(2026, 3, 15))
    feb = p["last_month"]
    assert (feb.start, feb.end) == (date(2026, 2, 1), date(2026, 2, 28))
    assert (feb.shift(1).start, feb.shift(1).end) == (date(2026, 1, 1), date(2026, 1, 31))
    assert p["this_week"].shift(1).start == p["this_week"].start - timedelta(days=7)
    assert p["this_month"].shift(1).end == date(2026, 2, 15)


def test_totals_treat_refunds_as_less_spending_and_skip_excluded():
    data = frame([
        ("2026-10-02", -100.0, "Shop", "Shopping", "spending"),
        ("2026-10-05", 20.0, "Shop", "Shopping", "spending"),
        ("2026-10-01", 2000.0, "Employer", "Salary", "income"),
        ("2026-10-03", -500.0, "Savings", "Transfers", "excluded"),
    ])
    t = A.totals(data)
    assert (t.income, t.spending, t.net) == (2000.0, 80.0, 1920.0)


def test_recurring_finds_subscription_and_price_change():
    rows = [(f"2026-{m:02d}-15", -13.99, "Netflix", "Subscriptions", "spending") for m in range(3, 10)]
    rows.append(("2026-10-15", -15.99, "Netflix", "Subscriptions", "spending"))
    rows += [(f"2026-{m:02d}-{d:02d}", -40.0 - d, "Lidl", "Groceries", "spending") for m in range(3, 11) for d in (2, 9, 19)]
    found = A.recurring(frame(rows), date(2026, 10, 20))
    assert [r.merchant for r in found] == ["Netflix"]
    netflix = found[0]
    assert netflix.cadence == "monthly" and netflix.changed and netflix.active
    assert netflix.yearly_cost == pytest.approx(13.99 * 12)


def test_euro_formatting():
    assert A.eur(1234.5) == "1.234 €"
    assert A.eur(-16.12) == "−16,12 €"
    assert A.eur(3.5, 2) == "3,50 €"


def test_balance_history_keeps_same_named_accounts_apart():
    from kontolupe.parse import Balance
    rows = frame([
        ("2026-11-20", -10.0, "A", "Groceries", "spending"),
        ("2026-11-20", -20.0, "B", "Groceries", "spending"),
    ])
    rows["account"] = ["DE00000000000011114321", "DE00000000000022224321"]
    rows["account_name"] = "Girokonto"
    rows["status"] = "Gebucht"
    balances = {
        "DE00000000000011114321": Balance("DE00000000000011114321", "Girokonto", date(2026, 11, 20), 100.0),
        "DE00000000000022224321": Balance("DE00000000000022224321", "Girokonto", date(2026, 11, 20), 5000.0),
    }
    history = A.balance_history(rows, balances)
    assert history["account"].nunique() == 2
    assert sorted(history["balance"]) == [100.0, 5000.0]


def test_month_period_and_list():
    p = A.month_period(date(2024, 2, 17))
    assert (p.start, p.end, p.title) == (date(2024, 2, 1), date(2024, 2, 29), "February 2024")
    assert (p.shift(1).start, p.shift(1).end) == (date(2024, 1, 1), date(2024, 1, 31))
    data = frame([("2026-01-05", -1.0, "A", "Groceries", "spending"), ("2026-03-02", -1.0, "A", "Groceries", "spending")])
    assert A.months_with_data(data) == [date(2026, 3, 1), date(2026, 2, 1), date(2026, 1, 1)]


def test_pnl_runs_income_minus_spending_and_skips_transfers():
    data = frame([
        ("2026-10-01", 3000.0, "Employer", "Salary", "income"),
        ("2026-10-02", -2000.0, "Landlord", "Housing", "spending"),
        ("2026-10-02", -50.0, "Lidl", "Groceries", "spending"),
        ("2026-10-03", -900.0, "Savings", "Transfers", "excluded"),
    ])
    curve = A.pnl(data, A.month_period(date(2026, 10, 1)))
    assert len(curve) == 31
    assert list(curve["result"][:3]) == [3000.0, 950.0, 950.0]
    assert curve["result"].iloc[-1] == 950.0
    assert list(A.pnl_events(data, A.month_period(date(2026, 10, 1)), 2)["merchant"]) == ["Employer", "Landlord"]


def test_buffer_is_the_deepest_dip_in_each_month():
    data = frame([
        ("2026-08-01", -1200.0, "Landlord", "Housing", "spending"),   # rent before salary: dips to −1200
        ("2026-08-01", -100.0, "Lidl", "Groceries", "spending"),
        ("2026-08-28", 3000.0, "Employer", "Salary", "income"),
        ("2026-09-01", 3000.0, "Employer", "Salary", "income"),       # salary first: never below zero
        ("2026-09-02", -1200.0, "Landlord", "Housing", "spending"),
        ("2026-10-01", -1200.0, "Landlord", "Housing", "spending"),
        ("2026-10-02", 500.0, "Refund", "Refunds", "income"),
        ("2026-10-03", -900.0, "Savings", "Transfers", "excluded"),   # transfers leave the account too
        ("2026-10-30", 3000.0, "Employer", "Salary", "income"),
        ("2026-11-02", -5000.0, "Car", "Shopping", "spending"),       # this month isn't over: left out
    ])
    buffer = A.buffer(data, date(2026, 11, 20))
    assert buffer.needs == {date(2026, 8, 1): 1300.0, date(2026, 9, 1): 0.0, date(2026, 10, 1): 1600.0}
    assert (buffer.median, buffer.max, buffer.worst) == (1300.0, 1600.0, date(2026, 10, 1))
    assert A.lowest_point(data, A.month_period(date(2026, 8, 1))) == 1300.0


def test_spending_per_month_only_counts_full_months():
    data = frame([
        ("2025-11-15", -100.0, "A", "Groceries", "spending"),   # exports start mid-month: left out
        ("2025-12-03", -400.0, "A", "Groceries", "spending"),
        ("2025-12-04", 900.0, "Employer", "Salary", "income"),
        ("2026-01-05", -300.0, "A", "Groceries", "spending"),
        ("2026-01-06", -50.0, "Savings", "Transfers", "excluded"),
        ("2026-02-02", -999.0, "A", "Groceries", "spending"),   # still running: left out
    ])
    months = A.spending_by_month(data, date(2026, 2, 10))
    assert list(months["month"].dt.date) == [date(2025, 12, 1), date(2026, 1, 1)]
    assert list(months["spending"]) == [400.0, 300.0]
    assert list(months["year"]) == [2025, 2026]


def test_fixed_costs_calendar_reserve_and_history():
    from kontolupe.analysis import due_day, fixed_history, next_due, recurring, reserve, upcoming
    rows = [(f"2026-{m:02d}-03", -1000.0, "Landlord", "Housing", "spending") for m in range(1, 11)] \
        + [(f"2026-{m:02d}-15", -55.08, "Rundfunk", "Utilities", "spending") for m in (1, 4, 7, 10)] \
        + [(f"2026-{m:02d}-28", 3000.0, "Employer", "Salary", "income") for m in range(1, 11)]
    data = frame(rows)
    today = date(2026, 10, 20)
    items = recurring(data, today)
    rent = next(r for r in items if r.merchant == "Landlord")
    fee = next(r for r in items if r.merchant == "Rundfunk")
    assert (due_day(rent), next_due(rent)) == (3, date(2026, 11, 3))
    assert (fee.cadence, next_due(fee)) == ("quarterly", date(2027, 1, 15))  # the usual day, not 91 days on
    assert [(d, r.merchant) for d, r in upcoming(items, today)] == [(date(2026, 11, 3), "Landlord")]
    put_aside, rare = reserve(items)
    assert round(put_aside, 2) == round(55.08 * 4 / 12, 2) and [r.merchant for r in rare] == ["Rundfunk"]
    history = fixed_history(data, items, today)
    assert history.set_index("month").loc["2026-04-01", "Utilities"] == 55.08
    assert history["income"].iloc[-1] == 3000.0


def test_one_name_many_payees_are_separate_fixed_costs():
    # a rule calls all three "Rent": the rent, the Hausgeld and a garage, each monthly at its own amount
    rows = [(f"2026-{m:02d}-{day:02d}", amount, "Rent", "Housing", "spending", payee)
            for m in range(1, 11) for payee, amount, day in (("Landlord", -1885.5, 1), ("WEG Hausgeld", -441.0, 2),
                                                               ("Garagen GbR", -238.5, 3))]
    data = pd.DataFrame(rows, columns=["date", "amount", "merchant", "category", "kind", "counterparty"])
    data["date"] = pd.to_datetime(data["date"])
    found = A.recurring(data, date(2026, 10, 20))
    assert sorted((r.merchant, r.typical) for r in found) == [
        ("Rent (Garagen GbR)", 238.5), ("Rent (Landlord)", 1885.5), ("Rent (WEG Hausgeld)", 441.0)]
    assert {r.key for r in found} == {"Landlord", "WEG Hausgeld", "Garagen GbR"}


def test_your_changes_to_fixed_costs():
    from kontolupe.analysis import fixed_costs, fixed_id, next_due, recurring
    rows = [(f"2026-{m:02d}-03", -1000.0, "Landlord", "Housing", "spending") for m in range(1, 11)] \
        + [(f"2026-{m:02d}-15", -9.99, "Streamer", "Subscriptions", "spending") for m in range(1, 11)] \
        + [("2026-06-20", -120.0, "Club", "Leisure", "spending"), ("2026-09-20", -120.0, "Club", "Leisure", "spending")]
    data, today = frame(rows), date(2026, 10, 20)
    found = recurring(data, today)
    rent, stream = (next(r for r in found if r.merchant == m) for m in ("Landlord", "Streamer"))
    changes = {
        fixed_id(rent): {"name": "Rent", "amount": 1100.0},
        "manual:club": {"name": "Club", "payee": "Club", "amount": 120.0, "cadence": "quarterly", "category": "Leisure"},
        "manual:cash": {"name": "Cleaner", "amount": 200.0, "cadence": "monthly", "day": 25, "category": "Housing"},
    }
    mine = {r.merchant: r for r in fixed_costs(found, changes, [fixed_id(stream)], data, today)}
    assert set(mine) == {"Rent", "Club", "Cleaner"}                       # the streamer is left out
    assert (mine["Rent"].typical, mine["Rent"].yearly_cost) == (1100.0, 13200.0)
    assert (mine["Club"].last_date, next_due(mine["Club"])) == (date(2026, 9, 20), date(2026, 12, 20))
    assert (mine["Cleaner"].last_date, mine["Cleaner"].next_date) == (date(2026, 9, 25), date(2026, 10, 25))
    assert fixed_id(mine["Rent"]) == fixed_id(rent)                         # an edit doesn't change how it's remembered
