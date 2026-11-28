"""Baut das deutsche Notebook zu 'Kryptografie, Teil 6' (Spaltentransposition) fuer das edu-lab-Repo.

Aufruf: python tools/build_trasposizione_de.py [repo-root]
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/06-spaltentransposition-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/german_bigrams.json").read_text(encoding="utf-8"))
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["de"]["freq"]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/de/blog/edu/kryptografie-teil-6/?{UTM}"
ART1 = f"https://coinback.page/de/blog/edu/kryptografie-teil-1/?{UTM}"
ART5 = f"https://coinback.page/de/blog/edu/kryptografie-teil-5/?{UTM}"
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


# Die Bigramm-Tabelle (Zaehlung an Kafkas "Die Verwandlung") steht im Notebook, damit es allein auf Colab laeuft.
BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]
FREQ_LITERAL = json.dumps({k: FREQ[k] for k in sorted(FREQ)}, separators=(", ", ": "))

cells = [
    md(f"""
# Spaltentransposition in Python: verschlüsseln, erkennen und knacken

Das ist das Labor zu **[Teil 6 der Kryptografie-Reihe]({ART})** auf CoinBack Edu.
Im Artikel steht die Geschichte der Zimmermann-Depesche (Januar 1917), der Unterschied zwischen *Code* und *Chiffre* und das Rätsel, das du von Hand lösen sollst:
**Löse es zuerst dort**, hier gibt es keine Lösung. In diesem Notebook warten dafür neue Übungen, mit anderen Nachrichten und anderen Schlüsseln.

Die Zimmermann-Depesche reiste in einem **Code**: ganze Wörter, ersetzt durch Zifferngruppen. In der Reihe interessiert uns aber auch die andere Familie von Verfahren, die **die Buchstaben nicht ersetzt, sondern durcheinanderwürfelt**: die Transposition.

Wir machen vier Dinge:

1. die Spaltentransposition in wenigen Funktionen schreiben;
2. an den Häufigkeiten erkennen, ob ein Geheimtext eine Transposition ist;
3. eine Transposition knacken, indem wir alle Spaltenreihenfolgen ausprobieren, und sehen, warum Brute Force irgendwann nicht mehr reicht;
4. ein kleines Codebuch bauen und sehen, wie man die Bedeutung der Gruppen erraten kann.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.
"""),
    md("""
## 1. Die Spaltentransposition

Man wählt ein **Schlüsselwort** (zum Beispiel `HAHN`). Die Nachricht wird zeilenweise unter die Buchstaben des Schlüssels geschrieben, mit so vielen Spalten, wie der Schlüssel Buchstaben hat.
Dann liest man die Spalten **in der alphabetischen Reihenfolge der Schlüsselbuchstaben**: zuerst die Spalte unter dem Buchstaben, der dem A am nächsten ist, dann die nächste, und so weiter.
Kommt ein Buchstabe zweimal vor (die beiden H in `HAHN`), liest man die Spalten von links nach rechts.

Ist die letzte Zeile unvollständig, sind die Spalten links die längeren.

Die Buchstaben bleiben dieselben, nur die **Reihenfolge** ändert sich. Wir beginnen mit den Funktionen: `normalisiere` entfernt Leerzeichen und Satzzeichen, macht alles zu Großbuchstaben und schreibt Umlaute als AE, OE, UE und das ß als SS (so wie im Artikel).
"""),
    code('''
def normalisiere(text):
    """Nur Buchstaben A-Z in Grossschreibung: Umlaute als AE/OE/UE, ß als SS, sonst nichts."""
    text = text.upper().replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS")
    text = text.replace("ẞ", "SS")
    return "".join(c for c in text if "A" <= c <= "Z")

def schluessel_reihenfolge(schluessel):
    """Nummern der Spalten in der Reihenfolge, in der sie gelesen werden.
    Gleiche Buchstaben: zuerst der weiter links stehende."""
    schluessel = normalisiere(schluessel)
    return sorted(range(len(schluessel)), key=lambda i: (schluessel[i], i))

def verschluessele(text, schluessel):
    """Schreibt den Text zeilenweise unter den Schluessel und liest die Spalten in Schluesselreihenfolge."""
    text = normalisiere(text)
    n = len(normalisiere(schluessel))
    return "".join(text[spalte::n] for spalte in schluessel_reihenfolge(schluessel))

def entschluessele_mit_reihenfolge(geheimtext, reihenfolge):
    """Setzt die Spalten wieder zusammen, wenn man die Reihenfolge kennt, in der sie gelesen wurden."""
    n = len(reihenfolge)
    volle_zeilen, rest = divmod(len(geheimtext), n)
    spalten, start = {}, 0
    for spalte in reihenfolge:
        laenge = volle_zeilen + (1 if spalte < rest else 0)  # die linken Spalten sind laenger
        spalten[spalte] = geheimtext[start:start + laenge]
        start += laenge
    return "".join(spalten[c][r] for r in range(volle_zeilen + 1) for c in range(n) if r < len(spalten[c]))

def entschluessele(geheimtext, schluessel):
    return entschluessele_mit_reihenfolge(geheimtext, schluessel_reihenfolge(schluessel))

geheimtext = verschluessele("Ein Telegramm kommt am Abend", "HAHN")
print(geheimtext)
print(entschluessele(geheimtext, "HAHN"))
'''),
    md("""
Das Ergebnis `ILAOAEEERKTBNEMMMNTGMMAD` ist das Beispiel aus dem Artikel. Damit man sieht, was passiert, zeichnen wir das Gitter: der Text in Zeilen, die Spalten in Leseordnung nummeriert.
"""),
    code('''
def zeige_gitter(text, schluessel):
    text, schluessel = normalisiere(text), normalisiere(schluessel)
    n = len(schluessel)
    nummern = {spalte: pos + 1 for pos, spalte in enumerate(schluessel_reihenfolge(schluessel))}
    print("  ".join(schluessel))
    print("  ".join(str(nummern[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(text), n):
        print("  ".join(text[r:r + n]))

zeige_gitter("Ein Telegramm kommt am Abend", "HAHN")
'''),
    md("""
Jetzt du: ändere Nachricht und Schlüssel. Was passiert, wenn der Schlüssel so lang ist wie die Nachricht? Und wenn er nur ein Buchstabe ist?
"""),
    code('''
nachricht = "Der General trifft morgen mit Verstärkung ein"
schluessel = "FUNKE"

geheim = verschluessele(nachricht, schluessel)
print("Geheimtext:     ", geheim)
print("Entschlüsselt:  ", entschluessele(geheim, schluessel))
'''),
    md("""
## 2. Ist es eine Transposition? Das verraten die Häufigkeiten

In Teil 1 haben wir Caesar durch Zählen der Buchstaben geknackt: Jeder Buchstabe wurde ersetzt, also verschob sich das Häufigkeitsbild.
Die Transposition macht das Gegenteil: **Die Buchstaben sind die des Originals**, also bleiben die Häufigkeiten genau die des Deutschen.
Das ist ein wertvoller Hinweis: Hat ein Geheimtext die Häufigkeiten eines deutschen Textes, ist aber unlesbar, wurden die Buchstaben wahrscheinlich nur durcheinandergewürfelt.

Wir vergleichen drei Texte: das Original, denselben Text transponiert und denselben Text mit Caesar verschlüsselt. Als Maß nehmen wir das Chi-Quadrat aus Teil 1: Je kleiner es ist, desto mehr hat der Text die Häufigkeiten des Deutschen.
"""),
    code(f'''
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Buchstabenhäufigkeiten des Deutschen in Prozent (gezählt an fünf deutschen Wikipedia-Artikeln, siehe tools/letter_frequencies.json)
DEUTSCH = {FREQ_LITERAL}

def haeufigkeiten(text):
    buchstaben = normalisiere(text)
    zaehler = Counter(buchstaben)
    return [100 * zaehler[b] / len(buchstaben) for b in ALPHABET]

def chi_quadrat(text):
    return sum((o - DEUTSCH[b]) ** 2 / DEUTSCH[b] for o, b in zip(haeufigkeiten(text), ALPHABET))

def vokalanteil(text):
    buchstaben = normalisiere(text)
    return 100 * sum(c in "AEIOU" for c in buchstaben) / len(buchstaben)

def caesar(text, schluessel):
    return "".join(chr((ord(c) - 65 + schluessel) % 26 + 65) for c in normalisiere(text))

original = ("Herr Kommandant, wir haben heute Nacht eine lange Nachricht der feindlichen Funkstation aufgefangen. "
            "Der Text spricht von Schiffen, die im Morgengrauen den Hafen verlassen, und von Truppen auf dem Marsch zur Grenze. "
            "Wir bitten um Anweisungen, bevor der Feind die Frequenz wechselt.")

proben = {{
    "im Klartext": normalisiere(original),
    "transponiert (Schlüssel DAMPFBOOT)": verschluessele(original, "DAMPFBOOT"),
    "Caesar (Schlüssel 3)": caesar(original, 3),
}}

print(f"{{'Text':36}} {{'Chi-Quadrat':>11}} {{'Vokale %':>9}}")
for name, text in proben.items():
    print(f"{{name:36}} {{chi_quadrat(text):11.1f}} {{vokalanteil(text):9.1f}}")
'''),
    md("""
Der transponierte Text hat **genau** die Häufigkeiten des Originals (dieselben Buchstaben, dieselbe Anzahl), der Caesar-Text nicht: Sein Chi-Quadrat ist viel höher.
Auch der **Vokalanteil** bestätigt es: Im Deutschen liegt er bei etwa 36 %, und die Transposition rührt ihn nicht an, während Caesar ihn verschiebt (die Vokale werden zu anderen Buchstaben).
Das ist ein klassischer Test der Kryptoanalytiker: zählen, wie viele Buchstaben Vokale sind, um zu erkennen, welche Art von Chiffre man vor sich hat.

Aber Vorsicht: Es ist ein Hinweis, kein Beweis. Bei sehr wenig Text schwanken die Häufigkeiten stark, und eine Chiffre, die Transposition und Ersetzung verbindet, verwischt beide Spuren.
"""),
    code('''
import matplotlib.pyplot as plt

fig, achsen = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
for achse, (name, text), farbe in zip(achsen, proben.items(), ["#c9a227", "#444", "#888"]):
    achse.bar(list(ALPHABET), haeufigkeiten(text), color=farbe)
    achse.set_title(name + " (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
## 3. Brute Force: alle Spaltenreihenfolgen ausprobieren

Wissen wir (oder ahnen wir), wie viele Spalten es gibt, bleibt nur, **alle möglichen Reihenfolgen** auszuprobieren. Bei *n* Spalten sind es *n!* (Fakultät: 1·2·3·…·*n*).
Um die richtige Reihenfolge zu erkennen, brauchen wir einen automatischen Richter. Wir nehmen **Bigramme**, also Paare aufeinanderfolgender Buchstaben: Im Deutschen sind `ER`, `EN`, `CH`, `TE` sehr häufig, `QX` oder `ZK` kommen praktisch nie vor.
Wir haben die Bigramme von Kafkas *Die Verwandlung* gezählt (rund hunderttausend Buchstaben): Jeder Kandidat bekommt eine Punktzahl, indem wir die Logarithmen der Wahrscheinlichkeiten aller Paare addieren (mit +1 bei jedem Paar, damit nie gesehene Paare nicht alles auf null setzen). Je höher die Punktzahl, desto deutscher „klingt“ der Text.
"""),
    code(f'''
import math

# Zählung der Buchstabenpaare in Franz Kafka, Die Verwandlung (1915), de.wikisource.org (gemeinfrei); rund 82 Tausend Paare.
BIGRAMME = {BIGRAM_LITERAL}
GESAMT = {BIGRAM_TOTAL}

def punktzahl(text):
    """Summe der Log-Wahrscheinlichkeiten der Bigramme (mit +1 auf allen 676 möglichen Paaren)."""
    return sum(math.log((BIGRAMME.get(text[i:i + 2], 0) + 1) / (GESAMT + 676))
               for i in range(len(text) - 1))

for probe in ["DIEFUNKSTATIONMELDET", "IDEUFIKNOSTNATMOENDLE", "QXZKWJVBNMPLTRSQXZ"]:
    print(f"{{probe:24}} {{punktzahl(probe):8.1f}}")
'''),
    md("""
Jetzt eine abgefangene Nachricht, die **nicht** die aus dem Artikel ist: Sie ist von uns, der Schlüssel hat sechs Buchstaben, also gibt es 6! = 720 mögliche Reihenfolgen. Wir probieren alle aus und behalten die fünf besten.
"""),
    code('''
from itertools import permutations

abgefangen = verschluessele("Die Funkstation wiederholt die Nachricht jede Nacht kurz vor Tagesanbruch", "KABELN")
print(abgefangen, len(abgefangen), "Buchstaben")

kandidaten = []
for reihenfolge in permutations(range(6)):
    text = entschluessele_mit_reihenfolge(abgefangen, list(reihenfolge))
    kandidaten.append((punktzahl(text), reihenfolge, text))
kandidaten.sort(reverse=True)

print(len(kandidaten), "Reihenfolgen ausprobiert")
for p, reihenfolge, text in kandidaten[:5]:
    print(f"{p:8.1f}  {reihenfolge}  {text}")
'''),
    md("""
Der Erste in der Rangliste ist die richtige Nachricht, und man liest sie sofort. Die anderen Kandidaten sind Beinahe-Deutsch: Die Buchstaben sind alle da, aber die Silben sind zerrissen.

Mit 6 Spalten funktioniert das. Und mit 8, 10, 15?
"""),
    code('''
from math import factorial

def tausender(zahl):
    """1234567 -> '1.234.567' (deutsche Schreibweise)."""
    return f"{zahl:,.0f}".replace(",", ".")

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} Spalten: {tausender(factorial(n)):>27} Reihenfolgen")

# Wie lange würde dieser Computer brauchen? Wir messen die Geschwindigkeit an den 720 Reihenfolgen von eben.
import time
anfang = time.perf_counter()
for reihenfolge in permutations(range(6)):
    punktzahl(entschluessele_mit_reihenfolge(abgefangen, list(reihenfolge)))
pro_sekunde = 720 / (time.perf_counter() - anfang)
print(f"\\nEtwa {tausender(pro_sekunde)} Kandidaten pro Sekunde.")
print(f"15 Spalten: etwa {tausender(factorial(15) / pro_sekunde / 3600 / 24 / 365)} Jahre Rechenzeit.")
'''),
    md("""
Bei 10 Spalten sind es schon 3,6 Millionen Reihenfolgen, bei 15 über tausend Milliarden. Brute Force hört auf.

Es gibt aber einen anderen Weg, den die Kryptoanalytiker früher mit Papier und Schere gingen: **die Spalten Stück für Stück ordnen** und jeden Zug behalten, der den Text verbessert.
Das Programm macht dasselbe: Es beginnt mit einer zufälligen Reihenfolge, nimmt eine Spalte heraus und setzt sie an anderer Stelle wieder ein, **behält den Zug nur, wenn die Punktzahl steigt**, und wiederholt das, bis kein Zug mehr hilft (das heißt *Hill Climbing*, Bergsteigen).
Es kann auf einer „fast richtigen“ Reihenfolge hängen bleiben, deshalb startet man es mehrmals von zufälligen Anfangspunkten aus (*Neustarts*). Der feste Startwert des Zufallsgenerators macht das Ergebnis wiederholbar.

Die Nachricht unten hat über 200 Buchstaben und einen Schlüssel mit 9: 9! = 362 880 Reihenfolgen, wir probieren aber nur einen Bruchteil davon.
"""),
    code('''
import random

lang = verschluessele(original, "DAMPFBOOT")
n = 9

def steige(geheimtext, n, zufall):
    """Ein Aufstieg: eine Spalte herausnehmen und woanders einsetzen, den Zug behalten, wenn die Punktzahl steigt."""
    reihenfolge = list(range(n))
    zufall.shuffle(reihenfolge)
    beste = punktzahl(entschluessele_mit_reihenfolge(geheimtext, reihenfolge))
    verbessert = True
    while verbessert:
        verbessert = False
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                versuch = reihenfolge[:]
                versuch.insert(j, versuch.pop(i))   # Spalte i an die Stelle j schieben
                p = punktzahl(entschluessele_mit_reihenfolge(geheimtext, versuch))
                if p > beste:
                    beste, reihenfolge, verbessert = p, versuch, True
    return beste, reihenfolge

zufall = random.Random(42)  # fester Startwert: bei jedem Lauf dasselbe Ergebnis
bestes_gesamt = (float("-inf"), None)
for neustart in range(1, 61):
    p, reihenfolge = steige(lang, n, zufall)
    if p > bestes_gesamt[0]:
        bestes_gesamt = (p, reihenfolge)
        print(f"Neustart {neustart:2}: Punktzahl {p:8.1f}  {entschluessele_mit_reihenfolge(lang, reihenfolge)[:60]}...")

p, reihenfolge = bestes_gesamt
print()
print(entschluessele_mit_reihenfolge(lang, reihenfolge))
print("Richtige Reihenfolge?", reihenfolge == schluessel_reihenfolge("DAMPFBOOT"))
'''),
    md("""
Manche Aufstiege enden in einer Reihenfolge, die nur halb Sinn ergibt (einzelne Textstücke stimmen, aber Spalten stehen an falschen Stellen); andere kommen ganz nach oben. Deshalb braucht man Neustarts: Unter vielen billigen Versuchen kommt einer ans Ziel.

Das Verfahren kennt kein Deutsch: Es kennt nur die Buchstabenpaare. Das genügt, wenn die Nachricht lang genug ist. Bei kurzen Nachrichten verwirrt sich der Richter, und bei einer **doppelten Transposition** (man transponiert zweimal, mit zwei Schlüsseln) wird das Problem viel schwerer.
"""),
    md("""
## 4. Code oder Chiffre?

Bisher haben wir mit **Buchstaben** gearbeitet. Die Zimmermann-Depesche war anders: Sie war in einem **Code** geschrieben, einem Buch, in dem jedem Wort (oder jeder Wendung) eine Zifferngruppe entspricht.
Wer schrieb, suchte das Wort im Buch und schrieb die Nummer ab; wer empfing, machte das Gegenteil. Bleibt das Buch geheim, wirken die Zahlen sinnlos.

Wir bauen ein **erfundenes** Mini-Buch (ohne Bezug zu den echten Büchern von damals): eine Liste zum Verschlüsseln, eine zum Entschlüsseln.
"""),
    code('''
import random

WOERTER = ["STOP", "KOMMEN", "GEHEN", "SOLDATEN", "SCHIFFE", "NACHSCHUB", "BAHNHOF", "BRUECKE",
           "NORD", "SUED", "MORGEN", "HEUTENACHT", "HAFEN", "STADT", "ANGRIFF", "WARTEN",
           "BESTAETIGEN", "BEFEHL", "DRINGEND", "GEHEIM", "ABTEILUNG", "NACHRICHT"]

zufall = random.Random(1917)
gruppen = zufall.sample(range(1000, 10000), len(WOERTER))   # eine Gruppe aus 4 Ziffern pro Wort
CODE = dict(zip(WOERTER, gruppen))                          # Wort -> Gruppe (zum Verschlüsseln)
BUCH_UMGEKEHRT = {g: w for w, g in CODE.items()}            # Gruppe -> Wort (zum Entschlüsseln)

def kodiere(satz):
    return " ".join(str(CODE[wort]) for wort in satz.split())

def dekodiere(text):
    return " ".join(BUCH_UMGEKEHRT[int(g)] for g in text.split())

signal = kodiere("SCHIFFE KOMMEN HAFEN MORGEN STOP")
print(signal)
print(dekodiere(signal))
'''),
    md("""
Ein Code hat einen großen Vorteil: Er ist kurz und schnell zu benutzen. Er hat aber zwei Schwachstellen:

- **Er ändert sich nie**: Dasselbe Wort ist immer dieselbe Gruppe, also lernt man mit jeder abgefangenen Nachricht mehr;
- **Er enthält nicht alle Wörter**: Ein fehlender Name muss in Stücken geschrieben werden, Buchstabe für Buchstabe (oder in Buchstabenpaaren), mit besonderen Gruppen.

Der zweite Punkt war genau das, was bei der Depesche geschah: Im Codebuch für die Strecke nach Mexiko fehlte das Wort *Arizona*, und es wurde mit vier Gruppen geschrieben, eine für jedes Stück des Namens (*Texas* brauchte dagegen zwei).
Machen wir das auch, mit einer erfundenen Tabelle von Buchstabenpaaren.
"""),
    code('''
BUCHSTABEN = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
zufall = random.Random(7)
einzeln = zufall.sample(range(100, 1000), 26)                  # 3 Ziffern, alle verschieden
paare = zufall.sample(range(10000, 100000), 26 * 26)           # 5 Ziffern, alle verschieden
STUECKE = {a: einzeln[i] for i, a in enumerate(BUCHSTABEN)}    # einzelner Buchstabe
STUECKE.update({a + b: paare[i * 26 + j] for i, a in enumerate(BUCHSTABEN) for j, b in enumerate(BUCHSTABEN)})  # Buchstabenpaar
UMGEKEHRT = {g: s for s, g in STUECKE.items()}

def zerlege(name):
    """Schneidet den Namen in Buchstabenpaare; ein übrig bleibender Buchstabe steht allein."""
    name = normalisiere(name)
    return [name[i:i + 2] for i in range(0, len(name), 2)]

def schreibe_in_stuecken(name):
    return [STUECKE[s] for s in zerlege(name)]

stuecke = schreibe_in_stuecken("Kopenhagen")
print(zerlege("Kopenhagen"), "->", stuecke)
print("Rekonstruiert:", "".join(UMGEKEHRT[g] for g in stuecke))
'''),
    md("""
Der Name kostet jetzt fünf Gruppen, und diese Gruppen sind selten: Wer die Nachrichten abfängt, bemerkt sie sofort, denn sie stehen dort, wo sonst ein „normales“ Wort steht.

### Wie man die Bedeutung einer Gruppe errät

Ein Code wird geknackt wie ein Puzzle: mit **Häufigkeiten** und **Zusammenhang**. Wir simulieren 30 abgefangene Kurznachrichten mit festem Aufbau (Subjekt, Handlung, Ort, Zeit, und am Ende STOP). Das Buch kennen wir nicht: Wir sehen nur die Zahlen.
"""),
    code('''
zufall = random.Random(30)
subjekte = ["SOLDATEN", "SCHIFFE", "NACHSCHUB", "ABTEILUNG"]
handlungen = ["KOMMEN", "GEHEN", "WARTEN"]
orte = ["HAFEN", "STADT", "BRUECKE", "BAHNHOF"]
zeiten = ["MORGEN", "HEUTENACHT"]

nachrichten = []
for _ in range(30):
    satz = [zufall.choice(subjekte), zufall.choice(handlungen), zufall.choice(orte), zufall.choice(zeiten), "STOP"]
    nachrichten.append(kodiere(" ".join(satz)).split())     # Liste von Gruppen

for m in nachrichten[:5]:
    print(" ".join(map(str, m)))
print("...")
'''),
    code('''
alle = Counter(g for m in nachrichten for g in m)
print("Häufigste Gruppen:")
for gruppe, mal in alle.most_common(5):
    print(f"  {gruppe}: {mal} Mal")

am_ende = Counter(m[-1] for m in nachrichten)
print("\\nLetzte Gruppe jeder Nachricht:", dict(am_ende))
print("Erste Gruppe:", Counter(m[0] for m in nachrichten).most_common(4))
'''),
    md("""
Eine einzige Gruppe kommt 30 Mal vor, genau einmal pro Nachricht, und immer **am Ende**: Das ist ein Satzzeichen, mit ziemlicher Sicherheit STOP.
Genauso sind die vier Gruppen am Anfang der Nachrichten die Subjekte, und die darauf folgenden sind die Verben. Je mehr Nachrichten ankommen, desto mehr vom Buch lässt sich rekonstruieren.
Prüfen wir, ob unsere Vermutung stimmt (wir haben das Buch ja).
"""),
    code('''
vermutung = am_ende.most_common(1)[0][0]
print("Vermutung: Die Gruppe", vermutung, "bedeutet", BUCH_UMGEKEHRT[int(vermutung)])
'''),
    md("""
Das ist der Kernunterschied:

| | Code | Chiffre |
|---|---|---|
| Was es ersetzt | ganze Wörter, mit Zifferngruppen | Buchstaben oder das Durcheinanderwürfeln von Buchstaben |
| Man braucht | ein Buch (das geheime „Wörterbuch“) | eine Regel und einen Schlüssel |
| Man knackt es mit | Häufigkeiten der Gruppen und Zusammenhang, um das Buch zu rekonstruieren | Buchstabenhäufigkeiten, Bigramme, Ausprobieren von Schlüsseln |
| Schwachstelle | viel Verkehr = Buch entdeckt; fehlende Wörter müssen in Stücken geschrieben werden | kurze Schlüssel oder lange Nachrichten |

In der echten Geschichte treffen sich beide Systeme: Einen Code kann man härter machen, indem man den Zahlen danach einen geheimen Schlüssel hinzuaddiert, und einen transponierten Text kann man durch eine zweite Verschlüsselungsrunde schicken.
"""),
    md(f"""
## Zum Weitermachen

- Die ganze Geschichte der Depesche, die Spaltentransposition und das Rätsel stehen im **[Artikel zu Teil 6]({ART})**.
- Zum Auffrischen: **[Teil 1]({ART1})** (Caesar und Häufigkeitsanalyse, mit [seinem Notebook]({NB1})) und **[Teil 5]({ART5})**.
- In Teil 7 kommt Enigma.
- Alle Folgen der Reihe: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Buchstabenhäufigkeiten sind Näherungswerte; die Bigramme sind an Franz Kafkas* Die Verwandlung *(1915, gemeinfrei, de.wikisource.org) gezählt. Die Codebücher in diesem Notebook sind erfunden.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
