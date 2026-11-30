"""Things in a period that don't fit the usual pattern of your payments.

Every check compares a payment with your own history and says why it stands out in one sentence.
Robust statistics (median and median absolute deviation) keep one odd payment from hiding another.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .analysis import Period, eur, recurring, within
from .i18n import day, day_number, pct, t, tn

LABELS = {
    "overdraft": "Overdraft",
    "missing": "Didn't arrive",
    "twice": "Charged twice?",
    "bank": "Bank trouble",
    "amount": "Unusual amount",
    "large": "Large for its category",
    "price": "Price change",
    "new_recurring": "New regular payment",
    "spike": "Category spike",
}

# what the bank's wording means, checked in this order
TROUBLE = [
    (re.compile(r"r(ü|ue)cklastschrift|zur(ü|ue)ckgegeben|nicht eingel(ö|oe)st|r(ü|ue)ckbuchung", re.I),
     "a returned debit. Check that the payment went through in the end."),
    (re.compile(r"inkasso", re.I), "debt collection. Check what it's for."),
    (re.compile(r"mahn", re.I), "a payment reminder. A bill may have gone unpaid."),
    (re.compile(r"sollzins|(ü|ue)berziehung|dispo", re.I), "overdraft interest."),
    (re.compile(r"storno", re.I), "a cancelled booking. Check that it was meant to be."),
]


@dataclass(frozen=True)
class Anomaly:
    id: str            # stable, so "looks fine" can be remembered
    kind: str
    date: date | None
    merchant: str
    amount: float      # signed, as on the statement; for an overdraft the lowest balance
    text: str          # one sentence, **bold** marks the key parts
    score: float       # roughly the euros at stake, for ordering
    tx_id: str | None = None
    category: str | None = None

    @property
    def label(self) -> str:
        return t(LABELS[self.kind])


def detect(data: pd.DataFrame, period: Period, today: date, history: pd.DataFrame | None = None,
           cats: pd.DataFrame | None = None) -> list[Anomaly]:
    frame = within(data, period)
    found: list[Anomaly] = []
    found += _overdraft(history, period)
    found += _bank_trouble(frame)
    found += _charged_twice(data, frame)
    found += _unusual_amount(data, frame)
    found += _large_for_category(data, frame)
    found += _from_recurring(data, period, today)
    found += _category_spike(cats, period, found)
    # one payment gets one explanation: the first check that caught it wins
    seen, unique = set(), []
    for a in found:
        if a.tx_id and a.tx_id in seen:
            continue
        seen.add(a.tx_id)
        unique.append(a)
    return sorted(unique, key=lambda a: -a.score)


def _counted(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[frame["kind"] != "excluded"]


def _robust(values: np.ndarray) -> tuple[float, float]:
    """Median and a scale that a single outlier can't inflate."""
    median = float(np.median(values))
    return median, 1.4826 * float(np.median(np.abs(values - median)))


def _unusual_amount(data: pd.DataFrame, frame: pd.DataFrame) -> list[Anomaly]:
    """A merchant you pay often, at an amount far outside its usual range."""
    out = []
    for _, row in _counted(frame).iterrows():
        sign = np.sign(row["amount"])
        others = data[(data["merchant_key"] == row["merchant_key"]) & (np.sign(data["amount"]) == sign)
                      & (data["id"] != row["id"])]
        if len(others) < 5:
            continue
        median, spread = _robust(others["amount"].abs().to_numpy())
        size = abs(row["amount"])
        scale = max(spread, 0.08 * median, 2.0)
        z = (size - median) / scale
        if abs(z) < 4 or abs(size - median) < 20 or (sign < 0 and z < 0):
            continue
        past = others["amount"].abs()
        # paid this much at least twice before (rent to two landlords, child benefit for two children): normal
        if (np.abs(past - size) <= max(0.08 * size, 2.0)).sum() >= 2:
            continue
        # with a long history, only the top 2% count as unusual
        if len(past) >= 20 and ((past >= size).mean() >= 0.02 if z > 0 else (past <= size).mean() >= 0.02):
            continue
        text = ("**{merchant}** charged **{amount}** on {day}, usually around {usual}." if sign < 0 else
                "**{merchant}** paid in **{amount}** on {day}, usually around {usual}.")
        out.append(Anomaly(f"amount:{row['id']}", "amount", row["date"].date(), row["merchant"], row["amount"],
                           t(text, merchant=row["merchant"], amount=eur(size), day=day(row["date"]), usual=eur(median)),
                           abs(size - median), row["id"], row["category"]))
    return out


def _large_for_category(data: pd.DataFrame, frame: pd.DataFrame) -> list[Anomaly]:
    """A big payment to a merchant you rarely or never paid, judged against the rest of its category."""
    out = []
    spend = data[(data["kind"] == "spending") & (data["amount"] < 0)]
    for _, row in _counted(frame).iterrows():
        if row["kind"] != "spending" or row["amount"] >= 0:
            continue
        before = spend[(spend["merchant_key"] == row["merchant_key"]) & (spend["id"] != row["id"])]
        if len(before) >= 5:
            continue  # the unusual-amount check knows this merchant better
        peers = -spend[(spend["category"] == row["category"]) & (spend["id"] != row["id"])]["amount"]
        if len(peers) < 8:
            continue
        size = -row["amount"]
        if size <= max(float(peers.quantile(0.97)), 3 * float(peers.median()), 100.0):
            continue
        share = (peers < size).mean()
        lead = (t("First payment to **{merchant}**", merchant=row["merchant"]) if before.empty else
                tn(len(before), "**{merchant}**, paid {n} time before", "**{merchant}**, paid {n} times before",
                   merchant=row["merchant"]))
        compare = (t("larger than any earlier {category} payment", category=row["category"]) if share == 1 else
                   t("more than {share} of your {category} payments", share=pct(share), category=row["category"]))
        out.append(Anomaly(f"large:{row['id']}", "large", row["date"].date(), row["merchant"], row["amount"],
                           t("{lead}: **{amount}** on {day}, {compare}.", lead=lead, amount=eur(size),
                             day=day(row["date"]), compare=compare),
                           size - float(peers.median()), row["id"], row["category"]))
    return out


def _charged_twice(data: pd.DataFrame, frame: pd.DataFrame) -> list[Anomaly]:
    """The same amount to the same merchant within three days, unless that merchant does this regularly."""
    spend = data[(data["kind"] != "excluded") & (data["amount"] <= -5)].sort_values("date")
    in_period = set(frame["id"])
    out = []
    for (key, amount), group in spend[spend["merchant_key"].isin(frame["merchant_key"])].groupby(["merchant_key", "amount"]):
        if len(group) < 2:
            continue
        gaps = group["date"].diff().dt.days
        pairs = group[gaps <= 3]
        if pairs.empty:
            continue
        mine = pairs[pairs["id"].isin(in_period)]
        if mine.empty or len(pairs) - len(mine) >= 2:
            continue  # it happens all the time with this merchant, e.g. two school fees on one day
        for idx, row in mine.iterrows():
            earlier = group.loc[:idx].iloc[-2]
            days = (t("on {day}", day=day(row["date"])) if earlier["date"] == row["date"] else
                    t("on {first} and {second}", first=day_number(earlier["date"]), second=day(row["date"])))
            out.append(Anomaly(f"twice:{row['id']}", "twice", row["date"].date(), row["merchant"], amount,
                               t("**{merchant}** charged **{amount}** twice, {days}.", merchant=row["merchant"],
                                 amount=eur(-amount), days=days), -amount * 1.5, row["id"], row["category"]))
    return out


def _bank_trouble(frame: pd.DataFrame) -> list[Anomaly]:
    out = []
    for _, row in frame[frame["amount"].abs() >= 0.01].iterrows():
        text = " ".join(str(row.get(c, "")) for c in ("purpose", "type", "counterparty"))
        meaning = next((m for pattern, m in TROUBLE if pattern.search(text)), None)
        if not meaning:
            continue
        out.append(Anomaly(f"bank:{row['id']}", "bank", row["date"].date(), row["merchant"], row["amount"],
                           t("**{merchant}**, **{amount}** on {day}, looks like {meaning}", merchant=row["merchant"],
                             amount=eur(row["amount"]), day=day(row["date"]), meaning=t(meaning)),
                           max(abs(row["amount"]), 50.0), row["id"], row["category"]))
    return out


def _overdraft(history: pd.DataFrame | None, period: Period) -> list[Anomaly]:
    if history is None or history.empty:
        return []
    days = history[(history["date"].dt.date >= period.start) & (history["date"].dt.date <= period.end)]
    out = []
    for account, rows in days.groupby("account"):
        low = rows.loc[rows["balance"].idxmin()]
        if low["balance"] >= 0:
            continue
        below = int((rows["balance"] < 0).sum())
        out.append(Anomaly(f"overdraft:{account}:{low['date']:%Y-%m-%d}", "overdraft", low["date"].date(), account,
                           low["balance"], tn(below, "**{account}** went **{amount}** into overdraft on {day}, below zero on {n} day.",
                                              "**{account}** went **{amount}** into overdraft on {day}, below zero on {n} days.",
                                              account=account, amount=eur(-low["balance"]), day=day(low["date"])),
                           -low["balance"] * 2))
    return out


def _from_recurring(data: pd.DataFrame, period: Period, today: date) -> list[Anomaly]:
    """Regular payments and income that didn't come, changed price, or just became regular."""
    out = []
    for kind in ("spending", "income"):
        for r in recurring(data, today, kind):
            income = kind == "income"
            expected = r.last_date + timedelta(days=round(r.period_days))
            due = expected + timedelta(days=max(4, round(r.period_days * 0.15)))
            if period.start <= due <= min(period.end, today):
                text = (t("**{merchant}** usually pays **{amount}** {cadence}, last on {last}. "
                          "The one due around {due} hasn't arrived.", merchant=r.merchant, amount=eur(r.typical),
                          cadence=t(r.cadence), last=day(r.last_date), due=day(expected)) if income else
                        t("**{merchant}** usually charges **{amount}** {cadence}. The one due around {due} hasn't come. "
                          "Cancelled, or will it arrive late?", merchant=r.merchant, amount=eur(r.typical),
                          cadence=t(r.cadence), due=day(expected)))
                out.append(Anomaly(f"missing:{r.key}:{expected:%Y-%m-%d}", "missing", expected, r.merchant,
                                   r.typical if income else -r.typical, text, r.typical * (2 if income else 1)))
            if len(r.dates) >= 3 and period.start <= r.dates[2] <= period.end:
                text = ("**{merchant}** now pays you **{amount}** {cadence}, since {since}. That's {yearly} a year." if income
                        else "**{merchant}** now charges **{amount}** {cadence}, since {since}. That's {yearly} a year.")
                out.append(Anomaly(f"new_recurring:{r.key}:{r.dates[0]:%Y-%m-%d}", "new_recurring", r.dates[2], r.merchant,
                                   r.typical if income else -r.typical,
                                   t(text, merchant=r.merchant, amount=eur(r.typical), cadence=t(r.cadence),
                                     since=day(r.dates[0], year=True), yearly=eur(r.yearly_cost, 0)), r.yearly_cost / 4))
            if not income and r.changed and period.start <= r.last_date <= period.end:
                match = data[(data["merchant_key"] == r.key) & (data["date"].dt.date == r.last_date)]
                text = ("**{merchant}** now charges **{last}**, up from {usual}. That's {yearly} a year." if r.last > r.typical
                        else "**{merchant}** now charges **{last}**, down from {usual}. That's {yearly} a year.")
                out.append(Anomaly(f"price:{r.key}:{r.last_date:%Y-%m-%d}", "price", r.last_date, r.merchant, -r.last,
                                   t(text, merchant=r.merchant, last=eur(r.last), usual=eur(r.typical),
                                     yearly=eur(abs(r.last - r.typical) * r.yearly_cost / r.typical, 0)),
                                   abs(r.last - r.typical) * r.yearly_cost / r.typical,
                                   match["id"].iloc[0] if len(match) else None))
    return out


def _category_spike(cats: pd.DataFrame | None, period: Period, found: list[Anomaly]) -> list[Anomaly]:
    if cats is None or cats.empty:
        return []
    out = []
    for _, c in cats.iterrows():
        diff = c["spent"] - c["typical"]
        if c["typical"] <= 0 or diff < max(100.0, 0.5 * c["typical"]):
            continue
        explained = sum(-a.amount for a in found if a.category == c["category"] and a.amount < 0 and a.tx_id)
        if explained >= 0.7 * diff:
            continue
        ratio = c["spent"] / c["typical"]
        text = ("**{category}** came to **{spent}**, {how} above {typical} ({usual})." if ratio < 3 else
                "**{category}** came to **{spent}**, {how} times {typical} ({usual}).")
        out.append(Anomaly(f"spike:{c['category']}:{period.start:%Y-%m-%d}:{period.key}", "spike", None, c["category"],
                           -c["spent"], t(text, category=c["category"], spent=eur(c["spent"], 0),
                                          how=pct(ratio - 1) if ratio < 3 else f"{ratio:.0f}", typical=period.typical_phrase,
                                          usual=eur(c["typical"], 0)), diff, None, c["category"]))
    return out
