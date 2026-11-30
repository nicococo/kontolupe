"""Plotly figures, styled from one token set per colour scheme."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go

from .analysis import Period, eur
from .i18n import WEEKDAYS, d3, language, month, month_name, pct, t as _t, tn, weekday_day

FONT = '"Schibsted Grotesk", system-ui, -apple-system, "Segoe UI", sans-serif'


@dataclass(frozen=True)
class Tokens:
    page: str
    ink: str
    ink_2: str
    muted: str
    grid: str
    baseline: str
    income: str
    spending: str
    band: str
    categories: tuple[str, ...]
    heat: tuple[str, ...]   # sequential, low -> high


LIGHT = Tokens(
    page="#f3f5f7", ink="#15212e", ink_2="#4a5766", muted="#808b98", grid="#e2e6eb", baseline="#c3cad3",
    income="#2a78d6", spending="#eb6834", band="rgba(128,139,152,0.16)",
    categories=("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"),
    heat=("#eef1f4", "#fbd9c8", "#f6ad8a", "#ee8457", "#d9572a", "#a8401c"),
)
DARK = Tokens(
    page="#10161d", ink="#e8edf2", ink_2="#aab4bf", muted="#7d8896", grid="#1f2831", baseline="#34404d",
    income="#3987e5", spending="#d95926", band="rgba(125,136,150,0.18)",
    categories=("#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"),
    heat=("#18212a", "#4a2a1d", "#7a3619", "#ad4518", "#dc5f2a", "#f59366"),
)
OTHER = "#97a1ad"

CONFIG = {"displayModeBar": False, "scrollZoom": False}


def category_colors(order: list[str], t: Tokens) -> dict[str, str]:
    """Colour follows the category's place in rules.toml, never its rank."""
    colors = {c: t.categories[i] for i, c in enumerate(order[:len(t.categories)])}
    return colors


def colors_for(names: list[str], order: list[str], t: Tokens) -> dict[str, str]:
    """Like category_colors, but a category past the first eight takes a colour no other one here uses."""
    colors = {n: c for n, c in category_colors(order, t).items() if n in names}
    spare = [c for c in t.categories if c not in colors.values()]
    for n in names:
        if n not in colors:
            colors[n] = spare.pop(0) if spare else OTHER
    return colors


def _layout(fig: go.Figure, t: Tokens, height: int, **extra) -> go.Figure:
    settings = dict(
        height=height,
        margin=dict(l=4, r=12, t=8, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=13, color=t.ink_2),
        hoverlabel=dict(bgcolor=t.page, bordercolor=t.baseline, font=dict(family=FONT, color=t.ink, size=13)),
        showlegend=False,
        bargap=0.28,
        separators=",.",  # German: 1.234,56
    )
    fig.update_layout(**(settings | extra))
    axis = dict(gridcolor=t.grid, linecolor=t.baseline, zeroline=False, tickfont=dict(color=t.muted, size=12),
                title=None, ticks="", showspikes=False)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def _euro_axis(fig: go.Figure, axis: str = "y") -> None:
    getattr(fig, f"update_{axis}axes")(tickformat=",.0f", ticksuffix=" €", separatethousands=True)


def pace(now: pd.DataFrame, typical: pd.DataFrame | None, period: Period, t: Tokens) -> go.Figure:
    fig = go.Figure()
    if typical is not None:
        fig.add_trace(go.Scatter(x=typical["day"], y=typical["high"], mode="lines", line=dict(width=0), hoverinfo="skip"))
        fig.add_trace(go.Scatter(
            x=typical["day"], y=typical["low"], mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor=t.band, hoverinfo="skip",
        ))
        fig.add_trace(go.Scatter(
            x=typical["day"], y=typical["median"], mode="lines", line=dict(color=t.muted, width=2),
            name=_t("Typical"), customdata=[eur(v) for v in typical["median"]],
            hovertemplate=_t("Typical by now: %{customdata}") + "<extra></extra>",
        ))
    fig.add_trace(go.Scatter(
        x=now["day"], y=now["spent"], mode="lines", line=dict(color=t.spending, width=2.5, shape="hv"),
        name=_t("Spent"), customdata=[eur(v) for v in now["spent"]],
        hovertemplate="%{x|" + d3("weekday_day") + "}<br><b>" + _t("Spent so far: %{customdata}") + "</b><extra></extra>",
    ))
    last = now.iloc[-1]
    fig.add_trace(go.Scatter(
        x=[last["day"]], y=[last["spent"]], mode="markers",
        marker=dict(color=t.spending, size=9, line=dict(color=t.page, width=2)), hoverinfo="skip",
    ))
    fig.add_annotation(x=last["day"], y=last["spent"], text=f"<b>{eur(last['spent'], 0)}</b>", showarrow=False,
                       xanchor="left", xshift=8, yshift=10, font=dict(color=t.ink, size=13))
    _layout(fig, t, 280, hovermode="x unified")
    fig.update_layout(margin=dict(l=4, r=72, t=8, b=4))
    fig.update_xaxes(range=[pd.Timestamp(period.start) - pd.Timedelta(hours=12), pd.Timestamp(period.end) + pd.Timedelta(hours=12)],
                     showgrid=False, tickformat=d3("day"), showspikes=True, spikecolor=t.baseline,
                     spikethickness=1, spikedash="solid", spikemode="across")
    fig.update_yaxes(rangemode="tozero")
    _euro_axis(fig)
    return fig


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def signed(value: float, decimals: int = 0) -> str:
    return ("+" if value > 0 else "") + eur(value, decimals)


def pnl(curve: pd.DataFrame, events: pd.DataFrame, t: Tokens) -> go.Figure:
    """Running result as a step line, shaded blue while ahead and orange while behind."""
    # start from zero half a day before the period, so the first day's jump is visible
    start = pd.DataFrame({"day": [curve["day"].iloc[0] - pd.Timedelta(hours=12)], "result": [0.0], "in": [0.0], "out": [0.0]})
    curve = pd.concat([start, curve], ignore_index=True)
    days, result = curve["day"], curve["result"]
    fig = go.Figure()
    for clip, color in ((result.clip(lower=0), t.income), (result.clip(upper=0), t.spending)):
        fig.add_trace(go.Scatter(x=days, y=clip, mode="lines", line=dict(width=0, shape="hv"),
                                 fill="tozeroy", fillcolor=_rgba(color, 0.18), hoverinfo="skip"))
    custom = list(zip([signed(v) for v in result], [eur(v) for v in curve["in"]], [eur(v) for v in curve["out"]]))
    fig.add_trace(go.Scatter(
        x=days, y=result, mode="lines", line=dict(color=t.ink, width=2, shape="hv"), customdata=custom,
        hovertemplate="%{x|" + d3("weekday_day") + "}<br><b>" + _t("Running result: %{customdata[0]}") + "</b><br>"
                      + _t("In: %{customdata[1]}  Out: %{customdata[2]}") + "<extra></extra>",
    ))
    fig.add_hline(y=0, line=dict(color=t.baseline, width=1))

    lookup = dict(zip(days.iloc[1:].dt.normalize(), result.iloc[1:]))
    first, last = days.iloc[1], days.iloc[-1]
    for i, (_, e) in enumerate(events.sort_values("date").iterrows()):
        y = lookup.get(e["date"].normalize())
        if y is None:
            continue
        up = e["amount"] > 0
        # near the edges, lean the label inward so it doesn't sit on the axis or run off the plot
        where = (e["date"] - first) / max(last - first, pd.Timedelta(days=1))
        ax = 46 if where < 0.25 else (-46 if where > 0.75 else 0)
        fig.add_annotation(
            x=e["date"], y=y, text=f"{e['merchant']} <b>{signed(e['amount'])}</b>", showarrow=True,
            arrowhead=0, arrowwidth=1, arrowcolor=t.muted, ax=ax, ay=(-30 - 18 * (i % 2)) if up else (30 + 18 * (i % 2)),
            xanchor="left" if ax > 0 else ("right" if ax < 0 else "center"),
            font=dict(color=t.ink_2, size=12), bgcolor=_rgba(t.page, 0.85), borderpad=2,
        )

    end = curve.iloc[-1]
    color = t.income if end["result"] >= 0 else t.spending
    fig.add_trace(go.Scatter(x=[end["day"]], y=[end["result"]], mode="markers", hoverinfo="skip",
                             marker=dict(color=color, size=9, line=dict(color=t.page, width=2))))
    fig.add_annotation(x=end["day"], y=end["result"], text=f"<b>{signed(end['result'])}</b>", showarrow=False,
                       xanchor="left", xshift=9, font=dict(color=t.ink, size=14))

    _layout(fig, t, 320, hovermode="x unified")
    fig.update_layout(margin=dict(l=4, r=78, t=36, b=4))
    pad = pd.Timedelta(hours=12)
    fig.update_xaxes(range=[days.min() - pad, days.max() + pad], showgrid=False,
                     tickformat=d3("day") if len(days) > 7 else d3("weekday_short"), showspikes=True,
                     spikecolor=t.baseline, spikethickness=1, spikedash="solid", spikemode="across")
    span = max(result.max(), 0) - min(result.min(), 0) or 1.0
    fig.update_yaxes(range=[min(result.min(), 0) - span * 0.22, max(result.max(), 0) + span * 0.22])
    _euro_axis(fig)
    return fig


def categories(cats: pd.DataFrame, t: Tokens, selected: str | None) -> go.Figure:
    cats = cats[cats["spent"] > 0].sort_values("spent")
    colors = [t.spending if (selected in (None, c)) else t.band.replace("0.16", "0.45").replace("0.18", "0.5")
              for c in cats["category"]]
    has_typical = cats["typical"].sum() > 0
    custom = list(zip([eur(v) for v in cats["spent"]], [eur(v) for v in cats["typical"]], [eur(v) for v in cats["previous"]]))
    fig = go.Figure(go.Bar(
        x=cats["spent"], y=cats["category"], orientation="h", marker=dict(color=colors, cornerradius=4),
        text=[eur(v, 0) for v in cats["spent"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=t.ink, size=12), customdata=custom, name=_t("This period"),
        hovertemplate="<b>%{y}</b><br>" + _t("This period: %{customdata[0]}")
                      + ("<br>" + _t("Typical: %{customdata[1]}") if has_typical else "")
                      + "<br>" + _t("Previous: %{customdata[2]}") + "<extra></extra>",
    ))
    if has_typical:
        fig.add_trace(go.Scatter(
            x=cats["typical"], y=cats["category"], mode="markers", name=_t("Typical"),
            marker=dict(symbol="line-ns", size=18, line=dict(color=t.ink, width=2)), hoverinfo="skip",
        ))
    _layout(fig, t, 34 * len(cats) + 40, clickmode="event+select", dragmode=False, bargap=0.32)
    fig.update_layout(margin=dict(l=4, r=64, t=8, b=4))
    fig.update_xaxes(showgrid=True, showticklabels=False)
    fig.update_yaxes(showgrid=False, linecolor="rgba(0,0,0,0)", tickfont=dict(color=t.ink_2, size=13))
    return fig


def treemap(spend: pd.DataFrame, order: list[str], t: Tokens) -> go.Figure:
    colors = category_colors(order, t)
    spend = spend.assign(value=-spend["amount"])
    spend = spend[spend["value"] > 0]
    by_merchant = spend.groupby(["category", "merchant"])["value"].agg(["sum", "count"]).reset_index()
    by_cat = by_merchant.groupby("category")["sum"].sum()
    ids = list(by_cat.index) + [f"{c}/{m}" for c, m in zip(by_merchant["category"], by_merchant["merchant"])]
    labels = list(by_cat.index) + list(by_merchant["merchant"])
    parents = [""] * len(by_cat) + list(by_merchant["category"])
    values = list(by_cat.values) + list(by_merchant["sum"])
    counts = [""] * len(by_cat) + [tn(int(n), "{n} payment", "{n} payments") for n in by_merchant["count"]]
    fills = [colors.get(c, OTHER) for c in by_cat.index] + [colors.get(c, OTHER) for c in by_merchant["category"]]
    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
        marker=dict(colors=fills, line=dict(color=t.page, width=2), cornerradius=4),
        customdata=list(zip([eur(v) for v in values], counts)),
        texttemplate="<b>%{label}</b><br>%{customdata[0]}", textfont=dict(family=FONT, size=13, color="#ffffff"),
        hovertemplate="<b>%{label}</b><br>%{customdata[0]}<br>%{customdata[1]}<extra></extra>",
        tiling=dict(pad=2), pathbar=dict(visible=True, thickness=24, textfont=dict(family=FONT, color=t.ink)),
        root=dict(color=t.page), maxdepth=2,
    ))
    return _layout(fig, t, 420, margin=dict(l=0, r=0, t=0, b=0), uniformtext=dict(minsize=11, mode="hide"))


def daily(spend: pd.DataFrame, period: Period, t: Tokens) -> go.Figure:
    days = pd.date_range(period.start, period.end)
    frame = spend.assign(value=-spend["amount"], day=spend["date"].dt.normalize())
    totals = frame.groupby("day")["value"].sum().reindex(days, fill_value=0.0)
    detail = frame.sort_values("value", ascending=False).groupby("day").apply(
        lambda g: "<br>".join(f"{m}  {eur(v)}" for m, v in zip(g["merchant"][:5], g["value"][:5]))
        + ("<br>" + _t("+{n} more", n=len(g) - 5) if len(g) > 5 else ""),
        include_groups=False,
    ).reindex(days, fill_value=_t("Nothing spent"))
    fig = go.Figure(go.Bar(
        x=days, y=totals.values, marker=dict(color=t.spending, cornerradius=4),
        customdata=list(zip([eur(v) for v in totals.values], detail.values)),
        hovertemplate="<b>%{x|" + d3("weekday_day") + "}: %{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
    ))
    if len(days) > 1 and totals.max() > 0:
        top = totals.idxmax()
        fig.add_annotation(x=top, y=totals[top], text=eur(totals[top], 0), showarrow=False, yshift=12,
                           font=dict(color=t.ink, size=12))
    _layout(fig, t, 240, bargap=0.18 if len(days) > 14 else 0.4)
    fig.update_xaxes(showgrid=False, tickformat=d3("day") if len(days) > 7 else d3("weekday_short"))
    _euro_axis(fig)
    return fig


def monthly(months: pd.DataFrame, period: Period, t: Tokens) -> go.Figure:
    in_period = [(period.start <= m.date() <= period.end) or (m.date() <= period.start <= (m + pd.offsets.MonthEnd(0)).date())
                 for m in months["month"]]
    opacity = [1.0 if hit else 0.55 for hit in in_period]
    # a category axis keeps bars a sensible width however few months there are
    # labels must be unique, or Plotly merges e.g. two Novembers into one bar
    x = [f"{month_name(m, short=True)}<br>’{m:%y}" for m in months["month"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=x, y=months["income"], name=_t("Income"), marker=dict(color=t.income, opacity=opacity, cornerradius=4),
        customdata=[eur(v) for v in months["income"]], hovertemplate=_t("Income: %{customdata}") + "<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=x, y=months["spending"], name=_t("Spending"), marker=dict(color=t.spending, opacity=opacity, cornerradius=4),
        customdata=list(zip([eur(v) for v in months["spending"]], [eur(v) for v in months["net"]])),
        hovertemplate=_t("Spending: %{customdata[0]}") + "<br><b>" + _t("Left over: %{customdata[1]}") + "</b><extra></extra>",
    ))
    _layout(fig, t, 300, barmode="group", bargroupgap=0.08, hovermode="x unified", showlegend=True,
            clickmode="event+select", dragmode=False,
            legend=dict(orientation="h", x=0, y=1.12, font=dict(color=t.ink_2), itemclick=False, itemdoubleclick=False))
    fig.update_xaxes(showgrid=False, type="category", tickangle=0,
                     range=[-0.5, max(len(months), 6) - 0.5])
    _euro_axis(fig)
    return fig


def spread(months: pd.DataFrame, period: Period, t: Tokens) -> go.Figure:
    """One column per year: a dot per month's spending, a box across the middle half, the year's total on top."""
    years = sorted(months["year"].unique())
    fig = go.Figure()
    for i, year in enumerate(years):
        rows = months[months["year"] == year].reset_index(drop=True)
        fig.add_trace(go.Box(
            x=[i] * len(rows), y=rows["spending"], width=0.5, boxpoints=False, hoverinfo="skip",
            fillcolor=t.band, line=dict(color=t.muted, width=1.5), whiskerwidth=0.4,
        ))
        # spread the dots sideways in a fixed pattern so the chart doesn't shuffle between reruns
        offsets = [((k * 7) % 11 - 5) * 0.035 for k in range(len(rows))]
        focus = [period.start <= m.date() <= period.end for m in rows["month"]]
        fig.add_trace(go.Scatter(
            x=[i + o for o in offsets], y=rows["spending"], mode="markers",
            marker=dict(color=t.spending, size=[12 if f else 9 for f in focus], opacity=[1.0 if f else 0.7 for f in focus],
                        line=dict(color=[t.ink if f else t.page for f in focus], width=[2.5 if f else 1.5 for f in focus])),
            customdata=[(month(m), eur(v, 0), m.date().isoformat()) for m, v in zip(rows["month"], rows["spending"])],
            hovertemplate="%{customdata[0]}<br><b>" + _t("Spent %{customdata[1]}") + "</b><extra></extra>",
        ))
        n = len(rows)
        label = f"<b>{eur(rows['spending'].sum(), 0)}</b>" + ("<br>" + tn(n, "in {n} month", "in {n} months") if n < 12 else "")
        fig.add_annotation(x=i, y=1, yref="paper", yanchor="bottom", text=label, showarrow=False,
                           font=dict(color=t.ink, size=12))
    _layout(fig, t, 300, clickmode="event+select", dragmode=False)
    fig.update_layout(margin=dict(l=4, r=12, t=44, b=4))
    fig.update_xaxes(tickmode="array", tickvals=list(range(len(years))), ticktext=[str(y) for y in years],
                     range=[-0.6, max(len(years), 3) - 0.4], showgrid=False, tickfont=dict(color=t.ink_2, size=13))
    fig.update_yaxes(rangemode="tozero")
    _euro_axis(fig)
    return fig


def anomalies(payments: pd.DataFrame, found: list, period: Period, t: Tokens) -> go.Figure:
    """Every payment of the period as a dot by size; the ones that stand out are coloured and ringed."""
    flagged = {a.tx_id: a for a in found if a.tx_id}
    rows = payments[payments["amount"].abs() >= 0.01]
    calm = rows[~rows["id"].isin(flagged)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=calm["date"], y=calm["amount"].abs(), mode="markers",
        marker=dict(color=t.baseline, size=7, line=dict(color=t.page, width=1)),
        customdata=list(zip(calm["merchant"], [eur(v) for v in calm["amount"]])),
        hovertemplate="%{x|" + d3("day") + "}  %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
    ))
    hits = rows[rows["id"].isin(flagged)]
    if len(hits):
        notes = [flagged[i] for i in hits["id"]]
        fig.add_trace(go.Scatter(
            x=hits["date"], y=hits["amount"].abs(), mode="markers",
            marker=dict(color=[t.income if v > 0 else t.spending for v in hits["amount"]], size=13,
                        line=dict(color=t.ink, width=2)),
            customdata=[(a.label, _wrap(a.text.replace("**", ""))) for a in notes],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
        ))
    expected = [a for a in found if a.kind == "missing"]
    if expected:
        fig.add_trace(go.Scatter(
            x=[pd.Timestamp(a.date) for a in expected], y=[abs(a.amount) for a in expected], mode="markers",
            marker=dict(color="rgba(0,0,0,0)", size=13, line=dict(color=t.ink, width=2), symbol="circle"),
            customdata=[(a.label, _wrap(a.text.replace("**", ""))) for a in expected],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
        ))
    _layout(fig, t, 300)
    fig.update_xaxes(range=[pd.Timestamp(period.start) - pd.Timedelta(hours=18), pd.Timestamp(period.end) + pd.Timedelta(hours=18)],
                     showgrid=False, tickformat=d3("day"))
    ticks = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
    fig.update_yaxes(type="log", tickvals=ticks, ticktext=[eur(v, 0) for v in ticks])
    return fig


def _wrap(text: str, width: int = 60) -> str:
    """Hover labels don't wrap by themselves."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return "<br>".join(lines + [line])


def balance(history: pd.DataFrame, period: Period, t: Tokens) -> go.Figure:
    fig = go.Figure()
    several = history["account"].nunique() > 1
    for i, (account, frame) in enumerate(history.groupby("account")):
        color = t.categories[i % len(t.categories)] if several else t.income
        fig.add_trace(go.Scatter(
            x=frame["date"], y=frame["balance"], mode="lines", name=account, line=dict(color=color, width=2),
            customdata=[eur(v) for v in frame["balance"]],
            hovertemplate="%{x|" + d3("day_year") + "}<br><b>%{customdata}</b><extra>" + account + "</extra>",
        ))
        last = frame.iloc[-1]
        fig.add_annotation(x=last["date"], y=last["balance"], text=f"<b>{eur(last['balance'], 0)}</b>",
                           showarrow=False, xanchor="right", yshift=14, font=dict(color=t.ink, size=13))
    first, last_day = history["date"].min(), history["date"].max()
    x0, x1 = max(pd.Timestamp(period.start), first), min(pd.Timestamp(period.end) + pd.Timedelta(days=1), last_day)
    if x0 < x1:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=t.income, opacity=0.08, line_width=0)
    _layout(fig, t, 300, hovermode="x unified", showlegend=several,
            legend=dict(orientation="h", x=0, y=1.14, font=dict(color=t.ink_2)))
    short = (history["date"].max() - history["date"].min()).days < 75 if len(history) else True
    fig.update_xaxes(showgrid=False, tickformat=d3("day") if short else d3("month_year"))
    _euro_axis(fig)
    return fig


def heatmap(grid: pd.DataFrame, t: Tokens) -> go.Figure:
    pivot = grid.pivot(index="weekday", columns="week", values="spent")
    labels = grid.assign(label=grid["date"].map(weekday_day) + ": " + grid["spent"].map(eur))
    text = labels.pivot(index="weekday", columns="week", values="label").fillna("").values
    spent_days = grid.loc[grid["spent"] > 0, "spent"]
    cap = float(spent_days.quantile(0.9)) if len(spent_days) else 1.0
    steps = len(t.heat) - 1
    fig = go.Figure(go.Heatmap(
        z=pivot.values, x=pivot.columns, y=WEEKDAYS[language()],
        colorscale=[[i / steps, c] for i, c in enumerate(t.heat)], zmin=0, zmax=cap,
        xgap=3, ygap=3, text=text, hovertemplate="%{text}<extra></extra>",
        colorbar=dict(thickness=10, len=0.9, outlinewidth=0, tickformat=",.0f", ticksuffix=" €",
                      tickfont=dict(color=t.muted, size=11)),
    ))
    _layout(fig, t, 250)
    fig.update_xaxes(showgrid=False, tickformat=d3("day"), linecolor="rgba(0,0,0,0)")
    fig.update_yaxes(showgrid=False, autorange="reversed", linecolor="rgba(0,0,0,0)")
    return fig


def savings_rate(per_month: pd.DataFrame, t: Tokens) -> go.Figure:
    """The share of income left over, month by month, with the median across them as a line."""
    rate = per_month["rate"].fillna(0.0)
    x = [f"{month_name(m, short=True)}<br>’{m:%y}" for m in per_month["month"]]
    fig = go.Figure(go.Bar(
        x=x, y=rate, marker=dict(color=[t.income if r >= 0 else t.spending for r in rate], cornerradius=4),
        customdata=list(zip([month(m) for m in per_month["month"]], [pct(r) for r in rate], [eur(v) for v in per_month["net"]])),
        hovertemplate="%{customdata[0]}<br><b>" + _t("Savings rate: %{customdata[1]}") + "</b><br>"
                      + _t("Left over: %{customdata[2]}") + "<extra></extra>",
    ))
    median = float(per_month["rate"].median()) if per_month["rate"].notna().any() else 0.0
    fig.add_hline(y=median, line=dict(color=t.ink, width=1.5, dash="dot"))
    fig.add_annotation(x=1, xref="paper", y=median, text=_t("median {rate}", rate=pct(median)), showarrow=False,
                       xanchor="right", yshift=10, font=dict(color=t.ink, size=12))
    _layout(fig, t, 260, bargap=0.3)
    fig.update_xaxes(showgrid=False, type="category", tickangle=0)
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    return fig


def fixed_calendar(items: list, paydays: list, t: Tokens, order: list[str]) -> go.Figure:
    """When in the month the monthly payments go out: a bar per day, the running total, and the paydays."""
    from .analysis import due_day
    colors = colors_for(sorted({r.category for r in items}), order, t)
    days = list(range(1, 32))
    fig = go.Figure()
    by_category: dict[str, dict[int, list]] = {}
    for r in items:
        by_category.setdefault(r.category, {}).setdefault(due_day(r), []).append(r)
    for name, per_day in sorted(by_category.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99):
        amounts = [sum(r.typical for r in per_day.get(d, [])) for d in days]
        who = ["<br>".join(f"{r.merchant}  {eur(r.typical)}" for r in per_day.get(d, [])) for d in days]
        fig.add_trace(go.Bar(x=days, y=amounts, name=name, marker=dict(color=colors.get(name, OTHER), cornerradius=3),
                             customdata=who, hovertemplate="<b>" + name + "</b><br>%{customdata}<extra></extra>"))
    total = [sum(r.typical for r in items if due_day(r) <= d) for d in days]
    fig.add_trace(go.Scatter(
        x=days, y=total, mode="lines", line=dict(color=t.ink, width=2, shape="hv"), name=_t("Running total"),
        customdata=[eur(v, 0) for v in total], hovertemplate=_t("By day {x}: %{customdata}").replace("{x}", "%{x}")
        + "<extra></extra>",
    ))
    for day_of_month, label in paydays:
        fig.add_vline(x=day_of_month, line=dict(color=t.income, width=2, dash="dot"))
        fig.add_annotation(x=day_of_month, y=1, yref="paper", text=label, showarrow=False, yanchor="bottom",
                           font=dict(color=t.income, size=12))
    _layout(fig, t, 300, barmode="stack", bargap=0.25, showlegend=True, hovermode="closest",
            legend=dict(orientation="h", x=0, y=-0.18, font=dict(color=t.ink_2)))
    fig.update_layout(margin=dict(l=4, r=12, t=28, b=4))
    fig.update_xaxes(showgrid=False, tickmode="array", tickvals=[1, 5, 10, 15, 20, 25, 31], range=[0.4, 31.6])
    fig.update_yaxes(rangemode="tozero")
    _euro_axis(fig)
    return fig


def fixed_history(history: pd.DataFrame, t: Tokens, order: list[str]) -> go.Figure:
    """What the fixed costs came to each month, stacked by category, and their share of income as a line."""
    names = [c for c in history.columns if c not in ("month", "income")]
    names.sort(key=lambda c: order.index(c) if c in order else 99)
    colors = colors_for(names, order, t)
    x = [f"{month_name(m, short=True)}<br>’{m:%y}" for m in history["month"]]
    fig = go.Figure()
    for name in names:
        fig.add_trace(go.Bar(x=x, y=history[name], name=name, marker=dict(color=colors.get(name, OTHER)),
                             customdata=[eur(v) for v in history[name]],
                             hovertemplate=name + ": %{customdata}<extra></extra>"))
    fixed_total = history[names].sum(axis=1)
    share = (fixed_total / history["income"].where(history["income"] > 0)).astype(float)
    fig.add_trace(go.Scatter(
        x=x, y=share, mode="lines+markers", yaxis="y2", name=_t("Share of income"),
        line=dict(color=t.ink, width=2), marker=dict(size=6, color=t.ink),
        customdata=[pct(v) if v == v else "–" for v in share],
        hovertemplate=_t("Share of income: %{customdata}") + "<extra></extra>",
    ))
    _layout(fig, t, 320, barmode="stack", bargap=0.3, showlegend=True, hovermode="x unified",
            legend=dict(orientation="h", x=0, y=-0.2, font=dict(color=t.ink_2)))
    fig.update_xaxes(showgrid=False, type="category", tickangle=0)
    _euro_axis(fig)  # both y axes, so the share's own axis is set after it
    top = float(share.max()) if share.notna().any() else 0.5
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False, rangemode="tozero", tickformat=".0%",
                                  ticksuffix="", dtick=0.1 if top < 0.8 else 0.25, tickfont=dict(color=t.muted, size=11)))
    return fig


def fixed_by_category(items: list, t: Tokens, order: list[str]) -> go.Figure:
    """The yearly cost of the fixed payments per category, the payments inside on hover."""
    colors = colors_for(sorted({r.category for r in items}), order, t)
    totals: dict[str, float] = {}
    inside: dict[str, list[str]] = {}
    for r in sorted(items, key=lambda r: -r.yearly_cost):
        totals[r.category] = totals.get(r.category, 0.0) + r.yearly_cost
        inside.setdefault(r.category, []).append(f"{r.merchant}  {eur(r.yearly_cost, 0)}")
    names = sorted(totals, key=totals.get)
    fig = go.Figure(go.Bar(
        x=[totals[n] for n in names], y=names, orientation="h",
        marker=dict(color=[colors.get(n, OTHER) for n in names], cornerradius=4),
        text=[f"{eur(totals[n], 0)}  ·  {eur(totals[n] / 12, 0)}/{_t('mo')}" for n in names], textposition="outside",
        cliponaxis=False, textfont=dict(color=t.ink, size=12),
        customdata=["<br>".join(inside[n][:8]) for n in names],
        hovertemplate="<b>%{y}</b><br>%{customdata}<extra></extra>",
    ))
    _layout(fig, t, 38 * len(names) + 40, bargap=0.3)
    fig.update_layout(margin=dict(l=4, r=150, t=8, b=4))
    fig.update_xaxes(showgrid=True, showticklabels=False)
    fig.update_yaxes(showgrid=False, linecolor="rgba(0,0,0,0)", tickfont=dict(color=t.ink_2, size=13))
    return fig


def price_history(charges: pd.DataFrame, t: Tokens) -> go.Figure:
    """Every charge of one recurring payment, so a price change shows as a step."""
    fig = go.Figure(go.Scatter(
        x=charges["date"], y=charges["amount"], mode="lines+markers",
        line=dict(color=t.spending, width=2, shape="hv"), marker=dict(size=7, color=t.spending, line=dict(color=t.page, width=1.5)),
        customdata=[eur(v) for v in charges["amount"]],
        hovertemplate="%{x|" + d3("day_year") + "}<br><b>%{customdata}</b><extra></extra>",
    ))
    _layout(fig, t, 220)
    low, high = float(charges["amount"].min()), float(charges["amount"].max())
    pad = max((high - low) * 0.25, high * 0.05, 1.0)
    fig.update_yaxes(range=[max(0.0, low - pad), high + pad])
    fig.update_xaxes(showgrid=False, tickformat=d3("month_year"))
    _euro_axis(fig)
    return fig
