"""Build and execute the German notebook for 'Kryptografie, Teil 3' (Vigenère-Chiffre).

Usage: python tools/build_vigenere_de.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/03-vigenere-chiffre-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/german_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/de/blog/edu/kryptografie-teil-3/?{UTM}"
ART4 = f"https://coinback.page/de/blog/edu/kryptografie-teil-4/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/01-caesar-chiffre-python.ipynb"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": "de",
        },
        "cells": cells,
    }


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

TEXT_LANG = (
    "Jeden Morgen, bevor die Sonne über die Dächer des Dorfes stieg, ging Anton hinunter zum See und ruderte "
    "mit seinem alten Boot ein Stück hinaus. Der Markt am Hafen öffnete früh: Die Fischer luden ihre nassen "
    "Kisten aus, die Möwen kreisten über den Booten, und in der Luft lag der Geruch von Salz und frischem "
    "Kaffee. Anton kaufte immer dasselbe, zwei Forellen und ein Stück Räucherlachs, aber er blieb gern stehen "
    "und unterhielt sich mit allen. Er wusste, wer einen guten Fang gehabt hatte und wer mit leeren Netzen "
    "heimgekommen war, und er wusste auch, dass der Wind aus Norden im Herbst die Tage kürzer und die Nächte "
    "kälter macht. Nach dem Markt ging er zur Bäckerei, wo ihm der Bäcker jeden Tag ein warmes Brot "
    "zurücklegte, und dann stieg er den Weg hinauf, der am alten Leuchtturm vorbeiführt. Oben, am "
    "Küchenfenster, sah er zu, wie das Wasser seine Farbe wechselte: erst grau, dann grün und am Ende blau wie "
    "der Himmel nach einem Gewitter. Er kochte ohne Eile, denn am Nachmittag würden die Enkel kommen, und das "
    "Haus, das die ganze Woche still gewesen war, würde sich mit Stimmen, Spielen und Gelächter füllen. Wenn "
    "die Sonne zu sinken begann, zündete Anton die Lampe auf dem Tisch an, schlug das Heft auf, in dem er seit "
    "Jahren seine Erinnerungen aufschrieb, und erzählte den Tag, als würde er ihn einem fernen Freund erklären. "
    "Es gab keinen Grund zur Eile, und niemand wartete auf ihn: Die Worte kamen von allein, eins nach dem "
    "anderen, wie die Wellen, die seit jeher an das Ufer rollen."
)

cells = [
    md(f"""
# Wenn Caesar nicht mehr genügt: das Labor zur Vigenère-Chiffre

Das ist das Labor zum **[dritten Teil der Serie über Kryptografie]({ART3})** von CoinBack Edu.
Im Artikel stehen die Geschichte von Alberti, Bellaso und Vigenère, die Tabelle und zwei Rätsel, die du mit Papier und Stift lösen sollst: **Löse sie zuerst dort**, hier gibt es keine Lösungen.
In diesem Notebook rechnet der Computer, mit neuen Beispielen: anderen Schlüsseln, anderen Nachrichten.

Ein paar Begriffe vorab (sie werden unterwegs noch einmal erklärt):

- **Klartext**: die Nachricht vor dem Verschlüsseln; **Geheimtext**: danach;
- **Schlüssel**: das Wort, das bestimmt, *um wie viele Stellen* jeder Buchstabe verschoben wird (bei Caesar war es eine einzige Zahl, hier ist es ein Wort);
- **Häufigkeit**: wie oft unter hundert Buchstaben ein bestimmter Buchstabe vorkommt.

Wir machen fünf Dinge:

1. mit einem Schlüsselwort ver- und entschlüsseln, mit derselben Rechnung wie in der Tabelle;
2. die **Vigenère-Tabelle** ausdrucken und prüfen, dass sie dasselbe ergibt wie die Rechnung;
3. in einem Diagramm sehen, **warum das Zählen der Buchstaben nicht mehr funktioniert**;
4. **alle** kurzen Schlüssel ausprobieren und nachzählen, warum das bei einem langen Schlüssel nicht geht;
5. einen Vorgeschmack auf den Trick von Teil 4: Ein Schlüssel mit 4 Buchstaben ergibt **vier vermischte Caesar-Chiffren**.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.
"""),
    md("""
## 0. Die Werkzeuge: Buchstaben als Zahlen

Damit der Computer rechnen kann, wird jeder Buchstabe zu einer Zahl: A = 0, B = 1, … Z = 25. Verschlüsseln heißt: zur Zahl des Buchstabens die Zahl des Schlüsselbuchstabens **addieren**; kommt man über 25, fängt man wieder bei 0 an (man sagt „modulo 26“). Entschlüsseln heißt **subtrahieren**.

Die Nachricht wird immer gleich „aufgeräumt“: alles in Großbuchstaben, Umlaute als AE, OE, UE und ß als SS, keine Leerzeichen, keine Satzzeichen. Das macht `normalisiere`.
"""),
    code('''
def normalisiere(text):
    """Beliebiger Text -> nur Buchstaben A-Z in Großschreibung: Umlaute als AE/OE/UE, ß als SS, sonst nichts."""
    # Umlaute und ß werden ausgeschrieben, damit sie nicht einfach verschwinden
    text = text.upper().replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS")
    text = text.replace("ẞ", "SS")    # das große ẞ (selten) ebenso
    # nur Zeichen zwischen A und Z behalten: Leerzeichen und Satzzeichen fallen weg
    return "".join(c for c in text if "A" <= c <= "Z")

ORD_A = ord("A")  # in Unicode ist ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
BUCHSTABEN = 26   # die Buchstaben des Alphabets, das wir benutzen: A bis Z

def buchstabe_zu_zahl(buchstabe):
    """Buchstabe -> Zahl: A = 0, B = 1, ... Z = 25."""
    return ord(buchstabe) - ORD_A

def zahl_zu_buchstabe(zahl):
    """Zahl -> Buchstabe: 0 = A, 1 = B, ... Das % 26 sorgt dafür, dass es nach dem Z wieder bei A weitergeht."""
    return chr(zahl % BUCHSTABEN + ORD_A)

print(normalisiere("Grüße, ich bin's!"))
print(buchstabe_zu_zahl("D"), zahl_zu_buchstabe(3))
'''),
    md("""
### Die Rechnung, Schritt für Schritt

Python kennt Buchstaben als Zahlencodes (Unicode): `ord("A")` ist 65, `ord("B")` ist 66 und so weiter bis `ord("Z")` = 90. Wir wollen A = 0, also ziehen wir `ORD_A` ab. Zurück von der Zahl zum Buchstaben addiert man `ORD_A` wieder.
Das `% 26` („Rest der Division durch 26“) sorgt dafür, dass es nach dem Z wieder bei A weitergeht.
Probieren wir die Extremfälle: A + A (nichts wird verschoben), Z + Z (übersteigt 25 und muss „umlaufen“) und die Subtraktionen, auch eine, die unter null fällt. Pythons `%` liefert immer eine Zahl von 0 bis 25, auch bei negativen Zahlen.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = buchstabe_zu_zahl(x) + buchstabe_zu_zahl(y)
    print(f"{x} + {y}:  {buchstabe_zu_zahl(x)} + {buchstabe_zu_zahl(y)} = {n},  {n} % 26 = {n % BUCHSTABEN}  ->  {zahl_zu_buchstabe(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = buchstabe_zu_zahl(x) - buchstabe_zu_zahl(y)
    print(f"{x} - {y}:  {buchstabe_zu_zahl(x)} - {buchstabe_zu_zahl(y)} = {n},  {n} % 26 = {n % BUCHSTABEN}  ->  {zahl_zu_buchstabe(n)}")
'''),
    md("""
## 1. Ver- und entschlüsseln mit einem Schlüsselwort

Die Vigenère-Chiffre ist ein Caesar, bei dem sich die Verschiebung **bei jedem Buchstaben ändert**: Das Schlüsselwort wird unter die Nachricht geschrieben, so oft wiederholt wie nötig, und jeder Buchstabe der Nachricht wird um den Wert des Schlüsselbuchstabens darunter verschoben (A = 0 Stellen, B = 1 Stelle, C = 2 Stellen, …).

- `wiederhole_schluessel` verlängert den Schlüssel auf die Länge der Nachricht;
- `verschluessele` addiert Buchstabe für Buchstabe; `entschluessele` subtrahiert.
"""),
    code('''
def wiederhole_schluessel(schluessel, n):
    """Kurzer Schlüssel -> Schlüssel mit n Buchstaben, reihum wiederholt (BERG wird zu BERGBERGBERG...)."""
    # den Schlüssel so oft kopieren, dass n Buchstaben herauskommen, und das Zuviel mit [:n] abschneiden
    return (schluessel * (n // len(schluessel) + 1))[:n]

def verschluessele(text, schluessel):
    """Vigenère-Verschlüsselung: Jeder Buchstabe wird um den Wert des Schlüsselbuchstabens darunter verschoben."""
    lang = wiederhole_schluessel(schluessel, len(text))
    # zip(text, lang) stellt die Buchstaben an gleicher Position nebeneinander: (text[0], lang[0]), (text[1], lang[1]), ...
    return "".join(zahl_zu_buchstabe(buchstabe_zu_zahl(t) + buchstabe_zu_zahl(k)) for t, k in zip(text, lang))

def entschluessele(geheim, schluessel):
    """Vigenère-Entschlüsselung: die Umkehrung, also subtrahieren statt addieren."""
    lang = wiederhole_schluessel(schluessel, len(geheim))
    # das % 26 in zahl_zu_buchstabe holt auch negative Ergebnisse zurück in den Bereich 0-25
    return "".join(zahl_zu_buchstabe(buchstabe_zu_zahl(g) - buchstabe_zu_zahl(k)) for g, k in zip(geheim, lang))

nachricht = normalisiere("Der Zug fährt um acht Uhr vom Gleis zwei")
schluessel = "BERG"
geheim = verschluessele(nachricht, schluessel)

# die drei Texte untereinander in Zeilen zu 20 Buchstaben: So sieht man, welcher Schlüsselbuchstabe unter welchem steht
lang = wiederhole_schluessel(schluessel, len(nachricht))
for i in range(0, len(nachricht), 20):
    print("Klar:      ", nachricht[i:i + 20])
    print("Schlüssel: ", lang[i:i + 20])
    print("Geheim:    ", geheim[i:i + 20])
    print()

print("Entschlüsselt:", entschluessele(geheim, schluessel))
print("Stimmt mit der Nachricht überein?", entschluessele(geheim, schluessel) == nachricht)
'''),
    md("""
**Ein Sonderfall.** Hat der Schlüssel **nur einen Buchstaben**, wird jeder Buchstabe immer um dieselbe Anzahl verschoben: Das ist genau die Caesar-Chiffre. Die Vigenère-Chiffre ist also ein Caesar „mit mehreren Gängen“.
Mit dem Schlüssel `D` (D = 3) bekommen wir Caesar mit Verschiebung 3; mit dem Schlüssel `A` (A = 0) ändert sich nichts.
"""),
    code('''
print(verschluessele("HALLOWELT", "D"))   # Caesar mit Verschiebung 3: Jeder Buchstabe rückt um 3 Stellen vor
print(verschluessele("HALLOWELT", "A"))   # A = 0 Stellen: Der Text bleibt gleich
print(verschluessele("HALLOWELT", "DA"))  # zwei Buchstaben: erst um 3, dann um 0, dann um 3, dann um 0 ...
'''),
    md("""
## 2. Die Vigenère-Tabelle, vom Computer gedruckt

Im Artikel ist die Tabelle ein Werkzeug zum Antippen. Hier **bauen wir sie selbst**: Die Zeile des Schlüsselbuchstabens `K` ist das Alphabet, das bei `K` anfängt. Man verschlüsselt, indem man den Klartextbuchstaben in der Spalte oben, den Schlüsselbuchstaben in der Zeile links sucht und am Kreuzungspunkt abliest.

Wir bauen sie mit der Rechnung von vorhin: In Zeile `K` und Spalte `T` steht der Buchstabe `T + K`. Dann prüfen wir an **allen** 26 × 26 = 676 Feldern, dass Tabelle ablesen und Addieren dasselbe ergeben.
"""),
    code('''
ALPHABET = "".join(zahl_zu_buchstabe(n) for n in range(BUCHSTABEN))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# eine Zeile pro Schlüsselbuchstabe: Die Zeile K enthält der Reihe nach T + K für jeden Buchstaben T des Alphabets
tabelle = {k: "".join(zahl_zu_buchstabe(buchstabe_zu_zahl(t) + buchstabe_zu_zahl(k)) for t in ALPHABET) for k in ALPHABET}

print("    " + " ".join(ALPHABET))          # die Kopfzeile: die Klartextbuchstaben, spaltenweise
for k in ALPHABET:
    print(f"{k}   " + " ".join(tabelle[k]))   # links der Schlüsselbuchstabe, dann seine Zeile

# Kontrolle: Das Feld (Zeile k, Spalte t) ist immer gleich dem Ergebnis von verschluessele(t, k)
alles_gleich = all(tabelle[k][buchstabe_zu_zahl(t)] == verschluessele(t, k) for k in ALPHABET for t in ALPHABET)
print("\\nErgeben Tabelle und Rechnung immer dasselbe?", alles_gleich)
'''),
    md("""
Was auffällt: Jede Zeile ist eine Caesar-Chiffre (das verschobene Alphabet), und jeder Buchstabe kommt in jeder Zeile und in jeder Spalte **genau einmal** vor. Deshalb geht der Klartextbuchstabe nicht „verloren“: Kennt man den Schlüsselbuchstaben, findet man ihn in der Zeile wieder.
"""),
    md("""
## 3. Warum das Zählen der Buchstaben nicht mehr funktioniert

Bei Caesar ist der häufigste Buchstabe des Geheimtexts der, in den sich der häufigste Buchstabe der Sprache verwandelt hat (im Deutschen das **E**): Man muss nur zählen, das ist die Methode von al-Kindi. Sehen wir es an einem echten Text, verschlüsseln wir ihn dann mit Vigenère und vergleichen.

Der Text ist eine kurze Erzählung, die **für dieses Labor geschrieben wurde** (rund 1200 Buchstaben). Wir berechnen die Häufigkeit jedes Buchstabens in Prozent.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TEXT = normalisiere("""@@TEXT@@""")
print(len(TEXT), "Buchstaben")

def haeufigkeiten(text):
    """Für jeden Buchstaben A-Z der Prozentsatz, mit dem er im Text vorkommt."""
    # Counter zählt, wie oft jeder Buchstabe vorkommt; .get(b, 0) liefert 0 für Buchstaben, die nie vorkommen
    zaehlung = Counter(text)
    return [100 * zaehlung.get(b, 0) / len(text) for b in ALPHABET]

def haeufigster_buchstabe(text):
    """Der Buchstabe, der am häufigsten vorkommt, und sein Prozentsatz."""
    h = haeufigkeiten(text)
    # max mit key=... sucht den Index des höchsten Prozentsatzes; dann geht es vom Index zurück zum Buchstaben
    i = max(range(BUCHSTABEN), key=lambda n: h[n])
    return ALPHABET[i], h[i]

caesar = verschluessele(TEXT, "K")             # Schlüssel mit nur einem Buchstaben: ein Caesar (K = 10 Stellen)
vigenere = verschluessele(TEXT, "KOMPASS")     # Schlüssel mit 7 Buchstaben: echtes Vigenère

for name, text in [("Klartext", TEXT), ("Caesar (K)", caesar), ("Vigenère (KOMPASS)", vigenere)]:
    buchstabe, prozent = haeufigster_buchstabe(text)
    print(f"{name:20} häufigster Buchstabe: {buchstabe}  {prozent:.1f}%")
print(f"Wären alle Buchstaben gleich häufig, wären es je {100 / BUCHSTABEN:.1f}%.")
'''),
    code('''
fig, achsen = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # drei Diagramme übereinander, mit derselben senkrechten Skala
for achse, (titel, text) in zip(achsen, [("Klartext", TEXT),
                                         ("Verschlüsselt mit Caesar (Schlüssel K)", caesar),
                                         ("Verschlüsselt mit Vigenère (Schlüssel KOMPASS)", vigenere)]):
    h = haeufigkeiten(text)
    hoechster = max(h)
    # der höchste Balken in Gold, die anderen grau: So sieht man, wo die Spitzen sind
    achse.bar(list(ALPHABET), h, color=["#c9a227" if v == hoechster else "#999" for v in h])
    achse.set_title(titel, fontsize=10)
    achse.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
Im ersten Diagramm gibt es klare Spitzen (das **E**, das **N**, das **R** …) und Buchstaben, die fast nie vorkommen. Bei Caesar ist das Bild **dasselbe, nur verschoben**: Die Spitzen sind die gleichen, an anderen Stellen. Bei Vigenère werden die Spitzen **flacher und verteilen sich**, weil derselbe Klartextbuchstabe je nach Position in verschiedene Buchstaben übergeht.

Das Zählen funktioniert nur, wenn jeder verschlüsselte Buchstabe von **einer einzigen** Verschiebung abhängt. Das prüfen wir im nächsten Abschnitt.
"""),
    md(f"""
## 4. Alle Schlüssel ausprobieren

Ist der Schlüssel kurz, kann ein Computer **alle Schlüssel ausprobieren**. Um zu erkennen, welcher Versuch einen deutschen Text ergibt, nehmen wir **Bigramme**: Paare aufeinanderfolgender Buchstaben. Im Deutschen sind `EN`, `ER`, `CH` sehr häufig, `QX` gibt es nicht.
Wir haben die Bigramme aus Kafkas *Die Verwandlung* gezählt (über 100 000 Buchstaben; gezählt werden nur Paare innerhalb eines Wortes). Jedem Text geben wir eine Punktzahl: die Summe der Logarithmen der Wahrscheinlichkeit jedes Paares (mit +1 bei jedem Paar, damit nie gesehene Paare nicht alles auf null setzen).
Je höher die Punktzahl (weniger negativ), desto mehr „klingt“ der Text nach Deutsch. Wir teilen durch die Zahl der Paare, damit sich auch Texte verschiedener Länge vergleichen lassen.
"""),
    code('''
import math

# Zählung der Buchstabenpaare in Franz Kafka, Die Verwandlung (1915), de.wikisource.org.
BIGRAMME = @@BIGRAMME@@
GESAMT = @@GESAMT@@
MOEGLICHE_PAARE = BUCHSTABEN * BUCHSTABEN   # 26 x 26 = 676 mögliche Buchstabenpaare

def punktzahl(text):
    """Wie sehr der Text nach Deutsch aussieht: Je höher (weniger negativ) die Zahl, desto mehr."""
    # für jedes Paar benachbarter Buchstaben: Wahrscheinlichkeit = (wie oft gesehen + 1) / (Gesamt + 676).
    # Das +1 vermeidet Wahrscheinlichkeit null bei nie gesehenen Paaren. Der Logarithmus macht aus dem
    # Produkt vieler Wahrscheinlichkeiten eine Summe, die der Computer ohne Rundung auf null verarbeiten kann
    summe_log = sum(math.log((BIGRAMME.get(text[i:i + 2], 0) + 1) / (GESAMT + MOEGLICHE_PAARE))
                    for i in range(len(text) - 1))
    return summe_log / (len(text) - 1)    # Durchschnitt pro Paar

for probe in ["DERZUGFAEHRTUMACHT", "ZEUDRGAFREHTMUTHA", "QXZKWJVBNMPLTRSXQ"]:
    print(f"{probe:20} {punktzahl(probe):6.2f}")
'''),
    md("""
Der erste ist ein deutscher Satz, der zweite hat **dieselben Buchstaben** durcheinandergewürfelt, der dritte ist zufällig: Die Punktzahl trennt sie deutlich.

**Erster Versuch: Caesar gegen Vigenère.** Bei Caesar gibt es nur 26 mögliche Schlüssel (einen pro Buchstabe): Wir probieren alle aus und behalten den mit der besten Punktzahl. Machen wir das mit den beiden Geheimtexten aus Abschnitt 3, dem mit Caesar (Schlüssel `K`) und dem mit Vigenère (Schlüssel `KOMPASS`), und wenden dabei **nur einen** Schlüsselbuchstaben auf den ganzen Text an.
"""),
    code('''
def knacke_caesar(geheim):
    """Probiert die 26 Schlüsselbuchstaben am ganzen Text: liefert (Punktzahl, Buchstabe, Text) des besten Versuchs."""
    # für jeden Buchstaben des Alphabets wird der ganze Text mit nur diesem Buchstaben entschlüsselt und bewertet;
    # max wählt das Tupel, dessen erstes Element (die Punktzahl) am höchsten ist
    return max((punktzahl(entschluessele(geheim, k)), k, entschluessele(geheim, k)) for k in ALPHABET)

for name, text in [("Caesar (K)", caesar), ("Vigenère (KOMPASS)", vigenere)]:
    p, k, gelesen = knacke_caesar(text)
    print(f"{name:20} bester: {k}  Punktzahl {p:.2f}  {gelesen[:45]}...")
'''),
    md("""
Bei Caesar findet die Methode den Schlüssel `K`, der Text liest sich, mit der Punktzahl eines echten deutschen Textes. Bei Vigenère liefert der **beste** der 26 Buchstaben nur Buchstabensalat und eine viel niedrigere Punktzahl: Kein einzelner Buchstabe kann einen Text entschlüsseln, in dem sich die Verschiebung an jeder Position ändert.
Deshalb hielt die Chiffre rund drei Jahrhunderte.

**Zweiter Versuch: alle Schlüssel mit 3 Buchstaben.** Jetzt eine neue Nachricht, mit einem Schlüssel aus **3 Buchstaben** verschlüsselt, den wir „vergessen“: Ab hier ist die Variable `abgefangen` alles, was ein Lauscher sieht.
`itertools.product(ALPHABET, repeat=3)` liefert nacheinander **alle** Kombinationen aus drei Buchstaben (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

abgefangen = verschluessele(normalisiere("Morgen bringe ich das Brot zur alten Mühle am Fluss, bevor der Regen kommt"), "UHR")
print("Abgefangen:", abgefangen, len(abgefangen), "Buchstaben")

def probiere_alle_schluessel(geheim, laenge):
    """Probiert jeden Schlüssel dieser Länge: liefert die Liste (Punktzahl, Schlüssel), der beste zuerst."""
    ergebnisse = []
    # product(ALPHABET, repeat=laenge) liefert alle Folgen dieser Länge; "".join macht daraus Wörter
    for schluessel_buchstaben in product(ALPHABET, repeat=laenge):
        versuch = "".join(schluessel_buchstaben)
        ergebnisse.append((punktzahl(entschluessele(geheim, versuch)), versuch))
    # Tupel werden nach dem ersten Element (der Punktzahl) sortiert; reverse=True setzt die höchste nach oben
    return sorted(ergebnisse, reverse=True)

rangliste = probiere_alle_schluessel(abgefangen, 3)
print(len(rangliste), "Schlüssel probiert (26 x 26 x 26)")
print(f"{'Schlüssel':>10} {'Punktzahl':>10}  Anfang des entschlüsselten Textes")
for p, k in rangliste[:5]:
    print(f"{k:>10} {p:10.2f}  {entschluessele(abgefangen, k)[:40]}")
'''),
    md("""
An erster Stelle steht eine Punktzahl, die deutlich über den anderen liegt, und der entschlüsselte Text **lässt sich lesen**: Der Schlüssel ist gefunden, ohne dass wir etwas über ihn wussten.

**Und bei einem längeren Schlüssel?** Jeder zusätzliche Buchstabe multipliziert die Zahl der Schlüssel mit 26. Zählen wir nach und schätzen wir, wie lange es dauern würde, wenn der Computer **eine Milliarde Schlüssel pro Sekunde** ausprobierte (eine großzügige Annahme: Jeder Versuch muss auch entschlüsseln und bewerten).
"""),
    code('''
VERSUCHE_PRO_SEKUNDE = 1_000_000_000   # Annahme: eine Milliarde Schlüssel pro Sekunde
SEKUNDEN_PRO_JAHR = 60 * 60 * 24 * 365

print(f"{'Buchstaben':>10} {'mögliche Schlüssel':>28}  Zeit bei einer Milliarde Versuchen pro Sekunde")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    schluessel_zahl = BUCHSTABEN ** n    # für jede Stelle 26 unabhängige Möglichkeiten
    sekunden = schluessel_zahl / VERSUCHE_PRO_SEKUNDE
    if sekunden < 1:
        zeit = "weniger als eine Sekunde"
    elif sekunden < 3600:
        zeit = f"{sekunden / 60:.1f} Minuten"
    elif sekunden < 3600 * 24:
        zeit = f"{sekunden / 3600:.1f} Stunden"
    elif sekunden < SEKUNDEN_PRO_JAHR:
        zeit = f"{sekunden / 86400:.1f} Tage"
    else:
        zeit = f"{sekunden / SEKUNDEN_PRO_JAHR:,.0f} Jahre"
    print(f"{n:10} {schluessel_zahl:28,}  {zeit}")
'''),
    md("""
Bei 3 oder 4 Buchstaben ist der Computer im Nu fertig; bei 8 Buchstaben braucht er wenige Minuten, bei 10 ein paar Tage, bei 12 etwa drei Jahre, bei 20 Buchstaben Hunderte Milliarden Jahre, ein Vielfaches des Alters des Universums (rund 13,8 Milliarden Jahre).
**Achtung:** Das heißt nicht, dass Vigenère mit langem Schlüssel sicher wäre. Durchprobieren ist die naivste Methode: In **Teil 4** sehen wir, wie man die Länge des Schlüssels findet, *ohne* alle auszuprobieren, und die Chiffre fällt trotzdem.
"""),
    md("""
## 5. Ein Hinweis für Teil 4: vier vermischte Caesar-Chiffren

Ein Schlüssel mit 4 Buchstaben benutzt den ersten Buchstaben an den Positionen 1, 5, 9, 13 …, den zweiten an den Positionen 2, 6, 10, 14 … und so weiter. Wenn wir **wissen**, dass der Schlüssel 4 Buchstaben lang ist, können wir den Geheimtext in **4 Spalten** ordnen: In die erste Spalte kommen die Buchstaben an den Positionen 1, 5, 9 …, in die zweite die an den Positionen 2, 6, 10 … Und in jeder Spalte ist die Verschiebung immer dieselbe: **Es ist eine Caesar-Chiffre**.

Hier ist der Schlüssel bekannt; wie man die Länge herausfindet, wenn man sie nicht kennt, sehen wir in Teil 4.
"""),
    code('''
SCHLUESSEL_5 = "TURM"    # ein Schlüssel aus 4 Buchstaben
LAENGE = len(SCHLUESSEL_5)
geheim_lang = verschluessele(TEXT, SCHLUESSEL_5)

def spalten(text, wie_viele):
    """Teilt den Text in `wie_viele` Spalten: Die erste hat die Buchstaben 1, 1+wie_viele, ..., die zweite 2, 2+wie_viele, ..."""
    # text[j::wie_viele] beginnt beim Buchstaben j und springt jeweils um `wie_viele` weiter
    return [text[j::wie_viele] for j in range(wie_viele)]

spalten_geheim = spalten(geheim_lang, LAENGE)
spalten_klar = spalten(TEXT, LAENGE)

for j in range(LAENGE):
    # ist Spalte j des Geheimtexts der Caesar von Spalte j des Klartexts, mit nur dem Schlüsselbuchstaben j?
    ist_caesar = verschluessele(spalten_klar[j], SCHLUESSEL_5[j]) == spalten_geheim[j]
    print(f"Spalte {j + 1}: {spalten_geheim[j][:30]}...   ist ein Caesar mit dem Schlüsselbuchstaben {SCHLUESSEL_5[j]}? {ist_caesar}")
'''),
    code('''
SPALTEN_PROBE = 4    # wie viele Spalten wir machen: Hier wissen wir, dass der Schlüssel 4 Buchstaben lang ist

spalten_probe = spalten(geheim_lang, SPALTEN_PROBE)
fig, achsen = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, achse in enumerate(achsen.flat):    # .flat geht die vier Felder des 2x2 nacheinander durch
    h = haeufigkeiten(spalten_probe[j])
    hoechster = max(h)
    achse.bar(list(ALPHABET), h, color=["#c9a227" if v == hoechster else "#999" for v in h])
    achse.set_title(f"Spalte {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

buchstabe, prozent = haeufigster_buchstabe(geheim_lang)
print(f"Im ganzen Geheimtext ist der häufigste Buchstabe {buchstabe} mit {prozent:.1f}%.")
for j in range(SPALTEN_PROBE):
    buchstabe, prozent = haeufigster_buchstabe(spalten_probe[j])
    print(f"In Spalte {j + 1}: {buchstabe} mit {prozent:.1f}%.")
'''),
    md("""
Im ganzen Text ist die Verteilung flach, aber **Spalte für Spalte** kehren die Spitzen zurück: Jede Spalte hat nur eine Verschiebung, ihre Spitzen sind also die des Deutschen, nur verschoben. Man muss den Text nur richtig zerlegen, und jedes der vier Stücke lässt sich knacken wie ein Caesar.

**Probier es selbst.** Ändere in der Zelle oben `SPALTEN_PROBE` von 4 auf 3 (oder auf 5) und führe sie noch einmal aus: Die Spalten passen dann nicht mehr zu den Umläufen des Schlüssels, und die Balken werden wieder niedrig und gleichmäßig. Bleibt die Frage: Wie findet man die Länge des Schlüssels, wenn man sie nicht kennt? Die Antwort gibt es in Teil 4.
"""),
    md(f"""
## Zum Weitermachen

- Die ganze Geschichte, die Tabelle und die zwei Rätsel stehen im **[Artikel zu Teil 3]({ART3})**.
- In **[Teil 4]({ART4})** sehen wir, wie man Vigenère knackt, ohne alle Schlüssel auszuprobieren.
- Zum Auffrischen von Caesar und der Häufigkeitsanalyse: [das Notebook zu Teil 1]({NB1}).
- Alle Folgen der Serie: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte unter CC BY 4.0. Die Erzählung und die Nachrichten in diesem Notebook sind erfunden; die Bigramme sind in Franz Kafkas* Die Verwandlung *gezählt (1915, de.wikisource.org, gemeinfrei).*
"""),
]

# die Platzhalter @@...@@ der Codeblöcke werden mit den echten Daten gefüllt
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TEXT@@", TEXT_LANG).replace("@@BIGRAMME@@", BIGRAM_LITERAL).replace("@@GESAMT@@", str(BIGRAM_TOTAL))
        cell["source"] = src.splitlines(keepends=True)


def run_cells(nb):
    ns = {"__name__": "__main__"}
    count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        count += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout",
                         "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"], cell["execution_count"] = outs, count
        print(f"--- cell {count}")
        print(buf.getvalue())


nb = notebook(cells)
run_cells(nb)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
