# Kontolupe: Häufige Fragen

[**English**](FAQ.md) · Deutsch

- [Über Kontolupe](#über-kontolupe)
- [Datenschutz und Sicherheit](#datenschutz-und-sicherheit)
- [Die Online-Demo](#die-online-demo)
- [Installieren und starten](#installieren-und-starten)
- [Bankexporte](#bankexporte)
- [Kategorien und Änderungen](#kategorien-und-änderungen)
- [Die Zahlen](#die-zahlen)
- [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt)
- [Mithelfen](#mithelfen)

## Über Kontolupe

**Was ist Kontolupe?**
Eine App, die aus den CSV-Exporten deines Onlinebankings eine Übersicht deiner Finanzen macht: wohin dein
Geld geht, welche Kosten jeden Monat fest sind, was ungewöhnlich aussieht und wie weit die finanzielle
Unabhängigkeit (FIRE) entfernt ist. Sie läuft auf deinem eigenen Computer im Browser, auf Deutsch oder Englisch.

**Was kostet das?**
Nichts. Kontolupe ist Open Source unter der MIT-Lizenz. Es gibt keine Bezahlversion, keine Werbung und nichts,
was dir verkauft werden soll.

**Wer steckt dahinter?**
Eine einzelne Person ([nicococo](https://github.com/nicococo)), die Kontolupe für die eigenen Konten gebaut hat,
weil sie keinem Dienst ihren Bank-Login geben wollte. Kontolupe gehört weder zu Finanzguru noch zu einer
Bank.

**Was ist anders als bei Finanzguru und ähnlichen Apps?**
Diese Apps melden sich bei deiner Bank an, speichern deine Umsätze auf ihren Servern und verdienen an
Verträgen, die sie dir vermitteln. Kontolupe liest nur Dateien, die du selbst herunterlädst, und behält sie auf
deinem Computer. Dazu zeigt es Dinge, die die meisten Apps nicht zeigen: das laufende Ergebnis im Monat, den
Puffer, mit dem du nie ins Minus rutschst, einen Fixkosten-Kalender mit Preisverlauf, Auffälligkeiten und eine
FIRE-Ansicht.

**Was kann Kontolupe nicht?**
Es synchronisiert nicht automatisch: Du lädst ab und zu einen neuen Export herunter. Es wechselt keine
Verträge, macht keine Überweisungen und gibt keine Anlageberatung. Eine Handy-App gibt es nicht; mit `--lan`
öffnest du es zu Hause auch auf dem Handy.

## Datenschutz und Sicherheit

**Verlassen meine Daten meinen Computer?**
Nein. Kontolupe liest und schreibt nur seinen Datenordner. Der Browser spricht nur mit dem Kontolupe-Prozess auf
deinem Computer. Schriften sind eingebaut, nichts wird aus dem Internet geladen, und Streamlits
Nutzungsstatistik ist abgeschaltet. Das kannst du in den Entwicklerwerkzeugen deines Browsers im Netzwerk-Tab
prüfen.

**Braucht Kontolupe meinen Bank-Login, meine PIN oder TAN?**
Nie. Es kann gar nicht mit deiner Bank sprechen.

**Wo liegen meine Dateien?**
In dem Datenordner, mit dem du es startest (`--data`), sonst im Ordner `data` dort, wo du es startest:

| Datei | Was drin ist |
|---|---|
| `*.csv` | deine Exporte, unverändert |
| `edits.json` | deine Kategorien, Händlernamen, „passt so“-Markierungen, Fixkosten-Änderungen und FIRE-Eingaben |
| `rules.toml`, `banks.toml` | optional: deine eigenen Regeln und Bankformate |

Das sind ganz normale Dateien. Sichere sie wie andere Dateien auch, oder leg den Ordner in einen verschlüsselten
Container.

**Wie lösche ich alles?**
Lösch den Datenordner. Kontolupe speichert nirgendwo sonst etwas.

**Können andere in meinem Netzwerk zugreifen?**
Standardmäßig nicht: Nur dein eigener Computer kann es öffnen. Mit `--lan` kann jedes Gerät in deinem Netzwerk
zugreifen, und es gibt keinen Login. Nutze `--lan` also nur in einem Netzwerk, dem du vertraust, etwa zu Hause.

**Kann ich den Code prüfen?**
Ja, er liegt vollständig auf [GitHub](https://github.com/nicococo/kontolupe). Er ist überschaubar: Einlesen,
Regeln, Rechnen und die App sind jeweils eine Datei.

## Die Online-Demo

**Was ist [kontolupe.streamlit.app](https://kontolupe.streamlit.app/?lang=de)?**
Dieselbe App auf Streamlit Community Cloud, einem kostenlosen Hosting-Dienst von Snowflake, auf Servern in den
USA. Sie ist dafür da, dass du dich ohne Installation umschauen kannst.

**Was passiert mit Dateien, die ich dort hinzufüge?**
Sie werden an diesen Server geschickt und dort gelesen. Kontolupe hält sie nur im Speicher deiner Sitzung: Nichts
wird auf die Festplatte geschrieben, andere Besucher sehen nichts davon, und alles ist weg, sobald du den Tab
schließt oder neu lädst. Kontolupe schickt sie nirgendwohin weiter.

**Soll ich dort also meine echten Bankdaten nutzen?**
Lieber nicht. Kontolupe macht dort nichts mit deinen Dateien, aber es bleibt ein fremder Server, den du nicht
prüfen kannst. Schau dich mit dem Knopf *Demokonto mit erfundenen Buchungen hinzufügen* um, und starte Kontolupe für deine echten Daten
auf deinem eigenen Computer. Das ist ein Befehl (siehe unten).

## Installieren und starten

**Was brauche ich?**
Nur [uv](https://docs.astral.sh/uv/getting-started/installation/), ein kleines Werkzeug, das Python-Apps
installiert. Das passende Python holt es sich selbst:

```sh
# macOS und Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Wie starte ich es?**

```sh
uvx kontolupe --demo                     # erfundene Daten zum Umschauen
uvx kontolupe --data ~/Finanzen          # deine eigenen Daten, in einem Ordner deiner Wahl
```

Dein Browser öffnet <http://localhost:8501>. Beenden mit Strg+C im Terminal. Ohne `--data` nimmt Kontolupe
einen Ordner `data` dort, wo du es startest; gib also am besten immer einen Ordner an.

**Kann ich es dauerhaft installieren?**

```sh
uv tool install kontolupe
kontolupe --data ~/Finanzen
```

**Wie aktualisiere ich?**
`uvx kontolupe@latest` startet die neueste Version; nach `uv tool install` hilft `uv tool upgrade kontolupe`.
Dein Datenordner bleibt, wie er ist.

**Geht es auch mit pip?**
Ja: `pip install kontolupe` (Python 3.12 oder neuer), dann `kontolupe`. Auch `pipx run kontolupe` funktioniert.

**Läuft es unter Windows, macOS und Linux?**
Ja. Entwickelt wird auf macOS, getestet auf Linux; wenn unter Windows etwas nicht klappt, bitte
[ein Issue anlegen](https://github.com/nicococo/kontolupe/issues).

**Kann ich es auf dem Handy öffnen?**
Starte es auf deinem Computer mit `--lan`; es zeigt dir die Adresse, die du auf dem Handy im selben Netzwerk
öffnest.

## Bankexporte

**Welche Banken gehen?**
DKB, ING, Sparkasse (auch LBBW/BW-Bank), Volksbank, Raiffeisenbank, Sparda, PSD, GLS, Deutsche Bank, Postbank,
norisbank, Commerzbank, N26, C24 und Vivid werden direkt gelesen. comdirect und Revolut sind nach
veröffentlichten Beschreibungen gebaut und noch nicht mit einem echten Export getestet. Die Import-Seite sagt
dir, wo deine Bank den CSV-Export versteckt.

**Meine Bank ist nicht dabei.**
Jede CSV geht: Auf der Import-Seite sagst du einmal, welche Spalte Datum, Betrag, Gegenseite und
Verwendungszweck ist. Kontolupe speichert sie als *Kontolupe CSV*, die es immer liest. Du kannst das Format auch
in einer `banks.toml` in deinem Datenordner beschreiben, dann wird der nächste Export direkt gelesen.

**Mehrere Konten, auch bei verschiedenen Banken?**
Leg alle Exporte in denselben Ordner. Konten werden an der IBAN unterschieden. In der Seitenleiste wählst du
eines, mehrere oder alle; Umbuchungen zwischen deinen eigenen Konten zählen als Überweisungen, nicht als
Ausgaben.

**Überlappen sich Exporte? Muss ich sie sortieren?**
Überlappende Exporte sind kein Problem: Doppelte Buchungen werden erkannt. Füg jeden neuen Export einfach so
hinzu.

**Wie weit zurück soll ich exportieren?**
So weit, wie deine Bank es erlaubt. Ein Jahr oder mehr ergibt bessere typische Monate, Fixkosten und FIRE-Zahlen.

**Warum fehlt PayPal?**
PayPal-Zahlungen tauchen auch auf deinem Bankkonto auf und würden doppelt zählen.

**Und PDF-Kontoauszüge?**
Werden nicht gelesen. Fast jede Bank bietet im Onlinebanking einen CSV-Export an, meist direkt bei der
Umsatzliste.

## Kategorien und Änderungen

**Wie werden Zahlungen eingeordnet?**
Mit Regeln: Muster, die auf Gegenseite und Verwendungszweck passen, die erste passende gewinnt. Die eingebauten
Regeln kennen gängige deutsche Supermärkte, Drogerien, Tankstellen, Versicherungen, Streamingdienste und so weiter.

**Eine Zahlung steht in der falschen Kategorie.**
Ändere sie auf der Seite *Buchungen* direkt in der Tabelle, für diese eine Zahlung oder für alle Zahlungen an
diesen Händler. Dort legst du auch eigene Kategorien an. Änderungen landen in `edits.json`.

**Vieles steht unter *Ohne Kategorie*.**
Der Reiter *Vorschläge* auf der Seite *Buchungen* schlägt Kategorien für Händler ohne Kategorie vor, gelernt aus
denen, die du schon sortiert hast, dazu Händler, die unter mehreren Namen auftauchen. Ein Klick übernimmt einen
Vorschlag oder eine ganze Gruppe.

**Kann ich eigene Regeln schreiben?**
Kopier [`rules.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/rules.toml) in deinen
Datenordner und bearbeite sie. Kontolupe nimmt dann deine und übernimmt Änderungen beim Speichern.

**Gilt eine Änderung auf Deutsch auch auf Englisch?**
Ja. Kategorien werden in deiner Sprache angezeigt, aber auf Englisch gespeichert, deshalb gelten Änderungen in
beiden Sprachen.

## Die Zahlen

**Was zählt als Einnahme und als Ausgabe?**
Geld rein und Geld raus, ohne Umbuchungen zwischen deinen eigenen Konten. Geld, das an einen Broker oder in einen
ETF-Sparplan geht, steht in der Kategorie *Geldanlage* und zählt als gespart, nicht als ausgegeben.

**Wie werden Fixkosten gefunden?**
Zahlungen an denselben Empfänger in festem Rhythmus (monatlich, vierteljährlich, jährlich und so weiter) mit
ähnlichen Beträgen. Auf der Seite *Fixkosten* korrigierst, entfernst und ergänzt du sie direkt in der Tabelle.

**Warum zeigt die FIRE-Ansicht andere Jahresausgaben als *Langzeit*?**
Sie umfassen verschiedene Monate. Die FIRE-Ansicht zählt deine letzten 12 vollen Monate zusammen, zum Beispiel
November bis Oktober. *Langzeit → Monatsstreuung* zeigt Kalenderjahre, und das laufende Jahr nur mit den
Monaten bis jetzt. Beide nutzen dieselben Zahlungen.

**Wie wird die Sparquote berechnet?**
Einnahmen minus Ausgaben, als Anteil der Einnahmen, über die letzten 12 vollen Monate. Geldanlagen zählen als
gespart.

**Was ist die FIRE-Zahl?**
Die Ausgaben eines Jahres geteilt durch deine Entnahmerate (standardmäßig 3,5 %, einstellbar). Die
*Lean*-FIRE-Zahl nimmt nur das Nötigste: Wohnen, Lebensmittel, Strom & Nebenkosten, Versicherungen,
Gesundheit, Mobilität, Telefon & Internet, Kinder & Schule sowie Gebühren & Steuern. Ausgaben ohne Kategorie zählen nicht als nötig; wer sie einsortiert,
bekommt eine genauere Lean-Zahl.

**Ist das eine Finanzberatung?**
Nein. Kontolupe zeigt, was in deinen Exporten steht, und rechnet einfach mit Annahmen, die du selbst wählst.

## Wenn etwas nicht klappt

**Meine Datei wird nicht erkannt.**
Nutze die Spaltenzuordnung auf der Import-Seite. Wenn deine Bank auf der Liste steht, leg bitte ein Issue an
(siehe unten), denn Banken ändern ihre Exporte ab und zu.

**Port 8501 ist schon belegt.**
Starte mit einem anderen Port: `uvx kontolupe --port 8600`.

**Der Browser öffnet sich nicht.**
Öffne <http://localhost:8501> selbst, oder die Adresse, die im Terminal steht.

**Beträge oder Umlaute sehen falsch aus.**
Bitte leg ein Issue an, mit ein paar anonymisierten Zeilen des Exports.

## Mithelfen

**Ich habe einen Fehler gefunden oder eine Idee.**
[Leg ein Issue auf GitHub an](https://github.com/nicococo/kontolupe/issues). Bei einem Export, der falsch gelesen
wird, häng die Kopfzeile und zwei, drei Zeilen mit erfundenen Namen, IBANs und Beträgen an.

**Kann ich meine Bank hinzufügen?**
Ja, gern. Jede Bank ist ein kurzer Eintrag in
[`banks.toml`](https://github.com/nicococo/kontolupe/blob/main/src/kontolupe/banks.toml); ein Pull Request mit
ein paar erfundenen Zeilen im Format der Bank für die Tests ist sehr willkommen. comdirect- und Revolut-Nutzer
können besonders helfen, ihr Format zu bestätigen.
