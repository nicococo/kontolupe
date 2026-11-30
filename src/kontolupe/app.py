"""Kontolupe: a private look at your bank account, built from the CSV exports in a folder.

Start it with `uv run kontolupe` (reads ./data) or `uv run kontolupe --data path/to/folder`. Started without
a folder, as on Streamlit Community Cloud, it keeps files and edits in the session's memory only.
"""

from __future__ import annotations

import argparse
import html
import os
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from kontolupe import analysis as A
from kontolupe import charts as C
from kontolupe.anomalies import detect
from kontolupe.categorize import categorize, load_rules
from kontolupe.edits import Edits, all_categories, apply
from kontolupe.parse import (Balance, Mapping, latest_balances, load_directory, load_files, map_columns, read_statement, sniff,
                             to_kontolupe_csv, with_keys)

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE / "rules.toml"

st.set_page_config(page_title="Kontolupe", page_icon="🔍", layout="wide", initial_sidebar_state="auto")


def data_dir() -> Path | None:
    """The data folder, or None when started without one: then nothing is written to disk."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=os.environ.get("KONTOLUPE_DATA"))
    args, _ = parser.parse_known_args()
    return Path(args.data).expanduser().resolve() if args.data else None


def shown(path: Path) -> str:
    """A path as short as it can be: relative to where Kontolupe was started, or from your home folder."""
    for base, prefix in ((Path.cwd(), ""), (Path.home(), "~/")):
        try:
            return prefix + str(path.relative_to(base))
        except ValueError:
            continue
    return str(path)


def rules_file(directory: Path) -> Path:
    """Your own rules.toml in the data folder, if you made one, else the defaults that ship with the app."""
    own = directory / "rules.toml"
    return own if own.exists() else DEFAULT_RULES


def signature(directory: Path) -> tuple:
    files = sorted(directory.glob("*.csv"))
    return tuple((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files) + (rules_file(directory).stat().st_mtime_ns,)


@st.cache_data(show_spinner=False)
def load(directory: str, files: tuple):
    """Cached per folder and per state of its files: a new or changed export loads afresh."""
    return prepare(load_directory(Path(directory)), rules_file(Path(directory)))


def prepare(loaded: tuple, rules_path: Path):
    data, balances, problems = loaded
    rules = load_rules(rules_path)
    if len(data):
        data = categorize(data, rules)
    return data, latest_balances(balances), problems, rules


def tokens() -> C.Tokens:
    theme = getattr(getattr(st.context, "theme", None), "type", None)
    return C.DARK if theme == "dark" else C.LIGHT


def inject_style(t: C.Tokens) -> None:
    dark = t is C.DARK
    css = (HERE / "style.css").read_text()
    variables = f"""
    :root {{
      --kb-page: {t.page}; --kb-ink: {t.ink}; --kb-ink-2: {t.ink_2}; --kb-muted: {t.muted};
      --kb-grid: {t.grid}; --kb-baseline: {t.baseline};
      --kb-income-text: {"#6aa6ee" if dark else "#1f63b8"}; --kb-spending-text: {"#ef8456" if dark else "#c4501f"};
    }}"""
    st.html(f"<style>{variables}\n{css}</style>")


def bold(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def pct(change: float) -> str:
    return f"{abs(change):.0%}"


def lead_in(period: A.Period) -> str:
    return {
        "last_month": f"In {period.title}", "last_week": "Last week", "d30": "Over the last 30 days",
        "d7": "Over the last 7 days", "this_month": "So far this month", "this_week": "So far this week",
        "month": f"In {period.title}",
    }.get(period.key, f"From {period.start:%-d %b} to {period.end:%-d %b}")


def hero(period: A.Period, now: A.Totals, typical: A.Totals | None, previous: A.Totals, has_previous: bool) -> str:
    spent = f'<span class="out">{A.eur(now.spending, 0)}</span>'
    income = f'<span class="in">{A.eur(now.income, 0)}</span>'
    headline = f"{lead_in(period)} you spent {spent}" + (f" and took in {income}." if now.income > 0 else ".")

    compare, basis = (typical, f"a typical {period.noun}") if typical else (previous, f"the {period.noun} before")
    sentences = []
    if (typical or has_previous) and compare.spending > 0:
        change = now.spending / compare.spending - 1
        if abs(change) < 0.03:
            sentences.append(f"That's about the same as {basis}.")
        else:
            sentences.append(f"That's {pct(change)} {'more' if change > 0 else 'less'} than {basis}.")
    if now.income > 0:
        if now.net >= 0:
            sentences.append(f"{A.eur(now.net, 0)} was left over, {now.savings_rate:.0%} of what came in.")
        else:
            sentences.append(f"{A.eur(-now.net, 0)} more went out than came in.")
    return headline, " ".join(sentences)


def figure(label: str, value: str, delta: str = "") -> str:
    return (f'<div class="kb-figure"><div class="label">{label}</div><div class="value">{value}</div>'
            f'<div class="delta">{delta or "&nbsp;"}</div></div>')


def delta_text(now: float, before: float, noun: str) -> str:
    if before <= 0:
        return ""
    if now == 0:
        return f"none, vs. {A.eur(before, 0)} the previous {noun}"
    change = now / before - 1
    if abs(change) < 0.005:
        return f"same as previous {noun}"
    return f"{'▲' if change > 0 else '▼'} {pct(change)} vs. previous {noun}"


# ---------------------------------------------------------------- page

def heading(title: str, sub: str = "", when: str | None = None) -> None:
    """Each view opens with the period it covers and one sentence answering its question."""
    when = period_line() if when is None else when
    st.html((f'<p class="kb-when">{html.escape(when)}</p>' if when else "")
            + f'<h1 class="kb-title">{title}</h1>' + (f'<p class="kb-sub">{sub}</p>' if sub else ""))


def period_line() -> str:
    span = f"{period.start:%-d %b} – {period.end:%-d %b %Y}"
    return span if period.key in ("last_month", "month", "custom") else f"{period.title}, {span}"


def tabs(labels: list[str], key: str) -> list:
    """Tabs that remember which one was open when you come back to a view. Only the open one is drawn."""
    if key not in st.session_state and f"keep_{key}" in st.session_state:
        st.session_state[key] = st.session_state[f"keep_{key}"]
    containers = st.tabs(labels, key=key, on_change="rerun")
    st.session_state[f"keep_{key}"] = st.session_state.get(key, labels[0])
    return containers


def clicked(event, field: str, memory: str):
    """The value a chart click picked, once: the chart keeps reporting its last click on every rerun."""
    points = (event or {}).get("selection", {}).get("points", [])
    value = points[0].get(field) if points else None
    if isinstance(value, list):
        value = value[-1]
    if value == st.session_state.get(memory):
        return None
    st.session_state[memory] = value
    return value


def out(value: float) -> str:
    return f'<span class="out">{A.eur(value, 0)}</span>'


t = tokens()
inject_style(t)
directory = data_dir()
ONLINE = directory is None
ONLINE_NOTE = ("In this online version, files you add and changes you make stay in this session's memory on the "
               "server only. Nothing is written to disk, nothing is shared with other visitors, and it's all gone "
               "when you close or reload the tab. To keep your data on your own computer, "
               '<a href="https://github.com/nicococo/kontolupe" target="_blank">run Kontolupe there</a>.')
if ONLINE:  # per session, and not in st.cache_data, which every session shares
    session_files: dict[str, bytes] = st.session_state.setdefault("files", {})
    state = tuple((name, hash(content)) for name, content in session_files.items())
    if st.session_state.get("loaded_state") != state:
        st.session_state["loaded"] = prepare(load_files(sorted(session_files.items())), DEFAULT_RULES)
        st.session_state["loaded_state"] = state
    data, balances, problems, rules = st.session_state["loaded"]
    edits = st.session_state.setdefault("edits", Edits(None))
    file_count = len(session_files)
else:
    directory.mkdir(parents=True, exist_ok=True)
    data, balances, problems, rules = load(str(directory), signature(directory))
    edits = Edits.load(directory / "edits.json")
    file_count = len(signature(directory)) - 1
if len(data):
    data = apply(data, rules, edits)
spending_order = rules.spending + [c for c in edits.categories if c not in rules.spending]
account_names = ", ".join(sorted({b.account_name for b in balances.values()})) or "Your accounts"

for p in problems:
    st.warning(p, icon="⚠️")



def overview() -> None:
    left, right = st.columns([5, 7], gap="large")
    with left:
        headline, sub = hero(period, now, typical, previous, has_previous)
        first_day = A.history_start(data)
        if period.start < first_day <= period.end:
            sub += f" Your exports start on {first_day:%-d %b}, so this only covers part of the period."
        st.html(f'<p class="kb-when">{html.escape(period_line())}</p>'
                f'<h1 class="kb-hero">{headline}</h1><p class="kb-sub">{html.escape(sub)}</p>')
        end_balance = history[history["date"].dt.date <= period.end].groupby("account")["balance"].last().sum() if len(history) else None
        noun = period.noun.split()[0] if period.key not in ("d30", "d7") else "period"
        figs = [
            figure("Spent", A.eur(now.spending, 0), delta_text(now.spending, previous.spending, noun) if has_previous else ""),
            figure("Came in", A.eur(now.income, 0), delta_text(now.income, previous.income, noun) if has_previous else ""),
            figure("Left over", A.eur(now.net, 0), f"{now.savings_rate:.0%} of income" if now.net >= 0 and now.savings_rate is not None else ""),
            figure(f"Balance on {min(period.end, today):%-d %b}", A.eur(end_balance, 0) if end_balance is not None else "–",
                   f"{len(balances)} account{'s' * (len(balances) != 1)}"),
        ]
        st.html(f'<div class="kb-figures">{"".join(figs)}</div>')

    with right:
        st.html('<p class="kb-when">Running result: everything in minus everything out</p>'
                f'<span class="kb-key"><i class="bar" style="background:{C._rgba(t.income, 0.45)}"></i>Ahead</span>'
                f'<span class="kb-key"><i class="bar" style="background:{C._rgba(t.spending, 0.45)}"></i>Behind</span>')
        st.plotly_chart(C.pnl(A.pnl(data, period), A.pnl_events(data, period), t), config=C.CONFIG, width="stretch")
        cushion = A.buffer(data, today)
        if cushion:
            need = A.lowest_point(data, period)
            this = (f" {period.title if period.key in ('last_month', 'month') else 'This period'} needed **{A.eur(need, 0)}**."
                    if period.start >= A.history_start(data) else "")
            text = (f"To never drop below zero, the median month needed **{A.eur(cushion.median, 0)}** in the account "
                    f"at its start, the worst one ({cushion.worst:%B %Y}) **{A.eur(cushion.max, 0)}**, "
                    f"across {len(cushion.needs)} full month{'s' * (len(cushion.needs) != 1)}.{this}")
            st.html(f'<p class="kb-cushion">{bold(html.escape(text))}</p>')
        notes = A.insights(data, period, cats, fixed)
        if notes:
            items = "".join(f"<li>{bold(html.escape(n))}</li>" for n in notes)
            st.html(f'<ul class="kb-notes">{items}</ul>')
        if open_anomalies:
            n = len(open_anomalies)
            st.page_link(PAGES["anomalies"], label=f"{n} thing{'s' * (n != 1)} in this period look{'s' * (n == 1)} out of the ordinary",
                         icon=":material/arrow_forward:")


def spending() -> None:
    spent = cats[cats["spent"] > 0]
    if spent.empty:
        heading("Nothing spent", "There's no spending in this period. Pick another one in the sidebar.")
        return
    top = spent.iloc[0]
    heading(f"Where {out(now.spending)} went",
            f"{html.escape(top['category'])} took the most: {A.eur(top['spent'], 0)}, "
            f"{top['spent'] / now.spending:.0%} of everything.")
    by_category, by_day = tabs(["By category", "Day by day"], "spending_tab")
    if by_category.open:
        with by_category:
            cl, cr = st.columns([5, 7], gap="large")
            with cl:
                st.html('<p class="kb-caption">Click a category to see its payments.</p>'
                        f'<span class="kb-key"><i class="bar" style="background:{t.spending}"></i>This period</span>'
                        + (f'<span class="kb-key"><i class="tick" style="background:{t.ink}"></i>Typical</span>'
                           if cats["typical"].sum() > 0 else ""))
                event = st.plotly_chart(C.categories(cats, t, None), config=C.CONFIG, width="stretch",
                                        on_select="rerun", selection_mode="points", key="category_chart")
                category = clicked(event, "y", "last_click")
                if category:
                    st.session_state["category"] = category
                    st.switch_page(PAGES["transactions"])
            with cr:
                st.html('<p class="kb-caption">Each category broken down by merchant</p>')
                st.plotly_chart(C.treemap(current[current["kind"] == "spending"], spending_order, t),
                                config=C.CONFIG, width="stretch")
    if by_day.open:
        with by_day:
            dl, dr = st.columns([7, 5], gap="large")
            with dl:
                st.html('<p class="kb-caption">Spending per day. Hover a bar for the payments behind it.</p>')
                st.plotly_chart(C.daily(current[current["kind"] == "spending"], period, t), config=C.CONFIG, width="stretch")
            with dr:
                pace_now, pace_typical = A.pace(data, period)
                st.html('<p class="kb-caption">Spending added up as the period went on</p>'
                        f'<span class="kb-key"><i style="background:{t.spending}"></i>This period</span>'
                        + (f'<span class="kb-key"><i style="background:{t.muted}"></i>Typical, shaded across the middle half '
                           f'of the last {len(A.baseline_periods(data, period))} periods</span>' if pace_typical is not None else ""))
                st.plotly_chart(C.pace(pace_now, pace_typical, period, t), config=C.CONFIG, width="stretch")


def fixed_costs() -> None:
    if not fixed:
        heading("Nothing recurring yet", "This needs at least three payments to the same place, so add a few months of exports.", "")
        return
    active = [r for r in fixed if r.active]
    monthly_fixed = sum(r.yearly_cost for r in active) / 12
    stopped = len(fixed) - len(active)
    heading(f"{out(monthly_fixed)} a month is spoken for",
            f"That's before you buy anything: {A.eur(monthly_fixed * 12, 0)} a year across {len(active)} payments "
            "that repeat at a steady rhythm, found automatically."
            + (f" {stopped} greyed out at the bottom look like they've stopped." if stopped else ""),
            "Everything in your exports")
    rows = []
    for r in sorted(fixed, key=lambda r: (not r.active, -r.yearly_cost)):
        flag = ""
        if r.changed:
            flag = f'<span class="kb-flag">{"▲ price up" if r.last > r.typical else "▼ price down"} to {A.eur(r.last)}</span>'
        nxt = r.next_date.strftime("%-d %b") if r.active else "stopped?"
        rows.append(
            f'<tr class="{"" if r.active else "inactive"}"><td class="name">{html.escape(r.merchant)}{flag}</td>'
            f'<td>{html.escape(r.category)}</td><td>{r.cadence}</td><td class="num">{A.eur(r.typical)}</td>'
            f'<td class="num">{A.eur(r.yearly_cost, 0)}</td><td>{r.last_date:%-d %b %Y}</td><td>{nxt}</td></tr>'
        )
    st.html('<div class="kb-scroll"><table class="kb-fixed"><thead><tr><th>Payment</th><th>Category</th><th>Rhythm</th>'
            '<th class="num">Usually</th><th class="num">Per year</th><th>Last paid</th><th>Next expected</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def long_view() -> None:
    spread = A.spending_by_month(data, today)
    span = f'{data["date"].min():%-d %b %Y} – {data["date"].max():%-d %b %Y}'
    if len(spread):
        heading(f"A typical month costs {out(spread['spending'].median())}",
                f"That's the median across {len(spread)} full months. "
                "The highlighted month is the one picked in the sidebar.", span)
    else:
        heading("Your history", "Add a few months of exports to compare them.", span)
    months_tab, spread_tab, balance_tab, rhythm_tab = tabs(
        ["Income & spending", "Monthly spread", "Balance", "Weekday rhythm"], "long_tab")
    if months_tab.open:
        with months_tab:
            months = A.monthly(data)
            st.html('<p class="kb-caption">Income and spending per month. Click a month to open it.</p>')
            event = st.plotly_chart(C.monthly(months, period, t), config=C.CONFIG, width="stretch",
                                    on_select="rerun", selection_mode="points", key="month_chart")
            index = clicked(event, "point_index", "last_month_click")
            if index is not None:
                open_month(months["month"].iloc[index].date())
    if spread_tab.open:
        with spread_tab:
            if spread.empty:
                st.caption("Needs at least one full month of exports.")
            else:
                sl, sr = st.columns([7, 5], gap="large")
                with sl:
                    st.html('<p class="kb-caption">Each dot is a month, the box spans the middle half and its line is the '
                            'median. Click a dot to open that month.</p>')
                    event = st.plotly_chart(C.spread(spread, period, t), config=C.CONFIG, width="stretch",
                                            on_select="rerun", selection_mode="points", key="spread_chart")
                    month = clicked(event, "customdata", "last_spread_click")
                    if month:
                        open_month(date.fromisoformat(month))
                with sr:
                    st.html(year_table(spread))
    if balance_tab.open:
        with balance_tab:
            st.html('<p class="kb-caption">Account balance, worked back from the latest statement</p>')
            if len(history):
                st.plotly_chart(C.balance(history, period, t), config=C.CONFIG, width="stretch")
            else:
                st.caption("Your exports carry no statement balance to work back from.")
    if rhythm_tab.open:
        with rhythm_tab:
            st.html('<p class="kb-caption">Spending per day over the last 26 weeks</p>')
            st.plotly_chart(C.heatmap(A.weekday_profile(data, 26, today), t), config=C.CONFIG, width="stretch")


def year_table(spread: pd.DataFrame) -> str:
    rows = []
    for year, months in spread.groupby("year"):
        peak = months.loc[months["spending"].idxmax()]
        n = len(months)
        rows.append(f'<tr><td class="name">{year}</td><td class="num">{A.eur(months["spending"].sum(), 0)}'
                    f'{f"<small>{n} months</small>" if n < 12 else ""}</td>'
                    f'<td class="num">{A.eur(months["spending"].median(), 0)}</td>'
                    f'<td>{peak["month"]:%b} <span class="kb-dim">{A.eur(peak["spending"], 0)}</span></td></tr>')
    return ('<table class="kb-fixed kb-years"><thead><tr><th>Year</th><th class="num">Spent</th>'
            '<th class="num">Median month</th><th>Priciest month</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def open_month(first: date) -> None:
    st.session_state["pending_month"] = first
    st.switch_page(PAGES["overview"])


def transactions() -> None:
    selected = st.session_state.get("category")
    uncategorised = int((current["category"] == "Uncategorised").sum())
    heading(f"{len(current)} payments", "Change a category or a merchant's name right in the table. "
            + ("Changes are kept for this session only." if ONLINE else
               "Changes are saved to <code>edits.json</code> next to your CSV files.")
            + (f" {uncategorised} in this period still need a category." if uncategorised else ""))
    query = st.text_input("Search", placeholder="Search merchant or purpose", label_visibility="collapsed",
                          icon=":material/search:")
    categories_all = all_categories(rules, edits)

    def matches(frame: pd.DataFrame) -> pd.Series:
        needle = query.lower()
        return (frame["merchant"] + " " + frame["counterparty"] + " " + frame["purpose"]).str.lower().str.contains(needle, regex=False)

    def saved() -> None:
        edits.save()
        st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
        st.toast("Saved for this session" if ONLINE else "Saved to edits.json")
        st.rerun()

    version = st.session_state.get("edit_version", 0)
    pay_tab, merchant_tab, category_tab = tabs(["Payments", "Merchants", "Categories"], "tx_tab")

    if pay_tab.open:
        with pay_tab:
            cat_options = [c for c in categories_all if c in set(current["category"])]
            chosen = st.pills("Category", cat_options, default=selected if selected in cat_options else None,
                              key=f"pills_{selected}", label_visibility="collapsed")
            if chosen != selected:
                st.session_state["category"] = chosen
                st.rerun()
            table = current
            if selected:
                table = table[table["category"] == selected]
            if query:
                table = table[matches(table)]
            st.html(f'<p class="kb-caption">{len(table)} payments{f" in {html.escape(selected)}" if selected else ""}, '
                    f'{A.eur(table["amount"].sum())} in total. A ✎ marks a category you changed.</p>')
            shown = table[["id", "merchant_key", "merchant_category", "date", "merchant", "category", "amount", "purpose", "edited"]]
            shown = shown.assign(edited=shown["edited"].map({True: "✎", False: ""})).reset_index(drop=True)
            options_here = categories_all + sorted(set(shown["category"]) - set(categories_all))
            pay_key = f"payments_{version}"
            st.data_editor(
                shown.style.format({"amount": A.eur}).map(
                    lambda v: f"color: {'#6aa6ee' if t is C.DARK else '#1f63b8'}" if v > 0 else "", subset=["amount"]),
                key=pay_key, hide_index=True, width="stretch", height=min(42 + 35 * len(shown), 620),
                column_order=["date", "merchant", "category", "edited", "amount", "purpose"],
                disabled=["date", "amount", "purpose", "edited"],
                column_config={
                    "date": st.column_config.DateColumn("Date", format="DD.MM.YYYY", width="small"),
                    "merchant": st.column_config.TextColumn("Merchant", width="medium", help="Renames this merchant everywhere"),
                    "category": st.column_config.SelectboxColumn("Category", options=options_here, width="medium", required=True,
                                                                 help="Changes this one payment"),
                    "edited": st.column_config.TextColumn("", width=36),
                    "amount": st.column_config.NumberColumn("Amount", width="small"),
                    "purpose": st.column_config.TextColumn("Purpose", width="large"),
                },
            )
            changes = st.session_state.get(pay_key, {}).get("edited_rows", {})
            if changes:
                for index, change in changes.items():
                    row = shown.iloc[int(index)]
                    if "category" in change:
                        edits.set_transaction_category(row["id"], change["category"], row["merchant_category"])
                    if "merchant" in change:
                        edits.set_merchant(row["merchant_key"], name=change["merchant"])
                saved()

    if merchant_tab.open:
        with merchant_tab:
            everyone = data[data["kind"].notna()]
            if query:
                everyone = everyone[matches(everyone)]
            merchants = (
                everyone.groupby("merchant_key")
                .agg(name=("merchant", "first"), category=("merchant_category", lambda c: c.mode().iat[0]),
                     payments=("amount", "size"), total=("amount", "sum"), last=("date", "max"))
                .reset_index()
                .sort_values("total", key=lambda v: v.abs(), ascending=False)
                .reset_index(drop=True)
            )
            st.html(f'<p class="kb-caption">{len(merchants)} merchants across all your exports. Setting a category here '
                    'applies it to every payment to that merchant, unless you changed a single payment yourself.</p>')
            merchant_key = f"merchants_{version}"
            st.data_editor(
                merchants.style.format({"total": A.eur}),
                key=merchant_key, hide_index=True, width="stretch", height=min(42 + 35 * len(merchants), 620),
                column_order=["name", "category", "payments", "total", "last", "merchant_key"],
                disabled=["payments", "total", "last", "merchant_key"],
                column_config={
                    "name": st.column_config.TextColumn("Name", width="medium"),
                    "category": st.column_config.SelectboxColumn(
                        "Category", options=categories_all + sorted(set(merchants["category"]) - set(categories_all)),
                        width="medium", required=True),
                    "payments": st.column_config.NumberColumn("Payments", width="small"),
                    "total": st.column_config.NumberColumn("Total", width="small"),
                    "last": st.column_config.DateColumn("Last", format="DD.MM.YYYY", width="small"),
                    "merchant_key": st.column_config.TextColumn("As the bank calls it", width="medium"),
                },
            )
            changes = st.session_state.get(merchant_key, {}).get("edited_rows", {})
            if changes:
                for index, change in changes.items():
                    row = merchants.iloc[int(index)]
                    edits.set_merchant(row["merchant_key"], name=change.get("name"), category=change.get("category"))
                saved()

    if category_tab.open:
        with category_tab:
            kinds = {c: "Spending" for c in spending_order} | {c: "Income" for c in rules.income} \
                | {c: "Not counted" for c in rules.excluded}
            counts = data["category"].value_counts()
            listing = pd.DataFrame({
                "category": categories_all,
                "kind": [kinds.get(c, "Spending") for c in categories_all],
                "payments": [int(counts.get(c, 0)) for c in categories_all],
                "source": ["You added it" if c in edits.categories else "rules.toml" for c in categories_all],
            })
            cl, cr = st.columns([7, 5], gap="large")
            with cl:
                st.html('<p class="kb-caption">Every category you can pick. "Not counted" payments, like transfers '
                        'between your own accounts, stay out of income and spending.</p>')
                st.dataframe(listing, hide_index=True, width="stretch", height=min(42 + 35 * len(listing), 620),
                             column_config={
                                 "category": st.column_config.TextColumn("Category"),
                                 "kind": st.column_config.TextColumn("Counts as"),
                                 "payments": st.column_config.NumberColumn("Payments"),
                                 "source": st.column_config.TextColumn("From"),
                             })
            with cr:
                with st.form("new_category", clear_on_submit=True, border=False):
                    new_category = st.text_input("Add a category", placeholder="e.g. Holidays",
                                                 help="New categories count as spending. Pick them in the Payments or Merchants tab.")
                    if st.form_submit_button("Add category") and new_category:
                        if edits.add_category(new_category, rules):
                            saved()
                        else:
                            st.toast(f"{new_category.strip()} already exists")


def anomalies_view() -> None:
    n = len(open_anomalies)
    if n:
        heading(f"{n} thing{'s' * (n != 1)} look{'s' * (n == 1)} out of the ordinary",
                "Each one is compared with your own history: amounts a merchant doesn't usually charge, payments that "
                "came twice or didn't come at all, and what the bank flags itself.")
    else:
        heading("Nothing out of the ordinary",
                "Every payment in this period fits the pattern of your history."
                + (f" You marked {len(fine)} as fine." if fine else ""))
    st.html('<p class="kb-caption">Every payment in the period by size. Coloured dots are the ones listed below, '
            "an empty ring is a payment that was expected but didn't come.</p>")
    st.plotly_chart(C.anomalies(A.within(data, period), open_anomalies, period, t), config=C.CONFIG, width="stretch")

    todo, done = tabs([f"To check ({n})", f"Marked as fine ({len(fine)})"], "anomaly_tab")

    def toggle(anomaly_id: str, dismissed: bool) -> None:
        edits.set_dismissed(anomaly_id, dismissed)
        edits.save()
        st.toast("Marked as fine" if dismissed else "Back on the list")

    def listing(items: list, dismissed: bool) -> None:
        for a in items:
            row = st.columns([2.6, 8, 2], vertical_alignment="center", gap="medium")
            when = f"{a.date:%-d %b}" if a.date else period_line().split(",")[0]
            row[0].html(f'<div class="kb-alert-kind kb-alert-{a.kind}">{html.escape(a.label)}</div>'
                        f'<div class="kb-alert-when">{html.escape(when)}</div>')
            row[1].html(f'<p class="kb-alert">{bold(html.escape(a.text))}</p>')
            row[2].button("Back on the list" if dismissed else "Looks fine", key=f"{'undo' if dismissed else 'ok'}_{a.id}",
                          on_click=toggle, args=(a.id, not dismissed), width="stretch",
                          icon=":material/undo:" if dismissed else ":material/check:")
            st.html('<hr class="kb-rule">')

    if todo.open:
        with todo:
            if open_anomalies:
                listing(open_anomalies, False)
            else:
                st.caption("Nothing to check in this period.")
    if done.open:
        with done:
            if fine:
                listing(fine, True)
            else:
                st.caption("Anything you mark as fine shows up here, and won't be flagged again.")
    st.html('<details class="kb-how"><summary>What gets checked</summary><ul>'
            '<li><b>Unusual amount</b>: a merchant you’ve paid at least five times charges far outside its usual range. '
            'Amounts you’ve paid twice before count as normal.</li>'
            '<li><b>Large for its category</b>: a big payment to a merchant you rarely or never paid, compared with the rest of its category.</li>'
            '<li><b>Charged twice?</b>: the same amount to the same merchant within three days, unless that merchant does this regularly.</li>'
            '<li><b>Didn’t arrive</b>: a regular payment or regular income that’s overdue.</li>'
            '<li><b>New regular payment</b>: something that just repeated for the third time at a steady rhythm.</li>'
            '<li><b>Price change</b>: a flat recurring fee that changed.</li>'
            '<li><b>Category spike</b>: a category well above its typical total, when no single payment above explains it.</li>'
            '<li><b>Overdraft</b> and <b>Bank trouble</b>: the balance went below zero, or the booking mentions a returned debit, '
            'reminder, debt collection or overdraft interest.</li></ul></details>')


def guess_column(columns: list[str], *hints: str) -> int | None:
    for i, c in enumerate(columns):
        if any(h in c.lower() for h in hints):
            return i
    return None


def import_view() -> None:
    first_time = data.empty
    heading("Add your bank exports" if not first_time else "Welcome to Kontolupe",
            ("Drop the CSV files from your online banking here. " if not first_time else
             "Kontolupe shows where your money goes, from the CSV exports of your bank account. Drop your first file here to start. ")
            + ("" if ONLINE else
               f"Files are read on the computer running Kontolupe and saved to <code>{html.escape(shown(directory))}</code>. "
               "Nothing goes anywhere else."), "")
    if ONLINE:
        st.html(f'<p class="kb-file-facts">🔒 {ONLINE_NOTE}</p>')
    if demo_button("import_demo"):
        st.session_state["after_import"] = True
        st.rerun()
    with st.expander("How to export from DKB"):
        st.markdown("1. Log in to DKB online banking (in the browser, not the app).\n"
                    "2. Open your account and go to **Umsätze**.\n"
                    "3. Pick a period: as far back as you like, overlapping exports are fine.\n"
                    "4. Choose **Exportieren → CSV** and drop the file below.\n\n"
                    "Other banks work too: Kontolupe asks you once which column is which.")

    version = st.session_state.get("upload_version", 0)
    files = st.file_uploader("CSV exports", type=["csv", "txt"], accept_multiple_files=True,
                             key=f"upload_{version}", label_visibility="collapsed")
    known = set(data["id"]) if len(data) else set()
    ready: list[tuple[str, bytes]] = []
    for upload in files or []:
        raw = upload.getvalue()
        st.html(f'<p class="kb-file">{html.escape(upload.name)}</p>')
        try:
            statement = read_statement(raw, upload.name)
            frame, balance, layout = statement.frame, statement.balance, statement.format
            content = raw
        except ValueError:
            mapped = map_unknown(upload.name, raw)
            if mapped is None:
                continue
            frame, balance = mapped
            layout = "Your column mapping"
            content = to_kontolupe_csv(frame, balance).encode("utf-8")
        if frame.empty:
            st.caption("No payments in this file.")
            continue
        ids = with_keys(frame)
        ids = ids["key"] + "-" + ids["occurrence"].astype(str)
        new = int((~ids.isin(known)).sum())
        account = frame["account"].iloc[0]
        owner = html.escape(frame["account_name"].iloc[0])
        facts = [layout, owner if account == frame["account_name"].iloc[0] else f"{owner} …{html.escape(str(account)[-4:])}",
                 f'{frame["date"].min():%-d %b %Y} – {frame["date"].max():%-d %b %Y}', f"{len(frame)} payments"]
        if balance:
            facts.append(f"balance {A.eur(balance.amount)} on {balance.as_of:%-d %b %Y}")
        status = (f"<b>{new} new</b>, {len(frame) - new} already in your data" if new and new < len(frame) else
                  "<b>All new</b>" if new else "<b>Nothing new</b>: every payment is already in your data")
        st.html(f'<p class="kb-file-facts">{", ".join(facts)}. {status}.</p>')
        st.dataframe(frame[["date", "counterparty", "purpose", "amount"]].head(6).style.format({"amount": A.eur}),
                     hide_index=True, width="stretch",
                     column_config={"date": st.column_config.DateColumn("Date", format="DD.MM.YYYY", width="small"),
                                    "counterparty": "Counterparty", "purpose": "Purpose",
                                    "amount": st.column_config.TextColumn("Amount", width="small")})
        if new:
            name = upload.name if layout != "Your column mapping" else f"{Path(upload.name).stem}.kontolupe.csv"
            ready.append((name, content))

    if files:
        if ready:
            n = len(ready)
            if st.button(f"Add {n} file{'s' * (n != 1)} to your data", type="primary", icon=":material/add:"):
                for name, content in ready:
                    add_file(name, content)
                st.session_state["upload_version"] = version + 1
                st.toast(f"Added {n} file{'s' * (n != 1)}")
                st.session_state["after_import"] = True
                st.rerun()  # reload the data, then show the overview
        else:
            st.caption("Nothing to add: these files hold no payments you don't already have.")

    saved = sorted(session_files.items()) if ONLINE else [(path.name, path) for path in sorted(directory.glob("*.csv"))]
    if saved:
        st.html('<p class="kb-when" style="margin-top:2.2rem">Your files</p>')
        for name, source in saved:
            try:
                statement = read_statement(source, name)
                f = statement.frame
                text = (f'{statement.format}, {html.escape(str(f["account_name"].iloc[0]))}, '
                        f'{f["date"].min():%-d %b %Y} – {f["date"].max():%-d %b %Y}, {len(f)} payments'
                        if len(f) else f"{statement.format}, no payments")
            except ValueError:
                text = "Kontolupe can't read this one. Remove it and add it again above to match up its columns."
            row = st.columns([9, 2], vertical_alignment="center")
            row[0].html(f'<p class="kb-file">{html.escape(name)}</p><p class="kb-file-facts">{text}</p>')
            with row[1].popover("Remove", icon=":material/delete:", width="stretch"):
                st.write(f"Remove **{name}** from this session?" if ONLINE else
                         f"Move **{name}** out of your data? It goes to the `removed` folder next to it, "
                         "so you can put it back.")
                if st.button("Remove file", key=f"remove_{name}", type="primary"):
                    if ONLINE:
                        del session_files[name]
                    else:
                        (directory / "removed").mkdir(exist_ok=True)
                        source.rename(directory / "removed" / name)
                    st.rerun()


def demo_button(key: str, **kwargs) -> bool:
    """Add a made-up household, with a new account number each time, marked "(Demo)" so it's easy to spot."""
    if not st.button("Add a demo account with generated content", key=key, icon=":material/science:",
                     help="Made-up payments for an invented household. Add several to try more accounts; "
                          "remove one on the Import page.", **kwargs):
        return False
    from kontolupe.demo import demo_files
    for name, text in demo_files().items():
        add_file(name, text.encode("utf-8"))
    return True


def add_file(name: str, content: bytes) -> None:
    """Keep an export under its own name, or a numbered one if a different file already has it."""
    def taken(candidate: str) -> bytes | None:
        if ONLINE:
            return session_files.get(candidate)
        target = directory / candidate
        return target.read_bytes() if target.exists() else None

    target, stem, k = name, Path(name).stem, 2
    while taken(target) not in (None, content):
        target = f"{stem}-{k}.csv"
        k += 1
    if ONLINE:
        session_files[target] = content
    else:
        (directory / target).write_bytes(content)


def map_unknown(name: str, raw: bytes) -> tuple[pd.DataFrame, Balance | None] | None:
    """Another bank's export: say once which column is which, and it's saved as a Kontolupe CSV."""
    from kontolupe.parse import decode
    text = decode(raw)
    try:
        guess = sniff(text)
    except ValueError as exc:
        st.error(f"{exc} Is this a CSV export of your account?")
        return None
    cols = guess.columns
    st.html('<p class="kb-file-facts">Kontolupe doesn’t know this layout yet. Say which column is which, '
            "and it’s saved in a form Kontolupe always reads.</p>")
    a, b, c, d = st.columns(4)
    key = f"map_{name}"
    date_col = a.selectbox("Date", cols, index=guess_column(cols, "buchung", "datum", "date"), key=f"{key}_date")
    amount_col = b.selectbox("Amount", cols, index=guess_column(cols, "betrag", "amount", "umsatz", "wert"), key=f"{key}_amount")
    who_col = c.selectbox("Counterparty", cols, index=guess_column(cols, "empf", "auftrag", "name", "payee", "zahlungs"),
                          key=f"{key}_who")
    what_col = d.selectbox("Purpose", [None, *cols], format_func=lambda x: x or "None",
                           index=(guess_column(cols, "zweck", "beschreibung", "purpose", "text", "memo") or -1) + 1,
                           key=f"{key}_what")
    e, f, g, h = st.columns(4)
    account_name = e.text_input("Account name", value=Path(name).stem.replace("_", " ").replace("-", " ").title(),
                                key=f"{key}_name")
    iban = f.text_input("IBAN (optional)", key=f"{key}_iban", help="Tells accounts apart if you add several")
    known_balance = g.number_input("Balance (optional)", value=None, step=0.01, format="%.2f", key=f"{key}_bal",
                                   help="Your balance on the given date, for the balance chart")
    balance_day = h.date_input("on", value=None, format="DD.MM.YYYY", key=f"{key}_balday")
    if not (date_col and amount_col and who_col):
        st.caption("Pick the date, amount and counterparty columns to continue.")
        return None
    mapping = Mapping(date=date_col, amount=amount_col, counterparty=who_col, purpose=what_col,
                      account=iban.replace(" ", ""), account_name=account_name.strip() or "Account")
    try:
        frame = map_columns(text, guess, mapping, name)
    except ValueError as exc:
        st.error(f"That doesn't fit: {exc}. Check the date and amount columns.")
        return None
    balance = None
    if known_balance is not None and balance_day:
        account = mapping.account or mapping.account_name
        balance = Balance(account, mapping.account_name, balance_day, float(known_balance))
    return frame, balance


PAGES = {
    "overview": st.Page(overview, title="Overview", icon=":material/insights:", default=True),
    "spending": st.Page(spending, title="Spending", icon=":material/donut_small:", url_path="spending"),
    "fixed": st.Page(fixed_costs, title="Fixed costs", icon=":material/event_repeat:", url_path="fixed-costs"),
    "long": st.Page(long_view, title="Long view", icon=":material/timeline:", url_path="long-view"),
    "anomalies": st.Page(anomalies_view, title="Anomalies", icon=":material/notification_important:", url_path="anomalies"),
    "transactions": st.Page(transactions, title="Transactions", icon=":material/receipt_long:", url_path="transactions"),
    "import": st.Page(import_view, title="Import", icon=":material/upload_file:", url_path="import"),
}

if data.empty:  # nothing to show yet: the Import page is the way in
    with st.sidebar:
        st.html(f'<div class="kb-brand"><b>Kontolupe</b><span>No accounts yet</span></div>')
    st.navigation([PAGES["import"]], position="hidden").run()
    st.stop()

page = st.navigation(list(PAGES.values()), position="hidden")
if st.session_state.pop("after_import", False):
    st.switch_page(PAGES["overview"])

# --- sidebar: where you are, which period, which accounts, and what the data covers
today = date.today()
options = A.periods(today)
keys = ["last_month", "this_month", "last_week", "this_week", "d30", "d7", "month", "custom"]
labels = {k: options[k].label for k in options} | {"month": "Pick a month", "custom": "Custom"}
months_available = A.months_with_data(data)

# a click on a month asks for that month; apply it before the period chips are drawn
if "pending_month" in st.session_state:
    st.session_state["period"] = "month"
    st.session_state["focus_month"] = st.session_state.pop("pending_month")
# open on last month, unless the exports don't reach back that far yet
default = "last_month" if len(A.within(data, options["last_month"])) else "d30"
if st.session_state.get("period") not in keys:
    st.session_state["period"] = default

with st.sidebar:
    st.html(f'<div class="kb-brand"><b>Kontolupe</b><span>{html.escape(account_names)}</span></div>')
    links = st.container()

    st.html('<p class="kb-side-label">Period</p>')
    choice = st.pills("Period", keys, format_func=labels.get, key="period", required=True,
                      label_visibility="collapsed") or default
    if choice == "month":
        if st.session_state.get("focus_month") not in months_available:
            st.session_state["focus_month"] = next((m for m in months_available if m <= options["last_month"].start),
                                                   months_available[-1])

        def step(delta: int) -> None:
            i = months_available.index(st.session_state["focus_month"]) - delta
            st.session_state["focus_month"] = months_available[min(max(i, 0), len(months_available) - 1)]

        at = months_available.index(st.session_state["focus_month"])
        nav = st.columns([1, 3, 1], vertical_alignment="center", gap="small")
        nav[0].button("", icon=":material/chevron_left:", help="Previous month", on_click=step, args=(-1,),
                      disabled=at == len(months_available) - 1, width="stretch")
        nav[1].selectbox("Month", months_available, key="focus_month", format_func=lambda m: m.strftime("%b %Y"),
                         label_visibility="collapsed")
        nav[2].button("", icon=":material/chevron_right:", help="Next month", on_click=step, args=(1,),
                      disabled=at == 0, width="stretch")
        period = A.month_period(st.session_state["focus_month"])
    elif choice == "custom":
        first, last = data["date"].min().date(), max(data["date"].max().date(), today)
        picked_range = st.date_input("Custom range", value=(max(first, today - timedelta(days=89)), today),
                                     min_value=first, max_value=last, format="DD.MM.YYYY", label_visibility="collapsed")
        if not (isinstance(picked_range, tuple) and len(picked_range) == 2):
            st.caption("Pick an end date too.")
            st.stop()
        period = A.custom_period(*picked_range)
    else:
        period = options[choice]

    # by account number, so two accounts both called "Girokonto" stay apart; none picked means all of them
    labels = A.account_labels(dict(zip(data["account"], data["account_name"])))
    if len(labels) > 1:
        st.html('<p class="kb-side-label">Accounts</p>')
        picked = st.multiselect("Accounts", sorted(labels, key=labels.get), format_func=labels.get,
                                label_visibility="collapsed", placeholder="All accounts combined")
        if picked:
            data = data[data["account"].isin(picked)]
            balances = {k: v for k, v in balances.items() if k in picked}

    if demo_button("side_demo", width="stretch"):
        st.rerun()

    files = file_count
    uncategorised = int((data["category"] == "Uncategorised").sum())
    st.html(f'<p class="kb-side-foot">{len(data):,} payments from {files} file{"s" * (files != 1)}, '.replace(",", ".")
            + f'{data["date"].min():%-d %b %Y} to {data["date"].max():%-d %b %Y}. '
            + (f"{uncategorised} still uncategorised. " if uncategorised else "")
            + ("Kept in this session's memory only, never on disk.</p>" if ONLINE else
               f'Kept in <code>{html.escape(shown(directory))}</code>.</p>'))

current = A.within(data, period)
now = A.totals(current)
previous_period = period.shift(1)
previous = A.totals(A.within(data, previous_period))
has_previous = previous_period.start >= A.history_start(data)
typical = A.typical_totals(data, period)
history = A.balance_history(data, balances)
cats = A.by_category(data, period, spending_order)
fixed = A.recurring(data, today)
found = detect(data, period, today, history, cats)
open_anomalies = [a for a in found if a.id not in edits.dismissed]
fine = [a for a in found if a.id in edits.dismissed]

with links:
    for key, p in PAGES.items():
        label = f"{p.title} ({len(open_anomalies)})" if key == "anomalies" and open_anomalies else None
        st.page_link(p, label=label, width="stretch")

page.run()
