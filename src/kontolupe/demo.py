"""Made-up DKB-style exports for trying Kontolupe without your own data.

Each call invents a household (account number, people, city, income, contracts) and writes about
14 months of its account as two overlapping files, with a few oddities planted for the Anomalies
view. Everything is relative to today, so "last month" always has data. Run `kontolupe --demo`,
or `python -m kontolupe.demo FOLDER`.
"""

from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

HEADER = ['"Buchungsdatum"', '"Wertstellung"', '"Status"', '"Zahlungspflichtige*r"', '"Zahlungsempfänger*in"',
          '"Verwendungszweck"', '"Umsatztyp"', '"IBAN"', '"Betrag (€)"', '"Gläubiger-ID"', '"Mandatsreferenz"',
          '"Kundenreferenz"']
FIRST = ["Alex", "Sam", "Kim", "Robin", "Jule", "Noah", "Mia", "Lea", "Jonas", "Elif", "Can", "Lina", "Tom", "Maya"]
LAST = ["Berger", "Yilmaz", "Hoffmann", "Wagner", "Nowak", "Schulz", "Krämer", "Lange", "Becker", "Aydin", "Vogel"]
CITIES = {  # transit ticket, savings bank, pharmacy, café
    "München": ("MVV Ticket", "Stadtsparkasse München", "Isar-Apotheke", "Café Kranz"),
    "Berlin": ("BVG Ticket", "Berliner Sparkasse", "Spree-Apotheke", "Café Lindenblatt"),
    "Hamburg": ("HVV Ticket", "Hamburger Sparkasse", "Alster-Apotheke", "Café Elbblick"),
    "Köln": ("KVB Ticket", "Sparkasse KölnBonn", "Dom-Apotheke", "Café Rheinlust"),
    "Leipzig": ("LVB Ticket", "Sparkasse Leipzig", "Auen-Apotheke", "Café Pleiße"),
}
EMPLOYERS = ["Brightwave Software GmbH", "Nordlicht Logistik AG", "Grünwerk Energie GmbH", "Klinikum Lindenhof",
             "Atelier Morgenrot GmbH", "Hansen & Partner Steuerberatung"]
ENERGY = ["Tibber Deutschland GmbH", "Polarstern GmbH", "LichtBlick SE"]
PHONE = ["congstar - eine Marke der Telekom Deutschland GmbH", "Vodafone GmbH", "Telefonica Germany GmbH",
         "1&1 Telecom GmbH"]
STREAMING = [("Netflix International B.V.", "Netflix Monatsabo", 13.99), ("Spotify AB", "Spotify Premium Family", 17.99),
             ("Disney Plus", "Disney+ Abo", 9.99), ("Audible GmbH", "Audible Mitgliedschaft", 9.95),
             ("Apple Services", "iCloud+ 200 GB", 2.99)]
ACCOUNT_NAMES = ["Girokonto", "Girokonto", "Gemeinschaftskonto", "Haushaltskonto"]


def money(value: float) -> str:
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return text.removesuffix(",00")


def _add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, 1)


def made_up_iban(rng: random.Random) -> str:
    """A German IBAN with valid check digits and bank code 00000000, which no bank has."""
    bban = "00000000" + "".join(str(rng.randrange(10)) for _ in range(10))
    check = 98 - int(bban + "131400") % 97  # "DE00" moved to the end, letters as numbers
    return f"DE{check:02d}{bban}"


def demo_files(today: date | None = None, seed: int | None = None) -> dict[str, str]:
    """Two overlapping exports of a new made-up account, by file name. A seed gives the same one again."""
    rng = random.Random(seed)
    today = today or date.today()
    start = _add_months(today.replace(day=1), -13)
    last_month = _add_months(today.replace(day=1), -1)
    rows: list[tuple[date, str, str, str, float, str]] = []  # date, payer, payee, purpose, amount, reference

    iban, account_name = made_up_iban(rng), f"{rng.choice(ACCOUNT_NAMES)} (Demo)"
    us = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    city = rng.choice(list(CITIES))
    transit, sparkasse, pharmacy, cafe = CITIES[city]
    landlord = f"Hausverwaltung {rng.choice(LAST)} & {rng.choice(LAST)}"
    rent, rent_day = round(rng.uniform(720, 1750), -1), rng.randint(1, 3)
    employer, salary, payday = rng.choice(EMPLOYERS), round(rng.uniform(2100, 4200), -1), rng.randint(25, 28)
    partner = rng.random() < 0.6  # a second income
    partner_employer = rng.choice([e for e in EMPLOYERS if e != employer])
    partner_salary, partner_day = round(rng.uniform(900, 2600), -1), rng.randint(25, 28)
    kids, car, gym = rng.randint(0, 2), rng.random() < 0.6, rng.random() < 0.7
    kita = f"Kita {rng.choice(['Sonnenblume', 'Regenbogen', 'Pusteblume', 'Wichtelhaus'])} e.V."
    kita_fee = round(rng.uniform(120, 320))
    energy, energy_base, energy_day = rng.choice(ENERGY + [f"Stadtwerke {city}"]), rng.uniform(40, 75), rng.randint(14, 24)
    phone, phone_fee, phone_day = rng.choice(PHONE), rng.choice([19.99, 24.99, 29.99, 35.0]), rng.randint(10, 20)
    streams = rng.sample(STREAMING, rng.randint(1, 4))
    stream_days = [rng.randint(1, 28) for _ in streams]
    insurance, insurance_day = round(rng.uniform(38, 95), 2), rng.randint(1, 28)
    gym_name = f"Fitnessstudio {rng.choice(['Vital', 'Kraftwerk', 'Move', 'Pulsschlag'])}"
    gym_fee, gym_day = rng.choice([19.90, 29.90, 39.90, 54.90]), rng.randint(1, 6)
    tax_month = rng.randint(4, 9)
    # most of what's left each month goes to savings, so the balance drifts rather than piles up
    left = (salary + partner * partner_salary + kids * (255 - kita_fee) - rent - phone_fee - energy_base
            - sum(fee for _, _, fee in streams) - car * (insurance + 150) - gym * gym_fee - 1250 - kids * 250)
    if left < 250:  # a demo household that runs into the red every month isn't much of a demo
        salary += round(250 - left, -1)
        left = 250
    saving = max(0, round(left * rng.uniform(0.75, 1.0), -1))

    def add(day: date, payee: str, purpose: str, amount: float, payer: str = us) -> None:
        if start <= day <= today:  # each booking has its own reference, as in real exports
            rows.append((day, payer, payee, purpose, round(amount, 2), f"{rng.getrandbits(48):012X}"))

    month = start
    while month <= today:
        y, m = month.year, month.month
        idx = (y - start.year) * 12 + m
        add(date(y, m, rent_day), landlord, f"Miete {us}", -rent)
        if saving:
            add(date(y, m, 2), f"Tagesgeld {us}", "Umbuchung Sparplan", -saving)
        add(date(y, m, payday), us, "Gehalt", salary, payer=employer)
        if partner:
            add(date(y, m, partner_day), us, "Lohn/Gehalt", partner_salary, payer=partner_employer)
        if kids:
            add(date(y, m, 17), us, "Kindergeld", 255 * kids, payer="Bundesagentur für Arbeit - Familienkasse")
            add(date(y, m, 5), kita, "Kita Beitrag", -kita_fee * kids)
        winter = m in (11, 12, 1, 2, 3)
        add(date(y, m, energy_day), energy, "Abschlag Strom",
            -energy_base * (rng.uniform(1.45, 1.8) if winter else rng.uniform(0.9, 1.1)))
        # the phone contract got dearer about two months ago: a price change
        add(date(y, m, phone_day), phone, "Mobilfunk Rechnung", -(phone_fee if (today - date(y, m, 1)).days > 75 else phone_fee + 4))
        for (payee, purpose, fee), day in zip(streams, stream_days):
            add(date(y, m, day), payee, purpose, -fee)
        if gym and month < last_month:  # the gym membership ends: its payment goes missing last month
            add(date(y, m, gym_day), gym_name, "Mitgliedsbeitrag", -gym_fee)
        if car:
            add(date(y, m, insurance_day), "HUK-COBURG Versicherung", "Kfz-Versicherung", -insurance)
        if m in (1, 4, 7, 10):  # the broadcasting fee, every quarter
            add(date(y, m, 15), "Rundfunk ARD, ZDF, DRadio", "Rundfunkbeitrag", -55.08)
        if m == 2:
            add(date(y, m, 5), "Allianz Versicherungs-AG", "Hausratversicherung Jahresbeitrag", -round(rng.uniform(90, 180), 2))
        if m == tax_month:
            add(date(y, m, 12), us, "Erstattung Einkommensteuer", round(rng.uniform(150, 1400), 2), payer=f"Finanzamt {city}")

        day = month
        while day.month == m:
            wd = day.weekday()
            if wd in (1, 4) or (wd == 5 and rng.random() < 0.6):
                shop = rng.choice(["Lidl", "Aldi", "Penny", "EDEKA", "REWE", "dm-drogerie markt", "Netto", "Kaufland"])
                add(day, shop, f"VISA Debitkartenumsatz vom {day:%d.%m.%Y}", -rng.uniform(18, 95 if wd == 5 else 70), payer="ISSUER")
            if car and rng.random() < 0.11:
                add(day, rng.choice(["Esso", "Aral", "Shell", "JET"]), "VISA Debitkartenumsatz", -rng.uniform(45, 78), payer="ISSUER")
            if rng.random() < 0.13:
                add(day, "AMAZON PAYMENTS EUROPE S.C.A.", "AMZN Mktp DE", -rng.uniform(8, 60))
            if wd >= 4 and rng.random() < 0.28:
                add(day, rng.choice(["Pizzeria Da Mario", cafe, "Bäckerei Wagner", "Lieferando"]),
                    "VISA Debitkartenumsatz", -rng.uniform(9, 64), payer="ISSUER")
            if rng.random() < 0.05:
                add(day, f"{sparkasse} Geldautomat", "Bargeldauszahlung", -rng.choice([50, 100]), payer="ISSUER")
            if rng.random() < (0.04 if car else 0.12):
                add(day, "LOGPAY Financial Services GmbH", transit, -rng.choice([3.8, 4.1, 9.9, 25.8]))
            if rng.random() < 0.035:
                add(day, rng.choice([pharmacy, "Praxis Dr. Huber", "Optik Seidl"]), "VISA Debitkartenumsatz",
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
    order, shoes = rng.randrange(10_000_000, 99_999_999), round(rng.uniform(39, 129), 2)
    add(date(y, m, 11), "Zalando SE", f"Zalando Bestellung {order}", -shoes)
    add(date(y, m, 12), "Zalando SE", f"Zalando Bestellung {order}", -shoes)
    add(date(y, m, 24), energy, "Jahresabrechnung Nachzahlung", -round(rng.uniform(250, 650), 2))
    if car:
        add(date(y, m, 19), "Autohaus Lindner", "Inspektion + Bremsen", -round(rng.uniform(700, 1600), 2), payer="ISSUER")
    else:
        add(date(y, m, 19), "MediaMarkt", "Waschmaschine", -round(rng.uniform(450, 900), 2), payer="ISSUER")

    rows.sort(key=lambda r: r[0], reverse=True)
    balance = round(rng.uniform(800, 6000)) + sum(r[4] for r in rows)
    files = {}
    cut_new, cut_old = today - timedelta(days=200), today - timedelta(days=150)
    for part_name, lo, hi in (("older", start, cut_old), ("newer", cut_new, today)):
        part = [r for r in rows if lo <= r[0] <= hi]
        final = balance - sum(r[4] for r in rows if r[0] > hi)
        lines = [f'﻿"{account_name}";"{iban}"', "", f'"Kontostand vom {hi:%d.%m.%Y}:";"{money(final)} €"', '""',
                 ";".join(HEADER)]
        for d, payer, payee, purpose, amount, reference in part:
            kind = "Eingang" if amount > 0 else "Ausgang"
            lines.append(";".join(f'"{v}"' for v in [
                f"{d:%d.%m.%y}", f"{d:%d.%m.%y}", "Gebucht", payer, payee, purpose, kind, "DE00000000000000000000",
                money(amount), "", "", reference,
            ]))
        files[f"demo-{iban[-4:]}-{part_name}.csv"] = "\n".join(lines) + "\n"
    return files


def write_demo(folder: Path, today: date | None = None) -> None:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in demo_files(today).items():
        (folder / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "demo")
    write_demo(target)
    print(f"Wrote a made-up account to {target}")
