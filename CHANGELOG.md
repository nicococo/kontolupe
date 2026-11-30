# Changelog

All notable changes to Kontolupe are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Bank layouts as templates** in `banks.toml`: ING, Sparkasse (CSV-CAMT V2 and CSV-MT940, also LBBW/BW-Bank),
  Volksbank/Raiffeisenbank/Sparda/PSD/GLS, Deutsche Bank/Postbank/norisbank, Commerzbank, N26, C24 and Vivid,
  next to DKB; comdirect and Revolut from published descriptions, not yet tested with a real export. A
  `banks.toml` in the data folder adds your own layouts. The Import page lists every bank with its export path.
- **German**: the whole app in English or German, switched in the sidebar, starting in the browser's language;
  `?lang=de` in a link picks German. Categories are shown translated but stored in English, so edits work in
  both languages.
- **FIRE view**: savings rate over the last 12 full months, FIRE and lean FIRE number, years to financial
  independence from your own inputs, the savings-rate table, and the levers that move it.
- An *Investments* category for transfers to brokers and ETF savings plans: counted as saved, not spent.

### Changed

- Accounts carry their bank's name ("ING Girokonto"), so accounts at different banks are told apart at a glance.
- Income rules now come before spending rules: a salary paid by a clinic was sorted as health spending.
- Bookings of 0,00 € (bank notices such as account statements) are left out.
- Demo households always earn at least what they spend.

## [0.1.0] - 2026-11-30

The first public release.

### Views

- **Overview**: last month in one sentence, the running result day by day, the cushion you need to stay
  above zero, and plain-language insights.
- **Spending**: categories against a typical month, merchants inside each category, spending per day and
  its pace.
- **Fixed costs**: subscriptions and contracts found automatically, with price changes and payments that
  stopped.
- **Long view**: income and spending per month, the spread of months per year, balance over time and a
  weekday heatmap.
- **Anomalies**: unusual amounts, double charges, missing payments or salary, new subscriptions, price
  changes, overdrafts and returned debits. Anything marked as fine stays quiet.
- **Transactions**: search everything, and change a payment's category or a merchant's name in the table.
- **Import**: add exports with a preview, map the columns of any bank's CSV once, remove files.

### Data

- Reads DKB exports (current and before 2023) directly, and any other bank's CSV after mapping its
  columns once, saved as a plain *Kontolupe CSV*.
- Overlapping exports are fine: duplicate payments are recognised.
- Rule-based categories from `rules.toml`, with your own rules file and in-app edits kept in `edits.json`.

### Several accounts

- Accounts are told apart by IBAN; the sidebar picker shows one, several, or all accounts combined.
- Accounts with the same name are labelled with the end of their IBAN.
- Balance history and overdraft alerts per account.

### Trying it out

- `kontolupe --demo` and the *Add a demo account with generated content* button add made-up households,
  each with a new account number (bank code 00000000, which no bank has) and marked "(Demo)".
- An online version on Streamlit Community Cloud. Started without a data folder, Kontolupe keeps files and
  edits only in the session's memory, writes nothing to disk and shares nothing between visitors.

### Running it

- `kontolupe` runs on your own computer: no account, no cloud, no tracking, no outside requests.
- `--data FOLDER` chooses the data folder, `--port` the port, and `--lan` opens it to other devices on your
  network and shows the address to use.

[Unreleased]: https://github.com/nicococo/kontolupe/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/nicococo/kontolupe/releases/tag/v0.1.0
