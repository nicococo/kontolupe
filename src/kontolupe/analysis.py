"""Periods, totals, comparisons, balance history and recurring-payment detection."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .categorize import clean_merchant
from .i18n import category as shown_category
from .i18n import day, month, pct, span, stored, t
from .parse import Balance

# the nouns a period can have; anything else is a custom range of some days
NOUNS = ("month", "week", "month so far", "week so far", "30 days", "7 days")


@dataclass(frozen=True)
class Period:
    key: str
    label: str        # shown in the period switcher
    title: str        # shown as the headline, e.g. "November 2026"
    start: date
    end: date         # inclusive
    noun: str         # "month", "week", "30 days" — picks the phrases below

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def typical_phrase(self) -> str:
        """'a typical month', what a period is compared with."""
        return t(f"a typical {self.noun}") if self.noun in NOUNS else t("a typical {n} days", n=self.days)

    @property
    def before_phrase(self) -> str:
        """'the month before', when there's no typical period yet."""
        return t(f"the {self.noun} before") if self.noun in NOUNS else t("the {n} days before", n=self.days)

    @property
    def previous_phrase(self) -> str:
        """'previous month', short, for the change under a figure."""
        noun = self.noun.split()[0] if self.key not in ("d30", "d7", "custom") else "period"
        return t(f"previous {noun}")

    def shift(self, n: int) -> "Period":
        """The comparable period n steps back (calendar-aware for months)."""
        if self.key in ("last_month", "this_month", "month"):
            first = _add_months(self.start.replace(day=1), -n)
            last = _month_end(first)
            end = last if self.key != "this_month" else min(last, first.replace(day=min(self.end.day, last.day)))
            return Period("month", self.label, month(first), first, end, self.noun)
        step = 7 if self.key in ("last_week", "this_week") else self.days
        delta = timedelta(days=step * n)
        return Period(self.key, self.label, self.title, self.start - delta, self.end - delta, self.noun)


def _add_months(d: date, n: int) -> date:
    month = d.month - 1 + n
    return d.replace(year=d.year + month // 12, month=month % 12 + 1, day=1)


def _month_end(d: date) -> date:
    return _add_months(d, 1) - timedelta(days=1)


def periods(today: date) -> dict[str, Period]:
    this_month = today.replace(day=1)
    last_month = _add_months(this_month, -1)
    this_week = today - timedelta(days=today.weekday())
    last_week = this_week - timedelta(days=7)
    d30, d7 = today - timedelta(days=29), today - timedelta(days=6)
    return {p.key: p for p in [
        Period("last_month", t("Last month"), month(last_month), last_month, this_month - timedelta(days=1), "month"),
        Period("last_week", t("Last week"),
               t("Week {week}, {span}", week=last_week.isocalendar().week, span=span(last_week, this_week - timedelta(days=1))),
               last_week, this_week - timedelta(days=1), "week"),
        Period("d30", t("Last 30 days"), span(d30, today), d30, today, "30 days"),
        Period("d7", t("Last 7 days"), span(d7, today), d7, today, "7 days"),
        Period("this_month", t("This month"), t("{month} so far", month=month(today)), this_month, today, "month so far"),
        Period("this_week", t("This week"), t("This week, {span}", span=span(this_week, today)), this_week, today, "week so far"),
    ]}


def month_period(first: date) -> Period:
    first = first.replace(day=1)
    return Period("month", t("Pick a month"), month(first), first, _month_end(first), "month")


def months_with_data(data: pd.DataFrame) -> list[date]:
    """First days of every month the exports touch, newest first."""
    if data.empty:
        return []
    first, last = data["date"].min().date().replace(day=1), data["date"].max().date().replace(day=1)
    out, month = [], last
    while month >= first:
        out.append(month)
        month = _add_months(month, -1)
    return out


def custom_period(start: date, end: date) -> Period:
    return Period("custom", t("Custom"), span(start, end), start, end, f"{(end - start).days + 1} days")


def within(data: pd.DataFrame, period: Period) -> pd.DataFrame:
    dates = data["date"].dt.date
    return data[(dates >= period.start) & (dates <= period.end)]


def spending_amount(data: pd.DataFrame) -> pd.Series:
    """Positive numbers for money spent; refunds come through as negatives."""
    return -data.loc[data["kind"] == "spending", "amount"]


@dataclass
class Totals:
    income: float
    spending: float
    count: int

    @property
    def net(self) -> float:
        return self.income - self.spending

    @property
    def savings_rate(self) -> float | None:
        return self.net / self.income if self.income > 0 else None


def totals(data: pd.DataFrame) -> Totals:
    income = data.loc[data["kind"] == "income", "amount"].sum()
    return Totals(float(income), float(spending_amount(data).sum()), int((data["kind"] != "excluded").sum()))


def history_start(data: pd.DataFrame) -> date | None:
    return data["date"].min().date() if len(data) else None


def baseline_periods(data: pd.DataFrame, period: Period, n: int = 6) -> list[Period]:
    """Up to n earlier comparable periods that are fully covered by the data."""
    first = history_start(data)
    if first is None:
        return []
    return [p for p in (period.shift(i) for i in range(1, n + 1)) if p.start >= first]


def typical_totals(data: pd.DataFrame, period: Period) -> Totals | None:
    """The median earlier comparable period (needs at least two)."""
    past = [totals(within(data, p)) for p in baseline_periods(data, period)]
    if len(past) < 2:
        return None
    return Totals(float(np.median([t.income for t in past])), float(np.median([t.spending for t in past])), 0)


def pace(data: pd.DataFrame, period: Period) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Cumulative spending by day of period, for the period and the median earlier period."""

    def cumulative(p: Period) -> pd.Series:
        frame = within(data, p)
        frame = frame[frame["kind"] == "spending"]
        offset = (frame["date"].dt.date - p.start).apply(lambda d: d.days)
        daily = (-frame["amount"]).groupby(offset).sum()
        return daily.reindex(range(p.days), fill_value=0.0).cumsum()

    current = cumulative(period)
    days = pd.date_range(period.start, period.end)
    now = pd.DataFrame({"day": days, "offset": range(period.days), "spent": current.values})
    past = baseline_periods(data, period)
    if len(past) < 2:
        return now, None
    length = period.days
    stacked = np.vstack([cumulative(p).reindex(range(length)).ffill().values[:length] for p in past])
    typical = pd.DataFrame({
        "day": days, "offset": range(length),
        "median": np.median(stacked, axis=0),
        "low": np.percentile(stacked, 25, axis=0), "high": np.percentile(stacked, 75, axis=0),
    })
    return now, typical


def by_category(data: pd.DataFrame, period: Period, order: list[str]) -> pd.DataFrame:
    """Spending per category now, in the previous period and in a typical period."""
    def per_cat(frame: pd.DataFrame) -> pd.Series:
        spend = frame[frame["kind"] == "spending"]
        return (-spend["amount"]).groupby(spend["category"]).sum()

    current = per_cat(within(data, period))
    previous = per_cat(within(data, period.shift(1)))
    past = baseline_periods(data, period)
    typical = (
        pd.concat([per_cat(within(data, p)) for p in past], axis=1).fillna(0).median(axis=1)
        if len(past) >= 2 else pd.Series(dtype=float)
    )
    result = pd.DataFrame({"spent": current, "previous": previous, "typical": typical}).fillna(0.0)
    result = result[(result["spent"].abs() > 0.005) | (result["typical"] > 0.005)]
    rank = {c: i for i, c in enumerate(order)}
    result["order"] = [rank.get(c, len(rank)) for c in result.index]
    return result.sort_values("spent", ascending=False).rename_axis("category").reset_index()


def pnl(data: pd.DataFrame, period: Period) -> pd.DataFrame:
    """Running result over the period: everything in minus everything out, day by day."""
    frame = within(data, period)
    frame = frame[frame["kind"] != "excluded"]
    days = pd.date_range(period.start, period.end)
    net = frame.groupby(frame["date"].dt.normalize())["amount"].sum().reindex(days, fill_value=0.0)
    inflow = frame[frame["amount"] > 0].groupby(frame["date"].dt.normalize())["amount"].sum().reindex(days, fill_value=0.0)
    outflow = frame[frame["amount"] < 0].groupby(frame["date"].dt.normalize())["amount"].sum().reindex(days, fill_value=0.0)
    return pd.DataFrame({"day": days, "net": net.values, "in": inflow.values, "out": -outflow.values,
                         "result": net.cumsum().values})


def pnl_events(data: pd.DataFrame, period: Period, n: int = 4) -> pd.DataFrame:
    """The few payments that move the running result most, for labelling the curve."""
    frame = within(data, period)
    frame = frame[frame["kind"] != "excluded"]
    return frame.reindex(frame["amount"].abs().sort_values(ascending=False).index).head(n)


def lowest_point(data: pd.DataFrame, period: Period) -> float:
    """How much you'd need at the start of the period for the account never to go below zero.

    Counts every payment, transfers included, since they leave the account too. Bookings carry
    no time of day, so the balance is checked at the end of each day.
    """
    frame = within(data, period)
    running = frame["amount"].groupby(frame["date"].dt.normalize()).sum().cumsum()
    return float(max(0.0, -running.min())) if len(frame) else 0.0


@dataclass
class Buffer:
    needs: dict[date, float]   # first of month -> amount needed at its start
    median: float
    max: float
    worst: date


def full_months(data: pd.DataFrame, today: date) -> list[date]:
    """First days of the finished months the exports cover from start to end, oldest first."""
    first = history_start(data)
    return [m for m in sorted(months_with_data(data)) if m >= first and _month_end(m) < today] if first else []


def buffer(data: pd.DataFrame, today: date) -> Buffer | None:
    """The start-of-month cushion that kept every finished, fully exported month at or above zero."""
    months = full_months(data, today)
    if not months:
        return None
    needs = {m: lowest_point(data, month_period(m)) for m in months}
    worst = max(needs, key=needs.get)
    return Buffer(needs, float(np.median(list(needs.values()))), needs[worst], worst)


def monthly(data: pd.DataFrame) -> pd.DataFrame:
    frame = data[data["kind"] != "excluded"].copy()
    frame["month"] = frame["date"].dt.to_period("M").dt.to_timestamp()
    income = frame[frame["kind"] == "income"].groupby("month")["amount"].sum()
    spent = (-frame[frame["kind"] == "spending"]["amount"]).groupby(frame["month"]).sum()
    out = pd.DataFrame({"income": income, "spending": spent}).fillna(0.0).sort_index()
    out["net"] = out["income"] - out["spending"]
    return out.rename_axis("month").reset_index()


def spending_by_month(data: pd.DataFrame, today: date) -> pd.DataFrame:
    """Total spending of each full month, with its year, for comparing months within and across years."""
    months = pd.to_datetime(full_months(data, today))
    spent = monthly(data).set_index("month")["spending"].reindex(months, fill_value=0.0)
    out = spent.rename_axis("month").reset_index()
    out["year"] = out["month"].dt.year
    return out


def account_labels(names: dict[str, str]) -> dict[str, str]:
    """Account names by account, plus the shortest IBAN ending that tells same-named accounts apart."""
    labels = {}
    for account, name in names.items():
        twins = [a for a, n in names.items() if n == name]
        if len(twins) == 1:
            labels[account] = name
            continue
        longest = max(len(a) for a in twins)
        n = next((n for n in range(4, longest) if len({a[-n:] for a in twins}) == len(twins)), longest)
        labels[account] = f"{name} …{account[-n:]}"
    return labels


def balance_history(data: pd.DataFrame, balances: dict[str, Balance]) -> pd.DataFrame:
    """Daily end-of-day balance per account, reconstructed backwards from the statement balance.

    The statement balance is taken to include every booked row in the export.
    """
    rows = []
    labels = account_labels({account: bal.account_name for account, bal in balances.items()})
    for account, bal in balances.items():
        label = labels[account]
        frame = data[(data["account"] == account) & (data["status"] != "Vorgemerkt")]
        if frame.empty:
            continue
        daily = frame.groupby(frame["date"].dt.normalize())["amount"].sum().sort_index()
        days = pd.date_range(daily.index.min(), max(daily.index.max(), pd.Timestamp(bal.as_of)))
        flows = daily.reindex(days, fill_value=0.0)
        # balance at end of day d = final balance - everything booked after d
        after = flows[::-1].cumsum()[::-1].shift(-1, fill_value=0.0)
        for day, value in zip(days, bal.amount - after):
            rows.append({"date": day, "account": label, "balance": value})
    return pd.DataFrame(rows, columns=["date", "account", "balance"])


@dataclass
class Recurring:
    merchant: str
    category: str
    cadence: str
    typical: float
    last: float
    last_date: date
    next_date: date
    count: int
    changed: bool        # last amount differs noticeably from the usual one
    active: bool         # seen within roughly one cycle
    yearly_cost: float
    key: str = ""        # the other side as the bank calls it: one series of payments
    dates: tuple = ()    # every charge, oldest first
    period_days: float = 30.4
    ident: str = ""      # how your changes to it are remembered, see fixed_id


CADENCES = [("weekly", 7, 2), ("monthly", 30.4, 6), ("quarterly", 91, 12), ("half-yearly", 182, 20), ("yearly", 365, 30)]
PER_YEAR = {"weekly": 52, "monthly": 12, "quarterly": 4, "half-yearly": 2, "yearly": 1}
LENGTH = {name: length for name, length, _ in CADENCES}


def recurring(data: pd.DataFrame, today: date, kind: str = "spending") -> list[Recurring]:
    """Payments to (or, with kind="income", from) the same merchant at a steady interval with a steady amount."""
    sign = -1 if kind == "spending" else 1
    out = data[(data["kind"] == kind) & (data["amount"] * sign > 0)]
    out = out.assign(payee=payee(out))
    found = []
    # by whom the bank says is paid, not the name shown: a rule may call rent, Hausgeld and a garage all "Rent"
    for (key, category), group in out.groupby(["payee", "category"]):
        merchant = group["merchant"].mode().iat[0]
        # several charges on one day (e.g. two school fees) count as one charge
        per_day = (sign * group["amount"]).groupby(group["date"].dt.normalize()).sum().sort_index()
        if len(per_day) < 3:
            continue
        gaps = np.diff(per_day.index.values).astype("timedelta64[D]").astype(int)
        median_gap = float(np.median(gaps))
        cadence = next(((name, length) for name, length, tol in CADENCES if abs(median_gap - length) <= tol), None)
        if cadence is None:
            continue
        name, length = cadence
        regular = np.mean(np.abs(gaps - length) <= max(3, length * 0.2))
        amounts = per_day.values
        typical = float(np.median(amounts))
        # bills like electricity vary, so allow a wide band; flat fees are what price changes are judged on
        steady = np.mean(np.abs(amounts - typical) <= max(1.0, typical * 0.4))
        if regular < 0.7 or steady < 0.6:
            continue
        flat = np.mean(np.abs(amounts[:-1] - typical) <= max(0.5, typical * 0.02)) >= 0.8
        last_date = per_day.index[-1].date()
        found.append(Recurring(
            merchant=merchant, category=category, cadence=name, typical=typical,
            last=float(amounts[-1]), last_date=last_date,
            next_date=last_date + timedelta(days=round(length)), count=len(per_day),
            changed=flat and abs(amounts[-1] - typical) > max(0.5, typical * 0.03),
            active=(today - last_date).days <= length * 1.5 + 5,
            yearly_cost=typical * PER_YEAR[name],
            key=key, dates=tuple(d.date() for d in per_day.index), period_days=length,
        ))
    # several series under one shown name: say who each one goes to. Running ones only need it among themselves;
    # a stopped one (often the same contract under the payee's old name) gets it next to a running one
    running = Counter(r.merchant for r in found if r.active)
    named = Counter(r.merchant for r in found)
    for r in found:
        clash = running[r.merchant] > 1 if r.active else named[r.merchant] > 1
        who = clean_merchant(r.key)
        if clash and who.lower() != r.merchant.lower():
            r.merchant = f"{r.merchant} ({who})"
    return sorted(found, key=lambda r: (not r.active, -r.yearly_cost))


def payee(data: pd.DataFrame) -> pd.Series:
    """The other side of each payment as the bank names it (the shown merchant, where the bank names none)."""
    if "counterparty" not in data:
        return data["merchant"]
    return data["counterparty"].where(data["counterparty"].str.strip() != "", data["merchant"])


MONTHLY_OR_MORE = ("weekly", "monthly")  # the rest comes a few times a year and needs money put aside


def due_day(r: Recurring) -> int:
    """The day of the month a payment usually comes on."""
    return int(np.median([d.day for d in r.dates]))


def _after(r: Recurring, d: date) -> date:
    """The charge after one on d: a week later, or so many months later on the usual day of the month."""
    if r.cadence == "weekly":
        return d + timedelta(days=7)
    return _on_day(_add_months(d, round(r.period_days / 30.4)), due_day(r))


def next_due(r: Recurring) -> date:
    """When the next charge is expected, by the calendar rather than a fixed number of days."""
    return _after(r, r.last_date)


def upcoming(items: list[Recurring], today: date, days: int = 30) -> list[tuple[date, Recurring]]:
    """Every payment expected from today on for the next days, oldest first; overdue ones come first."""
    out = []
    for r in items:
        if not r.active:
            continue
        due = next_due(r)
        if due < today:
            out.append((due, r))  # should have come already
            due = _after(r, due)
        while due <= today + timedelta(days=days):
            if due >= today:
                out.append((due, r))
            due = _after(r, due)
    return sorted(out, key=lambda x: (x[0], -x[1].typical))


def _on_day(d: date, day: int) -> date:
    return d.replace(day=min(day, _month_end(d).day))


def fixed_id(r: Recurring) -> str:
    """A detected payment is remembered by its payee and category (as stored, so in any language); yours by its own id."""
    return r.ident or f"{r.key}|{stored(r.category)}"


def fixed_costs(found: list[Recurring], changes: dict[str, dict], left_out: list[str], data: pd.DataFrame,
                today: date) -> list[Recurring]:
    """The detected recurring payments with your changes: some left out, some edited, some you added yourself."""
    out = []
    for r in found:
        ident = fixed_id(r)
        if ident not in left_out:
            out.append(_changed(replace(r, ident=ident), changes.get(ident, {})))
    out += [_added(ident, entry, data, today) for ident, entry in changes.items() if ident.startswith("manual:")]
    return sorted(out, key=lambda r: (not r.active, -r.yearly_cost))


def _changed(r: Recurring, change: dict) -> Recurring:
    if not change:
        return r
    rhythm = change.get("cadence", r.cadence)
    amount = float(change.get("amount", r.typical))
    out = replace(r, merchant=change.get("name") or r.merchant,
                  category=shown_category(change["category"]) if change.get("category") else r.category,
                  cadence=rhythm, typical=amount, period_days=LENGTH[rhythm], yearly_cost=amount * PER_YEAR[rhythm],
                  changed=r.changed and "amount" not in change)  # an amount you set is the price from now on
    return replace(out, next_date=next_due(out))


def _added(ident: str, entry: dict, data: pd.DataFrame, today: date) -> Recurring:
    """A fixed cost you added: tied to a payee's payments, or on a day of the month you gave."""
    rhythm = entry.get("cadence", "monthly")
    amount = float(entry.get("amount", 0.0))
    dates: tuple = ()
    if entry.get("payee"):
        paid = data[(payee(data) == entry["payee"]) & (data["amount"] < 0)]
        dates = tuple(sorted(set(paid["date"].dt.date)))
    if not dates:  # nothing in your exports: assume it was last paid on its day, this month or last
        this_month = _on_day(today, int(entry.get("day", 1)))
        dates = (this_month if this_month <= today else _on_day(_add_months(today, -1), int(entry.get("day", 1))),)
    r = Recurring(merchant=entry.get("name") or entry.get("payee") or "?", category=shown_category(entry.get("category", "Uncategorised")),
                  cadence=rhythm, typical=amount, last=amount, last_date=dates[-1], next_date=dates[-1],
                  count=len(dates) if entry.get("payee") else 0, changed=False,
                  active=not entry.get("payee") or (today - dates[-1]).days <= LENGTH[rhythm] * 1.5 + 5,
                  yearly_cost=amount * PER_YEAR[rhythm], key=entry.get("payee") or ident, dates=dates,
                  period_days=LENGTH[rhythm], ident=ident)
    return replace(r, next_date=next_due(r))


def fixed_history(data: pd.DataFrame, items: list[Recurring], today: date) -> pd.DataFrame:
    """What the recurring payments actually cost in each full month, by category, next to that month's income."""
    picked = {r.key: r.category for r in items}  # by payee, under the category it has here, which you may have changed
    spend = data[(data["kind"] == "spending") & (data["amount"] < 0)]
    who = payee(spend)
    spend, who = spend[who.isin(picked)], who[who.isin(picked)]
    months = pd.to_datetime(full_months(data, today))
    month = spend["date"].dt.to_period("M").dt.to_timestamp()
    table = (-spend["amount"]).groupby([month, who.map(picked).rename("category")]).sum().unstack(fill_value=0.0)
    table = table.reindex(months, fill_value=0.0).rename_axis("month")
    income = monthly(data).set_index("month")["income"].reindex(months, fill_value=0.0)
    return table.assign(income=income.values).reset_index()


def reserve(items: list[Recurring]) -> tuple[float, list[Recurring]]:
    """What to put aside each month for the payments that come only a few times a year, and those payments."""
    rare = [r for r in items if r.active and r.cadence not in MONTHLY_OR_MORE]
    return sum(r.yearly_cost for r in rare) / 12, sorted(rare, key=next_due)


def price_history(data: pd.DataFrame, r: Recurring) -> pd.DataFrame:
    """Every charge of one recurring payment: date and amount."""
    rows = data[(payee(data) == r.key) & (data["kind"] == "spending") & (data["amount"] < 0)]
    per_day = (-rows["amount"]).groupby(rows["date"].dt.normalize()).sum().sort_index()
    return per_day.rename("amount").rename_axis("date").reset_index()


def weekday_profile(data: pd.DataFrame, weeks: int = 26, today: date | None = None) -> pd.DataFrame:
    """Spending per calendar day over recent weeks, for a week × weekday heatmap."""
    today = today or date.today()
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=weeks - 1)
    frame = data[(data["kind"] == "spending") & (data["date"].dt.date >= start)]
    daily = (-frame["amount"]).groupby(frame["date"].dt.normalize()).sum()
    days = pd.date_range(start, today)
    grid = pd.DataFrame({"date": days, "spent": daily.reindex(days, fill_value=0.0).values})
    grid["week"] = grid["date"] - pd.to_timedelta(grid["date"].dt.weekday, unit="D")
    grid["weekday"] = grid["date"].dt.weekday
    return grid


def insights(data: pd.DataFrame, period: Period, cats: pd.DataFrame, recurring_list: list[Recurring]) -> list[str]:
    """A handful of plain-language observations about the period."""
    notes: list[str] = []
    frame = within(data, period)
    spend = frame[(frame["kind"] == "spending") & (frame["amount"] < 0)]

    if len(cats) and cats["typical"].sum() > 0:
        cats = cats.assign(diff=cats["spent"] - cats["typical"])
        up = cats.sort_values("diff", ascending=False).iloc[0]
        down = cats.sort_values("diff").iloc[0]
        if up["diff"] > 25:
            notes.append(t("**{category}** ran {diff} above {typical} ({spent} vs. {usual}).", category=up["category"],
                           diff=eur(up["diff"]), typical=period.typical_phrase, spent=eur(up["spent"]), usual=eur(up["typical"])))
        if down["diff"] < -25:
            notes.append(t("**{category}** came in {diff} below usual.", category=down["category"], diff=eur(-down["diff"])))

    if len(spend):
        big = spend.loc[spend["amount"].idxmin()]
        share = -big["amount"] / max(spending_amount(frame).sum(), 1)
        notes.append(t("Largest payment: **{merchant}**, {amount} on {day}, {share} of all spending.", merchant=big["merchant"],
                       amount=eur(-big["amount"]), day=day(big["date"]), share=pct(share)))

        seen_before = set(data[data["date"].dt.date < period.start]["merchant"])
        if seen_before:
            new = spend[~spend["merchant"].isin(seen_before)]
            if len(new):
                names = new.groupby("merchant")["amount"].sum().sort_values().index[:3]
                listed = ", ".join(f"**{n}**" for n in names)
                notes.append(t("New in this period: {names} and others.", names=listed) if new["merchant"].nunique() > 3
                             else t("New in this period: {names}.", names=listed))

        top = (-spend["amount"]).groupby(spend["merchant"]).agg(["sum", "count"]).sort_values("sum", ascending=False)
        frequent = top[top["count"] >= 3]
        if len(frequent):
            name, row = frequent.index[0], frequent.iloc[0]
            notes.append(t("Most frequent: **{merchant}**, {n} payments adding up to {total}.", merchant=name,
                           n=int(row["count"]), total=eur(row["sum"])))

    changed = [r for r in recurring_list if r.active and r.changed and r.last_date >= period.start]
    for r in changed[:2]:
        text = ("**{merchant}** charged {last}, up from the usual {usual}." if r.last > r.typical else
                "**{merchant}** charged {last}, down from the usual {usual}.")
        notes.append(t(text, merchant=r.merchant, last=eur(r.last), usual=eur(r.typical)))
    return notes


def eur(value: float, decimals: int | None = None) -> str:
    """German-style euro amounts: 1.234,56 € (whole euros from 1.000 € up)."""
    if decimals is None:
        decimals = 0 if abs(value) >= 1000 else 2
    text = f"{abs(value):,.{decimals}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{"−" if value < 0 else ""}{text}\u00a0€"


# --- financial independence: what you spend in a year, what that takes invested, and how long to get there

# what a lean life still pays for (by the English names in rules.toml)
ESSENTIALS = ("Housing", "Groceries", "Utilities", "Insurance", "Health", "Mobility", "Phone & internet",
              "Kids & school", "Fees & taxes")


@dataclass
class Fire:
    months: list[date]          # the full months it's based on, oldest first
    per_month: pd.DataFrame     # month, income, spending, net, rate
    income: float               # per year
    spending: float             # per year
    essentials: float           # per year, the essential categories only
    by_category: pd.Series      # per year, largest first

    @property
    def savings(self) -> float:
        return self.income - self.spending

    @property
    def rate(self) -> float | None:
        return self.savings / self.income if self.income > 0 else None


def fire(data: pd.DataFrame, today: date, essentials: set[str], window: int = 12) -> Fire | None:
    """Income and spending over the last full months, scaled to a year (needs at least three months)."""
    months = full_months(data, today)[-window:]
    if len(months) < 3:
        return None
    start, end = months[0], _month_end(months[-1])
    frame = data[(data["date"].dt.date >= start) & (data["date"].dt.date <= end)]
    per_month = monthly(frame).set_index("month").reindex(pd.to_datetime(months), fill_value=0.0)
    per_month["net"] = per_month["income"] - per_month["spending"]
    per_month["rate"] = (per_month["net"] / per_month["income"].where(per_month["income"] > 0)).astype(float)
    scale = 12 / len(months)
    spend = frame[frame["kind"] == "spending"]
    by_category = ((-spend["amount"]).groupby(spend["category"]).sum() * scale).sort_values(ascending=False)
    return Fire(months, per_month.rename_axis("month").reset_index(), float(per_month["income"].sum() * scale),
                float(per_month["spending"].sum() * scale),
                float(by_category[by_category.index.isin(essentials)].sum()), by_category[by_category > 0])


def years_to(target: float, invested: float, saving: float, real_return: float) -> float | None:
    """Years until invested savings reach the target, saving a fixed amount a year at a steady real return."""
    if invested >= target:
        return 0.0
    if saving <= 0 and (invested <= 0 or real_return <= 0):
        return None
    if real_return == 0:
        return (target - invested) / saving
    growth = (target * real_return + saving) / (invested * real_return + saving)
    return float(np.log(growth) / np.log1p(real_return)) if growth > 0 else None


def years_by_rate(rate: float, withdrawal: float, real_return: float) -> float | None:
    """Years to financial independence from nothing, for a savings rate alone: the classic table."""
    if rate <= 0:
        return None
    if rate >= 1:
        return 0.0
    # spending (1 - rate) of income needs (1 - rate) / withdrawal invested; each year adds rate
    return years_to((1 - rate) / withdrawal, 0.0, rate, real_return)
