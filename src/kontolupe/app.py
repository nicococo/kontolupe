"""Kontolupe: a private look at your bank account, built from the CSV exports in a folder.

Start it with `uv run kontolupe` (reads ./data) or `uv run kontolupe --data path/to/folder`. Started without
a folder, as on Streamlit Community Cloud, it keeps files and edits in the session's memory only.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import secrets
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from kontolupe import analysis as A
from kontolupe import charts as C
from kontolupe import suggest as S
from kontolupe.anomalies import detect
from kontolupe.categorize import categorize, load_rules
from kontolupe.edits import Edits, all_categories, apply
from kontolupe.i18n import (LANGUAGES, category, day, language, month, month_name, month_short, number, pct, set_language,
                            span, stored, t, tn)
from kontolupe.parse import (Balance, Bank, Mapping, latest_balances, load_banks, load_directory, load_files, map_columns,
                             read_statement, sniff, to_kontolupe_csv, with_keys)

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE / "rules.toml"
BANKS_FILE = HERE / "banks.toml"

st.set_page_config(page_title="Kontolupe", page_icon="🔍", layout="wide", initial_sidebar_state="auto")


def first_language() -> str:
    """?lang=de in the link, else the browser's language."""
    asked = st.query_params.get("lang")
    if asked in LANGUAGES:
        return asked
    return "de" if str(getattr(st.context, "locale", "") or "").lower().startswith("de") else "en"


# set before anything is read: category names come out of the rules in the reader's language. Kept apart from the
# switch's own state, which Streamlit forgets on a run that doesn't draw it, e.g. right after a page switch
st.session_state.setdefault("language", first_language())
set_language(st.session_state["language"])
if st.query_params.get("lang") != language():  # in the link too, so a shared or reloaded page keeps it
    st.query_params["lang"] = language()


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


def bank_layouts(directory: Path | None) -> list[Bank]:
    """The layouts in banks.toml, after your own from the data folder, if you made one."""
    return load_banks(*([directory / "banks.toml"] if directory else []), BANKS_FILE)


def signature(directory: Path) -> tuple:
    files = sorted(directory.glob("*.csv"))
    own = directory / "banks.toml"
    return (tuple((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files)
            + (rules_file(directory).stat().st_mtime_ns, own.stat().st_mtime_ns if own.exists() else 0))


@st.cache_data(show_spinner=False)
def load(directory: str, files: tuple, lang: str):
    """Cached per folder, per state of its files and per language: a new or changed export loads afresh."""
    return prepare(load_directory(Path(directory), bank_layouts(Path(directory))), rules_file(Path(directory)))


def prepare(loaded: tuple, rules_path: Path):
    data, balances, problems = loaded
    rules = load_rules(rules_path)
    if len(data):
        data = categorize(data, rules)
    return data, latest_balances(balances), problems, rules


def tokens() -> C.Tokens:
    theme = getattr(getattr(st.context, "theme", None), "type", None)
    return C.DARK if theme == "dark" else C.LIGHT


def inject_style(ink: C.Tokens) -> None:
    dark = ink is C.DARK
    css = (HERE / "style.css").read_text()
    variables = f"""
    :root {{
      --kb-page: {ink.page}; --kb-ink: {ink.ink}; --kb-ink-2: {ink.ink_2}; --kb-muted: {ink.muted};
      --kb-grid: {ink.grid}; --kb-baseline: {ink.baseline};
      --kb-income-text: {"#6aa6ee" if dark else "#1f63b8"}; --kb-spending-text: {"#ef8456" if dark else "#c4501f"};
    }}"""
    st.html(f"<style>{variables}\n{css}</style>")


def bold(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def lead_in(period: A.Period) -> str:
    return {
        "last_month": t("In {month}", month=period.title), "last_week": t("Last week"), "d30": t("Over the last 30 days"),
        "d7": t("Over the last 7 days"), "this_month": t("So far this month"), "this_week": t("So far this week"),
        "month": t("In {month}", month=period.title),
    }.get(period.key, t("From {start} to {end}", start=day(period.start), end=day(period.end)))


def hero(period: A.Period, now: A.Totals, typical: A.Totals | None, previous: A.Totals, has_previous: bool) -> str:
    spent = f'<span class="out">{A.eur(now.spending, 0)}</span>'
    income = f'<span class="in">{A.eur(now.income, 0)}</span>'
    headline = (t("{lead_in} you spent {spent} and took in {income}.", lead_in=lead_in(period), spent=spent, income=income)
                if now.income > 0 else t("{lead_in} you spent {spent}.", lead_in=lead_in(period), spent=spent))

    compare, basis = (typical, period.typical_phrase) if typical else (previous, period.before_phrase)
    sentences = []
    if (typical or has_previous) and compare.spending > 0:
        change = now.spending / compare.spending - 1
        if abs(change) < 0.03:
            sentences.append(t("That's about the same as {basis}.", basis=basis))
        elif change > 0:
            sentences.append(t("That's {change} more than {basis}.", change=pct(change), basis=basis))
        else:
            sentences.append(t("That's {change} less than {basis}.", change=pct(-change), basis=basis))
    if now.income > 0:
        if now.net >= 0:
            sentences.append(t("{net} was left over, {rate} of what came in.", net=A.eur(now.net, 0), rate=pct(now.savings_rate)))
        else:
            sentences.append(t("{net} more went out than came in.", net=A.eur(-now.net, 0)))
    return headline, " ".join(sentences)


def figure(label: str, value: str, delta: str = "") -> str:
    return (f'<div class="kb-figure"><div class="label">{label}</div><div class="value">{value}</div>'
            f'<div class="delta">{delta or "&nbsp;"}</div></div>')


def delta_text(now: float, before: float, previous: str) -> str:
    """The change under a figure; `previous` is e.g. 'previous month'."""
    if before <= 0:
        return ""
    if now == 0:
        return t("none, vs. {amount} in the {previous}", amount=A.eur(before, 0), previous=previous)
    change = now / before - 1
    if abs(change) < 0.005:
        return t("same as {previous}", previous=previous)
    return t("{arrow} {change} vs. {previous}", arrow="▲" if change > 0 else "▼", change=pct(abs(change)), previous=previous)


# ---------------------------------------------------------------- page

def heading(title: str, sub: str = "", when: str | None = None) -> None:
    """Each view opens with the period it covers and one sentence answering its question."""
    when = period_line() if when is None else when
    st.html((f'<p class="kb-when">{html.escape(when)}</p>' if when else "")
            + f'<h1 class="kb-title">{title}</h1>' + (f'<p class="kb-sub">{sub}</p>' if sub else ""))


def period_line() -> str:
    dates = span(period.start, period.end)
    return dates if period.key in ("last_month", "month", "custom") else f"{period.title}, {dates}"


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


ink = tokens()
inject_style(ink)
directory = data_dir()
ONLINE = directory is None
banks = bank_layouts(directory)
FAQ = t("https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.md")  # the German one in German
if ONLINE:  # per session, and not in st.cache_data, which every session shares
    session_files: dict[str, bytes] = st.session_state.setdefault("files", {})
    state = (language(), *((name, hash(content)) for name, content in session_files.items()))
    if st.session_state.get("loaded_state") != state:
        st.session_state["loaded"] = prepare(load_files(sorted(session_files.items())), DEFAULT_RULES)
        st.session_state["loaded_state"] = state
    data, balances, problems, rules = st.session_state["loaded"]
    edits = st.session_state.setdefault("edits", Edits(None))
    file_count = len(session_files)
else:
    directory.mkdir(parents=True, exist_ok=True)
    data, balances, problems, rules = load(str(directory), signature(directory), language())
    edits = Edits.load(directory / "edits.json")
    file_count = len(list(directory.glob("*.csv")))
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
            sub += " " + t("Your exports start on {day}, so this only covers part of the period.", day=day(first_day))
        st.html(f'<p class="kb-when">{html.escape(period_line())}</p>'
                f'<h1 class="kb-hero">{headline}</h1><p class="kb-sub">{html.escape(sub)}</p>')
        end_balance = history[history["date"].dt.date <= period.end].groupby("account")["balance"].last().sum() if len(history) else None
        before = period.previous_phrase
        figs = [
            figure(t("Spent"), A.eur(now.spending, 0), delta_text(now.spending, previous.spending, before) if has_previous else ""),
            figure(t("Came in"), A.eur(now.income, 0), delta_text(now.income, previous.income, before) if has_previous else ""),
            figure(t("Left over"), A.eur(now.net, 0),
                   t("{rate} of income", rate=pct(now.savings_rate)) if now.net >= 0 and now.savings_rate is not None else ""),
            figure(t("Balance on {day}", day=day(min(period.end, today))), A.eur(end_balance, 0) if end_balance is not None else "–",
                   tn(len(balances), "{n} account", "{n} accounts")),
        ]
        st.html(f'<div class="kb-figures">{"".join(figs)}</div>')

    with right:
        st.html(f'<p class="kb-when">{t("Running result: everything in minus everything out")}</p>'
                f'<span class="kb-key"><i class="bar" style="background:{C._rgba(ink.income, 0.45)}"></i>{t("Ahead")}</span>'
                f'<span class="kb-key"><i class="bar" style="background:{C._rgba(ink.spending, 0.45)}"></i>{t("Behind")}</span>')
        st.plotly_chart(C.pnl(A.pnl(data, period), A.pnl_events(data, period), ink), config=C.CONFIG, width="stretch")
        cushion = A.buffer(data, today)
        if cushion:
            need = A.lowest_point(data, period)
            this = (" " + t("{period} needed **{amount}**.", amount=A.eur(need, 0),
                            period=period.title if period.key in ("last_month", "month") else t("This period"))
                    if period.start >= A.history_start(data) else "")
            text = tn(len(cushion.needs),
                      "To never drop below zero, the median month needed **{median}** in the account at its start, "
                      "the worst one ({worst}) **{max}**, across {n} full month.",
                      "To never drop below zero, the median month needed **{median}** in the account at its start, "
                      "the worst one ({worst}) **{max}**, across {n} full months.",
                      median=A.eur(cushion.median, 0), worst=month(cushion.worst), max=A.eur(cushion.max, 0)) + this
            st.html(f'<p class="kb-cushion">{bold(html.escape(text))}</p>')
        notes = A.insights(data, period, cats, fixed)
        if notes:
            items = "".join(f"<li>{bold(html.escape(n))}</li>" for n in notes)
            st.html(f'<ul class="kb-notes">{items}</ul>')
        if open_anomalies:
            n = len(open_anomalies)
            st.page_link(PAGES["anomalies"], icon=":material/arrow_forward:",
                         label=tn(n, "{n} thing in this period looks out of the ordinary",
                                  "{n} things in this period look out of the ordinary"))


def spending() -> None:
    spent = cats[cats["spent"] > 0]
    if spent.empty:
        heading(t("Nothing spent"), t("There's no spending in this period. Pick another one in the sidebar."))
        return
    top = spent.iloc[0]
    heading(t("Where {amount} went", amount=out(now.spending)),
            t("{category} took the most: {amount}, {share} of everything.", category=html.escape(top["category"]),
              amount=A.eur(top["spent"], 0), share=pct(top["spent"] / now.spending)))
    by_category, by_day = tabs([t("By category"), t("Day by day")], "spending_tab")
    if by_category.open:
        with by_category:
            cl, cr = st.columns([5, 7], gap="large")
            with cl:
                st.html(f'<p class="kb-caption">{t("Click a category to see its payments.")}</p>'
                        f'<span class="kb-key"><i class="bar" style="background:{ink.spending}"></i>{t("This period")}</span>'
                        + (f'<span class="kb-key"><i class="tick" style="background:{ink.ink}"></i>{t("Typical")}</span>'
                           if cats["typical"].sum() > 0 else ""))
                event = st.plotly_chart(C.categories(cats, ink, None), config=C.CONFIG, width="stretch",
                                        on_select="rerun", selection_mode="points", key="category_chart")
                category = clicked(event, "y", "last_click")
                if category:
                    st.session_state["category"] = category
                    st.switch_page(PAGES["transactions"])
            with cr:
                st.html(f'<p class="kb-caption">{t("Each category broken down by merchant")}</p>')
                st.plotly_chart(C.treemap(current[current["kind"] == "spending"], spending_order, ink),
                                config=C.CONFIG, width="stretch")
    if by_day.open:
        with by_day:
            dl, dr = st.columns([7, 5], gap="large")
            with dl:
                st.html(f'<p class="kb-caption">{t("Spending per day. Hover a bar for the payments behind it.")}</p>')
                st.plotly_chart(C.daily(current[current["kind"] == "spending"], period, ink), config=C.CONFIG, width="stretch")
            with dr:
                pace_now, pace_typical = A.pace(data, period)
                st.html(f'<p class="kb-caption">{t("Spending added up as the period went on")}</p>'
                        f'<span class="kb-key"><i style="background:{ink.spending}"></i>{t("This period")}</span>'
                        + (f'<span class="kb-key"><i style="background:{ink.muted}"></i>'
                           + t("Typical, shaded across the middle half of the last {n} periods",
                               n=len(A.baseline_periods(data, period))) + "</span>" if pace_typical is not None else ""))
                st.plotly_chart(C.pace(pace_now, pace_typical, period, ink), config=C.CONFIG, width="stretch")


def fixed_editor() -> None:
    """The fixed costs as a table you can change: edit a cell, delete a row to leave it out, add one at the bottom."""
    rhythms = {c: t(c) for c in A.PER_YEAR}  # stored -> shown
    rows = sorted(fixed, key=lambda r: (not r.active, -r.yearly_cost))

    def note(r: A.Recurring) -> str:
        if r.ident.startswith("manual:"):
            return t("added by you")
        if not r.active:
            return t("stopped?")
        if r.changed:
            return ("▲ " if r.last > r.typical else "▼ ") + A.eur(r.last)
        return t("changed by you") if r.ident in edits.fixed else ""

    table = pd.DataFrame({
        "ident": [r.ident for r in rows], "name": [r.merchant for r in rows], "category": [r.category for r in rows],
        "rhythm": [rhythms[r.cadence] for r in rows], "amount": [r.typical for r in rows],
        "yearly": [r.yearly_cost for r in rows], "last": [r.last_date if r.count else None for r in rows],
        "next": [A.next_due(r) if r.active else None for r in rows], "note": [note(r) for r in rows],
    })
    version = st.session_state.get("fixed_version", 0)
    key = f"fixed_editor_{version}"
    kinds = list(dict.fromkeys(spending_order + list(table["category"])))
    st.data_editor(
        table, key=key, num_rows="dynamic", hide_index=True, width="stretch", height=min(42 + 35 * (len(table) + 1), 640),
        column_order=["name", "category", "rhythm", "amount", "yearly", "last", "next", "note"],
        disabled=["yearly", "last", "next", "note"],
        column_config={
            "name": st.column_config.TextColumn(t("Payment"), width="medium", required=True),
            "category": st.column_config.SelectboxColumn(t("Category"), options=kinds, width="medium", required=True),
            "rhythm": st.column_config.SelectboxColumn(t("Rhythm"), options=list(rhythms.values()), width="small", required=True),
            "amount": st.column_config.NumberColumn(t("Usually"), format="%.2f €", min_value=0.0, width="small", required=True),
            "yearly": st.column_config.NumberColumn(t("Per year"), format="%.0f €", width="small"),
            "last": st.column_config.DateColumn(t("Last paid"), format="DD.MM.YYYY", width="small"),
            "next": st.column_config.DateColumn(t("Next expected"), format="DD.MM.YYYY", width="small"),
            "note": st.column_config.TextColumn("", width="small"),
        },
    )
    st.html(f'<p class="kb-caption">{t("Change a cell to correct a payment, delete a row to leave it out of your fixed costs, or add a row at the bottom for one your exports can’t show, like rent paid from another account.")}</p>')
    state = st.session_state.get(key, {})
    back = {shown: stored_name for stored_name, shown in rhythms.items()}
    if not edits.change_fixed(list(table["ident"]), state, back, today.day):
        return  # nothing yet, or a new row still being filled in
    edits.save()
    st.session_state["fixed_version"] = version + 1
    st.toast(t("Fixed costs saved"))
    st.rerun()


def add_fixed_from_payments() -> None:
    """For what the detection missed, e.g. only two payments so far: pick the payee, the rest is filled in."""
    spend = data[(data["kind"] == "spending") & (data["amount"] < 0)]
    who = A.payee(spend)
    taken = {r.key for r in fixed}
    payees = (spend.assign(who=who)[~who.isin(taken)].groupby("who")
              .agg(name=("merchant", lambda m: m.mode().iat[0]), n=("amount", "size"), usual=("amount", "median"),
                   kind=("category", lambda c: c.mode().iat[0]), last=("date", "max"))
              .sort_values(["n", "last"], ascending=False).head(300))
    if payees.empty:
        return
    labels = {p: tn(int(row["n"]), "{name}: {n} payment of {amount}, on {day}", "{name}: {n} payments, usually {amount}, last on {day}",
                    name=row["name"], amount=A.eur(-row["usual"]), day=day(row["last"], year=True))
              for p, row in payees.iterrows()}
    rhythms = {c: t(c) for c in A.PER_YEAR}
    with st.form("add_fixed", border=False):
        picked = st.selectbox(t("Payee"), list(labels), format_func=labels.get)
        a, b, c = st.columns(3)
        rhythm = a.selectbox(t("Rhythm"), list(rhythms), index=1, format_func=rhythms.get)
        amount = b.number_input(t("Amount"), value=None, min_value=0.0, step=1.0, format="%.2f",
                                help=t("Leave empty for the usual amount of its payments"))
        kind = c.selectbox(t("Category"), [None, *spending_order], format_func=lambda k, auto=t("as its payments"): k or auto)
        if st.form_submit_button(t("Add as fixed cost"), icon=":material/add:"):
            row = payees.loc[picked]
            edits.fixed[f"manual:{secrets.token_hex(4)}"] = {
                "name": row["name"], "payee": picked, "amount": float(amount if amount else -row["usual"]),
                "cadence": rhythm, "category": stored(kind or row["kind"])}
            edits.save()
            st.session_state["fixed_version"] = st.session_state.get("fixed_version", 0) + 1
            st.toast(t("Added {name}", name=row["name"]))
            st.rerun()


def recurring_table(items: list[A.Recurring]) -> str:
    rows = []
    for r in sorted(items, key=lambda r: (not r.active, -r.yearly_cost)):
        flag = ""
        if r.changed:
            change = (t("▲ price up to {amount}", amount=A.eur(r.last)) if r.last > r.typical else
                      t("▼ price down to {amount}", amount=A.eur(r.last)))
            flag = f'<span class="kb-flag">{change}</span>'
        nxt = day(A.next_due(r)) if r.active else t("stopped?")
        rows.append(
            f'<tr class="{"" if r.active else "inactive"}"><td class="name">{html.escape(r.merchant)}{flag}</td>'
            f'<td>{html.escape(r.category)}</td><td>{t(r.cadence)}</td><td class="num">{A.eur(r.typical)}</td>'
            f'<td class="num">{A.eur(r.yearly_cost, 0)}</td><td>{day(r.last_date, year=True)}</td><td>{nxt}</td></tr>'
        )
    head = "".join(f'<th{" class=num" if n in ("Usually", "Per year") else ""}>{t(n)}</th>'
                   for n in ("Payment", "Category", "Rhythm", "Usually", "Per year", "Last paid", "Next expected"))
    return (f'<div class="kb-scroll"><table class="kb-fixed"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def fixed_costs() -> None:
    if not fixed:
        heading(t("Nothing recurring yet"), t("This needs at least three payments to the same place, so add a few months "
                                              "of exports. Or add your fixed costs yourself, below."), "")
        fixed_editor()
        with st.expander(t("Add from your payments"), expanded=True):
            add_fixed_from_payments()
        return
    active = [r for r in fixed if r.active]
    monthly_fixed = sum(r.yearly_cost for r in active) / 12
    stopped = len(fixed) - len(active)
    earnings = [r for r in A.recurring(data, today, "income") if r.active]
    regular_income = sum(r.yearly_cost for r in earnings) / 12
    put_aside, rare = A.reserve(fixed)
    heading(t("{amount} a month is spoken for", amount=out(monthly_fixed)),
            t("That's before you buy anything: {yearly} a year across {n} payments that repeat at a steady rhythm, "
              "found automatically.", yearly=A.eur(monthly_fixed * 12, 0), n=len(active))
            + (" " + tn(stopped, "{n} greyed out at the bottom looks like it has stopped.",
                        "{n} greyed out at the bottom look like they've stopped.") if stopped else ""),
            t("Everything in your exports"))
    figs = [
        figure(t("Fixed costs a month"), A.eur(monthly_fixed, 0), tn(len(active), "{n} payment", "{n} payments")),
        figure(t("Share of regular income"), pct(monthly_fixed / regular_income) if regular_income else "–",
               t("of {amount} a month", amount=A.eur(regular_income, 0)) if regular_income else t("no regular income found")),
        figure(t("Left after fixed costs"), A.eur(regular_income - monthly_fixed, 0) if regular_income else "–",
               t("a month, for everything else") if regular_income else ""),
        figure(t("Put aside a month"), A.eur(put_aside, 0),
               tn(len(rare), "for {n} payment that comes a few times a year", "for {n} payments that come a few times a year")
               if rare else t("everything comes monthly")),
    ]
    st.html(f'<div class="kb-figures">{"".join(figs)}</div>')

    list_tab, calendar_tab, history_tab, category_tab, income_tab = tabs(
        [t("List"), t("Calendar"), t("History"), t("By category"), t("Regular income")], "fixed_tab")
    if list_tab.open:
        with list_tab:
            fixed_editor()
            version = st.session_state.get("fixed_version", 0)
            with st.expander(t("Add from your payments")):
                add_fixed_from_payments()
            with st.expander(t("Left out of your fixed costs")):
                every = {A.fixed_id(r): f"{r.merchant} · {r.category}" for r in sorted(recurring, key=lambda r: r.merchant)}

                def keep() -> None:
                    edits.not_fixed[:] = st.session_state[f"not_fixed_{version}"]
                    edits.save()

                st.multiselect(t("Leave these out of your fixed costs"), list(every), format_func=every.get,
                               key=f"not_fixed_{version}", default=[i for i in edits.not_fixed if i in every], on_change=keep,
                               help=t("For payments that repeat but that you don't see as fixed, like a weekly market. "
                                      "They stay in your spending, just not in the fixed costs. Take one out of this "
                                      "list to count it again."))
            st.html(f'<p class="kb-side-label" style="margin-top:1.6rem">{t("Price history")}</p>')
            names = {r.ident: f"{r.merchant} · {r.category}" for r in sorted(fixed, key=lambda r: -r.yearly_cost)}
            first = next((r.ident for r in fixed if r.changed), next(iter(names), None))
            if first:
                picked = st.selectbox(t("Payment"), list(names), index=list(names).index(first), format_func=names.get,
                                      label_visibility="collapsed", key=f"price_pick_{version}")
                r = next(r for r in fixed if r.ident == picked)
                charges = A.price_history(data, r)
                if charges.empty:
                    st.caption(t("No payments of its own in your exports."))
                else:
                    steps = int((charges["amount"].diff().abs() > charges["amount"].shift().abs().clip(lower=25) * 0.02).sum())
                    st.html('<p class="kb-caption">' + t("{n} charges since {first}.", n=len(charges),
                                                          first=day(charges["date"].iloc[0], year=True)) + " "
                            + (tn(steps, "The price changed once.", "The price changed {n} times.") if steps
                               else t("The price never changed.")) + "</p>")
                    st.plotly_chart(C.price_history(charges, ink), config=C.CONFIG, width="stretch")
    if calendar_tab.open:
        with calendar_tab:
            cl, cr = st.columns([7, 5], gap="large")
            monthly_items = [r for r in active if r.cadence == "monthly"]
            with cl:
                st.html(f'<p class="kb-caption">{t("When in the month your monthly payments go out, with the running total. The dotted lines are your paydays.")}</p>')
                if monthly_items:
                    paydays = [(A.due_day(r), r.merchant[:16]) for r in earnings if r.cadence == "monthly"]
                    st.plotly_chart(C.fixed_calendar(monthly_items, paydays, ink, spending_order), config=C.CONFIG,
                                    width="stretch")
                    total = sum(r.typical for r in monthly_items)
                    half = next(d for d in range(1, 32) if sum(r.typical for r in monthly_items if A.due_day(r) <= d) >= total / 2)
                    note = t("Half of it has gone out by day {day} of the month.", day=half)
                    biggest = max((r for r in earnings if r.cadence == "monthly"), key=lambda r: r.typical, default=None)
                    if biggest and A.due_day(biggest) > half:
                        note += " " + t("Your biggest income only comes on day {day}, so that money has to be in the "
                                        "account already.", day=A.due_day(biggest))
                    st.html(f'<p class="kb-caption">{note}</p>')
                else:
                    st.caption(t("No monthly payments."))
            with cr:
                coming = A.upcoming(active, today)
                st.html(f'<p class="kb-caption">{t("The next 30 days")}</p>')
                if coming:
                    body = "".join(
                        f'<tr><td>{day(d)}{" <span class=kb-flag>" + t("overdue?") + "</span>" if d < today else ""}</td>'
                        f'<td class="name">{html.escape(r.merchant)}</td><td class="num">{A.eur(r.typical)}</td></tr>'
                        for d, r in coming)
                    st.html(f'<table class="kb-fixed"><tbody>{body}</tbody></table>'
                            f'<p class="kb-caption" style="margin-top:.6rem">'
                            + t("{total} in {n} payments.", total=A.eur(sum(r.typical for _, r in coming), 0), n=len(coming))
                            + "</p>")
                else:
                    st.caption(t("Nothing expected in the next 30 days."))
                if rare:
                    st.html(f'<p class="kb-caption" style="margin-top:1.4rem">'
                            + t("Payments a few times a year: put aside {amount} a month and they're covered.",
                                amount=A.eur(put_aside, 0)) + "</p>"
                            + "".join(f'<p class="kb-file-facts">{html.escape(r.merchant)}: {A.eur(r.typical)} {t(r.cadence)}, '
                                      + t("next around {day}", day=day(A.next_due(r))) + "</p>" for r in rare))
    if history_tab.open:
        with history_tab:
            history_fixed = A.fixed_history(data, fixed, today)
            if len(history_fixed) < 2:
                st.caption(t("Needs at least two full months of exports."))
            else:
                parts = [c for c in history_fixed.columns if c not in ("month", "income")]
                totals = history_fixed[parts].sum(axis=1)
                early, late = totals.head(3).mean(), totals.tail(3).mean()
                change = late / early - 1 if early else 0
                trend = (t("about the same as at the start") if abs(change) < 0.03 else
                         t("{change} more than at the start", change=pct(change)) if change > 0 else
                         t("{change} less than at the start", change=pct(-change)))
                st.html('<p class="kb-caption">'
                        + t("What your fixed costs actually came to each month, and their share of that month's income. "
                            "Lately {late} a month, {trend}.", late=A.eur(late, 0), trend=trend) + "</p>")
                st.plotly_chart(C.fixed_history(history_fixed, ink, spending_order), config=C.CONFIG, width="stretch")
    if category_tab.open:
        with category_tab:
            st.html(f'<p class="kb-caption">{t("The fixed costs per category, per year and per month. Hover for the payments inside.")}</p>')
            if active:
                st.plotly_chart(C.fixed_by_category(active, ink, spending_order), config=C.CONFIG, width="stretch")
    if income_tab.open:
        with income_tab:
            if earnings:
                st.html('<p class="kb-caption">' + t("Income that comes at a steady rhythm: {amount} a month.",
                                                      amount=A.eur(regular_income, 0)) + "</p>")
                st.html(recurring_table(earnings))
            else:
                st.caption(t("No regular income found yet."))


def long_view() -> None:
    spread = A.spending_by_month(data, today)
    covered = span(data["date"].min().date(), data["date"].max().date())
    if len(spread):
        heading(t("A typical month costs {amount}", amount=out(spread["spending"].median())),
                tn(len(spread), "That's the median across {n} full month. The highlighted month is the one picked in the sidebar.",
                   "That's the median across {n} full months. The highlighted month is the one picked in the sidebar."), covered)
    else:
        heading(t("Your history"), t("Add a few months of exports to compare them."), covered)
    months_tab, spread_tab, balance_tab, rhythm_tab = tabs(
        [t("Income & spending"), t("Monthly spread"), t("Balance"), t("Weekday rhythm")], "long_tab")
    if months_tab.open:
        with months_tab:
            months = A.monthly(data)
            st.html(f'<p class="kb-caption">{t("Income and spending per month. Click a month to open it.")}</p>')
            event = st.plotly_chart(C.monthly(months, period, ink), config=C.CONFIG, width="stretch",
                                    on_select="rerun", selection_mode="points", key="month_chart")
            index = clicked(event, "point_index", "last_month_click")
            if index is not None:
                open_month(months["month"].iloc[index].date())
    if spread_tab.open:
        with spread_tab:
            if spread.empty:
                st.caption(t("Needs at least one full month of exports."))
            else:
                sl, sr = st.columns([7, 5], gap="large")
                with sl:
                    st.html(f'<p class="kb-caption">{t("Each dot is a month, the box spans the middle half and its line is the median. Click a dot to open that month.")}</p>')
                    event = st.plotly_chart(C.spread(spread, period, ink), config=C.CONFIG, width="stretch",
                                            on_select="rerun", selection_mode="points", key="spread_chart")
                    month = clicked(event, "customdata", "last_spread_click")
                    if month:
                        open_month(date.fromisoformat(month))
                with sr:
                    st.html(year_table(spread))
    if balance_tab.open:
        with balance_tab:
            st.html(f'<p class="kb-caption">{t("Account balance, worked back from the latest statement")}</p>')
            if len(history):
                st.plotly_chart(C.balance(history, period, ink), config=C.CONFIG, width="stretch")
            else:
                st.caption(t("Your exports carry no statement balance to work back from."))
    if rhythm_tab.open:
        with rhythm_tab:
            st.html(f'<p class="kb-caption">{t("Spending per day over the last 26 weeks")}</p>')
            st.plotly_chart(C.heatmap(A.weekday_profile(data, 26, today), ink), config=C.CONFIG, width="stretch")


def year_table(spread: pd.DataFrame) -> str:
    rows = []
    for year, months in spread.groupby("year"):
        peak = months.loc[months["spending"].idxmax()]
        n = len(months)
        rows.append(f'<tr><td class="name">{year}</td><td class="num">{A.eur(months["spending"].sum(), 0)}'
                    f'{f"<small>{tn(n, "{n} month", "{n} months")}</small>" if n < 12 else ""}</td>'
                    f'<td class="num">{A.eur(months["spending"].median(), 0)}</td>'
                    f'<td>{month_name(peak["month"], short=True)} <span class="kb-dim">{A.eur(peak["spending"], 0)}</span></td></tr>')
    return (f'<table class="kb-fixed kb-years"><thead><tr><th>{t("Year")}</th><th class="num">{t("Spent")}</th>'
            f'<th class="num">{t("Median month")}</th><th>{t("Priciest month")}</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def fire_view() -> None:
    """Financial independence: the savings rate, the number to aim for, and how long it takes."""
    f = A.fire(data, today, {category(c) for c in A.ESSENTIALS})
    if f is None:
        heading(t("Not enough history yet"), t("The FIRE view needs at least three full months of exports, better twelve."), "")
        return
    settings = edits.fire

    def save(name: str) -> None:
        settings[name] = st.session_state[f"fire_{name}"]
        edits.save()

    basis = t("Your last {n} full months, {span}", n=len(f.months), span=f"{month_short(f.months[0])} – {month_short(f.months[-1])}")
    if f.rate is None:
        heading(t("No income in these months"), t("The savings rate needs income to compare spending with."), basis)
        return
    counting = t("Money moved to savings or investments counts as kept, since it isn't spent. This view looks at "
                 "whole months, not the period in the sidebar.")
    if f.savings >= 0:
        heading(t("You keep {rate} of what comes in", rate=f'<span class="in">{pct(f.rate)}</span>'),
                t("That's {saved} a year from {income} of income.", saved=A.eur(f.savings, 0), income=A.eur(f.income, 0))
                + " " + counting, basis)
    else:
        heading(t("You spend {rate} more than comes in", rate=f'<span class="out">{pct(-f.rate)}</span>'),
                t("That's {deficit} a year more than your {income} of income. Before financial independence comes "
                  "spending less than you earn.", deficit=A.eur(-f.savings, 0), income=A.eur(f.income, 0))
                + " " + counting, basis)

    st.html(f'<p class="kb-side-label" style="margin-top:.6rem">{t("Your assumptions")}</p>')
    a, b, c = st.columns(3)
    invested = a.number_input(t("Invested so far"), min_value=0.0, step=1000.0, format="%.0f", key="fire_invested",
                              value=float(settings.get("invested", 0.0)), on_change=save, args=("invested",),
                              help=t("ETFs, shares, funds and savings you'd live off. Not your home or your current account."))
    rates = {r: pct(r, len(f"{r * 100:g}".partition(".")[2])) for r in (0.03, 0.0325, 0.035, 0.0375, 0.04)}
    withdrawal = b.selectbox(t("Withdrawal rate"), list(rates), key="fire_withdrawal",
                             index=list(rates).index(settings["withdrawal"]) if settings.get("withdrawal") in rates else 2,
                             format_func=rates.get, on_change=save,
                             args=("withdrawal",),
                             help=t("How much of your investments you take out per year. 4 % is the classic rule from US "
                                    "studies; for retirements longer than 30 years many plan with 3–3.5 %, and German "
                                    "capital gains tax comes on top."))
    real = c.slider(t("Real return per year"), 0.0, 8.0, step=0.5, format="%.1f %%", key="fire_return",
                    value=float(settings.get("return", 5.0)), on_change=save, args=("return",),
                    help=t("Growth after inflation. A world-wide stock ETF has returned about 5 % a year after "
                           "inflation over long periods, with big swings along the way.")) / 100

    target, lean = f.spending / withdrawal, f.essentials / withdrawal
    years = A.years_to(target, invested, f.savings, real)
    when = (t("You're there") if years == 0 else t("Not at this savings rate") if years is None else
            tn(round(years), "about {n} year", "about {n} years"))
    figs = [
        figure(t("Savings rate"), pct(f.rate), t("{amount} a year", amount=A.eur(f.savings, 0))),
        figure(t("Spending per year"), A.eur(f.spending, 0), t("{amount} a month", amount=A.eur(f.spending / 12, 0))),
        figure(t("FIRE number"), A.eur(target, 0), t("Lean FIRE: {amount}", amount=A.eur(lean, 0))),
        figure(t("Years to FI"), when, t("{share} of the way", share=pct(min(invested / target, 1.0))) if target else ""),
    ]
    st.html(f'<div class="kb-figures">{"".join(figs)}</div>')

    left, right = st.columns([7, 5], gap="large")
    with left:
        st.html(f'<p class="kb-caption">{t("Savings rate per month: the share of income that wasn’t spent")}</p>')
        st.plotly_chart(C.savings_rate(f.per_month, ink), config=C.CONFIG, width="stretch")
        notes = []
        per_100 = 1200 / withdrawal
        sooner = A.years_to(target - per_100, invested, f.savings + 1200, real)
        if years and sooner is not None:
            notes.append(t("Every **100 € a month** you don't spend lowers your FIRE number by **{amount}** and brings it "
                           "about **{years} years** closer.", amount=A.eur(per_100, 0), years=number(years - sooner, 1)))
        else:
            notes.append(t("Every **100 € a month** you don't spend lowers your FIRE number by **{amount}**.",
                           amount=A.eur(per_100, 0)))
        for name, yearly in f.by_category.head(3).items():
            notes.append(t("**{category}**: {yearly} a year, which takes **{amount}** of your FIRE number.",
                           category=name, yearly=A.eur(yearly, 0), amount=A.eur(yearly / withdrawal, 0)))
        fixed_yearly = sum(r.yearly_cost for r in fixed if r.active)
        if fixed_yearly:
            notes.append(t("Fixed costs are **{share}** of your spending: {amount} a year that repeats by itself.",
                           share=pct(fixed_yearly / f.spending), amount=A.eur(fixed_yearly, 0)))
        cash = sum(b.amount for b in balances.values())
        if cash > 0 and f.spending > 0:
            notes.append(t("Your account balance of **{amount}** covers **{months}** of spending. Three to six months "
                           "is the usual emergency fund.", amount=A.eur(cash, 0),
                           months=t("{n} months", n=number(cash / (f.spending / 12), 1))))
        notes.append(t("Lean FIRE counts only essentials ({names}): {amount} a year.",
                       names=", ".join(category(c) for c in A.ESSENTIALS[:4]) + " …", amount=A.eur(f.essentials, 0)))
        st.html('<ul class="kb-notes">' + "".join(f"<li>{bold(html.escape(n))}</li>" for n in notes) + "</ul>")
    with right:
        st.html(f'<p class="kb-caption">{t("Years to financial independence, starting from nothing, by savings rate")}</p>')
        mine = round(f.rate, 2)
        rows = sorted({0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7} | ({mine} if 0 < mine < 1 else set()))
        body = "".join(
            f'<tr class="{"kb-mine" if r == mine else ""}"><td>{pct(r)}{" ← " + t("you") if r == mine else ""}</td>'
            f'<td class="num">{(lambda y: "–" if y is None else f"{y:.0f}")(A.years_by_rate(r, withdrawal, real))}</td></tr>'
            for r in rows)
        st.html(f'<table class="kb-fixed kb-years"><thead><tr><th>{t("Savings rate")}</th>'
                f'<th class="num">{t("Years")}</th></tr></thead><tbody>{body}</tbody></table>'
                f'<p class="kb-caption" style="margin-top:.6rem">'
                + t("At {withdrawal} withdrawal and {real} real return. Only the share you keep matters here, not "
                    "the size of your income.", withdrawal=pct(withdrawal, 1), real=pct(real, 1)) + "</p>")


def open_month(first: date) -> None:
    st.session_state["pending_month"] = first
    st.switch_page(PAGES["overview"])


def transactions() -> None:
    selected = st.session_state.get("category")
    uncategorised = int((current["category"] == category("Uncategorised")).sum())
    tidy = S.suggestions(data, category("Uncategorised"), spending_order, set(edits.ignored), edits.merchants)
    heading(tn(len(current), "{n} payment", "{n} payments"), t("Change a category or a merchant's name right in the table.") + " "
            + (t("Changes are kept for this session only.") if ONLINE else
               t("Changes are saved to <code>edits.json</code> next to your CSV files."))
            + (" " + tn(uncategorised, "{n} in this period still needs a category.", "{n} in this period still need a category.")
               if uncategorised else "")
            + (" " + tn(len(tidy), "The Suggestions tab has {n} idea for tidying up.", "The Suggestions tab has {n} ideas for tidying up.")
               if tidy else ""))
    query = st.text_input(t("Search"), placeholder=t("Search merchant or purpose"), label_visibility="collapsed",
                          icon=":material/search:")
    categories_all = all_categories(rules, edits)

    def matches(frame: pd.DataFrame) -> pd.Series:
        needle = query.lower()
        return (frame["merchant"] + " " + frame["counterparty"] + " " + frame["purpose"]).str.lower().str.contains(needle, regex=False)

    def saved() -> None:
        edits.save()
        st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
        st.toast(t("Saved for this session") if ONLINE else t("Saved to edits.json"))
        st.rerun()

    version = st.session_state.get("edit_version", 0)
    pay_tab, merchant_tab, category_tab, tidy_tab = tabs([t("Payments"), t("Merchants"), t("Categories"), t("Suggestions")],
                                                         "tx_tab")

    if tidy_tab.open:
        with tidy_tab:
            suggestions_view(tidy)

    if pay_tab.open:
        with pay_tab:
            cat_options = [c for c in categories_all if c in set(current["category"])]
            chosen = st.pills(t("Category"), cat_options, default=selected if selected in cat_options else None,
                              key=f"pills_{selected}", label_visibility="collapsed")
            if chosen != selected:
                st.session_state["category"] = chosen
                st.rerun()
            table = current
            if selected:
                table = table[table["category"] == selected]
            if query:
                table = table[matches(table)]
            st.html('<p class="kb-caption">'
                    + (tn(len(table), "{n} payment in {category}", "{n} payments in {category}", category=html.escape(selected))
                       if selected else tn(len(table), "{n} payment", "{n} payments"))
                    + ", " + t("{total} in total. A ✎ marks a category you changed.", total=A.eur(table["amount"].sum())) + "</p>")
            shown = table[["id", "merchant_key", "merchant_category", "date", "merchant", "category", "amount", "purpose", "edited"]]
            shown = shown.assign(edited=shown["edited"].map({True: "✎", False: ""})).reset_index(drop=True)
            options_here = categories_all + sorted(set(shown["category"]) - set(categories_all))
            pay_key = f"payments_{version}"
            st.data_editor(
                shown.style.format({"amount": A.eur}).map(
                    lambda v: f"color: {'#6aa6ee' if ink is C.DARK else '#1f63b8'}" if v > 0 else "", subset=["amount"]),
                key=pay_key, hide_index=True, width="stretch", height=min(42 + 35 * len(shown), 620),
                column_order=["date", "merchant", "category", "edited", "amount", "purpose"],
                disabled=["date", "amount", "purpose", "edited"],
                column_config={
                    "date": st.column_config.DateColumn(t("Date"), format="DD.MM.YYYY", width="small"),
                    "merchant": st.column_config.TextColumn(t("Merchant"), width="medium", help=t("Renames this merchant everywhere")),
                    "category": st.column_config.SelectboxColumn(t("Category"), options=options_here, width="medium", required=True,
                                                                 help=t("Changes this one payment")),
                    "edited": st.column_config.TextColumn("", width=36),
                    "amount": st.column_config.NumberColumn(t("Amount"), width="small"),
                    "purpose": st.column_config.TextColumn(t("Purpose"), width="large"),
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
            st.html('<p class="kb-caption">' + tn(len(merchants), "{n} merchant across all your exports.",
                                                  "{n} merchants across all your exports.") + " "
                    + t("Setting a category here applies it to every payment to that merchant, unless you changed a single "
                        "payment yourself.") + "</p>")
            merchant_key = f"merchants_{version}"
            st.data_editor(
                merchants.style.format({"total": A.eur}),
                key=merchant_key, hide_index=True, width="stretch", height=min(42 + 35 * len(merchants), 620),
                column_order=["name", "category", "payments", "total", "last", "merchant_key"],
                disabled=["payments", "total", "last", "merchant_key"],
                column_config={
                    "name": st.column_config.TextColumn(t("Name"), width="medium"),
                    "category": st.column_config.SelectboxColumn(
                        t("Category"), options=categories_all + sorted(set(merchants["category"]) - set(categories_all)),
                        width="medium", required=True),
                    "payments": st.column_config.NumberColumn(t("Payments"), width="small"),
                    "total": st.column_config.NumberColumn(t("Total"), width="small"),
                    "last": st.column_config.DateColumn(t("Last"), format="DD.MM.YYYY", width="small"),
                    "merchant_key": st.column_config.TextColumn(t("As the bank calls it"), width="medium"),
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
            kinds = {c: t("Spending") for c in spending_order} | {c: t("Income") for c in rules.income} \
                | {c: t("Not counted") for c in rules.excluded}
            counts = data["category"].value_counts()
            listing = pd.DataFrame({
                "category": categories_all,
                "kind": [kinds.get(c, t("Spending")) for c in categories_all],
                "payments": [int(counts.get(c, 0)) for c in categories_all],
                "source": [t("You added it") if c in edits.categories else "rules.toml" for c in categories_all],
            })
            cl, cr = st.columns([7, 5], gap="large")
            with cl:
                st.html(f'<p class="kb-caption">{t("Every category you can pick. “Not counted” payments, like transfers between your own accounts and investments, stay out of income and spending.")}</p>')
                st.dataframe(listing, hide_index=True, width="stretch", height=min(42 + 35 * len(listing), 620),
                             column_config={
                                 "category": st.column_config.TextColumn(t("Category")),
                                 "kind": st.column_config.TextColumn(t("Counts as")),
                                 "payments": st.column_config.NumberColumn(t("Payments")),
                                 "source": st.column_config.TextColumn(t("From")),
                             })
            with cr:
                with st.form("new_category", clear_on_submit=True, border=False):
                    new_category = st.text_input(t("Add a category"), placeholder=t("e.g. Holidays"),
                                                 help=t("New categories count as spending. Pick them in the Payments or Merchants tab."))
                    if st.form_submit_button(t("Add category")) and new_category:
                        if edits.add_category(new_category, rules):
                            saved()
                        else:
                            st.toast(t("{name} already exists", name=new_category.strip()))


def suggestions_view(tidy: list[S.Suggestion]) -> None:
    """One click to take or turn down each idea; a whole group at once when they're all good."""
    if not tidy:
        st.caption(t("Nothing to tidy up right now. New ideas come as you add exports and sort payments."))
        return

    def take(*picked: S.Suggestion) -> None:
        for s in picked:
            for key in s.keys:
                if s.kind == "merge":
                    edits.set_merchant(key, name=s.target)
                else:
                    edits.set_merchant(key, category=s.target)
        edits.save()
        st.session_state["edit_version"] = st.session_state.get("edit_version", 0) + 1
        st.toast(tn(len(picked), "Applied {n} suggestion", "Applied {n} suggestions"))

    def drop(s: S.Suggestion) -> None:
        edits.ignored.append(s.id)
        edits.save()

    groups = [
        ("category", t("A category for merchants without one, learned from the payments you've already sorted")),
        ("merge", t("Merchants that look like the same one, to show under one name")),
        ("consistent", t("Merchants whose payments ended up in several categories, to put in their main one")),
    ]
    for kind, caption in groups:
        mine = [s for s in tidy if s.kind == kind]
        if not mine:
            continue
        head = st.columns([10, 3], vertical_alignment="center")
        head[0].html(f'<p class="kb-side-label" style="margin-top:1.2rem">{caption}</p>')
        if len(mine) > 1:
            head[1].button(tn(len(mine), "Apply {n}", "Apply all {n}"), key=f"all_{kind}", on_click=take, args=tuple(mine),
                           width="stretch", icon=":material/done_all:")
        for s in mine:
            if kind == "category":
                text = t("**{name}** to **{category}**: {payments}, {amount}.", name=s.names[0], category=s.target,
                         payments=tn(s.payments, "{n} payment", "{n} payments"), amount=A.eur(s.amount))
                if s.because:
                    text += " " + t("Like {examples}.", examples=", ".join(s.because))
            elif kind == "merge":
                text = t("**{names}** as **{target}**: {payments}.", names=" · ".join(s.names), target=s.target,
                         payments=tn(s.payments, "{n} payment", "{n} payments"))
            else:
                text = t("All payments to **{name}** in **{category}**, where most of them are. Now also in {others}.",
                         name=s.names[0], category=s.target, others=", ".join(s.because))
            row = st.columns([10, 1.6, 1.6], vertical_alignment="center", gap="small")
            row[0].html(f'<p class="kb-alert">{bold(html.escape(text))}</p>')
            row[1].button(t("Apply"), key=f"take_{s.id}", on_click=take, args=(s,), width="stretch", type="primary")
            row[2].button(t("Ignore"), key=f"drop_{s.id}", on_click=drop, args=(s,), width="stretch")


def anomalies_view() -> None:
    n = len(open_anomalies)
    if n:
        heading(tn(n, "{n} thing looks out of the ordinary", "{n} things look out of the ordinary"),
                t("Each one is compared with your own history: amounts a merchant doesn't usually charge, payments that "
                  "came twice or didn't come at all, and what the bank flags itself."))
    else:
        heading(t("Nothing out of the ordinary"),
                t("Every payment in this period fits the pattern of your history.")
                + (" " + t("You marked {n} as fine.", n=len(fine)) if fine else ""))
    st.html(f'<p class="kb-caption">{t("Every payment in the period by size. Coloured dots are the ones listed below, an empty ring is a payment that was expected but didn’t come.")}</p>')
    st.plotly_chart(C.anomalies(A.within(data, period), open_anomalies, period, ink), config=C.CONFIG, width="stretch")

    todo, done = tabs([t("To check ({n})", n=n), t("Marked as fine ({n})", n=len(fine))], "anomaly_tab")

    def toggle(anomaly_id: str, dismissed: bool) -> None:
        edits.set_dismissed(anomaly_id, dismissed)
        edits.save()
        st.toast(t("Marked as fine") if dismissed else t("Back on the list"))

    def listing(items: list, dismissed: bool) -> None:
        for a in items:
            row = st.columns([2.6, 8, 2], vertical_alignment="center", gap="medium")
            when = day(a.date) if a.date else period_line().split(",")[0]
            row[0].html(f'<div class="kb-alert-kind kb-alert-{a.kind}">{html.escape(a.label)}</div>'
                        f'<div class="kb-alert-when">{html.escape(when)}</div>')
            row[1].html(f'<p class="kb-alert">{bold(html.escape(a.text))}</p>')
            row[2].button(t("Back on the list") if dismissed else t("Looks fine"), key=f"{'undo' if dismissed else 'ok'}_{a.id}",
                          on_click=toggle, args=(a.id, not dismissed), width="stretch",
                          icon=":material/undo:" if dismissed else ":material/check:")
            st.html('<hr class="kb-rule">')

    if todo.open:
        with todo:
            if open_anomalies:
                listing(open_anomalies, False)
            else:
                st.caption(t("Nothing to check in this period."))
    if done.open:
        with done:
            if fine:
                listing(fine, True)
            else:
                st.caption(t("Anything you mark as fine shows up here, and won't be flagged again."))
    checks = [
        ("Unusual amount", "a merchant you’ve paid at least five times charges far outside its usual range. "
                           "Amounts you’ve paid twice before count as normal."),
        ("Large for its category", "a big payment to a merchant you rarely or never paid, compared with the rest of its category."),
        ("Charged twice?", "the same amount to the same merchant within three days, unless that merchant does this regularly."),
        ("Didn't arrive", "a regular payment or regular income that’s overdue."),
        ("New regular payment", "something that just repeated for the third time at a steady rhythm."),
        ("Price change", "a flat recurring fee that changed."),
        ("Category spike", "a category well above its typical total, when no single payment above explains it."),
        ("Overdraft", "the balance went below zero."),
        ("Bank trouble", "the booking mentions a returned debit, reminder, debt collection or overdraft interest."),
    ]
    items = "".join(f"<li><b>{t(name)}</b>: {t(what)}</li>" for name, what in checks)
    st.html(f'<details class="kb-how"><summary>{t("What gets checked")}</summary><ul>{items}</ul></details>')


def guess_column(columns: list[str], *hints: str) -> int | None:
    for i, c in enumerate(columns):
        if any(h in c.lower() for h in hints):
            return i
    return None


def import_view() -> None:
    first_time = data.empty
    heading(t("Add your bank exports") if not first_time else t("Welcome to Kontolupe"),
            (t("Drop the CSV files from your online banking here.") if not first_time else
             t("Kontolupe shows where your money goes, from the CSV exports of your bank account. Drop your first file here to start."))
            + ("" if ONLINE else " " +
               t("Files are read on the computer running Kontolupe and saved to <code>{folder}</code>. Nothing goes anywhere else.",
                 folder=html.escape(shown(directory)))), "")
    if ONLINE:
        st.html('<div class="kb-online">'
                + bold(t("**This is the public online demo, not your computer.** It runs on Streamlit Community Cloud, "
                         "on Snowflake's servers in the US. Files you add are read there and kept in this session's "
                         "memory only: never written to disk, never shown to other visitors, gone when you close or "
                         "reload the tab. Kontolupe stores and sends nothing, but it's still someone else's server."))
                + "<br><br>"
                + bold(t("**To look around, add a demo account below. For your real bank data, run Kontolupe on your "
                         "own computer** with one command: <code>uvx kontolupe</code>. "
                         '<a href="{faq}" target="_blank">How, and answers to the usual questions</a>.', faq=FAQ))
                + "</div>")
    if demo_button("import_demo"):
        st.session_state["after_import"] = True
        st.rerun()
    with st.expander(t("Which banks work, and how to export")):
        listed = {}  # one line per bank, "Sparkasse (CSV-CAMT)" and "(CSV-MT940)" together, with its export path
        for bank in banks:
            name = re.sub(r"\s*\(.*?\)", "", bank.name)
            listed.setdefault(name, (name, bank.spec.get("export", ""), bank.verified))
        lines = [f"- **{name}**" + (f": {export}" if export else "")
                 + ("" if verified else " *" + t("(not yet tested with a real export)") + "*")
                 for name, export, verified in listed.values()]
        st.markdown(t("Log in to your online banking in the browser (the apps usually can't export), pick a period "
                      "as far back as you like, and export the payments as CSV. Overlapping exports are fine.")
                    + "\n\n" + "\n".join(lines) + "\n\n"
                    + t("**Any other bank** works too: Kontolupe asks you once which column is which."))

    version = st.session_state.get("upload_version", 0)
    files = st.file_uploader(t("CSV exports"), type=["csv", "txt"], accept_multiple_files=True,
                             key=f"upload_{version}", label_visibility="collapsed")
    known = set(data["id"]) if len(data) else set()
    ready: list[tuple[str, bytes]] = []
    for upload in files or []:
        raw = upload.getvalue()
        st.html(f'<p class="kb-file">{html.escape(upload.name)}</p>')
        try:
            statement = read_statement(raw, upload.name, banks)
            frame, balance, layout = statement.frame, statement.balance, statement.format
            content = raw
        except ValueError:
            mapped = map_unknown(upload.name, raw)
            if mapped is None:
                continue
            frame, balance = mapped
            layout = t("Your column mapping")
            content = to_kontolupe_csv(frame, balance).encode("utf-8")
        if frame.empty:
            st.caption(t("No payments in this file."))
            continue
        ids = with_keys(frame)
        ids = ids["key"] + "-" + ids["occurrence"].astype(str)
        new = int((~ids.isin(known)).sum())
        account = frame["account"].iloc[0]
        owner = html.escape(frame["account_name"].iloc[0])
        facts = [layout, owner if account == frame["account_name"].iloc[0] else f"{owner} …{html.escape(str(account)[-4:])}",
                 span(frame["date"].min(), frame["date"].max()), tn(len(frame), "{n} payment", "{n} payments")]
        if balance:
            facts.append(t("balance {amount} on {day}", amount=A.eur(balance.amount), day=day(balance.as_of, year=True)))
        status = (t("<b>{new} new</b>, {old} already in your data", new=new, old=len(frame) - new) if new and new < len(frame) else
                  t("<b>All new</b>") if new else t("<b>Nothing new</b>: every payment is already in your data"))
        st.html(f'<p class="kb-file-facts">{", ".join(facts)}. {status}.</p>')
        st.dataframe(frame[["date", "counterparty", "purpose", "amount"]].head(6).style.format({"amount": A.eur}),
                     hide_index=True, width="stretch",
                     column_config={"date": st.column_config.DateColumn(t("Date"), format="DD.MM.YYYY", width="small"),
                                    "counterparty": t("Counterparty"), "purpose": t("Purpose"),
                                    "amount": st.column_config.TextColumn(t("Amount"), width="small")})
        if new:
            name = upload.name if layout != t("Your column mapping") else f"{Path(upload.name).stem}.kontolupe.csv"
            ready.append((name, content))

    if files:
        if ready:
            n = len(ready)
            if st.button(tn(n, "Add {n} file to your data", "Add {n} files to your data"), type="primary", icon=":material/add:"):
                for name, content in ready:
                    add_file(name, content)
                st.session_state["upload_version"] = version + 1
                st.toast(tn(n, "Added {n} file", "Added {n} files"))
                st.session_state["after_import"] = True
                st.rerun()  # reload the data, then show the overview
        else:
            st.caption(t("Nothing to add: these files hold no payments you don't already have."))

    saved = sorted(session_files.items()) if ONLINE else [(path.name, path) for path in sorted(directory.glob("*.csv"))]
    if saved:
        st.html(f'<p class="kb-when" style="margin-top:2.2rem">{t("Your files")}</p>')
        for name, source in saved:
            try:
                statement = read_statement(source, name, banks)
                f = statement.frame
                text = (f'{statement.format}, {html.escape(str(f["account_name"].iloc[0]))}, '
                        f'{span(f["date"].min(), f["date"].max())}, {tn(len(f), "{n} payment", "{n} payments")}'
                        if len(f) else f'{statement.format}, {t("no payments")}')
            except ValueError:
                text = t("Kontolupe can't read this one. Remove it and add it again above to match up its columns.")
            row = st.columns([9, 2], vertical_alignment="center")
            row[0].html(f'<p class="kb-file">{html.escape(name)}</p><p class="kb-file-facts">{text}</p>')
            with row[1].popover(t("Remove"), icon=":material/delete:", width="stretch"):
                st.write(t("Remove **{name}** from this session?", name=name) if ONLINE else
                         t("Move **{name}** out of your data? It goes to the `removed` folder next to it, so you can put it back.",
                           name=name))
                if st.button(t("Remove file"), key=f"remove_{name}", type="primary"):
                    if ONLINE:
                        del session_files[name]
                    else:
                        (directory / "removed").mkdir(exist_ok=True)
                        source.rename(directory / "removed" / name)
                    st.rerun()


def demo_button(key: str, **kwargs) -> bool:
    """Add a made-up household, with a new account number each time, marked "(Demo)" so it's easy to spot."""
    if not st.button(t("Add a demo account with generated content"), key=key, icon=":material/science:",
                     help=t("Made-up payments for an invented household. Add several to try more accounts; "
                            "remove one on the Import page."), **kwargs):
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
        st.error(t("{error} Is this a CSV export of your account?", error=exc))
        return None
    cols = guess.columns
    st.html(f'<p class="kb-file-facts">{t("Kontolupe doesn’t know this layout yet. Say which column is which, and it’s saved in a form Kontolupe always reads.")}</p>')
    a, b, c, d = st.columns(4)
    key = f"map_{name}"
    date_col = a.selectbox(t("Date"), cols, index=guess_column(cols, "buchung", "datum", "date"), key=f"{key}_date")
    amount_col = b.selectbox(t("Amount"), cols, index=guess_column(cols, "betrag", "amount", "umsatz", "wert"), key=f"{key}_amount")
    who_col = c.selectbox(t("Counterparty"), cols, index=guess_column(cols, "empf", "auftrag", "name", "payee", "zahlungs"),
                          key=f"{key}_who")
    nothing = t("None")
    what_col = d.selectbox(t("Purpose"), [None, *cols], format_func=lambda x: x or nothing,
                           index=(guess_column(cols, "zweck", "beschreibung", "purpose", "text", "memo") or -1) + 1,
                           key=f"{key}_what")
    e, f, g, h = st.columns(4)
    account_name = e.text_input(t("Account name"), value=Path(name).stem.replace("_", " ").replace("-", " ").title(),
                                key=f"{key}_name")
    iban = f.text_input(t("IBAN (optional)"), key=f"{key}_iban", help=t("Tells accounts apart if you add several"))
    known_balance = g.number_input(t("Balance (optional)"), value=None, step=0.01, format="%.2f", key=f"{key}_bal",
                                   help=t("Your balance on the given date, for the balance chart"))
    balance_day = h.date_input(t("on"), value=None, format="DD.MM.YYYY", key=f"{key}_balday")
    if not (date_col and amount_col and who_col):
        st.caption(t("Pick the date, amount and counterparty columns to continue."))
        return None
    mapping = Mapping(date=date_col, amount=amount_col, counterparty=who_col, purpose=what_col,
                      account=iban.replace(" ", ""), account_name=account_name.strip() or t("Account"))
    try:
        frame = map_columns(text, guess, mapping, name)
    except ValueError as exc:
        st.error(t("That doesn't fit: {error}. Check the date and amount columns.", error=exc))
        return None
    balance = None
    if known_balance is not None and balance_day:
        account = mapping.account or mapping.account_name
        balance = Balance(account, mapping.account_name, balance_day, float(known_balance))
    return frame, balance


def language_switch() -> None:
    def switch() -> None:
        st.session_state["language"] = st.session_state["language_switch"]
        st.query_params["lang"] = st.session_state["language"]

    st.segmented_control(t("Language"), list(LANGUAGES), format_func=LANGUAGES.get, key="language_switch",
                         default=language(), required=True, on_change=switch, label_visibility="collapsed",
                         width="stretch")


PAGES = {
    "overview": st.Page(overview, title=t("Overview"), icon=":material/insights:", default=True),
    "spending": st.Page(spending, title=t("Spending"), icon=":material/donut_small:", url_path="spending"),
    "fixed": st.Page(fixed_costs, title=t("Fixed costs"), icon=":material/event_repeat:", url_path="fixed-costs"),
    "long": st.Page(long_view, title=t("Long view"), icon=":material/timeline:", url_path="long-view"),
    "fire": st.Page(fire_view, title=t("FIRE"), icon=":material/local_fire_department:", url_path="fire"),
    "anomalies": st.Page(anomalies_view, title=t("Anomalies"), icon=":material/notification_important:", url_path="anomalies"),
    "transactions": st.Page(transactions, title=t("Transactions"), icon=":material/receipt_long:", url_path="transactions"),
    "import": st.Page(import_view, title=t("Import"), icon=":material/upload_file:", url_path="import"),
}

if data.empty:  # nothing to show yet: the Import page is the way in
    with st.sidebar:
        st.html(f'<div class="kb-brand"><b>Kontolupe</b><span>{t("No accounts yet")}</span></div>')
        language_switch()
    st.navigation([PAGES["import"]], position="hidden").run()
    st.stop()

page = st.navigation(list(PAGES.values()), position="hidden")
if st.session_state.pop("after_import", False):
    st.switch_page(PAGES["overview"])

# --- sidebar: where you are, which period, which accounts, and what the data covers
today = date.today()
options = A.periods(today)
keys = ["last_month", "this_month", "last_week", "this_week", "d30", "d7", "month", "custom"]
labels = {k: options[k].label for k in options} | {"month": t("Pick a month"), "custom": t("Custom")}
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

    st.html(f'<p class="kb-side-label">{t("Period")}</p>')
    choice = st.pills(t("Period"), keys, format_func=labels.get, key="period", required=True,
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
        nav[0].button("", icon=":material/chevron_left:", help=t("Previous month"), on_click=step, args=(-1,),
                      disabled=at == len(months_available) - 1, width="stretch")
        names = {m: month_short(m) for m in months_available}  # labels made now, in this run's language
        nav[1].selectbox(t("Month"), months_available, key="focus_month", format_func=names.get,
                         label_visibility="collapsed")
        nav[2].button("", icon=":material/chevron_right:", help=t("Next month"), on_click=step, args=(1,),
                      disabled=at == 0, width="stretch")
        period = A.month_period(st.session_state["focus_month"])
    elif choice == "custom":
        first, last = data["date"].min().date(), max(data["date"].max().date(), today)
        picked_range = st.date_input(t("Custom range"), value=(max(first, today - timedelta(days=89)), today),
                                     min_value=first, max_value=last, format="DD.MM.YYYY", label_visibility="collapsed")
        if not (isinstance(picked_range, tuple) and len(picked_range) == 2):
            st.caption(t("Pick an end date too."))
            st.stop()
        period = A.custom_period(*picked_range)
    else:
        period = options[choice]

    # by account number, so two accounts both called "Girokonto" stay apart; none picked means all of them
    labels = A.account_labels(dict(zip(data["account"], data["account_name"])))
    if len(labels) > 1:
        st.html(f'<p class="kb-side-label">{t("Accounts")}</p>')
        picked = st.multiselect(t("Accounts"), sorted(labels, key=labels.get), format_func=labels.get,
                                label_visibility="collapsed", placeholder=t("All accounts combined"))
        if picked:
            data = data[data["account"].isin(picked)]
            balances = {k: v for k, v in balances.items() if k in picked}

    if demo_button("side_demo", width="stretch"):
        st.rerun()

    uncategorised = int((data["category"] == category("Uncategorised")).sum())
    st.html('<p class="kb-side-foot">'
            + t("{payments} from {files}, {span}.", payments=tn(len(data), "{n} payment", "{n} payments"),
                files=tn(file_count, "{n} file", "{n} files"), span=span(data["date"].min().date(), data["date"].max().date()))
            + " " + (tn(uncategorised, "{n} still uncategorised.", "{n} still uncategorised.") + " " if uncategorised else "")
            + (t("Kept in this session's memory only, never on disk.") if ONLINE else
               t("Kept in <code>{folder}</code>.", folder=html.escape(shown(directory))))
            + f' <a href="{FAQ}" target="_blank">FAQ</a></p>')
    language_switch()

current = A.within(data, period)
now = A.totals(current)
previous_period = period.shift(1)
previous = A.totals(A.within(data, previous_period))
has_previous = previous_period.start >= A.history_start(data)
typical = A.typical_totals(data, period)
history = A.balance_history(data, balances)
cats = A.by_category(data, period, spending_order)
recurring = A.recurring(data, today)
fixed = A.fixed_costs(recurring, edits.fixed, edits.not_fixed, data, today)  # with your changes, additions, removals
found = detect(data, period, today, history, cats)
open_anomalies = [a for a in found if a.id not in edits.dismissed]
fine = [a for a in found if a.id in edits.dismissed]

with links:
    for key, p in PAGES.items():
        label = f"{p.title} ({len(open_anomalies)})" if key == "anomalies" and open_anomalies else None
        st.page_link(p, label=label, width="stretch")

page.run()
