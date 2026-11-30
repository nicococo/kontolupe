"""Read bank CSV exports from a directory into one clean transactions table.

The layouts of many German banks are described in banks.toml and read directly. Kontolupe CSV is a
plain format any other bank's export can be turned into on the Import page.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from .i18n import t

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
    text = text.strip()
    for candidate in (text, text.split(" ")[0]):  # "2026-11-03 14:02:11" is a date too
        for fmt in ("%d.%m.%y", "%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(candidate, fmt).date()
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


def read_statement(source: Path | bytes, name: str | None = None, banks: list[Bank] | None = None) -> Statement:
    """Parse one export, whichever of the known layouts it uses."""
    name = name or Path(source).name
    text = decode(source if isinstance(source, bytes) else Path(source).read_bytes())
    if text.lstrip("\ufeff").startswith(KONTOLUPE_MARK):
        return _read_kontolupe(text, name)
    found = find_bank(text, banks if banks is not None else BANKS)
    if found is None:
        raise ValueError(t("{name}: this layout isn't one Kontolupe knows yet. Add it on the Import page, "
                           "where you can match up its columns once.", name=name))
    return _read_with(found[0], found[1], found[2], name)


def read_dkb(path: Path) -> tuple[pd.DataFrame, Balance | None]:
    statement = read_statement(path)
    return statement.frame, statement.balance


def _record(**fields) -> dict:
    for key in ("counterparty", "purpose"):
        fields[key] = re.sub(r"\s+", " ", fields.get(key) or "")
    return {c: fields.get(c, "") for c in COLUMNS[:-1]}


# --- bank templates: each layout described in banks.toml, read by the code below

@dataclass
class Bank:
    name: str
    detect: list[str]
    spec: dict

    @property
    def short(self) -> str:
        return self.spec.get("short", self.name)

    @property
    def verified(self) -> bool:
        return self.spec.get("verified", True)


def load_banks(*paths: Path) -> list[Bank]:
    """Layouts from banks.toml files, earlier files first; a later layout with a known name is left out."""
    banks: list[Bank] = []
    for path in paths:
        if not Path(path).exists():
            continue
        for spec in tomllib.loads(Path(path).read_text(encoding="utf-8")).get("bank", []):
            if spec["name"] not in {b.name for b in banks}:
                banks.append(Bank(spec["name"], [c.strip() for c in spec["detect"]], spec))
    return banks


BANKS = load_banks(Path(__file__).with_name("banks.toml"))
IBAN = re.compile(r"\b([A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?)\b")


def find_bank(text: str, banks: list[Bank]) -> tuple[Bank, list[list[str]], int] | None:
    """The layout whose header row is in the file (the most specific, if several are), its rows and header row."""
    parsed: dict[str, list[list[str]]] = {}
    best = None
    for bank in banks:
        delimiter = bank.spec.get("delimiter", ";")
        if delimiter not in parsed:
            parsed[delimiter] = list(csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter=delimiter))
        rows = parsed[delimiter]
        for i, row in enumerate(rows[:40]):
            if set(bank.detect) <= {cell.strip() for cell in row}:
                if best is None or len(bank.detect) > len(best[0].detect):
                    best = (bank, rows, i)
                break
    return best


def _columns(spec: dict, key: str) -> list[str]:
    value = spec.get(key, [])
    return [value] if isinstance(value, str) else list(value)


def _search(pattern: str | None, lines: list[str]) -> re.Match | None:
    if not pattern:
        return None
    regex = re.compile(pattern)
    return next((m for line in lines if (m := regex.search(line))), None)


def _group(match: re.Match | None, name: str | None = None) -> str:
    if match is None:
        return ""
    if name:
        return (match.groupdict().get(name) or "").strip()
    return (match.group(1) if match.groups() else match.group(0)).strip()


def _read_with(bank: Bank, rows: list[list[str]], header_at: int, name: str) -> Statement:
    spec = bank.spec
    header = [cell.strip() for cell in rows[header_at]]
    index = {col: i for i, col in reversed(list(enumerate(header)))}  # the first of two equal names
    decimal = spec.get("decimal", ",")

    def first(row: list[str], key: str) -> str:
        """The first non-empty value among the columns named under `key`."""
        for col in _columns(spec, key):
            i = index.get(col)
            if i is not None and i < len(row) and row[i].strip():
                return row[i].strip()
        return ""

    def pulled(row: list[str], key: str) -> str:
        value = first(row, key)
        match = re.search(spec[f"{key}_pattern"], value) if value and spec.get(f"{key}_pattern") else None
        return _group(match) if match else value

    # the table runs from the header to the first empty row; what's around it holds account and balance
    body, end = [], len(rows)
    for j, row in enumerate(rows[header_at + 1:], header_at + 1):
        if not any(cell.strip() for cell in row):
            if body:
                end = j
                break
            continue
        body.append(row)
    lines = [";".join(r) for r in rows[:header_at]]
    around = lines + [";".join(r) for r in rows[end:]]  # plus rows in the table that aren't bookings, below

    account_name = (first(body[0], "account_name") if body and spec.get("account_name") else "") \
        or _group(_search(spec.get("account_name_pattern"), lines)) or ""
    bank_name = (first(body[0], "bank") if body and spec.get("bank") else "") or bank.short
    # "ING Girokonto", but not "GLS Gemeinschaftsbank eG GLS Konto": the bank's name once is enough
    words = {w for w in re.findall(r"[a-zäöü0-9]+", bank_name.lower()) if len(w) >= 2} - {"bank", "eg", "ag", "se"}
    if not account_name:
        account_name = bank_name or bank.name
    elif bank_name and not any(w in account_name.lower() for w in words):
        account_name = f"{bank_name} {account_name}"

    def own_account(row: list[str]) -> str:
        value = first(row, "account") if spec.get("account") else ""
        if not value:
            iban = next((m.group(1) for line in lines if (m := IBAN.search(line))), "")
            value = iban or _group(_search(spec.get("account_pattern"), lines))
        compact = value.replace(" ", "")
        if IBAN.fullmatch(compact) and 15 <= len(compact) <= 34:
            return compact
        return f"{bank.short or bank.name}:{value or account_name}"

    skip = {col: re.compile(pattern) for col, pattern in spec.get("skip", {}).items()}
    pending = re.compile(spec["pending"], re.IGNORECASE) if spec.get("pending") else None
    records, balances = [], []
    for row in body:
        if len(row) < len(header) // 2:  # a note or a balance line below the table
            around.append(";".join(row))
            continue
        if any(skip_re.search(row[index[col]]) for col, skip_re in skip.items() if index.get(col, len(row)) < len(row)):
            continue
        day = None
        for col in _columns(spec, "date"):
            i = index.get(col)
            if i is not None and i < len(row) and row[i].strip():
                try:
                    day = parse_date(row[i])
                    break
                except ValueError:
                    continue
        if day is None:  # a footer such as "Kontostand;31.3.2024;…", or a row without any date
            around.append(";".join(row))
            continue
        amount_text = first(row, "amount")
        if amount_text:
            amount = parse_amount(amount_text, decimal)
        else:
            amount = parse_amount(first(row, "credit"), decimal) - abs(parse_amount(first(row, "debit"), decimal))
        if spec.get("fee"):
            amount -= abs(parse_amount(first(row, "fee"), decimal))
        if amount == 0:
            continue
        # the counterparty is whoever is on the other side of the booking
        counterparty = first(row, "counterparty_in" if amount >= 0 else "counterparty_out") or pulled(row, "counterparty")
        status = "Vorgemerkt" if pending and pending.search(first(row, "status")) else "Gebucht"
        account = own_account(row)
        records.append(_record(
            date=day, amount=round(amount, 2), counterparty=counterparty, purpose=pulled(row, "purpose"),
            type=first(row, "type"), status=status, account=account, account_name=account_name,
            iban=first(row, "iban"), creditor_id=first(row, "creditor_id"), mandate=first(row, "mandate"),
            reference=first(row, "reference"), source=name,
        ))
        if spec.get("balance_column") and first(row, "balance_column") and status == "Gebucht":
            balances.append((day, parse_amount(first(row, "balance_column"), decimal)))
    frame = pd.DataFrame.from_records(records, columns=COLUMNS[:-1])
    return Statement(frame, _balance(spec, around, frame, balances, decimal), bank.name)


def _balance(spec: dict, around: list[str], frame: pd.DataFrame, running: list[tuple[date, float]],
             decimal: str) -> Balance | None:
    """The balance as of the export: from a line around the table, or the running balance after the latest booking."""
    if frame.empty:
        return None
    account, account_name = frame["account"].iloc[0], frame["account_name"].iloc[0]
    found = _search(spec.get("balance_pattern"), around)
    if found:
        when = _group(found, "date") or _group(_search(spec.get("balance_date_pattern"), around))
        as_of = parse_date(when) if when else max(frame["date"])
        return Balance(account, account_name, as_of, parse_amount(_group(found, "amount"), decimal))
    if running:
        # exports list the newest booking first or last; within its day, it's the one at that end
        newest = running[0] if running[0][0] >= running[-1][0] else running[-1]
        return Balance(account, account_name, newest[0], newest[1])
    return None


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
        raise ValueError(t("No table found: the file needs at least three columns."))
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


def load_directory(directory: Path, banks: list[Bank] | None = None) -> tuple[pd.DataFrame, list[Balance], list[str]]:
    """Load every CSV in a directory, de-duplicating rows shared by overlapping exports."""
    return load_files(((path.name, path) for path in sorted(Path(directory).glob("*.csv"))), banks)


def load_files(files: Iterable[tuple[str, Path | bytes]],
               banks: list[Bank] | None = None) -> tuple[pd.DataFrame, list[Balance], list[str]]:
    """Load exports given as (name, file or contents), de-duplicating rows shared by overlapping exports.

    Identical rows can be genuine (two equal purchases on one day), so a row is kept
    as many times as it occurs in the file that contains it most often.
    """
    frames, balances, problems = [], [], []
    for name, source in files:
        try:
            statement = read_statement(source, name, banks)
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
    return [t("{n} transactions appear in more than one account ({files}). If one of these files is a copy of another, "
              "remove it; otherwise balances and totals count those payments twice.",
              n=len(shared.drop_duplicates(subset=same)), files=", ".join(files))]


def latest_balances(balances: list[Balance]) -> dict[str, Balance]:
    """The most recent balance statement per account."""
    latest: dict[str, Balance] = {}
    for b in balances:
        if b.account not in latest or b.as_of > latest[b.account].as_of:
            latest[b.account] = b
    return latest
