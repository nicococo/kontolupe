# Kontolupe FAQ

English · [**Deutsch**](FAQ.de.md)

- [About Kontolupe](#about-kontolupe)
- [Privacy and security](#privacy-and-security)
- [The online demo](#the-online-demo)
- [Installing and running](#installing-and-running)
- [Bank exports](#bank-exports)
- [Categories and edits](#categories-and-edits)
- [The figures](#the-figures)
- [When something goes wrong](#when-something-goes-wrong)
- [Helping out](#helping-out)

## About Kontolupe

**What is Kontolupe?**
An app that turns the CSV exports from your online banking into an overview of your finances: where your
money goes, which costs are fixed every month, what looks unusual, and how far financial independence (FIRE)
is. It runs on your own computer, in your browser, in English or German.

**What does it cost?**
Nothing. Kontolupe is open source under the MIT licence. There is no paid tier, no ads and nothing to sell you.

**Who is behind it?**
One person ([nicococo](https://github.com/nicococo)), who built it for their own accounts rather than hand any
service their bank login. Kontolupe isn't affiliated with Finanzguru or any bank.

**How is it different from Finanzguru and similar apps?**
Those apps log in to your bank, keep your transactions on their servers and earn money by selling you
contracts. Kontolupe only reads files you download yourself and keeps them on your computer. It also shows
things most apps don't: a running result through the month, the cushion you need to never go below zero, a
fixed-costs calendar and price history, anomaly checks and a FIRE view.

**What can't it do?**
It doesn't sync automatically: you download a fresh export now and then. It doesn't switch contracts, make
transfers or give investment advice. There is no phone app; with `--lan` you can open it on your phone at home.

## Privacy and security

**Does any of my data leave my computer?**
No. Kontolupe reads and writes only its data folder. The browser talks only to the Kontolupe process on
your computer. Fonts are bundled, nothing is loaded from the internet, and Streamlit's usage statistics are
switched off. You can check this in your browser's developer tools, on the network tab.

**Does Kontolupe need my bank login, PIN or TAN?**
Never. It has no way to talk to your bank at all.

**Where are my files stored?**
In the data folder you start it with (`--data`), by default `data` in the folder you start it from:

| File | What it is |
|---|---|
| `*.csv` | your exports, unchanged |
| `edits.json` | your categories, merchant names, "looks fine" marks, fixed-cost changes and FIRE inputs |
| `rules.toml`, `banks.toml` | optional: your own rules and bank layouts |

These are plain files. Back them up like any other files, or put the folder in an encrypted container.

**How do I delete everything?**
Delete the data folder. Kontolupe keeps nothing anywhere else.

**Can others on my network see it?**
Not by default: only your own computer can open it. With `--lan`, every device on your network can, and there
is no login. Use `--lan` only on a network you trust, such as your home network.

**Can I check the code?**
Yes, all of it is on [GitHub](https://github.com/nicococo/kontolupe). It is small: reading the exports, rules,
the maths and the app are each one file.

## The online demo

**What is [kontolupe.streamlit.app](https://kontolupe.streamlit.app/)?**
The same app on Streamlit Community Cloud, a free hosting service run by Snowflake, on servers in the US.
It's there so you can look around without installing anything.

**What happens to files I add there?**
They are sent to that server and read there. Kontolupe keeps them only in your session's memory: nothing is
written to disk, other visitors can't see them, and they are gone when you close or reload the tab. Kontolupe
doesn't send them anywhere else.

**So should I use it with my real bank data?**
Better not. Kontolupe does nothing with your files there, but it's still someone else's server that you can't
check. Use the *Add a demo account with generated content* button to look around, and run Kontolupe on your own computer for your
real data. That takes one command (see below).

## Installing and running

**What do I need?**
Only [uv](https://docs.astral.sh/uv/getting-started/installation/), a small tool that installs Python apps.
It fetches the right Python itself:

```sh
# macOS and Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**How do I start it?**

```sh
uvx kontolupe --demo                     # made-up data, to look around
uvx kontolupe --data ~/Finanzen          # your own data, in a folder of your choice
```

Your browser opens <http://localhost:8501>. Stop it with Ctrl+C in the terminal. Without `--data`,
Kontolupe uses a folder called `data` wherever you start it, so it's best to always name one.

**Can I install it for good?**

```sh
uv tool install kontolupe
kontolupe --data ~/Finanzen
```

**How do I update?**
`uvx kontolupe@latest` runs the newest version; after `uv tool install`, run `uv tool upgrade kontolupe`.
Your data folder stays as it is.

**Can I use pip instead?**
Yes: `pip install kontolupe` (Python 3.12 or newer), then `kontolupe`. `pipx run kontolupe` works too.

**Does it run on Windows, macOS and Linux?**
Yes. It is developed on macOS and tested on Linux; if something doesn't work on Windows, please
[open an issue](https://github.com/nicococo/kontolupe/issues).

**Can I open it on my phone?**
Start it with `--lan` on your computer; it shows the address to open on your phone in the same network.

## Bank exports

**Which banks work?**
DKB, ING, Sparkasse (also LBBW/BW-Bank), Volksbank, Raiffeisenbank, Sparda, PSD, GLS, Deutsche Bank,
Postbank, norisbank, Commerzbank, N26, C24 and Vivid are read directly. comdirect and Revolut are built from
published descriptions and not yet tested with a real export. The Import page says where each bank hides its
CSV export.

**My bank isn't listed.**
Any CSV works: on the Import page, say once which column is the date, the amount, the counterparty and the
purpose. Kontolupe saves it as a *Kontolupe CSV*, which it always reads. You can also describe the layout in a
`banks.toml` in your data folder, so the next export is read directly.

**Several accounts, or accounts at several banks?**
Put all exports in the same folder. Accounts are told apart by IBAN. In the sidebar you pick one, several or
all of them; moves between your own accounts count as transfers, not as spending.

**Do exports overlap? Do I need to sort them?**
Overlapping exports are fine: payments that appear twice are recognised. Just add each new export as it is.

**How far back should I export?**
As far as your bank allows. A year or more gives better typical months, fixed-cost detection and FIRE
figures.

**Why isn't PayPal supported?**
PayPal payments also show up in your bank account, so they would count twice.

**What about PDF statements?**
Not supported. Almost every bank offers CSV in online banking, usually next to the transaction list.

## Categories and edits

**How are payments categorised?**
By rules: patterns matched against the counterparty and purpose, first match wins. The built-in rules know
common German supermarkets, drugstores, fuel stations, insurers, streaming services and so on.

**A payment is in the wrong category.**
On the *Transactions* page, change it in the table, either for that one payment or for every payment to that
merchant. You can also add your own categories there. Edits go to `edits.json`.

**There's a lot in *Uncategorised*.**
The *Suggestions* tab on the *Transactions* page proposes categories for uncategorised merchants, learned from
the ones you've already sorted, and merchants that are the same one under several names. One click applies a
suggestion or a whole group.

**Can I write my own rules?**
Copy [`rules.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/rules.toml) into your data
folder and edit it. Kontolupe then uses yours and picks up changes when you save.

**Does a change in German also work in English?**
Yes. Categories are shown in your language but saved in English, so edits work in both.

## The figures

**What counts as income and as spending?**
Money in and money out, without transfers between your own accounts. Money moved to a broker or ETF savings
plan is in the *Investments* category and counts as kept, not spent.

**How are fixed costs found?**
Payments to the same payee at a steady rhythm (monthly, quarterly, yearly and so on) with similar amounts. You
can correct, remove and add fixed costs in the table on the *Fixed costs* page.

**Why does the FIRE view show a different yearly spending than *Long view*?**
They cover different months. The FIRE view adds up your last 12 full months, for example November to October.
*Long view → Monthly spread* shows calendar years, and the current year only has the months so far. Both use
the same payments.

**How is the savings rate calculated?**
Income minus spending, as a share of income, over the last 12 full months. Investments count as saved.

**What is the FIRE number?**
A year's spending divided by your withdrawal rate (3.5 % by default, adjustable). The *lean* FIRE number uses
only essentials: housing, groceries, utilities, insurance, health, mobility, phone, children and fees.
Uncategorised spending isn't counted as essential, so sorting it improves the lean figure.

**Is this financial advice?**
No. Kontolupe shows what your exports say and does simple maths with assumptions you choose.

## When something goes wrong

**My file isn't recognised.**
Use the column mapping on the Import page. If it's a bank on the list, please open an issue (see below), as
banks change their exports now and then.

**Port 8501 is already in use.**
Start with another port: `uvx kontolupe --port 8600`.

**The browser doesn't open.**
Open <http://localhost:8501> yourself, or the address shown in the terminal.

**Amounts or umlauts look wrong.**
Please open an issue with a few anonymised lines of the export.

## Helping out

**I found a bug or have an idea.**
[Open an issue on GitHub](https://github.com/nicococo/kontolupe/issues). For an export that isn't read
correctly, include the header line and two or three rows with made-up names, IBANs and amounts.

**Can I add my bank?**
Yes, please. Each bank is a short entry in
[`banks.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/banks.toml); a pull request with a
few made-up rows in the bank's layout for the tests is very welcome. comdirect and Revolut users are especially
welcome to confirm their layout.
