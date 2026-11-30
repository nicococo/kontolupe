from datetime import date

import pandas as pd

from kontolupe import analysis as A
from kontolupe.anomalies import detect

OCTOBER = A.month_period(date(2026, 10, 1))
TODAY = date(2026, 11, 20)


def frame(rows):
    data = pd.DataFrame(rows, columns=["date", "amount", "merchant", "category", "kind"])
    data["date"] = pd.to_datetime(data["date"])
    data["merchant_key"] = data["merchant"]
    data["purpose"] = ""
    data["type"] = ""
    data["id"] = [f"tx{i}" for i in range(len(data))]
    return data


def monthly(merchant, amount, category, kind, day=3, months=range(1, 11)):
    return [(f"2026-{m:02d}-{day:02d}", amount, merchant, category, kind) for m in months]


def kinds(found):
    return [a.kind for a in found]


def test_quiet_history_has_nothing_to_report():
    data = frame(monthly("Tibber", -57.30, "Utilities", "spending") + monthly("Employer", 3000.0, "Salary", "income", day=1))
    assert detect(data, OCTOBER, TODAY) == []


def test_unusual_amount_for_a_merchant_you_pay_often():
    rows = monthly("Tibber", -57.30, "Utilities", "spending", months=range(1, 10)) + [("2026-10-03", -143.0, "Tibber", "Utilities", "spending")]
    found = detect(frame(rows), OCTOBER, TODAY)
    assert "amount" in kinds(found)
    hit = next(a for a in found if a.kind == "amount")
    assert hit.merchant == "Tibber" and hit.amount == -143.0 and "57" in hit.text


def test_groceries_vary_without_raising_alarms():
    amounts = [-12.4, -87.1, -45.0, -23.9, -64.2, -31.5, -102.3, -18.7, -55.5, -76.0, -39.9, -91.2]
    rows = [(f"2026-{1 + i % 9:02d}-{10 + i:02d}", a, "Lidl", "Groceries", "spending") for i, a in enumerate(amounts)]
    rows.append(("2026-10-12", -95.0, "Lidl", "Groceries", "spending"))
    assert "amount" not in kinds(detect(frame(rows), OCTOBER, TODAY))


def test_charged_twice_but_not_for_a_merchant_that_always_does_that():
    rows = [("2026-10-05", -49.99, "Shop", "Shopping", "spending"), ("2026-10-06", -49.99, "Shop", "Shopping", "spending")]
    # two school fees on the same day, every month
    for m in range(1, 11):
        rows += [(f"2026-{m:02d}-01", -350.0, "School", "Kids", "spending")] * 2
    found = detect(frame(rows), OCTOBER, TODAY)
    assert [a.merchant for a in found if a.kind == "twice"] == ["Shop"]


def test_missing_salary_and_missing_bill():
    rows = monthly("Employer", 3000.0, "Salary", "income", day=1, months=range(1, 10))
    rows += monthly("Gym", -30.0, "Leisure", "spending", day=5, months=range(1, 10))
    found = detect(frame(rows), OCTOBER, TODAY)
    missing = {a.merchant for a in found if a.kind == "missing"}
    assert missing == {"Employer", "Gym"}
    assert next(a for a in found if a.merchant == "Employer").score > next(a for a in found if a.merchant == "Gym").score


def test_large_first_payment_new_recurring_and_bank_trouble():
    rows = [(f"2026-0{m}-15", -20.0 - m, "Cafe", "Eating out", "spending") for m in range(1, 10)]
    rows += [("2026-10-20", -640.0, "Fancy Restaurant", "Eating out", "spending")]
    rows += [("2026-08-08", -9.99, "Streamly", "Subscriptions", "spending"), ("2026-09-08", -9.99, "Streamly", "Subscriptions", "spending"),
             ("2026-10-08", -9.99, "Streamly", "Subscriptions", "spending")]
    data = frame(rows + [("2026-10-11", -3.0, "Bank", "Fees & taxes", "spending")])
    data.loc[data.index[-1], "purpose"] = "Entgelt Rücklastschrift"
    found = detect(data, OCTOBER, TODAY)
    assert {"large", "new_recurring", "bank"} <= set(kinds(found))
    assert next(a for a in found if a.kind == "large").merchant == "Fancy Restaurant"


def test_overdraft_from_the_balance_history():
    history = pd.DataFrame({"date": pd.to_datetime(["2026-10-01", "2026-10-02", "2026-10-03"]),
                            "account": "Giro", "balance": [120.0, -310.5, 80.0]})
    found = detect(frame(monthly("Tibber", -57.30, "Utilities", "spending")), OCTOBER, TODAY, history=history)
    hit = next(a for a in found if a.kind == "overdraft")
    assert hit.amount == -310.5 and hit.date == date(2026, 10, 2)


def test_ids_stay_put_so_dismissals_stick():
    rows = [("2026-10-05", -49.99, "Shop", "Shopping", "spending"), ("2026-10-06", -49.99, "Shop", "Shopping", "spending")]
    first = detect(frame(rows), OCTOBER, TODAY)
    again = detect(frame(rows), OCTOBER, TODAY)
    assert [a.id for a in first] == [a.id for a in again] and len({a.id for a in first}) == len(first)
