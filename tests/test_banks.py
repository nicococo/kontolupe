"""Each bank layout in banks.toml, read from a small made-up export in that bank's shape."""

from datetime import date
from pathlib import Path

import pytest

from kontolupe.parse import BANKS, load_banks, load_directory, read_statement

ING = (
    "Umsatzanzeige;Datei erstellt am: 16.11.2026 10:00\n\n"
    "IBAN;DE41 5001 0517 0123 4567 89\nKontoname;Girokonto\nBank;ING\nKunde;Erika Muster\n"
    "Zeitraum;01.10.2026 - 15.11.2026\nSaldo;5.003,18;EUR\n\nSortierung;Datum absteigend\n\n"
    "In der CSV-Datei finden Sie alle bereits gebuchten Umsätze.\n\n"
    "Buchung;Wertstellungsdatum;Auftraggeber/Empfänger;Buchungstext;Verwendungszweck;Betrag;Währung\n"
    "14.11.2026;14.11.2026;REWE Markt;Lastschrift;Einkauf;-23,40;EUR\n"
    "01.11.2026;01.11.2026;Arbeitgeber GmbH;Gehalt/Rente;Gehalt November;3.100,00;EUR\n"
)
SPARKASSE = (
    '"Auftragskonto";"Buchungstag";"Valutadatum";"Buchungstext";"Verwendungszweck";"Glaeubiger ID";'
    '"Mandatsreferenz";"Kundenreferenz (End-to-End)";"Sammlerreferenz";"Lastschrift Ursprungsbetrag";'
    '"Auslagenersatz Ruecklastschrift";"Beguenstigter/Zahlungspflichtiger";"Kontonummer/IBAN";"BIC (SWIFT-Code)";'
    '"Betrag";"Waehrung";"Info"\n'
    '"DE02120300000000202051";"13.11.26";"13.11.26";"FOLGELASTSCHRIFT";"Strom 11/26";"DE98ZZZ0999";"M-1";"E2E-7";'
    '"";"";"";"Stadtwerke";"DE89370400440532013000";"COBADEFFXXX";"-84,50";"EUR";"Umsatz gebucht"\n'
    '"DE02120300000000202051";"14.11.26";"14.11.26";"KARTENZAHLUNG";"Tankstelle";"";"";"";"";"";"";'
    '"Tankstelle Nord";"";"";"-45,00";"EUR";"Umsatz vorgemerkt"\n'
)
VOLKSBANK = (
    "Bezeichnung Auftragskonto;IBAN Auftragskonto;BIC Auftragskonto;Bankname Auftragskonto;Buchungstag;Valutadatum;"
    "Name Zahlungsbeteiligter;IBAN Zahlungsbeteiligter;BIC (SWIFT-Code) Zahlungsbeteiligter;Buchungstext;"
    "Verwendungszweck;Betrag;Waehrung;Saldo nach Buchung;Bemerkung;Gekennzeichneter Umsatz;Glaeubiger ID;Mandatsreferenz\n"
    "GiroKonto Online;DE89370400440532013000;GENODEF1XXX;VR Bank Musterstadt;02.12.2025;02.12.2025;Versicherung AG;"
    "DE62300500000000163568;WELADEDDXXX;Basislastschrift;Beitrag;-453,11;EUR;14.671,94;;;DE74ZZZ0005;M-2\n"
    "GiroKonto Online;DE89370400440532013000;GENODEF1XXX;VR Bank Musterstadt;01.12.2025;01.12.2025;Max Muster;"
    "DE89370400440532013000;GENODEF1S05;Gutschrift;Rate;175,00;EUR;15.125,05;;;;\n"
)
POSTBANK = (
    "Umsätze;;;;;;;;;;;;;;;;;\nKonto;Filial-/Kontonummer;IBAN;Währung;;;;;;;;;;;;;;\n"
    "Postbank Giro direkt;123 4567890 00;DE89370400440532013000;EUR;;;;;;;;;;;;;;\n;;;;;;;;;;;;;;;;;\n"
    "1.12.2025 - 2.1.2026;;;;;;;;;;;;;;;;;\nLetzter Kontostand;;;;-468,43;EUR;;;;;;;;;;;;\n"
    "Buchungstag;Wert;Umsatzart;Begünstigter / Auftraggeber;Verwendungszweck;IBAN / Kontonummer;BIC;Kundenreferenz;"
    "Mandatsreferenz;Gläubiger ID;Fremde Gebühren;Betrag;Abweichender Empfänger;Anzahl der Aufträge;Anzahl der Schecks;"
    "Soll;Haben;Währung\n"
    "2.1.2026;2.1.2026;SEPA Lastschrift;Versicherung AG;Kfz;DE50250500000101412112;;R-1;M-1;DE26ME01;;;;;;-74,8;;EUR\n"
    "15.12.2025;15.12.2025;SEPA Überweisung;Arbeitgeber;Lohn;DE02120300000000202051;;;;;;1.190;;;;;1.190;EUR\n"
    "Kontostand;2.1.2026;;;646,77;EUR;;;;;;;;;;;;\n"
)
COMMERZBANK = (
    "﻿Buchungstag;Wertstellung;Umsatzart;Buchungstext;Betrag;Währung;IBAN Kontoinhaber;Kategorie;Sender;Empfänger;"
    "Verwendungszweck\n"
    "28.10.2026;28.10.2026;Überweisung;Nordwerk GmbH RE-31 End-to-End-Ref.: X;4760;EUR;DE60123456780012345678;;"
    "Nordwerk GmbH;;RE-31\n"
    "15.10.2026;14.10.2026;Lastschrift;Telefon AG Rechnung 10/2026;-39,9;EUR;DE60123456780012345678;;;Telefon AG;"
    "Rechnung 10/2026\n"
)
COMDIRECT = (
    ';"Umsätze Girokonto";"Zeitraum: 30 Tage";\n"Neuer Kontostand";"1.234,56 EUR";\n\n'
    '"Buchungstag";"Wertstellung (Valuta)";"Vorgang";"Buchungstext";"Umsatz in EUR";\n'
    '"offen";"20.11.2026";"Lastschrift / Belastung";"Empfänger: Netflix Kto/IBAN: NL00 BLZ/BIC: X Buchungstext: Abo Ref. 1";"-13,99";\n'
    '"18.11.2026";"18.11.2026";"Übertrag / Überweisung";"Auftraggeber: Arbeitgeber GmbH Buchungstext: Gehalt 11/2026 Ref. 2";"3.000,00";\n'
    '\n"Buchungstag";"Umsatztag";"Vorgang";"Referenz";"Buchungstext";"Umsatz in EUR";\n'
    '"17.11.2026";"16.11.2026";"Visa-Umsatz";"123";"SHOP";"-5,00";\n'
)
N26 = (
    '"Booking Date","Value Date","Partner Name","Partner Iban",Type,"Payment Reference","Account Name","Amount (EUR)",'
    '"Original Amount","Original Currency","Exchange Rate"\n'
    '"2026-09-01","2026-09-01","Nordwerk GmbH","DE89370400440532013000",Income,"RE 30","Main Account",4760.00,,,\n'
    '"2026-09-05","2026-09-06","Cloud Inc.","",Presentment,"Subscription","Main Account",-21.37,-25.00,USD,1.1699\n'
)
C24 = (
    "﻿Transaktionstyp,Buchungsdatum,Karteneinsatz,Betrag,Zahlungsempfänger,IBAN,BIC,Verwendungszweck,Beschreibung,"
    "Kontonummer,Kontoname,Kategorie,Unterkategorie,Bargeldabhebung\n"
    'Überweisung,12.10.2026,,"-119,00 €",Bürohaus Nord,DE89370400440532013000,COBADEFFXXX,Miete,,1234567890,Hauptkonto,'
    "Wohnen,Miete\n"
)
REVOLUT = (
    "Type,Product,Started Date,Completed Date,Description,Amount,Fee,Currency,State,Balance\n"
    "CARD_PAYMENT,Current,2026-11-03 10:00:00,2026-11-04 09:00:00,Bakery,-4.50,0.00,EUR,COMPLETED,95.50\n"
    "CARD_PAYMENT,Current,2026-11-03 12:00:00,,Declined shop,-30.00,0.00,EUR,DECLINED,\n"
    "EXCHANGE,Current,2026-11-02 08:00:00,2026-11-02 08:00:00,Exchanged to USD,-50.00,0.50,EUR,COMPLETED,100.00\n"
)
VIVID = "Completed date,Counterparty name,Reference,Payment amount,Payment currency\n01.03.2026,Arbeitgeber,Gehalt,2500.00,EUR\n"


def read(text: str, encoding: str = "utf-8"):
    return read_statement(text.encode(encoding), "export.csv")


def test_ing_reads_iban_name_and_saldo_from_the_lines_above():
    s = read(ING, "cp1252")
    assert s.format == "ING"
    assert set(s.frame["account"]) == {"DE41500105170123456789"}
    assert set(s.frame["account_name"]) == {"ING Girokonto"}
    assert (s.balance.amount, s.balance.as_of) == (5003.18, date(2026, 11, 16))
    assert list(s.frame["amount"]) == [-23.40, 3100.0]
    assert s.frame["counterparty"].iloc[0] == "REWE Markt"


def test_sparkasse_camt_marks_pending_bookings_and_beats_the_mt940_layout():
    s = read(SPARKASSE)
    assert s.format == "Sparkasse (CSV-CAMT)"
    assert list(s.frame["status"]) == ["Gebucht", "Vorgemerkt"]
    assert s.frame[["mandate", "creditor_id", "reference"]].iloc[0].tolist() == ["M-1", "DE98ZZZ0999", "E2E-7"]
    assert s.balance is None


def test_volksbank_takes_the_balance_after_the_newest_booking():
    s = read(VOLKSBANK)
    assert set(s.frame["account_name"]) == {"VR Bank Musterstadt GiroKonto Online"}
    assert (s.balance.amount, s.balance.as_of) == (14671.94, date(2025, 12, 2))
    ascending = VOLKSBANK.splitlines()
    s = read("\n".join([ascending[0], ascending[2], ascending[1]]))
    assert (s.balance.amount, s.balance.as_of) == (14671.94, date(2025, 12, 2))


def test_postbank_soll_haben_and_closing_balance_below_the_table():
    s = read(POSTBANK)
    assert list(s.frame["amount"]) == [-74.8, 1190.0]
    assert set(s.frame["account"]) == {"DE89370400440532013000"}
    assert set(s.frame["account_name"]) == {"Postbank Giro direkt"}
    assert (s.balance.amount, s.balance.as_of) == (646.77, date(2026, 1, 2))  # not the opening -468,43


def test_commerzbank_counterparty_depends_on_direction():
    s = read(COMMERZBANK)
    assert list(s.frame["counterparty"]) == ["Nordwerk GmbH", "Telefon AG"]
    assert list(s.frame["purpose"]) == ["RE-31", "Rechnung 10/2026"]
    assert set(s.frame["account"]) == {"DE60123456780012345678"}


def test_comdirect_splits_the_booking_text_and_stops_at_the_next_section():
    s = read(COMDIRECT)
    assert list(s.frame["counterparty"]) == ["Netflix", "Arbeitgeber GmbH"]
    assert list(s.frame["purpose"]) == ["Abo", "Gehalt 11/2026"]
    assert list(s.frame["status"]) == ["Vorgemerkt", "Gebucht"]  # "offen" takes the value date
    assert s.frame["date"].iloc[0] == date(2026, 11, 20)
    assert s.balance.amount == 1234.56
    assert set(s.frame["account_name"]) == {"comdirect Girokonto"}


def test_n26_uses_dot_decimals_and_names_the_space():
    s = read(N26)
    assert list(s.frame["amount"]) == [4760.0, -21.37]
    assert set(s.frame["account_name"]) == {"N26 Main Account"}
    assert set(s.frame["account"]) == {"N26:Main Account"}


def test_c24_amount_with_euro_sign():
    s = read(C24)
    assert s.frame["amount"].iloc[0] == -119.0
    assert set(s.frame["account_name"]) == {"C24 Hauptkonto"}


def test_revolut_leaves_out_declined_and_subtracts_fees():
    s = read(REVOLUT)
    assert list(s.frame["amount"]) == [-4.5, -50.5]
    assert s.frame["date"].iloc[0] == date(2026, 11, 4)
    assert (s.balance.amount, s.balance.as_of) == (95.5, date(2026, 11, 4))


def test_vivid():
    assert read(VIVID).frame["amount"].iloc[0] == 2500.0


def test_every_layout_has_a_test_or_is_marked_untested():
    tested = {"DKB", "DKB (before 2023)", "ING", "Sparkasse (CSV-CAMT)", "Volksbank, Raiffeisenbank, Sparda, PSD, GLS",
              "Deutsche Bank, Postbank, norisbank", "Commerzbank", "comdirect", "N26", "C24", "Revolut", "Vivid"}
    assert {b.name for b in BANKS} - tested <= {"Sparkasse (CSV-MT940)", "N26 (older layout)"}


def test_your_own_banks_toml_adds_a_layout(tmp_path: Path):
    (tmp_path / "banks.toml").write_text(
        '[[bank]]\nname = "Hausbank"\ndetect = ["Tag", "Wer", "Euro"]\ndate = "Tag"\namount = "Euro"\n'
        'counterparty = "Wer"\naccount_name_pattern = "^Konto (.+)$"\n', encoding="utf-8")
    (tmp_path / "x.csv").write_text("Konto Haushalt\nTag;Wer;Euro\n03.11.2026;Bäcker;-3,20\n", encoding="utf-8")
    banks = load_banks(tmp_path / "banks.toml", Path(__file__).parents[1] / "src/kontolupe/banks.toml")
    data, _, problems = load_directory(tmp_path, banks)
    assert not problems
    assert (data["amount"].iloc[0], data["account_name"].iloc[0]) == (-3.2, "Hausbank Haushalt")
    with pytest.raises(ValueError):
        read_statement(tmp_path / "x.csv")  # the built-in layouts alone don't know it
