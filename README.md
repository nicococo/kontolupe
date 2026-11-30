# Kontolupe

**See where your money goes, without handing your bank data to anyone.**

[![Try the demo in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kontolupe.streamlit.app/)

Kontolupe (German for *account magnifier*) turns the CSV exports from your online banking into a clear
overview of your finances: what came in, what went out, where it went, what's fixed every month and what
looks odd. It runs on your own computer. There's no account, no cloud, no bank login and no tracking.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/overview-dark.png">
  <img alt="The overview: last month's spending and income in one sentence, the running result through the month, and the key figures" src="docs/screenshots/overview-light.png">
</picture>

## Why another finance app?

Apps like Finanzguru give you a good overview, but they ask for your bank login, keep your transactions on
their servers, and earn money by selling you contracts. Kontolupe is the opposite approach:

- **Private by design.** Your files are read on your computer and stay there. The app contacts no server
  at all, not even for fonts, and you can check that in your browser's network tab.
- **A more complete overview.** Running result through the month, a fixed-costs radar, a cushion figure
  ("how much do I need on the 1st to never go below zero?"), month-to-month spread per year, a spending heatmap
  and anomaly detection, all explained in plain sentences.
- **Simple to run and to understand.** One command to start. Your data is a folder of CSV files; your edits
  are one JSON file next to them. Nothing to migrate, nothing to lose.
- **Open source.** Read the code, change the rules, keep it forever.

*Kontolupe isn't affiliated with Finanzguru or any bank.*

## Try it in one minute

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), a small Python tool manager.

```sh
uvx --from git+https://github.com/nicococo/kontolupe kontolupe --demo
```

This starts Kontolupe with **made-up data** for an invented household and opens it at
<http://localhost:8501>. Look around; nothing is saved. The sidebar button **Add a demo account with
generated content** adds another made-up household, with its own account number, marked "(Demo)". It works
the same with your own data, and you remove a demo account on the Import page like any other file.

There's also an [online version](https://kontolupe.streamlit.app/) on Streamlit Community Cloud, with the
same button.
Files you add there stay only in your session's memory on the server: nothing is written to disk, other
visitors can't see them, and they're gone when you close or reload the tab. Still, that's someone else's
server, so for your real bank data, run Kontolupe on your own computer.

## Use it with your own data

```sh
git clone https://github.com/nicococo/kontolupe
cd kontolupe
uv run kontolupe
```

The first start opens the **Import** page. Drop the CSV export from your online banking there, check the
preview, and add it. Kontolupe keeps the files in `./data` (or any folder you name with `--data`):

```sh
uv run kontolupe --data ~/Documents/Finanzen
```

Add a new export whenever you like: overlapping exports are fine, duplicates are recognised.

| Option | What it does |
|---|---|
| `--data FOLDER` | where your exports and edits live (default `./data`, or `$KONTOLUPE_DATA`) |
| `--demo` | start with made-up data instead |
| `--port 8600` | use another port |
| `--lan` | allow other devices on your network to open it, and show its network address (there is no login, so only on a network you trust) |

### Which banks?

- **DKB**: current and older (before 2023) CSV exports are read directly.
  In online banking: *Konto → Umsätze → pick a period → Exportieren → CSV*.
- **Any other bank**: drop the CSV on the Import page and say once which column is the date, the amount, the
  counterparty and the purpose. Kontolupe saves it as a *Kontolupe CSV* (below), which it always reads.

Pull requests that add a bank's layout to [`parse.py`](src/kontolupe/parse.py) are very welcome.

### Several accounts

Drop the exports of all your accounts on the Import page, from DKB or any other bank. Kontolupe tells them
apart by IBAN (or by the name you give a mapped export), so a current account, a joint account and a
savings account can live in the same data folder.

- **Pick accounts in the sidebar**: choose one or several, or leave the picker empty to see all accounts
  combined. Every view and period follows your choice.
- **Same names, still apart**: two accounts that are both called "Girokonto" show up as
  "Girokonto …4821" and "Girokonto …0617".
- **Per-account balances**: the balance chart draws a line per account, and an overdraft is flagged for the
  account it happened in.
- **Moves between your accounts** are sorted as *Transfers*, which stay out of income and spending, so
  combining accounts doesn't count money twice.
- **Try it without your own data**: *Add a demo account with generated content* in the sidebar adds made-up
  accounts, each with a new account number and marked "(Demo)".

## What's inside

| View | What it answers |
|---|---|
| **Overview** | How did the month go? Spending and income in one sentence, the running result day by day, the cushion you need to stay above zero, and a few plain-language insights. |
| **Spending** | Where did it go? Categories against a typical month, merchants inside each category, spending per day and its pace. |
| **Fixed costs** | What's spoken for before you buy anything? Subscriptions and contracts found automatically, with price changes and payments that stopped. |
| **Long view** | How do months compare? Income and spending per month, the spread of months per year, your balance over time, a weekday heatmap. |
| **Anomalies** | What looks wrong? Unusual amounts, double charges, payments or salary that didn't arrive, new subscriptions, price changes, overdrafts, returned debits. Mark one as fine and it won't be flagged again. |
| **Transactions** | Search everything, change a payment's category or a merchant's name right in the table. |
| **Import** | Add exports, preview them, map columns for other banks, remove files. |

Every period works with every view: last month, this month, last or this week, the last 30 or 7 days,
any single month, or a custom range. With several accounts, pick the ones to look at in the sidebar, or
leave it empty to see them all combined.

<table>
  <tr>
    <td><img alt="Spending by category and merchant" src="docs/screenshots/spending.png"></td>
    <td><img alt="Anomalies: payments that don't fit your history" src="docs/screenshots/anomalies.png"></td>
  </tr>
  <tr>
    <td><img alt="Fixed costs found automatically" src="docs/screenshots/fixed-costs.png"></td>
    <td><img alt="The spread of monthly spending per year" src="docs/screenshots/long-view.png"></td>
  </tr>
</table>

## Categories

Payments are sorted by rules: regular expressions matched against the counterparty and purpose, first match
wins. The defaults in [`rules.toml`](src/kontolupe/rules.toml) know common German supermarkets, fuel
stations, streaming services, insurers and so on.

- **Quick fixes in the app**: in *Transactions*, change a payment's category, or a merchant's category or
  name for every payment at once. You can add your own categories there too. These edits are saved to
  `edits.json` in your data folder; delete it to undo them all.
- **Your own rules**: copy [`rules.toml`](src/kontolupe/rules.toml) into your data folder and edit it.
  Kontolupe then uses yours instead and picks up changes as soon as you save.

## Your data folder

```
data/
├── 30-11-2026_Umsatzliste_Girokonto.csv   your exports, as downloaded
├── sparkasse.kontolupe.csv                another bank's export, after mapping its columns
├── edits.json                             your categories, names and "looks fine" marks
└── rules.toml                             optional: your own categorisation rules
```

### Kontolupe CSV

A plain format for any bank: account details as `#` lines, then one payment per row, ISO dates and
`.` as the decimal point. Only `date`, `amount` and `counterparty` are required.

```
# Kontolupe CSV v1
# account: DE02120300000000202051
# account_name: Girokonto
# balance: 2026-11-30;1968.16
date;amount;counterparty;purpose;type;status;iban;creditor_id;mandate;reference
2026-11-28;-16.12;Amazon;Bestellung 302-8382607;;Gebucht;;;;
2026-11-27;2650.00;Brightwave Software GmbH;Gehalt;;Gebucht;;;;
```

The `balance` line is optional: with it, Kontolupe can draw your balance over time.

## Privacy, precisely

- Kontolupe reads and writes only the data folder you give it. Started without one, as the online version
  is, it writes nothing at all: files and edits stay in the session's memory and are gone when it ends.
- The browser talks only to the Kontolupe process on your computer. The typeface is bundled and
  Streamlit's usage statistics are switched off.
- By default only your own computer can open the app. `--lan` opens it to your network; there is no login,
  so use that only at home.
- The Import page "uploads" from your browser to the Kontolupe process, which runs on the same machine or
  one you chose.

## Development

```sh
uv sync
uv run pytest                    # the test suite
uv run kontolupe --demo          # look at it
uv run python -m kontolupe.demo examples   # write another made-up account's exports
```

The code is small and plain: [`parse.py`](src/kontolupe/parse.py) reads exports,
[`categorize.py`](src/kontolupe/categorize.py) applies rules, [`edits.py`](src/kontolupe/edits.py) layers your
edits on top, [`analysis.py`](src/kontolupe/analysis.py) and [`anomalies.py`](src/kontolupe/anomalies.py) do the
maths, [`charts.py`](src/kontolupe/charts.py) draws with Plotly, and [`app.py`](src/kontolupe/app.py) is the
Streamlit app. Built with [Streamlit](https://streamlit.io), [pandas](https://pandas.pydata.org) and
[Plotly](https://plotly.com/python/).

### Roadmap

- Run entirely in the browser with [stlite](https://github.com/whitphx/stlite) (no install, still no server)
- More bank layouts out of the box
- Direct, local bank sync via FinTS

## Changelog

What changed in each release is in [CHANGELOG.md](CHANGELOG.md).

## License

MIT for the code. The bundled Schibsted Grotesk typeface is under the
[SIL Open Font License](src/kontolupe/static/OFL.txt).
