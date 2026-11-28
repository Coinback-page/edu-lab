"""Baut das deutsche Notebook zu 'Kryptografie, Teil 5' (laufender Schluessel, One-Time-Pad, Schluesselwiederverwendung).

Aufruf: python tools/build_vernam_de.py [repo-root]
Danach ausfuehren: python tools/run_notebook_de.py de/kryptografie/05-one-time-pad-python.ipynb
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/05-one-time-pad-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/german_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART5 = f"https://coinback.page/de/blog/edu/kryptografie-teil-5/?{UTM}"
ART6 = f"https://coinback.page/de/blog/edu/kryptografie-teil-6/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/01-caesar-chiffre-python.ipynb"

# Ein Abschnitt aus Kleists "Michael Kohlhaas" (1810), gemeinfrei; Projekt Gutenberg-DE. Nicht der Anfang, den der Artikel benutzt.
BUCH = ("Er ritt einst, mit einer Koppel junger Pferde, wohlgenährt alle und glänzend, ins Ausland, und überschlug eben, "
        "wie er den Gewinst, den er auf den Märkten damit zu machen hoffte, anlegen wolle: teils, nach Art guter Wirte, "
        "auf neuen Gewinst, teils aber auch auf den Genuß der Gegenwart: als er an die Elbe kam, und bei einer stattlichen "
        "Ritterburg, auf sächsischem Gebiete, einen Schlagbaum traf, den er sonst auf diesem Wege nicht gefunden hatte. "
        "Er hielt, in einem Augenblick, da eben der Regen heftig stürmte, mit den Pferden still, und rief den Schlagwärter, "
        "der auch bald darauf, mit einem grämlichen Gesicht, aus dem Fenster sah.")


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

cells = [
    md(f"""
# One-Time-Pad in Python: den laufenden Schlüssel knacken, es richtig machen, den Schlüssel falsch benutzen

Das ist das Labor zu **[Teil 5 der Kryptografie-Reihe]({ART5})** auf CoinBack Edu.
Im Artikel stehen die Geschichte von Vernam, Shannons Beweis, das Projekt Venona und zwei Rätsel, die du von Hand lösen sollst: **Löse sie zuerst dort**, hier gibt es keine Lösung. In diesem Notebook warten dafür neue Nachrichten und neue Schlüssel.

Das One-Time-Pad ist nur unter drei Bedingungen unknackbar: Der Schlüssel muss **zufällig** sein, **so lang wie die Nachricht** und **nur einmal** benutzt werden. Wir machen fünf Dinge:

1. einen Schlüssel nehmen, der so lang ist wie die Nachricht, aber nicht zufällig (ein Buch), und sehen, dass der Kasiski-Test ihn nicht mehr entlarvt;
2. den Computer ein **wahrscheinliches Wort** entlang des Geheimtextes schieben lassen: Er findet die Stelle, an der es passt, und liest den Schlüssel;
3. das One-Time-Pad richtig machen, mit echtem Zufall, mit Buchstaben und mit Bytes;
4. nachrechnen, warum es **perfekt geheim** ist;
5. denselben Schlüssel zweimal benutzen und sehen, wie zwei Nachrichten sich gegenseitig verraten (dieser Fehler steckt hinter Venona).

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.
"""),
    md("""
## 1. Der laufende Schlüssel: so lang wie die Nachricht, aber ein Buch

Zuerst die Werkzeuge. Wir arbeiten wie im Artikel mit den 26 Buchstaben A bis Z, wobei **A = 0, B = 1, …, Z = 25**. `normalisiere` entfernt Leerzeichen und Satzzeichen, macht alles zu Großbuchstaben und schreibt Umlaute als AE, OE, UE und das ß als SS.
Verschlüsseln heißt: Buchstabe der Nachricht **plus** Buchstabe des Schlüssels, und nach dem Z geht es wieder bei A weiter (Rechnen modulo 26). Entschlüsseln heißt: **minus**.
"""),
    code('''
def normalisiere(text):
    """Text -> nur Buchstaben A-Z in Großschreibung: Umlaute als AE/OE/UE, ß als SS, sonst nichts."""
    # Umlaute und ß werden ausgeschrieben, damit sie nicht einfach verschwinden
    text = text.upper().replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS")
    text = text.replace("ẞ", "SS")    # das große ẞ (selten) ebenso
    # nur Zeichen zwischen A und Z behalten: Leerzeichen und Satzzeichen fallen weg
    return "".join(c for c in text if "A" <= c <= "Z")

ORD_A = ord("A")  # In Unicode ist ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def buchstabe_zu_zahl(buchstabe):
    """A -> 0, B -> 1, ... Z -> 25."""
    return ord(buchstabe) - ORD_A

def zahl_zu_buchstabe(zahl):
    """0 -> A, 1 -> B, ... 25 -> Z. Das % 26 sorgt dafür, dass es nach dem Z wieder bei A weitergeht."""
    return chr(zahl % 26 + ORD_A)

def addiere(a, b):
    """Buchstabe für Buchstabe a + b (A = 0 ... Z = 25), nach dem Z wieder bei A."""
    # zip(a, b) stellt die Buchstaben an gleicher Position nebeneinander: (a[0], b[0]), (a[1], b[1]), ...
    return "".join(zahl_zu_buchstabe(buchstabe_zu_zahl(x) + buchstabe_zu_zahl(y)) for x, y in zip(a, b))

def subtrahiere(a, b):
    """Buchstabe für Buchstabe a - b; ist das Ergebnis negativ, holt das % 26 es zurück in 0-25."""
    # gleiches Schema wie beim Addieren, nur mit Minus: Entschlüsseln ist die Umkehrung des Verschlüsselns
    return "".join(zahl_zu_buchstabe(buchstabe_zu_zahl(x) - buchstabe_zu_zahl(y)) for x, y in zip(a, b))

def gruppen(text, n=5):
    """Text -> derselbe Text in Fünfergruppen zum besseren Lesen: ABCDEFGH -> ABCDE FGH."""
    # range(0, len, n) springt in Schritten von n; text[i:i + n] schneidet jeweils ein Stück heraus
    return " ".join(text[i:i + n] for i in range(0, len(text), n))
'''),
    md("""
Die Rechnung an den Extremen, damit du siehst, was passiert: Computer kennen Buchstaben nur als Nummern (in Unicode hat das A die Nummer 65), deshalb ziehen wir `ORD_A` ab und bekommen A = 0 bis Z = 25. Addieren wir **Z + Z**, kommt 50 heraus, das gibt es im Alphabet nicht; `50 % 26` ist der Rest der Division durch 26, also 24, und das ist **Y**. Beim Subtrahieren kann das Ergebnis negativ werden (A − Z = −25); Pythons `%` liefert trotzdem eine Zahl von 0 bis 25: `−25 % 26 = 1`, also **B**.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    summe = buchstabe_zu_zahl(x) + buchstabe_zu_zahl(y)
    print(f"{x} + {y} -> {buchstabe_zu_zahl(x)} + {buchstabe_zu_zahl(y)} = {summe}, {summe} % 26 = {summe % 26} -> {zahl_zu_buchstabe(summe)}")
for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    differenz = buchstabe_zu_zahl(x) - buchstabe_zu_zahl(y)
    print(f"{x} - {y} -> {buchstabe_zu_zahl(x)} - {buchstabe_zu_zahl(y)} = {differenz}, {differenz} % 26 = {differenz % 26} -> {zahl_zu_buchstabe(differenz)}")

geheim_probe = addiere("WIR", "KEY")
print("\\nWIR + KEY =", geheim_probe, "  und zurück:", subtrahiere(geheim_probe, "KEY"))
'''),
    md("""
Jetzt der Schlüssel. Zwei Briefpartner haben dasselbe Buch: **Heinrich von Kleist, *Michael Kohlhaas*** (1810, gemeinfrei, Text vom Projekt Gutenberg-DE). Der Artikel benutzt den Anfang der Novelle; wir nehmen eine **andere Stelle**, den Ritt an die Elbe. Die Buchstaben des Textes, einer nach dem anderen, bilden den Schlüssel. Man nennt das einen **laufenden Schlüssel** (*running key*).
"""),
    code(f'''
BUCH = {BUCH!r}
BUCHSTABEN = normalisiere(BUCH)    # das Buch auf reine Buchstaben A-Z gebracht: so lang ist der Schlüsselvorrat
print(len(BUCHSTABEN), "Buchstaben:", gruppen(BUCHSTABEN[:40]), "...")

nachricht = ("Das Boot legt kurz nach Mitternacht am Nordufer an. Bleibt dort am Ufer, bis die Laterne zweimal aufblitzt, "
             "und geht dann ohne Licht durch den Wald zum Gutshof. Der Verwalter öffnet das Tor nur für den, der den Ausweis mit dem grünen Siegel zeigt.")
klar = normalisiere(nachricht)
print(len(klar), "Buchstaben")

# Schlüssel A: der Text des Buches ab dem ersten Buchstaben. Schlüssel B: ein kurzes Wort, immer wieder hintereinander.
schluessel_buch = BUCHSTABEN[:len(klar)]
# das kurze Wort wird oft genug hintereinandergesetzt, und mit [:len(klar)] schneiden wir das Überschüssige ab
schluessel_kurz = ("KOHLE" * len(klar))[:len(klar)]

geheim_buch = addiere(klar, schluessel_buch)
geheim_kurz = addiere(klar, schluessel_kurz)
print("\\nMit dem Buch:      ", gruppen(geheim_buch)[:77], "...")
print("Mit dem Wort KOHLE:", gruppen(geheim_kurz)[:77], "...")
print("\\nZurückgerechnet:    ", subtrahiere(geheim_buch, schluessel_buch)[:60], "...")
'''),
    md("""
Jetzt der **Kasiski-Test** aus Teil 4. Wenn ein kurzer Schlüssel sich wiederholt, wird dieselbe Stelle des Klartextes, die zufällig im Abstand eines Vielfachen der Schlüssellänge liegt, zweimal gleich verschlüsselt: im Geheimtext tauchen **wiederholte Folgen** auf. Die Abstände zwischen den Wiederholungen sind dann Vielfache der Schlüssellänge, und der größte gemeinsame Teiler der Abstände verrät sie.
Wir suchen alle Folgen von drei Buchstaben, die zweimal oder öfter vorkommen.
"""),
    code('''
from collections import defaultdict
from math import gcd
from functools import reduce

def wiederholungen(text, laenge=3):
    """Text -> Wörterbuch {Folge: Positionen} aller Folgen der gegebenen Länge, die mindestens zweimal vorkommen."""
    stellen = defaultdict(list)    # Wörterbuch, das für jede neue Folge selbst eine leere Liste anlegt
    for i in range(len(text) - laenge + 1):    # ein Fenster, das Buchstabe für Buchstabe weiterrückt
        stellen[text[i:i + laenge]].append(i)
    # nur Folgen behalten, die mindestens zweimal gesehen wurden
    return {folge: pos for folge, pos in stellen.items() if len(pos) > 1}

def kasiski(text, name):
    """Gibt die wiederholten Dreierfolgen, ihre Abstände und den größten gemeinsamen Teiler aus."""
    gefunden = wiederholungen(text)
    print(f"{name}: {len(gefunden)} wiederholte Dreierfolgen")
    abstaende = []
    for folge, pos in gefunden.items():
        # zip(pos, pos[1:]) paart jede Position mit der nächsten: so entstehen die Abstände
        ab = [b - a for a, b in zip(pos, pos[1:])]
        abstaende += ab
        print(f"  {folge} an den Stellen {pos}, Abstand {ab}")
    if abstaende:
        # reduce wendet gcd (größter gemeinsamer Teiler) auf die ganze Liste an; beim kurzen Schlüssel ergibt das ein Vielfaches von 5
        print(f"  Größter gemeinsamer Teiler der Abstände: {reduce(gcd, abstaende)}  -> vermutete Schlüssellänge")
    else:
        print("  Keine Abstände zu analysieren: keine Schlüssellänge in Sicht.")

kasiski(geheim_kurz, "Kurzer Schlüssel KOHLE")
print()
kasiski(geheim_buch, "Buchschlüssel")
'''),
    md("""
Beim kurzen Schlüssel sind die Abstände alle Vielfache von 5, und der größte gemeinsame Teiler ist **5**: genau die Länge von KOHLE. Beim Buch gibt es keine Wiederholungen, die Schlüssellänge ist so lang wie der Text, und der Test hat nichts, woran er sich festhalten kann.
(Reiner Zufall kann bei einem Text dieser Länge ab und zu eine Dreierfolge doppelt liefern; die Abstände wären dann aber ohne gemeinsamen Teiler.)

Das Buch ist also **nicht** durch Kasiski zu knacken. Aber ist es sicher? Nein, und im nächsten Abschnitt macht der Computer vor, warum.
"""),
    md("""
## 2. Der Computer schiebt ein wahrscheinliches Wort entlang des Geheimtextes

Der Schwachpunkt des Buchschlüssels: **Er ist Sprache**, und Sprache hat Muster, die ein Zufallsschlüssel nicht hat.
Wer mithört, rät ein Wort, das in der Nachricht vorkommen könnte (ein **wahrscheinliches Wort**, englisch *crib*), und **zieht es an jeder Stelle** des Geheimtextes ab: Geheimtext minus Wort ergibt, wenn das Wort an dieser Stelle steht, ein Stück des Schlüssels, also ein Stück **Kleist**. An allen anderen Stellen kommt Buchstabensalat heraus.
Das Entlangschieben heißt auf Englisch *crib dragging*, und es ist Fleißarbeit: genau das Richtige für einen Computer.

Wie erkennt der Computer, welches Stück nach Deutsch aussieht? Mit **Bigrammen**, also Paaren aufeinanderfolgender Buchstaben: `ER`, `EN`, `CH` sind im Deutschen häufig, `QX` oder `ZK` kommen praktisch nie vor.
Wir haben die Bigramme von Franz Kafkas *Die Verwandlung* (1915, gemeinfrei, de.wikisource.org) gezählt, rund hunderttausend Buchstaben. Ein Textstück bekommt **Punkte**: der Durchschnitt der Logarithmen der Wahrscheinlichkeiten seiner Paare (jedes Paar zählt mit +1, damit nie gesehene Paare nicht alles auf null setzen). Je höher die Punktzahl, desto deutscher „klingt“ es.
"""),
    code(f'''
import math

# Zählung der Buchstabenpaare in Franz Kafka, Die Verwandlung (1915), de.wikisource.org (gemeinfrei); rund 82 Tausend Paare.
BIGRAMME = {BIGRAM_LITERAL}
GESAMT = {BIGRAM_TOTAL}

def punkte(text):
    """Text -> Punktzahl: Durchschnitt der Log-Wahrscheinlichkeiten seiner Bigramme. Höher = deutscher."""
    if len(text) < 2:
        return float("-inf")    # ohne ein Paar gibt es nichts zu bewerten
    # Wahrscheinlichkeit eines Paares = (wie oft gesehen + 1) / (Gesamtzahl + 676). Das +1 verhindert Wahrscheinlichkeit null
    # bei nie gesehenen Paaren. Der Logarithmus macht aus dem Produkt vieler Wahrscheinlichkeiten eine Summe, die der
    # Computer ohne Rundung auf null verarbeitet; geteilt durch die Paarzahl, damit lange und kurze Stücke vergleichbar sind
    return sum(math.log((BIGRAMME.get(text[i:i + 2], 0) + 1) / (GESAMT + 676))
               for i in range(len(text) - 1)) / (len(text) - 1)

for probe in ["DIESOLDATEN", "NORDUFERBIS", "QXZKWJVBNMP", "TIAAYDLXRQK"]:
    print(f"{{probe:14}} {{punkte(probe):6.1f}}")
'''),
    md("""
Deutsche Stücke liegen bei etwa −5 bis −6, Buchstabensalat bei −9 oder darunter. Nun eine **neue** abgefangene Nachricht, verschlüsselt mit dem Buch ab seinem Anfang (das weiß der Lauscher nicht):
"""),
    code('''
nachricht2 = "Die Gesandten erreichen die Grenze am Samstag und verlangen sofort die Freilassung aller Gefangenen aus der Festung."
klar2 = normalisiere(nachricht2)
geheim2 = addiere(klar2, BUCHSTABEN[:len(klar2)])
print(len(geheim2), "Buchstaben:", gruppen(geheim2))
'''),
    md("""
Wir lassen den Computer vier Wörter ausprobieren, die in einer Nachricht über Grenzverhandlungen vorkommen könnten. Für jedes zieht er es an **allen** Stellen ab, gibt jedem Schlüsselstück Punkte und zeigt die drei besten Stellen. In der letzten Spalte sieht man, auf welchem Platz die **richtige** Stelle gelandet ist (das weiß nur das Notebook, der Lauscher hat es nicht).
"""),
    code('''
def schiebe(geheimtext, wort):
    """Zieht das Wort an jeder Stelle ab: gibt (Punkte, Stelle, Schlüsselstück) zurück, die beste zuerst."""
    treffer = []
    for stelle in range(len(geheimtext) - len(wort) + 1):
        # stünde das Wort hier, wäre Geheimtext minus Wort das Schlüsselstück an dieser Stelle
        stueck = subtrahiere(geheimtext[stelle:stelle + len(wort)], wort)
        treffer.append((punkte(stueck), stelle, stueck))
    # Tupel werden nach dem ersten Element (den Punkten) sortiert; reverse=True legt die höchste Punktzahl nach oben
    return sorted(treffer, reverse=True)

for wort in ["FREILASSUNG", "GESANDTEN", "SAMSTAG", "GRENZE"]:
    treffer = schiebe(geheim2, wort)
    richtig = klar2.find(wort)    # find liefert die Stelle (ab 0), an der das Wort im echten Klartext beginnt
    # an welcher Position der Rangliste steht die richtige Stelle? (index zählt ab 0, deshalb + 1)
    platz = [stelle for _, stelle, _ in treffer].index(richtig) + 1
    print(f"{wort} ({len(wort)} Buchstaben): die drei besten Stellen")
    for p, stelle, stueck in treffer[:3]:
        print(f"   Stelle {stelle:3}  Punkte {p:6.2f}  Schlüsselstück {stueck}")
    print(f"   richtige Stelle: {richtig}, Platz {platz} von {len(treffer)}\\n")
'''),
    md("""
Je **länger** das erratene Wort, desto sicherer der Treffer: Bei elf Buchstaben liegt die richtige Stelle klar vorn, bei einem kurzen Wort wie GRENZE kann der Zufall ein Stück liefern, das besser aussieht als das echte (das ist die Warnung aus dem Artikel vor kurzen Wörtern wie DEN).
Wir nehmen den Sieger, FREILASSUNG, und **verlängern**: Das Schlüsselstück ist ein Stück Kleist. Wir suchen es im Buch (das kennen wir), lesen daraus ab, wo der Schlüssel beginnt, und entschlüsseln den **ganzen** Text.
"""),
    code('''
_, stelle, stueck = schiebe(geheim2, "FREILASSUNG")[0]
print("Gewinner: Stelle", stelle, "mit dem Schlüsselstück", stueck)

# alle Stellen im Buch, an denen das Schlüsselstück beginnt (startswith(stueck, i) prüft ab Stelle i)
orte = [i for i in range(len(BUCHSTABEN)) if BUCHSTABEN.startswith(stueck, i)]
print("Das Stück steht im Buch an der Stelle", orte)

anfang = orte[0] - stelle                      # an welcher Stelle des Buches der Schlüssel beginnt
schluessel = BUCHSTABEN[anfang:anfang + len(geheim2)]
print("Der Schlüssel beginnt im Buch bei Buchstabe", anfang)
print()
print(subtrahiere(geheim2, schluessel))
print(klar2 == subtrahiere(geheim2, schluessel))
'''),
    md("""
Das ist der Preis eines Schlüssels aus der Sprache: Er ist **nicht** zufällig, und deshalb verrät schon ein einziges richtig geratenes Wort den ganzen Rest. Dazu muss man das Buch kennen oder wenigstens erraten (ein Lauscher mit einer Bibliothek findet es). Shannon sagte es allgemein: Das Deutsche ist so vorhersehbar, dass im Geheimtext Platz für zwei sinnvolle Texte ist, die Nachricht und den Schlüssel, und man sie meist nur auf eine Weise trennen kann.

Was, wenn der Schlüssel **wirklich zufällig** ist? Dann gibt es kein Stück, das nach Deutsch aussieht, und der Computer hat nichts zum Wiedererkennen.
"""),
    md("""
## 3. Das One-Time-Pad richtig gemacht

Ein Schlüssel aus Zufall. Auf dem Computer kommt der Zufall aus dem Modul `secrets`, das für Passwörter und Schlüssel gedacht ist: Es nimmt die Zufallsquelle des Betriebssystems. (Das Modul `random` ist für Spiele und Simulationen und für Schlüssel **nicht** geeignet: Seine Zahlen sind vorhersagbar, wenn man genug davon gesehen hat.)
Zuerst mit Buchstaben, wie im Artikel.
"""),
    code('''
import secrets

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def zufallsschluessel(n):
    """n -> Schlüssel aus n zufälligen Buchstaben, jeder mit gleicher Wahrscheinlichkeit."""
    # secrets (nicht random) fragt den Zufall beim Betriebssystem an: er ist nicht vorhersagbar.
    # Der Unterstrich _ sagt, dass wir die Nummer des Durchlaufs nicht brauchen, es zählt nur die n-malige Wiederholung
    return "".join(secrets.choice(ALPHABET) for _ in range(n))

def otp_verschluessele(text):
    """Text -> (Geheimtext, Schlüssel): frischer Zufallsschlüssel, so lang wie die Nachricht."""
    klartext = normalisiere(text)
    schluessel = zufallsschluessel(len(klartext))       # genau so lang wie die Nachricht, nur dieses eine Mal
    return addiere(klartext, schluessel), schluessel

def otp_entschluessele(geheimtext, schluessel):
    """(Geheimtext, Schlüssel) -> Klartext."""
    return subtrahiere(geheimtext, schluessel)

geheim, schluessel = otp_verschluessele("Die Fähre legt bei Sonnenaufgang vom Hafen ab")
print("Geheimtext:", gruppen(geheim))
print("Schlüssel: ", gruppen(schluessel))
print("Zurück:    ", otp_entschluessele(geheim, schluessel))
'''),
    md("""
Führe die Zelle mehrmals aus: Bei jedem Mal sind Schlüssel **und** Geheimtext anders, und der Geheimtext hat keinerlei Muster. Auch das E, der häufigste Buchstabe des Deutschen, ist im Geheimtext nicht häufiger als jeder andere.

Computer arbeiten allerdings nicht mit Buchstaben, sondern mit **Bytes** (Zahlen von 0 bis 255). Dort nimmt man statt der Addition modulo 26 das **XOR** (ausschließendes Oder), das Bit für Bit arbeitet: Das Ergebnis ist 1, wenn die beiden Bits verschieden sind, und 0, wenn sie gleich sind. Der Vorteil: **Verschlüsseln und Entschlüsseln sind dieselbe Operation**, denn zweimal XOR mit demselben Schlüssel hebt sich auf. So arbeitete schon Vernams Maschine, und so verschlüsseln Computer noch heute.
"""),
    code('''
def xor(a, b):
    """XOR Byte für Byte zwischen a und b (gleich lang) -> neue Bytes."""
    # x ^ y ist das XOR: jedes Bit des Ergebnisses ist 1 nur dann, wenn die beiden Bits verschieden sind
    return bytes(x ^ y for x, y in zip(a, b))

botschaft = "Ein Schlüssel nur für heute: ÄÖÜß gehen auch.".encode("utf-8")   # encode macht aus Text Bytes (ä, ö, ü, ß brauchen in UTF-8 zwei)
schluessel_bytes = secrets.token_bytes(len(botschaft))                       # Zufallsbytes vom Betriebssystem, so lang wie die Botschaft

geheim_bytes = xor(botschaft, schluessel_bytes)
# .hex(" ") schreibt jedes Byte als zwei Hexadezimalziffern (0-9, a-f), durch Leerzeichen getrennt, damit man es lesen kann
print("Botschaft:  ", botschaft.hex(" "))
print("Schlüssel:  ", schluessel_bytes.hex(" "))
print("Geheimtext: ", geheim_bytes.hex(" "))

zurueck = xor(geheim_bytes, schluessel_bytes)        # dieselbe Operation noch einmal
print("\\nWieder XOR: ", zurueck.decode("utf-8"))    # decode: von den Bytes zurück zum Text
print("Gleich?     ", zurueck == botschaft)
'''),
    md("""
## 4. Warum es perfekt geheim ist: zu jedem Geheimtext passt jede Nachricht

Das ist Shannons Gedanke. Nimm einen abgefangenen Geheimtext von zehn Buchstaben. Für **jede** Nachricht aus zehn Buchstaben gibt es genau **einen** Schlüssel, der sie in diesen Geheimtext verwandelt: Schlüssel = Geheimtext minus Nachricht. Da alle Schlüssel gleich wahrscheinlich sind, ist keine Nachricht glaubwürdiger als die andere.
Wir erzeugen einen Geheimtext (aus einer Nachricht und einem Zufallsschlüssel, die wir gleich vergessen) und rechnen für verschiedene Nachrichten den passenden Schlüssel aus.
"""),
    code('''
abgefangen, _ = otp_verschluessele("Heutenacht")        # die Nachricht und den Schlüssel vergessen wir gleich wieder
print("Abgefangen:", abgefangen)
print()

for kandidat in ["ERSTMITTAG", "DIEKAPELLE", "ALLESRUHIG", "NIEMANDHIER", "XQZJVWKBTP"]:
    nachricht_ = normalisiere(kandidat)
    if len(nachricht_) != len(abgefangen):
        print(f"{nachricht_:12} hat {len(nachricht_)} statt {len(abgefangen)} Buchstaben: passt nicht")
        continue
    passender_schluessel = subtrahiere(abgefangen, nachricht_)
    pruefung = addiere(nachricht_, passender_schluessel) == abgefangen
    print(f"{nachricht_:12} <- Schlüssel {passender_schluessel}   (verschlüsselt wieder zum Geheimtext: {pruefung})")
'''),
    md("""
Jede Nachricht, auch der Unsinn `XQZJVWKBTP`, hat ihren Schlüssel, und **keiner sieht verdächtiger aus als die anderen**: Alle sind zufällige Buchstabenfolgen. Wer den Geheimtext kennt, weiß nur, **wie lang** die Nachricht ist.
Wie viele Schlüssel gibt es? Pro Stelle 26, also bei *n* Buchstaben 26 hoch *n*. Und wie viele Nachrichten? Genauso viele, jeder Schlüssel liefert eine andere. Das kann man im Kleinen vollständig nachprüfen: bei drei Buchstaben alle Schlüssel durchprobieren.
"""),
    code('''
from itertools import product

def tausender(zahl):
    """Zahl -> Text mit Punkten als Tausendertrenner: 1234567 -> '1.234.567'."""
    # f"{zahl:,}" setzt Kommas als Trenner (englisch); replace macht daraus deutsche Punkte
    return f"{zahl:,}".replace(",", ".")

for n in (3, 6, 10, 20):
    print(f"{n:2} Buchstaben: {tausender(26 ** n):>45} mögliche Schlüssel")

# Vollständige Probe mit n = 3: alle 17.576 Schlüssel auf denselben Geheimtext "QXV" angewendet
geheimtext_klein = "QXV"
# product(ALPHABET, repeat=3) erzeugt alle Kombinationen aus drei Buchstaben (AAA, AAB, ... ZZZ); "".join macht aus dem Tupel einen Text
nachrichten = [subtrahiere(geheimtext_klein, "".join(k)) for k in product(ALPHABET, repeat=3)]
print()
print("Schlüssel durchprobiert:    ", tausender(len(nachrichten)))
print("verschiedene Nachrichten:   ", tausender(len(set(nachrichten))))
# set wirft Doppelte weg: sind es danach noch alle 26^3, kam jede Nachricht genau einmal vor
print("jede mögliche Nachricht kommt genau einmal vor:", len(set(nachrichten)) == 26 ** 3)
'''),
    md("""
Mit 20 Buchstaben sind es schon mehr Schlüssel, als es Sandkörner auf der Erde gibt, aber darum geht es nicht: Selbst wenn man **alle** ausprobieren könnte, käme **jede** Nachricht der richtigen Länge genau einmal heraus. Der Lauscher hätte nichts gewonnen, denn er könnte die richtige nicht von den falschen unterscheiden. Beim Buchschlüssel in Abschnitt 2 konnte der Computer Schlüsselstücke **verwerfen**, die nicht nach Deutsch aussahen. Hier gibt es nichts zu verwerfen.
"""),
    md("""
## 5. Der Schlüssel wird zweimal benutzt: zwei Nachrichten verraten sich

Die dritte Bedingung ist **nur einmal**. Was passiert, wenn derselbe Schlüssel zweimal benutzt wird? Bei den sowjetischen Schlüsselblättern, die im Projekt Venona ausgewertet wurden, geschah genau das: Nach der NSA entstanden die doppelten Blätter nicht, weil Chiffrierer sie wiederverwendeten, sondern weil sie bei der Herstellung doppelt gedruckt wurden. Hier machen wir den Fehler selbst: zwei **neue** Nachrichten gleicher Länge, **ein** Zufallsschlüssel, beide Male derselbe:
"""),
    code('''
n1 = "Die Soldaten verlassen heute Nacht das alte Lager"
n2 = "Der Hauptmann bewacht am Nordufer die zweite Furt"
m1, m2 = normalisiere(n1), normalisiere(n2)
assert len(m1) == len(m2), "Die Nachrichten müssen gleich lang sein"

schluessel = zufallsschluessel(len(m1))        # ein einziger Zufallsschlüssel ...
c1 = addiere(m1, schluessel)                   # ... für die erste Nachricht
c2 = addiere(m2, schluessel)                   # ... und noch einmal für die zweite: der Fehler

print("C1:", gruppen(c1))
print("C2:", gruppen(c2))
'''),
    md("""
Beide Geheimtexte sind für sich genommen Zufall. Aber der Lauscher kann sie **voneinander abziehen**:

C1 − C2 = (M1 + K) − (M2 + K) = M1 − M2

Der Schlüssel K **verschwindet**, ohne dass ihn jemand gefunden hätte, und übrig bleibt die Differenz der beiden **Klartexte**, zwei ineinander verflochtene deutsche Texte.
"""),
    code('''
d = subtrahiere(c1, c2)                     # der Lauscher kennt nur C1 und C2
print("C1 - C2:      ", gruppen(d))
print("M1 - M2:      ", gruppen(subtrahiere(m1, m2)))       # (das kennt nur das Notebook)
print("Dasselbe?     ", d == subtrahiere(m1, m2))
print("Schlüssel kommt in d nicht mehr vor, nur noch M1 und M2.")
# enumerate liefert zu jedem Buchstaben auch seine Stelle; A bedeutet Differenz 0, also derselbe Buchstabe in beiden Nachrichten
print("Stellen mit demselben Buchstaben in beiden Nachrichten (dort steht ein A):", [i for i, x in enumerate(d) if x == "A"])
'''),
    md("""
Jetzt dasselbe Spiel wie in Abschnitt 2, nur dass es **zwei** Nachrichten gibt und jede Vermutung beide betrifft: Steht das erratene Wort an einer Stelle in Nachricht 1, so ist die Differenz an dieser Stelle gleich Wort minus Nachricht 2, und **Nachricht 2 an dieser Stelle = Wort − Differenz**. Steht es in Nachricht 2, ist Nachricht 1 dort = Wort + Differenz.
Der Computer probiert beide Möglichkeiten an jeder Stelle und gibt dem **Stück der anderen Nachricht** Punkte (dem erratenen Wort würde man die Punkte ja nicht mehr ansehen).
"""),
    code('''
def schiebe_zwei(d, wort):
    """Nimmt das Wort an jeder Stelle in Nachricht 1 und in Nachricht 2 an: gibt (Punkte, Stelle, Nachricht, Stück der anderen) zurück, die beste zuerst."""
    treffer = []
    for stelle in range(len(d) - len(wort) + 1):
        stueck = d[stelle:stelle + len(wort)]
        andere_2 = subtrahiere(wort, stueck)       # Wort steht in Nachricht 1 -> so lautet Nachricht 2
        andere_1 = addiere(wort, stueck)           # Wort steht in Nachricht 2 -> so lautet Nachricht 1
        treffer.append((punkte(andere_2), stelle, 1, andere_2))
        treffer.append((punkte(andere_1), stelle, 2, andere_1))
    return sorted(treffer, reverse=True)

for wort in ["HAUPTMANN", "NORDUFER", "VERLASSEN", "BEWACHT", "DAS"]:
    treffer = schiebe_zwei(d, wort)
    print(f"{wort} ({len(wort)} Buchstaben): die drei besten Stellen")
    for p, stelle, in_nachricht, stueck in treffer[:3]:
        andere = 2 if in_nachricht == 1 else 1
        print(f"   Stelle {stelle:2}  Punkte {p:6.2f}  Steht in Nachricht {in_nachricht}, dann lautet Nachricht {andere}: {stueck}")
    richtig = (1, m1.find(wort)) if wort in m1 else (2, m2.find(wort))       # das weiß nur das Notebook
    # Platz des richtigen Paares (Nachricht, Stelle) in der Rangliste; index zählt ab 0, deshalb + 1
    platz = [(i, s) for _, s, i, _ in treffer].index((richtig[0], richtig[1])) + 1
    print(f"   richtig: Nachricht {richtig[0]}, Stelle {richtig[1]}, Platz {platz} von {len(treffer)}\\n")
'''),
    md("""
Bei den vier längeren Wörtern liegt oben ein deutsches Stück der **anderen** Nachricht; beim kurzen DAS (drei Buchstaben) nicht, denn zu viele Stellen sehen zufällig nach Deutsch aus. Wir nehmen das erste, HAUPTMANN: Der Computer sagt, dass HAUPTMANN an Stelle 3 in Nachricht 2 steht und dass Nachricht 1 dort **SOLDATENV** lautet. Das ist kein Salat: SOLDATEN plus ein Buchstabe, der ein neues Wort beginnt. Jetzt rekonstruieren wir beide Nachrichten von Hand, **Stück für Stück**: Jede Vermutung wird in beide Nachrichten eingetragen, und die Zelle zeigt, was die andere dazu sagt. Ein Punkt (·) heißt: Hier wissen wir noch nichts.
"""),
    code('''
n = len(c1)
# zwei Listen mit "·", so lang wie die Nachricht: erratene Stücke tragen wir anstelle der Punkte ein
wissen = {1: ["·"] * n, 2: ["·"] * n}

def zeige():
    """Gibt aus, was wir bisher von beiden Nachrichten wissen."""
    print("Nachricht 1:", "".join(wissen[1]))
    print("Nachricht 2:", "".join(wissen[2]))
    print()

def rate(nachricht, stelle, wort):
    """Trägt 'wort' ab 'stelle' in die gegebene Nachricht (1 oder 2) ein; die andere folgt aus d = M1 - M2."""
    stueck = d[stelle:stelle + len(wort)]    # das Stück der Differenz an dieser Stelle
    if nachricht == 1:
        eins, zwei = wort, subtrahiere(wort, stueck)
    else:
        eins, zwei = addiere(wort, stueck), wort
    # enumerate(..., stelle) zählt ab der Stelle weiter; zip(eins, zwei) paart die Buchstaben beider Nachrichten
    for i, (a, b) in enumerate(zip(eins, zwei), stelle):
        for welche, buchstabe in ((1, a), (2, b)):
            if wissen[welche][i] not in ("·", buchstabe):
                print(f"Widerspruch an Stelle {i}: Vermutung falsch, nichts eingetragen.")
                return
    # kein Widerspruch gefunden: jetzt wirklich eintragen
    for i, (a, b) in enumerate(zip(eins, zwei), stelle):
        wissen[1][i], wissen[2][i] = a, b
    zeige()

rate(2, 3, "HAUPTMANN")         # der Gewinner von eben
'''),
    md("""
Nachricht 1 beginnt (nach drei unbekannten Buchstaben) mit SOLDATEN, und danach beginnt ein Wort mit **V**. Zu Soldaten passt als Handlung VERLASSEN. Tragen wir es ein:
"""),
    code('''
rate(1, 3, "SOLDATENVERLASSEN")
'''),
    md("""
In Nachricht 2 steht jetzt `HAUPTMANNBEWACHTA`: Hauptmann, **bewacht**, und ein **A**, das ein neues Wort beginnt. Ein Hauptmann bewacht einen Ort. Dem Computer ist oben schon aufgefallen, dass das erratene Wort NORDUFER an Stelle 21 ein deutsches Stück von Nachricht 1 liefert; tragen wir es ein.
"""),
    code('''
rate(2, 21, "NORDUFER")
'''),
    md("""
Nachricht 1 liest sich jetzt `...VERLASSEN·EUTENACH`: **(h)eute Nach(t)**. Wir vervollständigen:
"""),
    code('''
rate(1, 20, "HEUTENACHT")
'''),
    md("""
Nachricht 2 zeigt jetzt `HAUPTMANNBEWACHTAMNORDUFERD`: **am Nordufer**, und danach beginnt ein neues Wort mit **D**. Ein Hauptmann bewacht etwas am Ufer: Wir probieren den Artikel **DIE**. Dabei erscheint in Nachricht 1 hinter NACHT ein `DA`.
"""),
    code('''
rate(2, 29, "DIE")
'''),
    md("""
Nachricht 1 zeigt jetzt `NACHTDA`: Ein neues Wort beginnt mit **DA**, vermutlich **DAS**, und die Soldaten verlassen etwas, das zu ihnen gehört: ein **altes Lager**. Tragen wir DASALTELAGER ein und lesen, was Nachricht 2 dazu sagt:
"""),
    code('''
rate(1, 30, "DASALTELAGER")
'''),
    md("""
Nachricht 2 endet jetzt mit `DIEZWEITEFURT`: **die zweite Furt**, eine Stelle, an der man den Fluss durchqueren kann. Es fehlen nur noch die ersten drei Buchstaben. Nachricht 1 beginnt vermutlich mit einem Artikel, und weil es Soldaten sind (Mehrzahl): **DIE**. Wenn das stimmt, muss Nachricht 2 mit etwas Sinnvollem beginnen:
"""),
    code('''
rate(1, 0, "DIE")
'''),
    md("""
Beide Nachrichten stehen da. Und der Schlüssel? Den brauchten wir nie, aber jetzt kennen wir ihn auch: Geheimtext minus Nachricht.
"""),
    code('''
m1_gefunden, m2_gefunden = "".join(wissen[1]), "".join(wissen[2])    # von der Liste der Buchstaben zurück zum Text
print("Nachricht 1 stimmt:", m1_gefunden == m1)
print("Nachricht 2 stimmt:", m2_gefunden == m2)
print()
# ist die Nachricht bekannt, folgt der Schlüssel sofort: Schlüssel = Geheimtext - Nachricht
print("Der Schlüssel, den wir nie gesucht haben:", gruppen(subtrahiere(c1, m1_gefunden)))
print("Der echte Schlüssel:                      ", gruppen(schluessel))
'''),
    md("""
So ähnlich gingen die amerikanischen Analytiker bei Venona vor, nur mit Codegruppen statt Buchstaben und mit Jahren statt Sekunden: Sie legten Nachrichten übereinander, die mit denselben Schlüsselblättern verschlüsselt waren. Gelesen werden konnten sie nur, weil zusätzlich der Code selbst geknackt wurde.
Daran sieht man, was „perfekt“ bedeutet: Das One-Time-Pad ist unknackbar, **solange man es richtig benutzt**. Sobald nur **eine** der drei Bedingungen fällt (Zufall, Länge, Einmaligkeit), hilft alle Mathematik nichts mehr.
"""),
    md(f"""
## Zum Weitermachen

- Die Geschichte von Vernam, Shannons Beweis, das Projekt Venona und die beiden Rätsel stehen im **[Artikel zu Teil 5]({ART5})**.
- Zum Auffrischen: **[Teil 1]({ART5.replace("teil-5", "teil-1")})** (Caesar und Häufigkeitsanalyse, mit [seinem Notebook]({NB1})).
- Weiter geht es mit **[Teil 6]({ART6})**: die Zimmermann-Depesche von 1917, der Unterschied zwischen Code und Chiffre und die ADFGVX.
- Alle Folgen der Reihe: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Der Buchschlüssel stammt aus Heinrich von Kleist,* Michael Kohlhaas *(1810, gemeinfrei, Projekt Gutenberg-DE); die Bigramme sind an Franz Kafkas* Die Verwandlung *(1915, gemeinfrei, de.wikisource.org) gezählt. Alle Nachrichten in diesem Notebook sind erfunden.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
