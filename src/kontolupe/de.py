"""German for every English text in the app, keyed by the English. A missing entry shows the English."""

# rules.toml's categories (and three merchant names), English as stored -> German as shown
CATEGORIES = {
    "Housing": "Wohnen",
    "Groceries": "Lebensmittel",
    "Kids & school": "Kinder & Schule",
    "Mobility": "Mobilität",
    "Shopping": "Einkäufe",
    "Utilities": "Strom & Nebenkosten",
    "Leisure": "Freizeit",
    "Subscriptions": "Abos",
    "Phone & internet": "Telefon & Internet",
    "Eating out": "Essen gehen",
    "Health": "Gesundheit",
    "Insurance": "Versicherungen",
    "Cash": "Bargeld",
    "Fees & taxes": "Gebühren & Steuern",
    "Uncategorised": "Ohne Kategorie",
    "Salary": "Gehalt",
    "Child benefit": "Kindergeld",
    "Refunds": "Erstattungen",
    "Other income": "Sonstige Einnahmen",
    "Transfers": "Umbuchungen",
    "Investments": "Geldanlage",
    "Rent": "Miete",
    "Cash withdrawal": "Bargeldabhebung",
    "Public transport (LogPay)": "ÖPNV (LogPay)",
}

DE: dict[str, str] = {
    # --- pages and navigation
    "Overview": "Übersicht",
    "Spending": "Ausgaben",
    "Fixed costs": "Fixkosten",
    "Long view": "Langzeit",
    "FIRE": "FIRE",
    "Anomalies": "Auffälligkeiten",
    "Transactions": "Buchungen",
    "Import": "Import",
    "Language": "Sprache",
    "No accounts yet": "Noch keine Konten",
    "Period": "Zeitraum",
    "Accounts": "Konten",
    "All accounts combined": "Alle Konten zusammen",
    "Month": "Monat",
    "Previous month": "Vorheriger Monat",
    "Next month": "Nächster Monat",
    "Custom range": "Eigener Zeitraum",
    "Pick an end date too.": "Wähle auch ein Enddatum.",
    "{payments} from {files}, {span}.": "{payments} aus {files}, {span}.",
    "{n} still uncategorised.": "{n} noch ohne Kategorie.",
    "Kept in this session's memory only, never on disk.": "Nur im Speicher dieser Sitzung, nie auf der Festplatte.",
    "Kept in <code>{folder}</code>.": "Gespeichert in <code>{folder}</code>.",

    # --- periods
    "Last month": "Letzter Monat",
    "Last week": "Letzte Woche",
    "Last 30 days": "Letzte 30 Tage",
    "Last 7 days": "Letzte 7 Tage",
    "This month": "Dieser Monat",
    "This week": "Diese Woche",
    "Pick a month": "Monat wählen",
    "Custom": "Eigener",
    "Week {week}, {span}": "KW {week}, {span}",
    "{month} so far": "{month} bis heute",
    "This week, {span}": "Diese Woche, {span}",
    "a typical month": "ein typischer Monat",
    "a typical week": "eine typische Woche",
    "a typical month so far": "ein typischer Monatsanfang",
    "a typical week so far": "ein typischer Wochenanfang",
    "a typical 30 days": "typische 30 Tage",
    "a typical 7 days": "typische 7 Tage",
    "a typical {n} days": "typische {n} Tage",
    "the month before": "der Monat davor",
    "the week before": "die Woche davor",
    "the month so far before": "derselbe Zeitraum im Vormonat",
    "the week so far before": "derselbe Zeitraum in der Vorwoche",
    "the 30 days before": "die 30 Tage davor",
    "the 7 days before": "die 7 Tage davor",
    "the {n} days before": "die {n} Tage davor",
    "previous month": "Vormonat",
    "previous week": "Vorwoche",
    "previous period": "Vorzeitraum",

    # --- overview
    "In {month}": "Im {month}",
    "Over the last 30 days": "In den letzten 30 Tagen",
    "Over the last 7 days": "In den letzten 7 Tagen",
    "So far this month": "Bisher in diesem Monat",
    "So far this week": "Bisher in dieser Woche",
    "From {start} to {end}": "Vom {start} bis {end}",
    "{lead_in} you spent {spent} and took in {income}.": "{lead_in} hast du {spent} ausgegeben und {income} eingenommen.",
    "{lead_in} you spent {spent}.": "{lead_in} hast du {spent} ausgegeben.",
    "That's about the same as {basis}.": "Das ist etwa so viel wie {basis}.",
    "That's {change} more than {basis}.": "Das sind {change} mehr als {basis}.",
    "That's {change} less than {basis}.": "Das sind {change} weniger als {basis}.",
    "{net} was left over, {rate} of what came in.": "{net} sind übrig geblieben, {rate} der Einnahmen.",
    "{net} more went out than came in.": "Es ging {net} mehr raus als rein.",
    "Your exports start on {day}, so this only covers part of the period.":
        "Deine Exporte beginnen am {day}, daher deckt das nur einen Teil des Zeitraums ab.",
    "none, vs. {amount} in the {previous}": "nichts, ggü. {amount} im {previous}",
    "same as {previous}": "wie im {previous}",
    "{arrow} {change} vs. {previous}": "{arrow} {change} ggü. {previous}",
    "Spent": "Ausgegeben",
    "Came in": "Eingenommen",
    "Left over": "Übrig",
    "{rate} of income": "{rate} der Einnahmen",
    "Balance on {day}": "Kontostand am {day}",
    "{n} account": "{n} Konto",
    "{n} accounts": "{n} Konten",
    "Running result: everything in minus everything out": "Laufendes Ergebnis: alle Einnahmen minus alle Ausgaben",
    "Ahead": "Im Plus",
    "Behind": "Im Minus",
    "This period": "Dieser Zeitraum",
    "{period} needed **{amount}**.": "{period} brauchte **{amount}**.",
    "To never drop below zero, the median month needed **{median}** in the account at its start, "
    "the worst one ({worst}) **{max}**, across {n} full month.":
        "Um nie ins Minus zu rutschen, brauchte der mittlere Monat zu Beginn **{median}** auf dem Konto, "
        "der schlechteste ({worst}) **{max}**, über {n} vollen Monat.",
    "To never drop below zero, the median month needed **{median}** in the account at its start, "
    "the worst one ({worst}) **{max}**, across {n} full months.":
        "Um nie ins Minus zu rutschen, brauchte der mittlere Monat zu Beginn **{median}** auf dem Konto, "
        "der schlechteste ({worst}) **{max}**, über {n} volle Monate.",
    "{n} thing in this period looks out of the ordinary": "{n} Sache in diesem Zeitraum fällt aus dem Rahmen",
    "{n} things in this period look out of the ordinary": "{n} Dinge in diesem Zeitraum fallen aus dem Rahmen",

    # --- insights
    "**{category}** ran {diff} above {typical} ({spent} vs. {usual}).":
        "**{category}** lag {diff} über dem Üblichen ({spent}; {typical}: {usual}).",
    "**{category}** came in {diff} below usual.": "**{category}** lag {diff} unter dem Üblichen.",
    "Largest payment: **{merchant}**, {amount} on {day}, {share} of all spending.":
        "Größte Zahlung: **{merchant}**, {amount} am {day}, {share} aller Ausgaben.",
    "New in this period: {names} and others.": "Neu in diesem Zeitraum: {names} und weitere.",
    "New in this period: {names}.": "Neu in diesem Zeitraum: {names}.",
    "Most frequent: **{merchant}**, {n} payments adding up to {total}.":
        "Am häufigsten: **{merchant}**, {n} Zahlungen, zusammen {total}.",
    "**{merchant}** charged {last}, up from the usual {usual}.": "**{merchant}** buchte {last} ab, mehr als die üblichen {usual}.",
    "**{merchant}** charged {last}, down from the usual {usual}.": "**{merchant}** buchte {last} ab, weniger als die üblichen {usual}.",

    # --- spending
    "Nothing spent": "Nichts ausgegeben",
    "There's no spending in this period. Pick another one in the sidebar.":
        "In diesem Zeitraum gibt es keine Ausgaben. Wähle links einen anderen.",
    "Where {amount} went": "Wohin {amount} gingen",
    "{category} took the most: {amount}, {share} of everything.": "{category} war am größten: {amount}, {share} von allem.",
    "By category": "Nach Kategorie",
    "Day by day": "Tag für Tag",
    "Click a category to see its payments.": "Klick auf eine Kategorie, um ihre Zahlungen zu sehen.",
    "Typical": "Üblich",
    "Each category broken down by merchant": "Jede Kategorie nach Händlern aufgeteilt",
    "Spending per day. Hover a bar for the payments behind it.": "Ausgaben pro Tag. Zeig auf einen Balken für die Zahlungen dahinter.",
    "Spending added up as the period went on": "Ausgaben im Lauf des Zeitraums aufsummiert",
    "Typical, shaded across the middle half of the last {n} periods":
        "Üblich, schattiert über die mittlere Hälfte der letzten {n} Zeiträume",

    # --- fixed costs
    "Nothing recurring yet": "Noch nichts Wiederkehrendes",
    "This needs at least three payments to the same place, so add a few months of exports. Or add your fixed costs "
    "yourself, below.":
        "Dafür braucht es mindestens drei Zahlungen an dieselbe Stelle, also füge ein paar Monate Exporte hinzu. "
        "Oder trag deine Fixkosten unten selbst ein.",
    "{amount} a month is spoken for": "{amount} im Monat sind schon verplant",
    "That's before you buy anything: {yearly} a year across {n} payments that repeat at a steady rhythm, found automatically.":
        "Das ist, bevor du irgendetwas kaufst: {yearly} im Jahr über {n} Zahlungen in festem Rhythmus, automatisch gefunden.",
    "{n} greyed out at the bottom looks like it has stopped.": "{n} ausgegraute Zahlung unten scheint beendet.",
    "{n} greyed out at the bottom look like they've stopped.": "{n} ausgegraute Zahlungen unten scheinen beendet.",
    "Everything in your exports": "Alles in deinen Exporten",
    "▲ price up to {amount}": "▲ teurer: {amount}",
    "▼ price down to {amount}": "▼ günstiger: {amount}",
    "stopped?": "beendet?",
    "Payment": "Zahlung",
    "Category": "Kategorie",
    "Rhythm": "Rhythmus",
    "Usually": "Üblich",
    "Per year": "Pro Jahr",
    "Last paid": "Zuletzt bezahlt",
    "Next expected": "Nächste erwartet",
    "weekly": "wöchentlich",
    "monthly": "monatlich",
    "quarterly": "vierteljährlich",
    "half-yearly": "halbjährlich",
    "yearly": "jährlich",

    "Fixed costs a month": "Fixkosten im Monat",
    "Share of regular income": "Anteil am festen Einkommen",
    "of {amount} a month": "von {amount} im Monat",
    "no regular income found": "kein festes Einkommen gefunden",
    "Left after fixed costs": "Übrig nach Fixkosten",
    "a month, for everything else": "im Monat für alles andere",
    "Put aside a month": "Monatlich zurücklegen",
    "for {n} payment that comes a few times a year": "für {n} Zahlung, die nur ein paarmal im Jahr kommt",
    "for {n} payments that come a few times a year": "für {n} Zahlungen, die nur ein paarmal im Jahr kommen",
    "everything comes monthly": "alles kommt monatlich",
    "List": "Liste",
    "Calendar": "Kalender",
    "History": "Verlauf",
    "Regular income": "Feste Einnahmen",
    "Price history": "Preisverlauf",
    "{n} charges since {first}.": "{n} Abbuchungen seit {first}.",
    "The price changed once.": "Der Preis hat sich einmal geändert.",
    "The price changed {n} times.": "Der Preis hat sich {n}-mal geändert.",
    "The price never changed.": "Der Preis hat sich nie geändert.",
    "Left out of your fixed costs": "Nicht als Fixkosten gezählt",
    "Add from your payments": "Aus deinen Zahlungen hinzufügen",
    "Add as fixed cost": "Als Fixkosten hinzufügen",
    "Added {name}": "{name} hinzugefügt",
    "Fixed costs saved": "Fixkosten gespeichert",
    "Payee": "Empfänger",
    "Leave empty for the usual amount of its payments": "Leer lassen für den üblichen Betrag seiner Zahlungen",
    "as its payments": "wie seine Zahlungen",
    "{name}: {n} payment of {amount}, on {day}": "{name}: {n} Zahlung über {amount}, am {day}",
    "{name}: {n} payments, usually {amount}, last on {day}": "{name}: {n} Zahlungen, meist {amount}, zuletzt am {day}",
    "added by you": "von dir hinzugefügt",
    "changed by you": "von dir geändert",
    "No payments of its own in your exports.": "Keine eigenen Zahlungen in deinen Exporten.",
    "Change a cell to correct a payment, delete a row to leave it out of your fixed costs, or add a row at the "
    "bottom for one your exports can’t show, like rent paid from another account.":
        "Ändere eine Zelle, um eine Zahlung zu korrigieren, lösche eine Zeile, um sie nicht als Fixkosten zu zählen, "
        "oder füge unten eine Zeile hinzu für etwas, das deine Exporte nicht zeigen, etwa Miete von einem anderen Konto.",
    "Leave these out of your fixed costs": "Diese nicht als Fixkosten zählen",
    "For payments that repeat but that you don't see as fixed, like a weekly market. They stay in your spending, "
    "just not in the fixed costs. Take one out of this list to count it again.":
        "Für Zahlungen, die sich wiederholen, die du aber nicht als fest siehst, etwa der Wochenmarkt. Sie bleiben "
        "in deinen Ausgaben, nur nicht in den Fixkosten. Nimm eine aus dieser Liste, um sie wieder zu zählen.",
    "When in the month your monthly payments go out, with the running total. The dotted lines are your paydays.":
        "Wann im Monat deine monatlichen Zahlungen abgehen, mit der laufenden Summe. Die gepunkteten Linien sind "
        "deine Zahltage.",
    "Half of it has gone out by day {day} of the month.": "Die Hälfte ist bis zum {day}. des Monats abgebucht.",
    "Your biggest income only comes on day {day}, so that money has to be in the account already.":
        "Deine größte Einnahme kommt erst am {day}., dieses Geld muss also schon auf dem Konto sein.",
    "No monthly payments.": "Keine monatlichen Zahlungen.",
    "The next 30 days": "Die nächsten 30 Tage",
    "overdue?": "überfällig?",
    "{total} in {n} payments.": "{total} in {n} Zahlungen.",
    "Nothing expected in the next 30 days.": "In den nächsten 30 Tagen ist nichts zu erwarten.",
    "Payments a few times a year: put aside {amount} a month and they're covered.":
        "Zahlungen, die nur ein paarmal im Jahr kommen: Leg {amount} im Monat zurück, dann sind sie gedeckt.",
    "next around {day}": "nächste etwa am {day}",
    "Needs at least two full months of exports.": "Braucht mindestens zwei volle Monate an Exporten.",
    "about the same as at the start": "etwa so viel wie am Anfang",
    "{change} more than at the start": "{change} mehr als am Anfang",
    "{change} less than at the start": "{change} weniger als am Anfang",
    "What your fixed costs actually came to each month, and their share of that month's income. "
    "Lately {late} a month, {trend}.":
        "Was deine Fixkosten jeden Monat tatsächlich gekostet haben, und ihr Anteil an den Einnahmen des Monats. "
        "Zuletzt {late} im Monat, {trend}.",
    "The fixed costs per category, per year and per month. Hover for the payments inside.":
        "Die Fixkosten pro Kategorie, pro Jahr und pro Monat. Zeig auf einen Balken für die Zahlungen darin.",
    "Income that comes at a steady rhythm: {amount} a month.": "Einnahmen in festem Rhythmus: {amount} im Monat.",
    "No regular income found yet.": "Noch keine festen Einnahmen gefunden.",
    "Running total": "Laufende Summe",
    "By day {x}: %{customdata}": "Bis zum {x}.: %{customdata}",
    "Share of income": "Anteil am Einkommen",
    "Share of income: %{customdata}": "Anteil am Einkommen: %{customdata}",
    "mo": "Monat",

    # --- long view
    "A typical month costs {amount}": "Ein typischer Monat kostet {amount}",
    "That's the median across {n} full month. The highlighted month is the one picked in the sidebar.":
        "Das ist der Median über {n} vollen Monat. Hervorgehoben ist der links gewählte Monat.",
    "That's the median across {n} full months. The highlighted month is the one picked in the sidebar.":
        "Das ist der Median über {n} volle Monate. Hervorgehoben ist der links gewählte Monat.",
    "Your history": "Dein Verlauf",
    "Add a few months of exports to compare them.": "Füge ein paar Monate Exporte hinzu, um sie zu vergleichen.",
    "Income & spending": "Einnahmen & Ausgaben",
    "Monthly spread": "Monatsstreuung",
    "Balance": "Kontostand",
    "Weekday rhythm": "Wochenrhythmus",
    "Income and spending per month. Click a month to open it.": "Einnahmen und Ausgaben pro Monat. Klick auf einen Monat, um ihn zu öffnen.",
    "Needs at least one full month of exports.": "Braucht mindestens einen vollen Monat an Exporten.",
    "Each dot is a month, the box spans the middle half and its line is the median. Click a dot to open that month.":
        "Jeder Punkt ist ein Monat, die Box umfasst die mittlere Hälfte, ihre Linie ist der Median. "
        "Klick auf einen Punkt, um den Monat zu öffnen.",
    "Account balance, worked back from the latest statement": "Kontostand, zurückgerechnet vom letzten Kontostand im Export",
    "Your exports carry no statement balance to work back from.": "Deine Exporte enthalten keinen Kontostand zum Zurückrechnen.",
    "Spending per day over the last 26 weeks": "Ausgaben pro Tag in den letzten 26 Wochen",
    "Year": "Jahr",
    "Median month": "Mittlerer Monat",
    "Priciest month": "Teuerster Monat",
    "{n} month": "{n} Monat",
    "{n} months": "{n} Monate",

    # --- FIRE
    "Not enough history yet": "Noch zu wenig Verlauf",
    "The FIRE view needs at least three full months of exports, better twelve.":
        "Die FIRE-Ansicht braucht mindestens drei volle Monate an Exporten, besser zwölf.",
    "Your last {n} full months, {span}": "Deine letzten {n} vollen Monate, {span}",
    "No income in these months": "Keine Einnahmen in diesen Monaten",
    "The savings rate needs income to compare spending with.": "Die Sparquote braucht Einnahmen, mit denen sie die Ausgaben vergleicht.",
    "You keep {rate} of what comes in": "Du behältst {rate} deiner Einnahmen",
    "That's {saved} a year from {income} of income.": "Das sind {saved} im Jahr bei {income} Einnahmen.",
    "Money moved to savings or investments counts as kept, since it isn't spent. This view looks at whole months, "
    "not the period in the sidebar.":
        "Geld, das aufs Tagesgeld oder in Geldanlagen fließt, zählt als behalten, denn es ist nicht ausgegeben. "
        "Diese Ansicht nutzt ganze Monate, nicht den Zeitraum links.",
    "You spend {rate} more than comes in": "Du gibst {rate} mehr aus, als reinkommt",
    "That's {deficit} a year more than your {income} of income. Before financial independence comes spending less "
    "than you earn.":
        "Das sind {deficit} im Jahr mehr als deine {income} Einnahmen. Vor der finanziellen Unabhängigkeit kommt, "
        "weniger auszugeben, als du verdienst.",
    "Your assumptions": "Deine Annahmen",
    "Invested so far": "Bisher angelegt",
    "ETFs, shares, funds and savings you'd live off. Not your home or your current account.":
        "ETFs, Aktien, Fonds und Erspartes, von dem du leben würdest. Nicht dein Eigenheim und nicht dein Girokonto.",
    "Withdrawal rate": "Entnahmerate",
    "How much of your investments you take out per year. 4 % is the classic rule from US studies; for retirements "
    "longer than 30 years many plan with 3–3.5 %, and German capital gains tax comes on top.":
        "Wie viel deines Vermögens du pro Jahr entnimmst. 4 % ist die klassische Regel aus US-Studien; für einen "
        "Ruhestand von mehr als 30 Jahren planen viele mit 3–3,5 %, und die Abgeltungsteuer kommt noch dazu.",
    "Real return per year": "Realrendite pro Jahr",
    "Growth after inflation. A world-wide stock ETF has returned about 5 % a year after inflation over long periods, "
    "with big swings along the way.":
        "Wachstum nach Inflation. Ein weltweiter Aktien-ETF hat über lange Zeiträume etwa 5 % im Jahr nach "
        "Inflation gebracht, mit großen Schwankungen unterwegs.",
    "You're there": "Geschafft",
    "Not at this savings rate": "Nicht mit dieser Sparquote",
    "about {n} year": "etwa {n} Jahr",
    "about {n} years": "etwa {n} Jahre",
    "Savings rate": "Sparquote",
    "{amount} a year": "{amount} im Jahr",
    "Spending per year": "Ausgaben pro Jahr",
    "{amount} a month": "{amount} im Monat",
    "FIRE number": "FIRE-Zahl",
    "Lean FIRE: {amount}": "Lean FIRE: {amount}",
    "Years to FI": "Jahre bis FI",
    "{share} of the way": "{share} geschafft",
    "Savings rate per month: the share of income that wasn’t spent": "Sparquote pro Monat: der Anteil der Einnahmen, der nicht ausgegeben wurde",
    "Every **100 € a month** you don't spend lowers your FIRE number by **{amount}** and brings it about **{years} years** closer.":
        "Jede **100 € im Monat**, die du nicht ausgibst, senken deine FIRE-Zahl um **{amount}** und bringen sie "
        "etwa **{years} Jahre** näher.",
    "Every **100 € a month** you don't spend lowers your FIRE number by **{amount}**.":
        "Jede **100 € im Monat**, die du nicht ausgibst, senken deine FIRE-Zahl um **{amount}**.",
    "**{category}**: {yearly} a year, which takes **{amount}** of your FIRE number.":
        "**{category}**: {yearly} im Jahr, das sind **{amount}** deiner FIRE-Zahl.",
    "Fixed costs are **{share}** of your spending: {amount} a year that repeats by itself.":
        "Fixkosten sind **{share}** deiner Ausgaben: {amount} im Jahr, die von selbst wiederkommen.",
    "Your account balance of **{amount}** covers **{months}** of spending. Three to six months is the usual emergency fund.":
        "Dein Kontostand von **{amount}** reicht für **{months}** Ausgaben. Drei bis sechs Monate sind der übliche Notgroschen.",
    "Lean FIRE counts only essentials ({names}): {amount} a year.": "Lean FIRE zählt nur das Nötigste ({names}): {amount} im Jahr.",
    "Years to financial independence, starting from nothing, by savings rate":
        "Jahre bis zur finanziellen Unabhängigkeit ohne Startkapital, nach Sparquote",
    "Years": "Jahre",
    "you": "du",
    "At {withdrawal} withdrawal and {real} real return. Only the share you keep matters here, not the size of your income.":
        "Bei {withdrawal} Entnahme und {real} Realrendite. Hier zählt nur der Anteil, den du behältst, nicht die Höhe deines Einkommens.",
    "Savings rate: %{customdata[1]}": "Sparquote: %{customdata[1]}",
    "median {rate}": "Median {rate}",

    # --- anomalies
    "Overdraft": "Überziehung",
    "Didn't arrive": "Nicht angekommen",
    "Charged twice?": "Doppelt abgebucht?",
    "Bank trouble": "Ärger mit der Bank",
    "Unusual amount": "Ungewöhnlicher Betrag",
    "Large for its category": "Groß für die Kategorie",
    "Price change": "Preisänderung",
    "New regular payment": "Neue regelmäßige Zahlung",
    "Category spike": "Ausreißer in einer Kategorie",
    "a returned debit. Check that the payment went through in the end.":
        "eine Rücklastschrift. Prüfe, ob die Zahlung am Ende geklappt hat.",
    "debt collection. Check what it's for.": "Inkasso. Prüfe, worum es geht.",
    "a payment reminder. A bill may have gone unpaid.": "eine Mahnung. Vielleicht ist eine Rechnung offen geblieben.",
    "overdraft interest.": "Überziehungszinsen.",
    "a cancelled booking. Check that it was meant to be.": "eine stornierte Buchung. Prüfe, ob das so gewollt war.",
    "**{merchant}** charged **{amount}** on {day}, usually around {usual}.":
        "**{merchant}** buchte am {day} **{amount}** ab, sonst meist um {usual}.",
    "**{merchant}** paid in **{amount}** on {day}, usually around {usual}.":
        "**{merchant}** zahlte am {day} **{amount}** ein, sonst meist um {usual}.",
    "First payment to **{merchant}**": "Erste Zahlung an **{merchant}**",
    "**{merchant}**, paid {n} time before": "**{merchant}**, vorher {n}-mal bezahlt",
    "**{merchant}**, paid {n} times before": "**{merchant}**, vorher {n}-mal bezahlt",
    "larger than any earlier {category} payment": "größer als jede frühere Zahlung in {category}",
    "more than {share} of your {category} payments": "mehr als {share} deiner Zahlungen in {category}",
    "{lead}: **{amount}** on {day}, {compare}.": "{lead}: **{amount}** am {day}, {compare}.",
    "on {day}": "am {day}",
    "on {first} and {second}": "am {first} und {second}",
    "**{merchant}** charged **{amount}** twice, {days}.": "**{merchant}** buchte **{amount}** zweimal ab, {days}.",
    "**{merchant}**, **{amount}** on {day}, looks like {meaning}": "**{merchant}**, **{amount}** am {day}, sieht aus nach {meaning}",
    "**{account}** went **{amount}** into overdraft on {day}, below zero on {n} day.":
        "**{account}** war am {day} mit **{amount}** im Minus, an {n} Tag unter null.",
    "**{account}** went **{amount}** into overdraft on {day}, below zero on {n} days.":
        "**{account}** war am {day} mit **{amount}** im Minus, an {n} Tagen unter null.",
    "**{merchant}** usually pays **{amount}** {cadence}, last on {last}. The one due around {due} hasn't arrived.":
        "**{merchant}** zahlt sonst {cadence} **{amount}**, zuletzt am {last}. Die um den {due} fällige Zahlung ist nicht angekommen.",
    "**{merchant}** usually charges **{amount}** {cadence}. The one due around {due} hasn't come. Cancelled, or will it arrive late?":
        "**{merchant}** bucht sonst {cadence} **{amount}** ab. Die um den {due} fällige Buchung kam nicht. Gekündigt, oder kommt sie später?",
    "**{merchant}** now pays you **{amount}** {cadence}, since {since}. That's {yearly} a year.":
        "**{merchant}** zahlt dir jetzt {cadence} **{amount}**, seit {since}. Das sind {yearly} im Jahr.",
    "**{merchant}** now charges **{amount}** {cadence}, since {since}. That's {yearly} a year.":
        "**{merchant}** bucht jetzt {cadence} **{amount}** ab, seit {since}. Das sind {yearly} im Jahr.",
    "**{merchant}** now charges **{last}**, up from {usual}. That's {yearly} a year.":
        "**{merchant}** bucht jetzt **{last}** ab statt {usual}. Das sind {yearly} mehr im Jahr.",
    "**{merchant}** now charges **{last}**, down from {usual}. That's {yearly} a year.":
        "**{merchant}** bucht jetzt **{last}** ab statt {usual}. Das sind {yearly} weniger im Jahr.",
    "**{category}** came to **{spent}**, {how} above {typical} ({usual}).":
        "**{category}** kam auf **{spent}**, {how} mehr als üblich ({typical}: {usual}).",
    "**{category}** came to **{spent}**, {how} times {typical} ({usual}).":
        "**{category}** kam auf **{spent}**, {how}-mal so viel wie üblich ({typical}: {usual}).",
    "{n} thing looks out of the ordinary": "{n} Sache fällt aus dem Rahmen",
    "{n} things look out of the ordinary": "{n} Dinge fallen aus dem Rahmen",
    "Each one is compared with your own history: amounts a merchant doesn't usually charge, payments that came twice "
    "or didn't come at all, and what the bank flags itself.":
        "Alles wird mit deinem eigenen Verlauf verglichen: Beträge, die ein Händler sonst nicht abbucht, Zahlungen, "
        "die doppelt oder gar nicht kamen, und was die Bank selbst markiert.",
    "Nothing out of the ordinary": "Nichts Auffälliges",
    "Every payment in this period fits the pattern of your history.": "Jede Zahlung in diesem Zeitraum passt zu deinem Verlauf.",
    "You marked {n} as fine.": "{n} hast du als in Ordnung markiert.",
    "Every payment in the period by size. Coloured dots are the ones listed below, an empty ring is a payment that "
    "was expected but didn’t come.":
        "Jede Zahlung im Zeitraum nach Größe. Farbige Punkte sind unten aufgelistet, ein leerer Ring ist eine "
        "erwartete Zahlung, die nicht kam.",
    "To check ({n})": "Zu prüfen ({n})",
    "Marked as fine ({n})": "In Ordnung ({n})",
    "Marked as fine": "Als in Ordnung markiert",
    "Back on the list": "Wieder auf der Liste",
    "Looks fine": "Ist in Ordnung",
    "Nothing to check in this period.": "In diesem Zeitraum gibt es nichts zu prüfen.",
    "Anything you mark as fine shows up here, and won't be flagged again.":
        "Was du als in Ordnung markierst, steht hier und wird nicht wieder gemeldet.",
    "What gets checked": "Was geprüft wird",
    "a merchant you’ve paid at least five times charges far outside its usual range. Amounts you’ve paid twice before count as normal.":
        "ein Händler, den du mindestens fünfmal bezahlt hast, bucht weit außerhalb des Üblichen ab. "
        "Beträge, die du schon zweimal gezahlt hast, gelten als normal.",
    "a big payment to a merchant you rarely or never paid, compared with the rest of its category.":
        "eine große Zahlung an einen Händler, den du selten oder nie bezahlt hast, verglichen mit dem Rest der Kategorie.",
    "the same amount to the same merchant within three days, unless that merchant does this regularly.":
        "derselbe Betrag an denselben Händler innerhalb von drei Tagen, außer der Händler macht das regelmäßig.",
    "a regular payment or regular income that’s overdue.": "eine regelmäßige Zahlung oder Einnahme, die überfällig ist.",
    "something that just repeated for the third time at a steady rhythm.": "etwas, das sich gerade zum dritten Mal im festen Rhythmus wiederholt hat.",
    "a flat recurring fee that changed.": "ein fester wiederkehrender Betrag, der sich geändert hat.",
    "a category well above its typical total, when no single payment above explains it.":
        "eine Kategorie deutlich über ihrer üblichen Summe, ohne dass eine einzelne Zahlung oben das erklärt.",
    "the balance went below zero.": "der Kontostand ging unter null.",
    "the booking mentions a returned debit, reminder, debt collection or overdraft interest.":
        "die Buchung erwähnt eine Rücklastschrift, Mahnung, Inkasso oder Überziehungszinsen.",

    # --- transactions
    "{n} payment": "{n} Zahlung",
    "{n} payments": "{n} Zahlungen",
    "Change a category or a merchant's name right in the table.": "Ändere Kategorien und Händlernamen direkt in der Tabelle.",
    "Changes are kept for this session only.": "Änderungen gelten nur für diese Sitzung.",
    "Changes are saved to <code>edits.json</code> next to your CSV files.":
        "Änderungen werden in <code>edits.json</code> neben deinen CSV-Dateien gespeichert.",
    "{n} in this period still needs a category.": "{n} in diesem Zeitraum braucht noch eine Kategorie.",
    "{n} in this period still need a category.": "{n} in diesem Zeitraum brauchen noch eine Kategorie.",
    "Search": "Suche",
    "Search merchant or purpose": "Händler oder Verwendungszweck suchen",
    "Saved for this session": "Für diese Sitzung gespeichert",
    "Saved to edits.json": "In edits.json gespeichert",
    "Payments": "Zahlungen",
    "Merchants": "Händler",
    "Categories": "Kategorien",
    "{n} payment in {category}": "{n} Zahlung in {category}",
    "{n} payments in {category}": "{n} Zahlungen in {category}",
    "{total} in total. A ✎ marks a category you changed.": "zusammen {total}. Ein ✎ markiert eine von dir geänderte Kategorie.",
    "Date": "Datum",
    "Merchant": "Händler",
    "Renames this merchant everywhere": "Benennt diesen Händler überall um",
    "Changes this one payment": "Ändert nur diese eine Zahlung",
    "Amount": "Betrag",
    "Purpose": "Verwendungszweck",
    "{n} merchant across all your exports.": "{n} Händler in allen deinen Exporten.",
    "{n} merchants across all your exports.": "{n} Händler in allen deinen Exporten.",
    "Setting a category here applies it to every payment to that merchant, unless you changed a single payment yourself.":
        "Eine Kategorie hier gilt für jede Zahlung an diesen Händler, außer du hast eine einzelne Zahlung selbst geändert.",
    "Name": "Name",
    "Total": "Summe",
    "Last": "Zuletzt",
    "As the bank calls it": "So nennt ihn die Bank",
    "Income": "Einnahmen",
    "Not counted": "Nicht gezählt",
    "You added it": "Von dir angelegt",
    "Every category you can pick. “Not counted” payments, like transfers between your own accounts and investments, "
    "stay out of income and spending.":
        "Jede Kategorie, die du wählen kannst. „Nicht gezählte“ Zahlungen, etwa Umbuchungen zwischen deinen Konten "
        "und Geldanlagen, bleiben außerhalb von Einnahmen und Ausgaben.",
    "Counts as": "Zählt als",
    "From": "Aus",
    "Add a category": "Kategorie hinzufügen",
    "e.g. Holidays": "z. B. Urlaub",
    "New categories count as spending. Pick them in the Payments or Merchants tab.":
        "Neue Kategorien zählen als Ausgaben. Wähle sie im Tab Zahlungen oder Händler.",
    "Add category": "Hinzufügen",
    "{name} already exists": "{name} gibt es schon",

    "Suggestions": "Vorschläge",
    "The Suggestions tab has {n} idea for tidying up.": "Unter Vorschläge gibt es {n} Idee zum Aufräumen.",
    "The Suggestions tab has {n} ideas for tidying up.": "Unter Vorschläge gibt es {n} Ideen zum Aufräumen.",
    "Nothing to tidy up right now. New ideas come as you add exports and sort payments.":
        "Gerade gibt es nichts aufzuräumen. Neue Ideen kommen, wenn du Exporte hinzufügst und Zahlungen sortierst.",
    "Applied {n} suggestion": "{n} Vorschlag übernommen",
    "Applied {n} suggestions": "{n} Vorschläge übernommen",
    "A category for merchants without one, learned from the payments you've already sorted":
        "Eine Kategorie für Händler ohne, gelernt aus den Zahlungen, die du schon sortiert hast",
    "Merchants that look like the same one, to show under one name":
        "Händler, die nach demselben aussehen, unter einem Namen zusammenfassen",
    "Merchants whose payments ended up in several categories, to put in their main one":
        "Händler, deren Zahlungen in mehreren Kategorien gelandet sind, in ihre Hauptkategorie legen",
    "Apply {n}": "{n} übernehmen",
    "Apply all {n}": "Alle {n} übernehmen",
    "**{name}** to **{category}**: {payments}, {amount}.": "**{name}** nach **{category}**: {payments}, {amount}.",
    "Like {examples}.": "Wie {examples}.",
    "**{names}** as **{target}**: {payments}.": "**{names}** als **{target}**: {payments}.",
    "All payments to **{name}** in **{category}**, where most of them are. Now also in {others}.":
        "Alle Zahlungen an **{name}** nach **{category}**, wo die meisten schon sind. Bisher auch in {others}.",
    "Apply": "Übernehmen",
    "Ignore": "Ignorieren",

    # --- import
    "https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.md":
        "https://github.com/nicococo/kontolupe/blob/main/docs/FAQ.de.md",
    "**This is the public online demo, not your computer.** It runs on Streamlit Community Cloud, on Snowflake's "
    "servers in the US. Files you add are read there and kept in this session's memory only: never written to disk, "
    "never shown to other visitors, gone when you close or reload the tab. Kontolupe stores and sends nothing, but "
    "it's still someone else's server.":
        "**Das ist die öffentliche Online-Demo, nicht dein Computer.** Sie läuft auf Streamlit Community Cloud, auf "
        "Servern von Snowflake in den USA. Dateien, die du hinzufügst, werden dort gelesen und nur im Speicher dieser "
        "Sitzung gehalten: nie auf die Festplatte geschrieben, nie anderen Besuchern gezeigt, weg, sobald du den Tab "
        "schließt oder neu lädst. Kontolupe speichert und verschickt nichts, aber es bleibt ein fremder Server.",
    "**To look around, add a demo account below. For your real bank data, run Kontolupe on your own computer** "
    'with one command: <code>uvx kontolupe</code>. <a href="{faq}" target="_blank">How, and answers to the usual '
    "questions</a>.":
        "**Zum Umschauen leg unten ein Demo-Konto an. Für deine echten Bankdaten starte Kontolupe auf deinem eigenen "
        'Computer**, mit einem Befehl: <code>uvx kontolupe</code>. <a href="{faq}" target="_blank">Wie das geht, und '
        "Antworten auf die üblichen Fragen</a>.",
    "Add your bank exports": "Füge deine Bankexporte hinzu",
    "Welcome to Kontolupe": "Willkommen bei Kontolupe",
    "Drop the CSV files from your online banking here.": "Zieh die CSV-Dateien aus deinem Onlinebanking hierher.",
    "Kontolupe shows where your money goes, from the CSV exports of your bank account. Drop your first file here to start.":
        "Kontolupe zeigt dir aus den CSV-Exporten deines Kontos, wohin dein Geld geht. Zieh deine erste Datei hierher, um zu starten.",
    "Files are read on the computer running Kontolupe and saved to <code>{folder}</code>. Nothing goes anywhere else.":
        "Die Dateien werden auf dem Computer gelesen, auf dem Kontolupe läuft, und in <code>{folder}</code> gespeichert. "
        "Nichts geht irgendwo anders hin.",
    "Which banks work, and how to export": "Welche Banken funktionieren und wie du exportierst",
    "(not yet tested with a real export)": "(noch nicht mit einem echten Export getestet)",
    "Log in to your online banking in the browser (the apps usually can't export), pick a period as far back as you "
    "like, and export the payments as CSV. Overlapping exports are fine.":
        "Melde dich im Browser beim Onlinebanking an (die Apps können meist nicht exportieren), wähle einen Zeitraum, "
        "so weit zurück, wie du magst, und exportiere die Umsätze als CSV. Überlappende Exporte sind kein Problem.",
    "**Any other bank** works too: Kontolupe asks you once which column is which.":
        "**Jede andere Bank** geht auch: Kontolupe fragt dich einmal, welche Spalte was ist.",
    "CSV exports": "CSV-Exporte",
    "Your column mapping": "Deine Spaltenzuordnung",
    "No payments in this file.": "Keine Zahlungen in dieser Datei.",
    "balance {amount} on {day}": "Kontostand {amount} am {day}",
    "<b>{new} new</b>, {old} already in your data": "<b>{new} neu</b>, {old} schon in deinen Daten",
    "<b>All new</b>": "<b>Alles neu</b>",
    "<b>Nothing new</b>: every payment is already in your data": "<b>Nichts Neues</b>: jede Zahlung ist schon in deinen Daten",
    "Counterparty": "Gegenseite",
    "Add {n} file to your data": "{n} Datei zu deinen Daten hinzufügen",
    "Add {n} files to your data": "{n} Dateien zu deinen Daten hinzufügen",
    "Added {n} file": "{n} Datei hinzugefügt",
    "Added {n} files": "{n} Dateien hinzugefügt",
    "Nothing to add: these files hold no payments you don't already have.":
        "Nichts hinzuzufügen: Diese Dateien enthalten keine Zahlungen, die du nicht schon hast.",
    "Your files": "Deine Dateien",
    "no payments": "keine Zahlungen",
    "Kontolupe can't read this one. Remove it and add it again above to match up its columns.":
        "Diese Datei kann Kontolupe nicht lesen. Entferne sie und füge sie oben erneut hinzu, um ihre Spalten zuzuordnen.",
    "Remove": "Entfernen",
    "Remove **{name}** from this session?": "**{name}** aus dieser Sitzung entfernen?",
    "Move **{name}** out of your data? It goes to the `removed` folder next to it, so you can put it back.":
        "**{name}** aus deinen Daten nehmen? Die Datei kommt in den Ordner `removed` daneben, sodass du sie zurücklegen kannst.",
    "Remove file": "Datei entfernen",
    "Add a demo account with generated content": "Demokonto mit erfundenen Buchungen hinzufügen",
    "Made-up payments for an invented household. Add several to try more accounts; remove one on the Import page.":
        "Erfundene Zahlungen eines ausgedachten Haushalts. Füge mehrere hinzu, um mehrere Konten auszuprobieren; "
        "entfernen kannst du sie auf der Import-Seite.",
    "{error} Is this a CSV export of your account?": "{error} Ist das ein CSV-Export deines Kontos?",
    "Kontolupe doesn’t know this layout yet. Say which column is which, and it’s saved in a form Kontolupe always reads.":
        "Kontolupe kennt dieses Format noch nicht. Sag, welche Spalte was ist, dann wird die Datei in einer Form "
        "gespeichert, die Kontolupe immer lesen kann.",
    "None": "Keine",
    "Account name": "Kontoname",
    "IBAN (optional)": "IBAN (optional)",
    "Tells accounts apart if you add several": "Unterscheidet Konten, wenn du mehrere hinzufügst",
    "Balance (optional)": "Kontostand (optional)",
    "Your balance on the given date, for the balance chart": "Dein Kontostand am angegebenen Tag, für den Kontostandverlauf",
    "on": "am",
    "Pick the date, amount and counterparty columns to continue.": "Wähle die Spalten für Datum, Betrag und Gegenseite, um weiterzumachen.",
    "Account": "Konto",
    "That doesn't fit: {error}. Check the date and amount columns.": "Das passt nicht: {error}. Prüfe die Spalten für Datum und Betrag.",
    "{name}: this layout isn't one Kontolupe knows yet. Add it on the Import page, where you can match up its columns once.":
        "{name}: Dieses Format kennt Kontolupe noch nicht. Füge die Datei auf der Import-Seite hinzu, dort kannst du "
        "ihre Spalten einmal zuordnen.",
    "{n} transactions appear in more than one account ({files}). If one of these files is a copy of another, remove it; "
    "otherwise balances and totals count those payments twice.":
        "{n} Buchungen kommen in mehr als einem Konto vor ({files}). Wenn eine dieser Dateien eine Kopie einer anderen "
        "ist, entferne sie; sonst zählen Kontostände und Summen diese Zahlungen doppelt.",
    "No table found: the file needs at least three columns.": "Keine Tabelle gefunden: Die Datei braucht mindestens drei Spalten.",
    "{n} file": "{n} Datei",
    "{n} files": "{n} Dateien",

    # --- charts
    "Typical by now: %{customdata}": "Üblich bis hier: %{customdata}",
    "Spent so far: %{customdata}": "Bisher ausgegeben: %{customdata}",
    "Running result: %{customdata[0]}": "Laufendes Ergebnis: %{customdata[0]}",
    "In: %{customdata[1]}  Out: %{customdata[2]}": "Rein: %{customdata[1]}  Raus: %{customdata[2]}",
    "This period: %{customdata[0]}": "Dieser Zeitraum: %{customdata[0]}",
    "Typical: %{customdata[1]}": "Üblich: %{customdata[1]}",
    "Previous: %{customdata[2]}": "Davor: %{customdata[2]}",
    "+{n} more": "+{n} weitere",
    "Income: %{customdata}": "Einnahmen: %{customdata}",
    "Spending: %{customdata[0]}": "Ausgaben: %{customdata[0]}",
    "Left over: %{customdata[1]}": "Übrig: %{customdata[1]}",
    "Left over: %{customdata[2]}": "Übrig: %{customdata[2]}",
    "Spent %{customdata[1]}": "Ausgegeben: %{customdata[1]}",
    "in {n} month": "in {n} Monat",
    "in {n} months": "in {n} Monaten",
}
