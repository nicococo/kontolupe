# Changelog

All notable changes to Kontolupe are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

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

[0.1.0]: https://github.com/nicococo/kontolupe/releases/tag/v0.1.0
