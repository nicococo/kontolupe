"""Made-up DKB-style exports for trying Kontolupe without your own data.

About 14 months for an invented couple in Munich, as two overlapping files, with a few
oddities planted for the Anomalies view. Everything is relative to today, so "last month"
always has data. Run `kontolupe --demo`, or `python -m kontolupe.demo FOLDER`.
"""

from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

IBAN = "DE02120300000000202051"  # DKB's published example IBAN
HEADER = ['"Buchungsdatum"', '"Wertstellung"', '"Status"', '"Zahlungspflichtige*r"', '"Zahlungsempfänger*in"',
          '"Verwendungszweck"', '"Umsatztyp"', '"IBAN"', '"Betrag (€)"', '"Gläubiger-ID"', '"Mandatsreferenz"',
          '"Kundenreferenz"']
US = "Alex Berger"


def money(value: float) -> str:
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return text.removesuffix(",00")


def _add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


def write_demo(folder: Path, today: date | None = None) -> int:
    rng = random.Random(7)
    today = today or date.today()
    start = _add_months(today.replace(day=1), -13)
    last_month = _add_months(today.replace(day=1), -1)
    rows: list[tuple[date, str, str, str, float]] = []  # date, payer, payee, purpose, amount

    def add(day: date, payee: str, purpose: str, amount: float, payer: str = US) -> None:
        if start <= day <= today:
            rows.append((day, payer, payee, purpose, round(amount, 2)))

    month = start
    while month <= today:
        y, m = month.year, month.month
        idx = (y - start.year) * 12 + m
        add(date(y, m, 1), "Hausverwaltung Weber & Kraus", "Miete Wohnung 2.OG", -1450)
        add(date(y, m, 2), "Tagesgeld Alex Berger", "Umbuchung Sparplan", -400)
        add(date(y, m, 28), US, "Gehalt", 2650, payer="Brightwave Software GmbH")
        add(date(y, m, 27), US, "Bezüge", 1380, payer="Landeshauptstadt München")
        add(date(y, m, 17), US, "Kindergeld", 255, payer="Bundesagentur für Arbeit - Familienkasse")
        winter = m in (11, 12, 1, 2, 3)
        add(date(y, m, 20), "Tibber Deutschland GmbH", "Tibber Rechnung", -(rng.uniform(85, 110) if winter else rng.uniform(48, 66)))
        add(date(y, m, 18), "congstar - eine Marke der Telekom Deutschland GmbH", "congstar Rechnung",
            -(35 if (today - date(y, m, 1)).days > 75 else 39))
        add(date(y, m, 15), "Netflix International B.V.", "Netflix Monatsabo", -13.99)
        add(date(y, m, 9), "Spotify AB", "Spotify Premium Family", -17.99)
        if month < last_month:  # the gym membership ends: its payment goes missing last month
            add(date(y, m, 3), "Fitnessstudio Isarfit", "Mitgliedsbeitrag", -39.90)
        add(date(y, m, 28), "HUK-COBURG Versicherung", "Kfz-Versicherung", -61.40)
        add(date(y, m, 5), "Kita Sonnenblume e.V.", "Kita Beitrag", -228)
        if m == 2:
            add(date(y, m, 5), "Allianz Versicherungs-AG", "Hausratversicherung Jahresbeitrag", -142.80)
        if m == 6:
            add(date(y, m, 12), US, "Erstattung Einkommensteuer", 812.40, payer="Finanzamt München")

        day = month
        while day.month == m:
            wd = day.weekday()
            if wd in (1, 4) or (wd == 5 and rng.random() < 0.6):
                shop = rng.choice(["Lidl", "Aldi", "Penny", "EDEKA", "REWE", "dm-drogerie markt"])
                add(day, shop, f"VISA Debitkartenumsatz vom {day:%d.%m.%Y}", -rng.uniform(18, 95 if wd == 5 else 70), payer="ISSUER")
            if rng.random() < 0.11:
                add(day, rng.choice(["Esso", "Aral", "Shell"]), "VISA Debitkartenumsatz", -rng.uniform(45, 78), payer="ISSUER")
            if rng.random() < 0.13:
                add(day, "AMAZON PAYMENTS EUROPE S.C.A.", "AMZN Mktp DE", -rng.uniform(8, 60))
            if wd >= 4 and rng.random() < 0.28:
                add(day, rng.choice(["Pizzeria Da Mario", "Café Kranz", "Bäckerei Wagner", "Lieferando"]),
                    "VISA Debitkartenumsatz", -rng.uniform(9, 64), payer="ISSUER")
            if rng.random() < 0.05:
                add(day, "Stadtsparkasse München Geldautomat", "Bargeldauszahlung", -rng.choice([50, 100]), payer="ISSUER")
            if rng.random() < 0.06:
                add(day, "LOGPAY Financial Services GmbH", "MVV Ticket", -rng.choice([14.2, 25.8, 4.1]))
            if rng.random() < 0.035:
                add(day, rng.choice(["Isar-Apotheke", "Praxis Dr. Huber", "Optik Seidl"]), "VISA Debitkartenumsatz",
                    -rng.uniform(8, 85), payer="ISSUER")
            if rng.random() < 0.02:
                add(day, rng.choice(["IKEA Deutschland", "Decathlon", "Kleinanzeigen", "MediaMarkt"]),
                    "VISA Debitkartenumsatz", -rng.uniform(25, 260), payer="ISSUER")
            day += timedelta(days=1)
        if idx % 5 == 0:  # a bigger one-off every few months
            add(date(y, m, 22), "Zweirad Huber", "Kauf E-Bike Service + Teile", -rng.uniform(380, 900), payer="ISSUER")
        month = _add_months(month, 1)

    # oddities for the Anomalies view, all in last month
    y, m = last_month.year, last_month.month
    add(date(y, m, 11), "Zalando SE", "Zalando Bestellung 10442817", -59.95)
    add(date(y, m, 12), "Zalando SE", "Zalando Bestellung 10442817", -59.95)
    add(date(y, m, 24), "Tibber Deutschland GmbH", "Jahresabrechnung Nachzahlung", -486.40)
    add(date(y, m, 19), "Autohaus Lindner", "Inspektion + Bremsen", -1240.00, payer="ISSUER")

    rows.sort(key=lambda r: r[0], reverse=True)
    balance = 3_200 + sum(r[4] for r in rows)  # the account starts at 3.200 €
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    cut_new, cut_old = today - timedelta(days=200), today - timedelta(days=150)
    for name, lo, hi in (("demo-export-older.csv", start, cut_old), ("demo-export-newer.csv", cut_new, today)):
        part = [r for r in rows if lo <= r[0] <= hi]
        final = balance - sum(r[4] for r in rows if r[0] > hi)
        lines = ['﻿"Girokonto";"' + IBAN + '"', "", f'"Kontostand vom {hi:%d.%m.%Y}:";"{money(final)} €"', '""', ";".join(HEADER)]
        for d, payer, payee, purpose, amount in part:
            kind = "Eingang" if amount > 0 else "Ausgang"
            lines.append(";".join(f'"{v}"' for v in [
                f"{d:%d.%m.%y}", f"{d:%d.%m.%y}", "Gebucht", payer, payee, purpose, kind, "DE00000000000000000000",
                money(amount), "", "", "",
            ]))
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows)


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "demo")
    print(f"Wrote {write_demo(target)} made-up payments to {target}")
