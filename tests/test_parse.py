from datetime import date
from pathlib import Path

import pytest

from kontolupe.parse import (Mapping, load_directory, map_columns, parse_amount, parse_date, read_dkb,
                             read_statement, sniff, to_kontolupe_csv)

HEADER = (
    '﻿"Girokonto";"DE00123456780000000001"\n'
    "\n"
    '"Kontostand vom 28.11.2026:";"1.000,50 €"\n'
    '""\n'
    '"Buchungsdatum";"Wertstellung";"Status";"Zahlungspflichtige*r";"Zahlungsempfänger*in";'
    '"Verwendungszweck";"Umsatztyp";"IBAN";"Betrag (€)";"Gläubiger-ID";"Mandatsreferenz";"Kundenreferenz"\n'
)
RENT = '"30.11.26";"30.11.26";"Gebucht";"Us";"Landlord";"Miete";"Ausgang";"DE1";"-2.047";"";"";""\n'
SALARY = '"27.11.26";"27.11.26";"Gebucht";"Employer";"Us";"Gehalt";"Eingang";"DE2";"3.100,25";"";"";""\n'
COFFEE = '"26.11.26";"26.11.26";"Gebucht";"ISSUER";"Cafe";"VISA";"Ausgang";"DE3";"-3,5";"";"";""\n'


@pytest.mark.parametrize("text, expected", [
    ("-2.047", -2047.0), ("-16,12", -16.12), ("300", 300.0), ("20.968,16 €", 20968.16), ("-0,99", -0.99),
])
def test_parse_amount_german_format(text, expected):
    assert parse_amount(text) == pytest.approx(expected)


def test_parse_date_two_and_four_digit_years():
    assert parse_date("30.11.26") == date(2026, 11, 30)
    assert parse_date("28.11.2026") == date(2026, 11, 28)


def test_read_dkb_header_and_counterparty_direction(tmp_path: Path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER + RENT + SALARY, encoding="utf-8")
    frame, balance = read_dkb(path)

    assert balance.amount == pytest.approx(1000.50)
    assert balance.as_of == date(2026, 11, 28)
    assert balance.account == "DE00123456780000000001"
    rent, salary = frame.iloc[0], frame.iloc[1]
    assert (rent.amount, rent.counterparty) == (-2047.0, "Landlord")
    assert (salary.amount, salary.counterparty) == (3100.25, "Employer")


def test_overlapping_exports_are_deduplicated_but_genuine_repeats_kept(tmp_path: Path):
    (tmp_path / "older.csv").write_text(HEADER + RENT + COFFEE + COFFEE, encoding="utf-8")
    (tmp_path / "newer.csv").write_text(HEADER + SALARY + RENT + COFFEE, encoding="utf-8")
    data, balances, problems = load_directory(tmp_path)

    assert problems == []
    assert len(data) == 4  # rent, salary, and the coffee bought twice on one day
    assert (data.counterparty == "Cafe").sum() == 2
    assert data.id.is_unique


def test_unreadable_file_is_reported_not_fatal(tmp_path: Path):
    (tmp_path / "good.csv").write_text(HEADER + RENT, encoding="utf-8")
    (tmp_path / "junk.csv").write_text("hello;world\n", encoding="utf-8")
    data, _, problems = load_directory(tmp_path)

    assert len(data) == 1
    assert problems and problems[0].startswith("junk.csv")


def test_copied_transactions_under_another_iban_are_flagged(tmp_path: Path):
    (tmp_path / "real.csv").write_text(HEADER + RENT + SALARY, encoding="utf-8")
    (tmp_path / "copy.csv").write_text(HEADER.replace("0000000001", "0000000002") + RENT, encoding="utf-8")
    _, _, problems = load_directory(tmp_path)

    assert any("copy.csv" in p and "real.csv" in p for p in problems)


OLD_DKB = (
    '"Kontonummer:";"DE00 1203 0000 0000 0000 09 / Girokonto";\n'
    '"";\n'
    '"Von:";"01.01.2023";\n'
    '"Bis:";"31.01.2023";\n'
    '"Kontostand vom 31.01.2023:";"1.234,56 EUR";\n'
    '"";\n'
    '"Buchungstag";"Wertstellung";"Buchungstext";"Auftraggeber / Begünstigter";"Verwendungszweck";'
    '"Kontonummer";"BLZ";"Betrag (EUR)";"Gläubiger-ID";"Mandatsreferenz";"Kundenreferenz";\n'
    '"31.01.2023";"31.01.2023";"Lastschrift";"Tibber Deutschland GmbH";"Strom Januar";"DE11";"BYLADEM1";"-57,30";"DE98ZZZ";"M-1";"";\n'
    '"30.01.2023";"30.01.2023";"Gutschrift";"Employer";"Gehalt Januar";"DE22";"BYLADEM1";"3.100,00";"";"";"";\n'
)


def test_older_dkb_exports_are_read_too(tmp_path: Path):
    path = tmp_path / "old.csv"
    path.write_bytes(OLD_DKB.encode("cp1252"))
    statement = read_statement(path)
    assert statement.format == "DKB (before 2023)"
    assert statement.balance.amount == pytest.approx(1234.56)
    assert statement.balance.account == "DE00120300000000000009"
    assert statement.balance.account_name == "DKB Girokonto"
    tibber, salary = statement.frame.iloc[0], statement.frame.iloc[1]
    assert (tibber.amount, tibber.counterparty, tibber.type) == (-57.30, "Tibber Deutschland GmbH", "Lastschrift")
    assert (salary.amount, salary.date) == (3100.0, date(2023, 1, 30))


def test_kontolupe_csv_round_trips(tmp_path: Path):
    (tmp_path / "a.csv").write_text(HEADER + RENT + SALARY, encoding="utf-8")
    original = read_statement(tmp_path / "a.csv")
    (tmp_path / "b.csv").write_text(to_kontolupe_csv(original.frame, original.balance), encoding="utf-8")
    copy = read_statement(tmp_path / "b.csv")
    assert copy.format == "Kontolupe CSV"
    assert copy.balance == original.balance
    cols = ["date", "amount", "counterparty", "purpose", "account", "account_name"]
    assert copy.frame[cols].equals(original.frame[cols])


OTHER_BANK = (
    "Umsätze Girokonto\n"
    "Datum,Empfänger,Beschreibung,Betrag\n"
    "03.11.2026,Rewe,Einkauf,\"-23,40\"\n"
    "01.11.2026,ACME GmbH,Lohn November,\"2.500,00\"\n"
)


def test_any_other_bank_via_a_column_mapping():
    guess = sniff(OTHER_BANK)
    assert (guess.delimiter, guess.header_row) == (",", 1)
    assert guess.columns == ["Datum", "Empfänger", "Beschreibung", "Betrag"]
    mapping = Mapping(date="Datum", amount="Betrag", counterparty="Empfänger", purpose="Beschreibung",
                      account="DE00999", account_name="Other bank")
    frame = map_columns(OTHER_BANK, guess, mapping)
    assert list(frame["amount"]) == [-23.40, 2500.0]
    assert list(frame["date"]) == [date(2026, 11, 3), date(2026, 11, 1)]
    assert set(frame["account"]) == {"DE00999"}


def test_unknown_layout_says_what_to_do(tmp_path: Path):
    (tmp_path / "x.csv").write_text(OTHER_BANK, encoding="utf-8")
    with pytest.raises(ValueError, match="Import"):
        read_statement(tmp_path / "x.csv")
