"""Read bank CSV exports from a directory into one clean transactions table.

Three layouts are read directly: DKB's current export, DKB's older export (before 2023) and
Kontolupe CSV, a plain format any other bank's export can be turned into on the Import page.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd

COLUMNS = [
    "date", "amount", "counterparty", "purpose", "type", "status",
    "account", "account_name", "iban", "creditor_id", "mandate", "reference",
    "source", "id",
]
# the columns a Kontolupe CSV keeps for each payment; account details live in its header
KONTOLUPE_COLUMNS = ["date", "amount", "counterparty", "purpose", "type", "status",
                     "iban", "creditor_id", "mandate", "reference"]
KONTOLUPE_MARK = "# Kontolupe CSV v1"


@dataclass(frozen=True)
class Balance:
    account: str
    account_name: str
    as_of: date
    amount: float


@dataclass
class Statement:
    frame: pd.DataFrame
    balance: Balance | None
    format: str


def parse_amount(text: str, decimal: str = ",") -> float:
    """German number format by default: '-2.047' is -2047, '-16,12' is -16.12."""
    cleaned = re.sub(r"[^\d,.\-+]", "", text or "")
    if not cleaned:
        return 0.0
    thousands = "." if decimal == "," else ","
    return float(cleaned.replace(thousands, "").replace(decimal, "."))


def parse_date(text: str) -> date:
    for fmt in ("%d.%m.%y", "%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date: {text!r}")


def decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def read_statement(source: Path | bytes, name: str | None = None) -> Statement:
    """Parse one export, whichever of the known layouts it uses."""
    name = name or Path(source).name
    text = decode(source if isinstance(source, bytes) else Path(source).read_bytes())
    if text.lstrip("﻿").startswith(KONTOLUPE_MARK):
        return _read_kontolupe(text, name)
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    for i, row in enumerate(rows):
        if row and row[0] == "Buchungsdatum":
            return _read_dkb(rows, i, name)
        if row and row[0] == "Buchungstag" and "Auftraggeber / Begünstigter" in row:
            return _read_dkb_old(rows, i, name)
    raise ValueError(f"{name}: this layout isn't one Kontolupe knows yet. Add it on the Import page, "
                     "where you can match up its columns once.")


def read_dkb(path: Path) -> tuple[pd.DataFrame, Balance | None]:
    statement = read_statement(path)
    return statement.frame, statement.balance


def _table(rows: list[list[str]], header_at: int):
    col = {name: idx for idx, name in enumerate(rows[header_at])}

    def get(row: list[str], name: str) -> str:
        idx = col.get(name)
        return row[idx].strip() if idx is not None and idx < len(row) else ""

    body = [r for r in rows[header_at + 1:] if r and any(cell.strip() for cell in r)]
    return body, get


def _record(**fields) -> dict:
    for key in ("counterparty", "purpose"):
        fields[key] = re.sub(r"\s+", " ", fields.get(key) or "")
    return {c: fields.get(c, "") for c in COLUMNS[:-1]}


def _balance_line(rows: list[list[str]], header_at: int, account: str, account_name: str) -> Balance | None:
    for row in rows[:header_at]:
        if row and row[0].startswith("Kontostand vom") and len(row) > 1:
            as_of = parse_date(row[0].removeprefix("Kontostand vom").strip(" :"))
            return Balance(account, account_name, as_of, parse_amount(row[1]))
    return None


def _read_dkb(rows: list[list[str]], header_at: int, name: str) -> Statement:
    """DKB's export since 2023: account name and IBAN on the first line, then the table."""
    account_name = rows[0][0].strip() if rows and rows[0] else Path(name).stem
    iban = rows[0][1].strip() if rows and len(rows[0]) > 1 else ""
    account = iban or Path(name).stem
    body, get = _table(rows, header_at)
    records = []
    for row in body:
        amount = parse_amount(get(row, "Betrag (€)"))
        # the counterparty is whoever is on the other side of the booking
        counterparty = get(row, "Zahlungspflichtige*r") if amount >= 0 else get(row, "Zahlungsempfänger*in")
        records.append(_record(
            date=parse_date(get(row, "Buchungsdatum")), amount=amount, counterparty=counterparty,
            purpose=get(row, "Verwendungszweck"), type=get(row, "Umsatztyp"), status=get(row, "Status"),
            account=account, account_name=account_name, iban=get(row, "IBAN"),
            creditor_id=get(row, "Gläubiger-ID"), mandate=get(row, "Mandatsreferenz"),
            reference=get(row, "Kundenreferenz"), source=name,
        ))
    frame = pd.DataFrame.from_records(records, columns=COLUMNS[:-1])
    return Statement(frame, _balance_line(rows, header_at, account, account_name), "DKB")


def _read_dkb_old(rows: list[list[str]], header_at: int, name: str) -> Statement:
    """DKB's export before 2023: '"Kontonummer:";"DE.. / Girokonto"' on top, cp1252, other column names."""
    label = rows[0][1].strip() if rows and len(rows[0]) > 1 else Path(name).stem
    iban, _, account_name = label.partition(" / ")
    account = iban.replace(" ", "") or Path(name).stem
    account_name = account_name.strip() or "Girokonto"
    body, get = _table(rows, header_at)
    records = [_record(
        date=parse_date(get(row, "Buchungstag")), amount=parse_amount(get(row, "Betrag (EUR)")),
        counterparty=get(row, "Auftraggeber / Begünstigter"), purpose=get(row, "Verwendungszweck"),
        type=get(row, "Buchungstext"), status="Gebucht", account=account, account_name=account_name,
        iban=get(row, "Kontonummer"), creditor_id=get(row, "Gläubiger-ID"), mandate=get(row, "Mandatsreferenz"),
        reference=get(row, "Kundenreferenz"), source=name,
    ) for row in body]
    frame = pd.DataFrame.from_records(records, columns=COLUMNS[:-1])
    return Statement(frame, _balance_line(rows, header_at, account, account_name), "DKB (before 2023)")


def _read_kontolupe(text: str, name: str) -> Statement:
    lines = text.lstrip("﻿").splitlines()
    meta = {}
    while lines and lines[0].startswith("#"):
        key, _, value = lines.pop(0)[1:].partition(":")
        meta[key.strip()] = value.strip()
    account, account_name = meta.get("account", Path(name).stem), meta.get("account_name", "Account")
    balance = None
    if meta.get("balance"):
        as_of, _, amount = meta["balance"].partition(";")
        balance = Balance(account, account_name, date.fromisoformat(as_of), float(amount))
    records = [_record(**row | {"date": date.fromisoformat(row["date"]), "amount": float(row["amount"]),
                                "account": account, "account_name": account_name, "source": name})
               for row in csv.DictReader(io.StringIO("\n".join(lines)), delimiter=";")]
    frame = pd.DataFrame.from_records(records, columns=COLUMNS[:-1])
    return Statement(frame, balance, "Kontolupe CSV")


def to_kontolupe_csv(frame: pd.DataFrame, balance: Balance | None, account: str | None = None,
                     account_name: str | None = None) -> str:
    """The plain format: account details as '#' lines, then one payment per row, ISO dates, '.' decimals."""
    account = account or (balance.account if balance else str(frame["account"].iloc[0]))
    account_name = account_name or (balance.account_name if balance else str(frame["account_name"].iloc[0]))
    out = io.StringIO()
    out.write(f"{KONTOLUPE_MARK}\n# account: {account}\n# account_name: {account_name}\n")
    if balance:
        out.write(f"# balance: {balance.as_of.isoformat()};{balance.amount:.2f}\n")
    writer = csv.writer(out, delimiter=";", lineterminator="\n")
    writer.writerow(KONTOLUPE_COLUMNS)
    for values in frame.to_dict("records"):
        day = values["date"]
        values["date"] = (day.date() if isinstance(day, pd.Timestamp) else day).isoformat()
        values["amount"] = f"{values['amount']:.2f}"
        writer.writerow([values.get(c, "") for c in KONTOLUPE_COLUMNS])
    return out.getvalue()


# --- any other bank: guess the table's shape, then let the user say which column is which

@dataclass
class Guess:
    delimiter: str
    header_row: int
    columns: list[str]
    rows: list[list[str]]      # the table below the header


@dataclass
class Mapping:
    date: str
    amount: str
    counterparty: str
    purpose: str | None = None
    account: str = ""
    account_name: str = "Account"


def sniff(text: str) -> Guess:
    """Find the delimiter and header row: the most common column count, and the first row that has it."""
    best = None
    for delimiter in (";", ",", "\t", "|"):
        rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
        counts = pd.Series([len(r) for r in rows if len(r) >= 3])
        if counts.empty:
            continue
        width = int(counts.mode().iat[0])
        score = int((counts == width).sum())
        if best is None or score > best[0]:
            header = next(i for i, r in enumerate(rows) if len(r) == width)
            best = (score, delimiter, header, rows)
    if best is None:
        raise ValueError("No table found: the file needs at least three columns.")
    _, delimiter, header, rows = best
    width = len(rows[header])
    body = [r for r in rows[header + 1:] if len(r) == width and any(c.strip() for c in r)]
    return Guess(delimiter, header, [c.strip() for c in rows[header]], body)


def _decimal(values: list[str]) -> str:
    comma = sum(bool(re.search(r"\d,\d{1,2}\s*\D*$", v)) for v in values)
    dot = sum(bool(re.search(r"\d\.\d{1,2}\s*\D*$", v)) for v in values)
    return "." if dot > comma else ","


def map_columns(text: str, guess: Guess, mapping: Mapping, name: str = "") -> pd.DataFrame:
    idx = {c: i for i, c in enumerate(guess.columns)}

    def column(col: str | None) -> list[str]:
        return [r[idx[col]].strip() for r in guess.rows] if col else [""] * len(guess.rows)

    amounts = column(mapping.amount)
    decimal = _decimal(amounts)
    records = [_record(date=parse_date(d), amount=parse_amount(a, decimal), counterparty=c, purpose=p,
                       status="Gebucht", account=mapping.account or mapping.account_name,
                       account_name=mapping.account_name, source=name)
               for d, a, c, p in zip(column(mapping.date), amounts, column(mapping.counterparty), column(mapping.purpose))]
    return pd.DataFrame.from_records(records, columns=COLUMNS[:-1])


def _row_key(row: pd.Series) -> str:
    parts = [str(row[c]) for c in ("account", "date", "amount", "counterparty", "purpose", "reference")]
    return hashlib.sha1("\x1f".join(parts).encode()).hexdigest()[:16]


def with_keys(frame: pd.DataFrame) -> pd.DataFrame:
    """A key per row, and how often that key occurred before it in the same file."""
    frame = frame.copy()
    frame["key"] = frame.apply(_row_key, axis=1) if len(frame) else []
    frame["occurrence"] = frame.groupby("key").cumcount()
    return frame


def load_directory(directory: Path) -> tuple[pd.DataFrame, list[Balance], list[str]]:
    """Load every CSV in a directory, de-duplicating rows shared by overlapping exports."""
    return load_files((path.name, path) for path in sorted(Path(directory).glob("*.csv")))


def load_files(files: Iterable[tuple[str, Path | bytes]]) -> tuple[pd.DataFrame, list[Balance], list[str]]:
    """Load exports given as (name, file or contents), de-duplicating rows shared by overlapping exports.

    Identical rows can be genuine (two equal purchases on one day), so a row is kept
    as many times as it occurs in the file that contains it most often.
    """
    frames, balances, problems = [], [], []
    for name, source in files:
        try:
            statement = read_statement(source, name)
        except Exception as exc:  # one bad file shouldn't hide the rest
            problems.append(str(exc) if str(exc).startswith(name) else f"{name}: {exc}")
            continue
        frames.append(with_keys(statement.frame))
        if statement.balance:
            balances.append(statement.balance)

    if not frames:
        return pd.DataFrame(columns=COLUMNS), balances, problems

    data = pd.concat(frames, ignore_index=True)
    problems += _copied_between_accounts(data)
    data = data.drop_duplicates(subset=["key", "occurrence"]).copy()
    data["id"] = data["key"] + "-" + data["occurrence"].astype(str)
    data["date"] = pd.to_datetime(data["date"])
    data = data.drop(columns=["key", "occurrence"])
    return data.sort_values(["date", "amount"], ascending=[False, True]).reset_index(drop=True), balances, problems


def _copied_between_accounts(data: pd.DataFrame) -> list[str]:
    """Spot a file whose transactions repeat another account's, e.g. an edited copy of an export.

    A transfer between two of your own accounts shows up with opposite signs, so it isn't matched.
    """
    same = ["date", "amount", "counterparty", "purpose", "reference"]
    shared = data[data.duplicated(subset=same, keep=False)]
    shared = shared[shared.groupby(same)["account"].transform("nunique") > 1]
    if shared.empty:
        return []
    files = sorted(shared["source"].unique())
    return [f"{len(shared.drop_duplicates(subset=same))} transactions appear in more than one account "
            f"({', '.join(files)}). If one of these files is a copy of another, remove it; "
            "otherwise balances and totals count those payments twice."]


def latest_balances(balances: list[Balance]) -> dict[str, Balance]:
    """The most recent balance statement per account."""
    latest: dict[str, Balance] = {}
    for b in balances:
        if b.account not in latest or b.as_of > latest[b.account].as_of:
            latest[b.account] = b
    return latest
