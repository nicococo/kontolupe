# Kontolupe

**The open-source replacement for Finanzguru's analysis. No bank login, no cloud, no contracts to sell you.**

[![Try the demo in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kontolupe.streamlit.app/)
[![PyPI](https://img.shields.io/pypi/v/kontolupe)](https://pypi.org/project/kontolupe/)
[![CI](https://github.com/nicococo/kontolupe/actions/workflows/ci.yml/badge.svg)](https://github.com/nicococo/kontolupe/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/nicococo/kontolupe/badges/coverage.json)](https://github.com/nicococo/kontolupe/actions/workflows/ci.yml)

English · [**Deutsch ↓**](#auf-deutsch) · [**FAQ**](https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.md)

Finanzguru wants your bank login, keeps your transactions on its servers and earns its money selling you
contracts. Kontolupe (German for *account magnifier*) does the part you actually came for: where your money
goes, what's spoken for every month, what looks wrong, and how far financial independence is. It works from
the CSV exports your bank already gives you, runs on your own computer, and nothing leaves it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/overview-dark.png">
  <img alt="The overview: last month's spending and income in one sentence, the running result through the month, and the key figures" src="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/overview-light.png">
</picture>

## Why not just use Finanzguru?

Because your bank data is nobody's business model. Kontolupe is the opposite approach:

- **Private by design.** Your files are read on your computer and stay there. The app contacts no server
  at all, not even for fonts, and you can check that in your browser's network tab.
- **A more complete overview.** Running result through the month, a fixed-costs radar, a cushion figure
  ("how much do I need on the 1st to never go below zero?"), month-to-month spread per year, a spending heatmap,
  anomaly detection and a FIRE view, all explained in plain sentences, in English or German.
- **Simple to run and to understand.** One command to start. Your data is a folder of CSV files; your edits
  are one JSON file next to them. Nothing to migrate, nothing to lose.
- **Open source.** Read the code, change the rules, keep it forever.

The trade-off, honestly: you download a CSV export now and then instead of an automatic sync, and Kontolupe
analyses your money but doesn't switch your contracts for you.

*Kontolupe isn't affiliated with Finanzguru or any bank.*

## Try it in one minute

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), a small Python tool manager.

```sh
uvx kontolupe --demo
```

This starts Kontolupe with **made-up data** for an invented household and opens it at
<http://localhost:8501>. Look around; nothing is saved. The sidebar button **Add a demo account with
generated content** adds another made-up household, with its own account number, marked "(Demo)". It works
the same with your own data, and you remove a demo account on the Import page like any other file.

There's also an [online version](https://kontolupe.streamlit.app/) on Streamlit Community Cloud, with the
same button.
Files you add there stay only in your session's memory on the server: nothing is written to disk, other
visitors can't see them, and they're gone when you close or reload the tab. Still, that's someone else's
server (Snowflake's, in the US), so for your real bank data, run Kontolupe on your own computer. The
[FAQ](https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.md#the-online-demo) has the details.

## Use it with your own data

```sh
uvx kontolupe --data ~/Documents/Finanzen
```

The first start opens the **Import** page. Drop the CSV export from your online banking there, check the
preview, and add it. Kontolupe keeps the files in the folder you named (without `--data`, in `./data` wherever
you start it). To install it for good, `uv tool install kontolupe` and then just `kontolupe --data …`;
`pip install kontolupe` works too. `uvx kontolupe@latest` or `uv tool upgrade kontolupe` updates it.

Add a new export whenever you like: overlapping exports are fine, duplicates are recognised.

| Option | What it does |
|---|---|
| `--data FOLDER` | where your exports and edits live (default `./data`, or `$KONTOLUPE_DATA`) |
| `--demo` | start with made-up data instead |
| `--port 8600` | use another port |
| `--lan` | allow other devices on your network to open it, and show its network address (there is no login, so only on a network you trust) |

### Which banks?

These exports are read directly; the Import page tells you where each bank hides its CSV export.

| Bank | Notes |
|---|---|
| **DKB** | current and older (before 2023) exports, with balance |
| **ING** | with balance when the export includes the *Saldo* line |
| **Sparkasse**, **LBBW/BW-Bank** | *CSV-CAMT V2* (best) and *CSV-MT940*; pending bookings are marked |
| **Volksbank, Raiffeisenbank, Sparda, PSD, GLS** | the Atruvia export, with balance after each booking |
| **Deutsche Bank, Postbank, norisbank** | current and older layout, *Soll/Haben* columns, with balance |
| **Commerzbank** | current and older layout |
| **N26** | current and older layout |
| **C24**, **Vivid** | |
| **comdirect**, **Revolut** | from published descriptions, not yet tested with a real export: please report what goes wrong |

**Any other bank**: drop the CSV on the Import page and say once which column is the date, the amount, the
counterparty and the purpose. Kontolupe saves it as a *Kontolupe CSV* (below), which it always reads.

**Add a bank yourself**: each layout is a short entry in [`banks.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/banks.toml): which
columns identify it, which column holds the date, amount and counterparty, and where the IBAN and balance are.
Put a `banks.toml` with your own entries in your data folder and Kontolupe tries them first. Pull requests that
add a layout to the built-in file are very welcome; a few made-up rows in the bank's shape for the tests help.

PayPal isn't on the list on purpose: its payments show up again in your bank account, so they would count twice.

### Several accounts

Drop the exports of all your accounts on the Import page, from DKB or any other bank. Kontolupe tells them
apart by IBAN (or by the name you give a mapped export), so a current account, a joint account and a
savings account can live in the same data folder.

- **Pick accounts in the sidebar**: choose one or several, or leave the picker empty to see all accounts
  combined. Every view and period follows your choice.
- **Same names, still apart**: accounts carry their bank's name ("ING Girokonto", "DKB Girokonto"), and two
  that are still called the same show up as "DKB Girokonto …4821" and "DKB Girokonto …0617".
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
| **Fixed costs** | What's spoken for before you buy anything? Subscriptions and contracts found automatically, with price changes and payments that stopped. Their share of your regular income, what's left after them, what to put aside each month for payments that come only a few times a year, when in the month they go out (next to your paydays), the next 30 days, what they actually cost month by month, a price history per contract, and your regular income. Edit them right in the table: correct a payment, delete a row to leave it out, add one your exports can't show, or add one from your payments that wasn't detected. |
| **Long view** | How do months compare? Income and spending per month, the spread of months per year, your balance over time, a weekday heatmap. |
| **FIRE** | How far is financial independence? Savings rate over the last 12 months, your FIRE number (and a lean one for essentials only), years to get there, what 100 € a month less spending changes, your biggest levers, and how many months your balance covers. |
| **Anomalies** | What looks wrong? Unusual amounts, double charges, payments or salary that didn't arrive, new subscriptions, price changes, overdrafts, returned debits. Mark one as fine and it won't be flagged again. |
| **Transactions** | Search everything, change a payment's category or a merchant's name right in the table. *Suggestions* offers one-click tidying: a category for uncategorised merchants, learned from the ones you've already sorted; merchants that are the same one under several names ("Lidl sagt Danke", "LIDL 4711"); and merchants whose payments ended up in several categories. |
| **Import** | Add exports, preview them, map columns for other banks, remove files. |

Every period works with every view: last month, this month, last or this week, the last 30 or 7 days,
any single month, or a custom range. With several accounts, pick the ones to look at in the sidebar, or
leave it empty to see them all combined. The language switch at the bottom of the sidebar shows everything in
English or German; it starts in your browser's language, and `?lang=de` in a link picks German.

### The FIRE view

For the financial-independence crowd: it looks at your last 12 full months (at least three), independent of
the period in the sidebar.

- **Savings rate**: income minus spending, as a share of income, per month and over the year. Money moved to
  savings or a broker (Trade Republic, Scalable, ETF savings plans, and so on: the *Investments* category)
  counts as kept, not spent.
- **FIRE number**: a year's spending divided by your withdrawal rate (3–4 %, 3.5 % by default), and a *lean*
  number for essentials only: housing, groceries, utilities, insurance, health, mobility, phone, kids, fees.
- **Years to FI**: from what you've invested so far, what you save a year and a real return you pick (5 % by
  default). The inputs are kept in `edits.json`.
- **Levers**: what 100 € a month less spending does to the number and the date, your three biggest
  categories as a share of the FIRE number, how much of your spending is fixed, and how many months your
  balance would cover.
- **The classic table**: years to financial independence by savings rate, from nothing, with yours marked.

<table>
  <tr>
    <td><img alt="Spending by category and merchant" src="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/spending.png"></td>
    <td><img alt="Anomalies: payments that don't fit your history" src="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/anomalies.png"></td>
  </tr>
  <tr>
    <td><img alt="Fixed costs found automatically" src="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/fixed-costs.png"></td>
    <td><img alt="The spread of monthly spending per year" src="https://raw.githubusercontent.com/nicococo/kontolupe/main/docs/screenshots/long-view.png"></td>
  </tr>
</table>

## Categories

Payments are sorted by rules: regular expressions matched against the counterparty and purpose, first match
wins. The defaults in [`rules.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/rules.toml) know common German supermarkets, fuel
stations, streaming services, insurers and so on.

- **Quick fixes in the app**: in *Transactions*, change a payment's category, or a merchant's category or
  name for every payment at once. You can add your own categories there too. These edits are saved to
  `edits.json` in your data folder; delete it to undo them all.
- **Your own rules**: copy [`rules.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/rules.toml) into your data folder and edit it.
  Kontolupe then uses yours instead and picks up changes as soon as you save.

## Your data folder

```
data/
├── 30-11-2026_Umsatzliste_Girokonto.csv   your exports, as downloaded
├── sparkasse.kontolupe.csv                another bank's export, after mapping its columns
├── edits.json                             your categories, names, "looks fine" marks and FIRE inputs
├── rules.toml                             optional: your own categorisation rules
└── banks.toml                             optional: your own bank layouts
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

More questions, from bank exports to how the FIRE number is calculated: see the [FAQ](https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.md).

## Auf Deutsch

**Die Open-Source-Alternative zur Finanzguru-Analyse. Ohne Bank-Login, ohne Cloud, ohne Verträge, die dir
jemand verkaufen will.**

[![Demo auf Deutsch ausprobieren](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kontolupe.streamlit.app/?lang=de)

[**Häufige Fragen**](https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.de.md): Datenschutz, Online-Demo, Installation, Banken, Kategorien und wie die Zahlen
berechnet werden.

Kontolupe macht aus den CSV-Exporten deines Onlinebankings eine klare Übersicht deiner Finanzen: was reinkam,
was rausging, wohin es ging, was jeden Monat fest verplant ist und was auffällt. Es läuft auf deinem eigenen
Computer. Kein Konto, keine Cloud, kein Bank-Login, kein Tracking. Die ganze Oberfläche gibt es auf Deutsch
und Englisch.

**Warum nicht einfach Finanzguru?** Finanzguru will deinen Bank-Login, speichert deine Umsätze auf seinen
Servern und verdient an Verträgen, die es dir vermittelt. Deine Bankdaten sind aber kein Geschäftsmodell.
Kontolupe liest nur Dateien, die du selbst herunterlädst, und schickt nichts irgendwohin: nicht einmal
Schriften werden nachgeladen, das kannst du im Netzwerk-Tab deines Browsers prüfen. Der Haken, ehrlich gesagt:
Du lädst ab und zu einen CSV-Export herunter, statt automatisch zu synchronisieren, und Kontolupe analysiert
dein Geld, wechselt aber keine Verträge für dich. Kontolupe gehört weder zu Finanzguru noch zu einer Bank.

### Ausprobieren

Mit [uv](https://docs.astral.sh/uv/getting-started/installation/) startet ein Befehl Kontolupe mit
erfundenen Daten unter <http://localhost:8501>:

```sh
uvx kontolupe --demo
```

Oder [online auf Streamlit Community Cloud](https://kontolupe.streamlit.app/?lang=de): Dort bleiben
hochgeladene Dateien nur im Speicher deiner Sitzung, nichts wird auf die Festplatte geschrieben, andere sehen
nichts davon, und alles ist weg, sobald du den Tab schließt. Es ist trotzdem ein fremder Server (von Snowflake, in den
USA), also nimm für deine echten Umsätze lieber die lokale Version.

### Mit deinen eigenen Daten

```sh
uvx kontolupe --data ~/Dokumente/Finanzen
```

Dauerhaft installieren: `uv tool install kontolupe`, danach reicht `kontolupe --data …`. Auch
`pip install kontolupe` geht.

Beim ersten Start öffnet sich die Import-Seite. Zieh deinen CSV-Export hinein, prüf die Vorschau und füg ihn
hinzu. Überlappende Exporte sind kein Problem, doppelte Buchungen werden erkannt.

**Direkt gelesen werden**: DKB, ING, Sparkasse (CSV-CAMT V2 und CSV-MT940, auch LBBW/BW-Bank), Volksbank,
Raiffeisenbank, Sparda, PSD und GLS, Deutsche Bank, Postbank und norisbank, Commerzbank, N26, C24 und Vivid;
comdirect und Revolut nach veröffentlichten Beschreibungen, noch ohne echten Test. **Jede andere Bank** geht
auch: Kontolupe fragt einmal, welche Spalte was ist. Eigene Formate kannst du in einer `banks.toml` in deinem
Datenordner beschreiben.

### Was drin ist

- **Übersicht**: Ausgaben und Einnahmen in einem Satz, das laufende Ergebnis Tag für Tag, der Puffer, den du
  am Monatsanfang brauchst, um nie ins Minus zu rutschen, und ein paar Hinweise in Klartext.
- **Ausgaben**: Kategorien im Vergleich zu einem typischen Monat, Händler in jeder Kategorie, Ausgaben pro Tag.
- **Fixkosten**: Abos und Verträge, automatisch gefunden, mit Preisänderungen und beendeten Zahlungen; dazu ihr
  Anteil am festen Einkommen, was danach übrig bleibt, die monatliche Rücklage für Zahlungen, die nur ein paarmal
  im Jahr kommen, ein Kalender, wann im Monat abgebucht wird, die nächsten 30 Tage, der Verlauf über die Monate,
  der Preisverlauf jedes Vertrags und deine festen Einnahmen. Direkt in der Tabelle korrigierst, entfernst und
  ergänzt du Fixkosten, auch solche, die nicht in deinen Exporten stehen.
- **Langzeit**: Monate im Vergleich, die Streuung pro Jahr, dein Kontostand über die Zeit, ein Wochenrhythmus.
- **FIRE**: deine Sparquote der letzten 12 Monate, deine FIRE-Zahl (und eine Lean-FIRE-Zahl nur für das
  Nötigste), wie viele Jahre es noch dauert, was 100 € weniger Ausgaben im Monat bringen, deine größten Hebel
  und wie viele Monate dein Kontostand als Notgroschen reicht. Überweisungen an Broker und ETF-Sparpläne zählen
  als gespart, nicht als ausgegeben.
- **Auffälligkeiten**: ungewöhnliche Beträge, doppelte Abbuchungen, ausgebliebene Zahlungen oder Gehälter,
  neue Abos, Preisänderungen, Überziehungen, Rücklastschriften.
- **Buchungen**: alles durchsuchen, Kategorien und Händlernamen direkt in der Tabelle ändern. Unter
  *Vorschläge* räumst du mit einem Klick auf: Kategorien für Händler ohne, gelernt aus dem, was du schon sortiert
  hast; Händler, die unter mehreren Namen auftauchen; und Händler, deren Zahlungen in mehreren Kategorien liegen.
- **Mehrere Konten**: wähle links eines, mehrere oder alle zusammen.

## Development

```sh
git clone https://github.com/nicococo/kontolupe && cd kontolupe
uv sync
uv run pytest                    # the test suite
uv run pytest --cov              # with coverage, as CI runs it on Python 3.12 to 3.14
uv run kontolupe --demo          # look at it
uv run python -m kontolupe.demo examples   # write another made-up account's exports
```

The code is small and plain: [`parse.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/parse.py) reads exports in the layouts of
[`banks.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/banks.toml), [`categorize.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/categorize.py) applies rules, [`edits.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/edits.py) layers your
edits on top, [`analysis.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/analysis.py) and [`anomalies.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/anomalies.py) do the
maths, [`charts.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/charts.py) draws with Plotly, and [`app.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/app.py) is the
Streamlit app. Text is written in English in the code and translated in [`de.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/de.py) through
[`i18n.py`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/i18n.py); a test fails when a German translation is missing. Built with [Streamlit](https://streamlit.io), [pandas](https://pandas.pydata.org) and
[Plotly](https://plotly.com/python/).

### Roadmap

- Run entirely in the browser with [stlite](https://github.com/whitphx/stlite) (no install, still no server)
- More bank layouts out of the box (Consorsbank, Trade Republic, …), checked against real exports
- Direct, local bank sync via FinTS

## Changelog

What changed in each release is in [CHANGELOG.md](https://github.com/nicococo/kontolupe/blob/main/CHANGELOG.md).

## License

MIT for the code. The bundled Schibsted Grotesk typeface is under the
[SIL Open Font License](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/static/OFL.txt).
