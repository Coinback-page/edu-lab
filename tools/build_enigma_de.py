"""Build the German notebook for 'Kryptografie, Teil 7' (die Enigma-Maschine) for the edu-lab repo.

Usage: python tools/build_enigma_de.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of every code cell in one
namespace (same approach as run_notebook_de.py) to check that every cell and every assert runs;
with --keep-outputs the executed copy (with outputs) replaces the clean file.
"""
import base64
import contextlib
import io
import json
import sys
import traceback
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/07-enigma-maschine-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/de/blog/edu/kryptografie-teil-7/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"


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


cells = [
    md(f"""
# Die Enigma-Maschine in Python: Walzen drehen und ihre Schwäche nutzen

Das ist das Labor zu **[Teil 7 der Kryptografie-Reihe]({ART})** auf CoinBack Edu.
Im Artikel stehen die Geschichte der Walzenmaschinen, der Enigma und der Kryptografen, die sie lasen, und das Rätsel, das du von Hand lösen sollst:
**Löse es zuerst dort**, hier gibt es keine Lösung. In diesem Notebook warten dafür neue Übungen, mit anderen Nachrichten und anderen Schlüsseln.

Die Idee der Enigma ist, dass das Ersetzungsalphabet **sich bei jedem Buchstaben ändert**, sodass die Buchstabenhäufigkeiten eingeebnet werden (in den Teilen 3 und 4 haben wir gesehen, wie man eine Chiffre knackt, die sie erhält). Aber die Maschine hat eine Schwäche, die in ihrem Bau steckt: **Ein Buchstabe wird nie als er selbst verschlüsselt.** Darauf stützte sich die Arbeit der Entzifferer.

Wir machen vier Dinge:

1. eine kleine Enigma I bauen (Walzen, Umkehrwalze, Ringe, Stecker, Weiterschalten der Walzen) und mit bekannten Ergebnissen prüfen;
2. experimentieren: dieselbe Taste oft drücken, mit derselben Maschine ver- und entschlüsseln, Buchstaben zählen;
3. die Suche nach dem **wahrscheinlichen Wort** (englisch *crib*) schreiben und auf eine neue Nachricht anwenden;
4. (freiwillig) alle 17.576 Grundstellungen der Walzen durchprobieren und sehen, wie lange ein Computer dafür braucht.

Eine Zelle führst du aus, indem du sie anklickst und **Umschalt + Eingabe** drückst. Du kannst jede Zeile ändern, du machst nichts kaputt.
"""),
    md("""
## 1. Die Teile der Maschine

Die Enigma I (die Version des deutschen Heeres) hat:

- eine **Tastatur** und ein **Steckerbrett**, das einige Buchstaben vor und nach den Walzen paarweise vertauscht;
- **drei Walzen**, ausgewählt aus fünf (I, II, III, IV, V). Jede Walze ist eine Scheibe mit 26 Kontakten vorn und 26 hinten, durch Drähte in durcheinandergewürfelter Ordnung verbunden: eine feste Ersetzung der 26 Buchstaben;
- eine **Umkehrwalze** (hier das Modell B), die den Strom durch dieselben drei Walzen auf einem anderen Weg zurückschickt. Sie verbindet die Buchstaben **paarweise**;
- den **Ring** jeder Walze, der die Verdrahtung gegenüber den aufgedruckten Buchstaben verschiebt, und die **Grundstellung**, die man in den drei Fensterchen sieht.

Jede Walze hat eine **Kerbe**: Wenn sie an der Kerbe vorbeikommt, schaltet sie die Walze links von ihr um eins weiter. Die Verdrahtungen sind die historischen und öffentlich bekannt: Die Sicherheit lag im Tagesschlüssel (Reihenfolge der Walzen, Ringe, Stellungen, Stecker), nicht im Geheimnis der Maschine.

Wir beginnen mit den Daten. Damit im Code keine „magischen“ Zahlen stehen, geben wir den Konstanten Namen: `ORD_A` ist der Zahlencode des Buchstabens A, `ANZAHL_BUCHSTABEN` die Zahl der Buchstaben im Alphabet.
"""),
    code('''
ORD_A = ord("A")      # Zahlencode von "A": zieht man ihn ab, wird A zu 0, B zu 1, ... Z zu 25
ANZAHL_BUCHSTABEN = 26   # Buchstaben des Alphabets, das die Enigma benutzt (keine Umlaute, keine Leerzeichen)
ANZAHL_WALZEN = 3     # Walzen in der Maschine: linke, mittlere, rechte
LINKS, MITTE, RECHTS = 0, 1, 2   # Indizes der drei Walzen in den Listen

# Historische Verdrahtungen der Walzen I-V der Enigma I: Der Buchstabe an Position k ist der, in den der k-te Buchstabe übergeht
VERDRAHTUNG = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Buchstabe im Fensterchen, bei dem die Walze die links von ihr stehende weiterschaltet
KERBEN = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Umkehrwalze B: 13 Buchstabenpaare, jeder Buchstabe ist immer mit einem anderen verbunden
UMKEHRWALZE_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# Für den Rückweg des Stroms braucht man die umgekehrte Verdrahtung: an welcher Position steht ein bestimmter Buchstabe
VERDRAHTUNG_UMGEKEHRT = {
    name: [draht.index(chr(ORD_A + k)) for k in range(ANZAHL_BUCHSTABEN)]
    for name, draht in VERDRAHTUNG.items()
}

def normalisiere(text):
    """Nur Großbuchstaben A-Z: Umlaute als AE/OE/UE, ß als SS, keine Leerzeichen oder Satzzeichen (wie man es damals tat)."""
    # Umlaute und ß werden ausgeschrieben, damit sie nicht einfach verschwinden
    text = text.upper().replace("Ä", "AE").replace("Ö", "OE").replace("Ü", "UE").replace("ß", "SS")
    # nur Zeichen zwischen A und Z behalten: Leerzeichen und Satzzeichen fallen weg
    return "".join(c for c in text if "A" <= c <= "Z")

def in_gruppen(text, groesse=5):
    """Schreibt den Text in Fünfergruppen, wie in Funksprüchen."""
    # range mit Schrittweite `groesse` springt in Fünferschritten: jeder Sprung ist der Anfang einer Gruppe
    return " ".join(text[i:i + groesse] for i in range(0, len(text), groesse))

print("Verfügbare Walzen:", ", ".join(VERDRAHTUNG))
print("Umkehrwalze B verbindet A mit", UMKEHRWALZE_B[0], "und", UMKEHRWALZE_B[0], "mit", UMKEHRWALZE_B[ord(UMKEHRWALZE_B[0]) - ORD_A])
'''),
    md("""
## 2. Das Weiterschalten der Walzen

Vor dem Verschlüsseln **jedes** Buchstabens schalten die Walzen weiter. Die Regel ist wie bei einem Kilometerzähler, mit einer Besonderheit:

- die **rechte** Walze schaltet immer weiter;
- die **mittlere** schaltet weiter, wenn die rechte gerade ihre Kerbe verlässt, **oder** wenn sie selbst auf ihrer Kerbe steht;
- die **linke** schaltet nur weiter, wenn die mittlere auf ihrer Kerbe steht.

Die letzte Bedingung führt zum **Doppelschritt** (*double stepping*): Kommt die mittlere Walze auf ihre Kerbe, nimmt sie beim nächsten Tastendruck die linke mit und **schaltet gleichzeitig selbst weiter**, sodass sich die mittlere bei zwei Tastendrücken hintereinander bewegt. Das ist ein mechanischer Fehler, aber die historische Maschine hatte ihn, und ohne ihn bekämen wir nicht dieselben Geheimtexte.
"""),
    code('''
def weiterschalten(stellungen, walzen):
    """Schaltet die Walzen um einen Schritt weiter und gibt die neuen Stellungen zurück (Liste aus drei Zahlen 0-25)."""
    links, mitte, rechts = stellungen
    # Nummern der Kerben der mittleren und der rechten Walze (A = 0, ..., Z = 25)
    kerbe_mitte = ord(KERBEN[walzen[MITTE]]) - ORD_A
    kerbe_rechts = ord(KERBEN[walzen[RECHTS]]) - ORD_A
    mitte_auf_kerbe = (mitte == kerbe_mitte)
    # die mittlere schaltet weiter, wenn die rechte sie mitnimmt oder wenn sie selbst auf der Kerbe steht (Doppelschritt)
    mitte_schaltet = (rechts == kerbe_rechts) or mitte_auf_kerbe
    # die linke wird nur von der mittleren mitgenommen, die auf der Kerbe steht
    links_schaltet = mitte_auf_kerbe
    return [
        (links + links_schaltet) % ANZAHL_BUCHSTABEN,
        (mitte + mitte_schaltet) % ANZAHL_BUCHSTABEN,
        (rechts + 1) % ANZAHL_BUCHSTABEN,              # die rechte schaltet immer weiter
    ]

def fensterchen(stellungen):
    """Macht aus [0, 3, 14] die Anzeige der drei Fensterchen: 'ADO'."""
    return "".join(chr(ORD_A + p) for p in stellungen)

def zahlen(buchstaben):
    """Macht aus 'ADO' die Liste [0, 3, 14]."""
    return [ord(c) - ORD_A for c in buchstaben]
'''),
    md("""
## 3. Der Weg des Signals und die Funktion `enigma`

Für jeden Buchstaben:

1. die Walzen schalten weiter;
2. der Buchstabe geht durchs Steckerbrett (ist er verbunden, wird er vertauscht);
3. er durchläuft die drei Walzen von rechts nach links;
4. er geht in die Umkehrwalze, die ihn in einen anderen verwandelt;
5. er durchläuft die drei Walzen von links nach rechts, auf dem umgekehrten Weg;
6. er geht noch einmal durchs Steckerbrett, und das Lämpchen leuchtet.

Der Ring verschiebt die Verdrahtung gegenüber dem Buchstaben im Fensterchen: Steht eine Walze in Stellung `p` mit Ring `a`, ist die Verdrahtung um `p - a` gedreht. Das sieht man in der Funktion `walze_durchlaufen`.
"""),
    code('''
def walze_durchlaufen(buchstabe, walze, stellung, ring, hinweg):
    """Schickt eine Zahl 0-25 durch eine Walze, auf dem Hinweg (zur Umkehrwalze) oder auf dem Rückweg."""
    verschiebung = stellung - ring     # um wie viel die Verdrahtung gegenüber dem festen Eingang gedreht ist
    # man geht mit dem verschobenen Buchstaben in die Verdrahtung hinein...
    eingang = (buchstabe + verschiebung) % ANZAHL_BUCHSTABEN
    if hinweg:
        ausgang = ord(VERDRAHTUNG[walze][eingang]) - ORD_A       # auf dem Hinweg liest man die Verdrahtung
    else:
        ausgang = VERDRAHTUNG_UMGEKEHRT[walze][eingang]          # auf dem Rückweg liest man die umgekehrte Verdrahtung
    # ...und zieht am Ausgang die Verschiebung wieder ab
    return (ausgang - verschiebung) % ANZAHL_BUCHSTABEN

def stecker_tabelle(stecker):
    """Aus 'OZ XA PU' ein Wörterbuch der Vertauschungen {'O':'Z', 'Z':'O', ...}; nicht verbundene Buchstaben bleiben sie selbst."""
    tausch = {}
    for paar in stecker.split():       # split() trennt die durch Leerzeichen geschriebenen Paare
        a, b = paar
        tausch[a], tausch[b] = b, a       # die Vertauschung gilt in beide Richtungen
    return tausch

def enigma(text, walzen, ringe, stellungen, stecker=""):
    """Verschlüsselt (oder entschlüsselt: es ist dieselbe Operation) einen Text mit einer Enigma I.

    walzen:     Reihenfolge von links nach rechts, zum Beispiel ("I", "II", "III")
    ringe:      Buchstaben der Ringe von links nach rechts, zum Beispiel "AAA"
    stellungen: Anfangsbuchstaben der Fensterchen, zum Beispiel "AAA"
    stecker:    vertauschte Buchstabenpaare, zum Beispiel "AB CD EF"
    """
    tausch = stecker_tabelle(stecker)
    ringe_num = zahlen(ringe)           # die Ringe als Zahlen 0-25
    pos = zahlen(stellungen)            # die aktuellen Stellungen als Zahlen 0-25
    ergebnis = []
    for buchstabe in normalisiere(text):
        pos = weiterschalten(pos, walzen)                    # 1. erst schalten die Walzen weiter, dann fließt der Strom
        buchstabe = tausch.get(buchstabe, buchstabe)         # 2. Steckerbrett (Hinweg)
        n = ord(buchstabe) - ORD_A
        for i in (RECHTS, MITTE, LINKS):                     # 3. Hinweg: von rechts nach links
            n = walze_durchlaufen(n, walzen[i], pos[i], ringe_num[i], hinweg=True)
        n = ord(UMKEHRWALZE_B[n]) - ORD_A                    # 4. Umkehrwalze
        for i in (LINKS, MITTE, RECHTS):                     # 5. Rückweg: von links nach rechts
            n = walze_durchlaufen(n, walzen[i], pos[i], ringe_num[i], hinweg=False)
        buchstabe = chr(ORD_A + n)
        ergebnis.append(tausch.get(buchstabe, buchstabe))    # 6. Steckerbrett (Rückweg)
    return "".join(ergebnis)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Prüfen wir, ob es wirklich die Enigma ist

Es reicht nicht, dass es „funktioniert“: Eine Maschine, die in einem einzigen Draht falsch ist, liefert andere Texte als das Original. Wir vergleichen mit veröffentlichten Ergebnissen, als **Tests**: Stimmt auch nur einer nicht, stoppt `assert` die Zelle mit einem Fehler.

- mit den Walzen I-II-III, Ringen `AAA`, Stellung `AAA` ergeben fünf Tastendrücke auf A `BDZGO`;
- mit den Ringen `BBB` ergeben sie `EWTYX`;
- die Folge der Fensterchen (Walzen III-II-I, ab `ADO`) zeigt den Doppelschritt: `ADP ADQ AER BFS BFT BFU`. Beachte den Sprung von `ADQ` auf `AER` und dann von `AER` auf `BFS`, wo sich die mittlere Walze zweimal hintereinander bewegt.
"""),
    code('''
# Test 1 und 2: die zwei bekannten Ergebnisse, mit den Ringen AAA und BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Test 3: die Folge der Fensterchen mit dem Doppelschritt
walzen_probe = ("III", "II", "I")           # links III, Mitte II, rechts I
pos = zahlen("ADO")                          # wir starten bei ADO und drücken sechs Tasten
folge = []
for _ in range(6):
    pos = weiterschalten(pos, walzen_probe)  # ein Tastendruck = ein Schritt
    folge.append(fensterchen(pos))
print("Fensterchen:", " ".join(folge))
assert folge == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("Alle Tests bestanden.")
'''),
    md("""
## 4. Experimente

### 4.1 Dieselbe Taste, oft gedrückt

Bei einer einfachen Ersetzung (Caesar, Teil 1) ergibt derselbe Buchstabe immer denselben Buchstaben. Hier nicht: Bei jedem Tastendruck ändert sich das Alphabet. Wir drücken 10.000-mal die Taste `A` und zählen, was aufleuchtet.
"""),
    code('''
from collections import Counter

DRUECKE = 10_000                  # wie oft wir dieselbe Taste drücken
schluessel = dict(walzen=("II", "I", "V"), ringe="FQM", stellungen="DKT", stecker="AB CD")

# dieselbe Taste "A" wiederholt: "A" * DRUECKE ist eine Zeichenkette aus DRUECKE Buchstaben A
ausgaben = enigma("A" * DRUECKE, **schluessel)
zaehlung = Counter(ausgaben)         # wie oft jeder Buchstabe herauskam

print("Verschiedene Buchstaben:", len(zaehlung))
print("Wie oft das A herauskam:", zaehlung["A"])
print("Seltenster / häufigster:", min(zaehlung.values()), "/", max(zaehlung.values()))
print("Wären alle gleich häufig, kämen etwa", DRUECKE // (ANZAHL_BUCHSTABEN - 1), "auf jeden (die anderen 25 Buchstaben)")
assert zaehlung["A"] == 0           # das A kommt nie heraus: Ein Buchstabe wird nie als er selbst verschlüsselt
'''),
    code('''
import matplotlib.pyplot as plt

# ein Histogramm mit den 26 Buchstaben: der Balken des A ist null hoch, die anderen sind fast gleich hoch
buchstaben = [chr(ORD_A + k) for k in range(ANZAHL_BUCHSTABEN)]
plt.figure(figsize=(9, 3))
plt.bar(buchstaben, [zaehlung[c] for c in buchstaben], color="#888")
plt.title(f"Was aufleuchtet, wenn man {DRUECKE}-mal die Taste A drückt")
plt.ylabel("Anzahl")
plt.show()
'''),
    md("""
Die anderen 25 Buchstaben kommen fast gleich häufig vor: **Die Häufigkeiten sind eingeebnet**, und die Häufigkeitsanalyse (Teile 1, 3 und 4) hilft hier nicht. Aber ein Balken ist null: das `A`.

### 4.2 Verschlüsseln und entschlüsseln: dieselbe Maschine

Die Umkehrwalze macht die Maschine **wechselseitig**: Wird mit einer bestimmten Einstellung der Buchstabe `X` zu `Y`, wird mit derselben Einstellung `Y` zu `X`. Zum Entschlüsseln genügt es deshalb, dieselben Einstellungen wieder zu setzen und den Geheimtext einzutippen.
"""),
    code('''
nachricht = "Morgenbericht: alles ruhig, keine Bewegung"
schluessel = dict(walzen=("V", "III", "II"), ringe="KAW", stellungen="MEZ", stecker="AF BG CS DX EK")

geheim = enigma(nachricht, **schluessel)
entschluesselt = enigma(geheim, **schluessel)           # dieselbe Maschine, derselbe Schlüssel, man tippt den Geheimtext ein

print("Nachricht:     ", in_gruppen(normalisiere(nachricht)))
print("Geheimtext:    ", in_gruppen(geheim))
print("Entschlüsselt: ", in_gruppen(entschluesselt))
assert entschluesselt == normalisiere(nachricht)       # wir bekommen die Nachricht zurück
'''),
    md("""
### 4.3 Nie er selbst, bei 10.000 zufälligen Buchstaben

Um sicher zu sein, dass es nicht am Zufall dieses einen Schlüssels liegt, wählen wir **zufällige Schlüssel** (Reihenfolge der Walzen, Ringe, Stellungen und 10 Stecker) und zufällige Buchstaben und zählen, wie oft der verschlüsselte Buchstabe mit dem ursprünglichen übereinstimmt. Der Zufallsgenerator hat einen festen Startwert, sodass immer dasselbe herauskommt.
"""),
    code('''
import random

generator = random.Random(2026)     # fester Startwert: bei jeder Ausführung dieselben Zufallszahlen
ANZAHL_STECKER = 10                 # die deutschen Vorschriften sahen 10 Kabel vor

def zufallsschluessel():
    """Ein zufälliger Schlüssel für die Enigma I: Walzen, Ringe, Stellungen und 10 Stecker."""
    alphabet = [chr(ORD_A + k) for k in range(ANZAHL_BUCHSTABEN)]
    gemischt = alphabet[:]
    generator.shuffle(gemischt)      # Alphabet in zufälliger Reihenfolge: daraus bilden wir die Paare
    # wir nehmen die ersten 20 Buchstaben (10 Paare) des gemischten Stapels
    paare = [gemischt[2 * k] + gemischt[2 * k + 1] for k in range(ANZAHL_STECKER)]
    return dict(
        walzen=tuple(generator.sample(list(VERDRAHTUNG), ANZAHL_WALZEN)),       # 3 von 5 Walzen, in Reihenfolge
        ringe="".join(generator.choice(alphabet) for _ in range(ANZAHL_WALZEN)),
        stellungen="".join(generator.choice(alphabet) for _ in range(ANZAHL_WALZEN)),
        stecker=" ".join(paare),
    )

BUCHSTABEN_GESAMT = 10_000
STUECKE = 100                        # 100 verschiedene Schlüssel mit je 100 Buchstaben
treffer = 0
for _ in range(STUECKE):
    schluessel = zufallsschluessel()
    # Text aus 100 zufälligen Buchstaben (join fügt die einzeln gewählten Buchstaben zusammen)
    text = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(BUCHSTABEN_GESAMT // STUECKE))
    geheim = enigma(text, **schluessel)
    # zip legt Klartext- und Geheimbuchstaben nebeneinander: wir zählen die Fälle, in denen sie gleich sind
    treffer += sum(1 for klar, geh in zip(text, geheim) if klar == geh)

print(f"Verschlüsselte Buchstaben: {BUCHSTABEN_GESAMT}; als sie selbst verschlüsselt: {treffer}")
print(f"Bei einer zufälligen Chiffre wären etwa {BUCHSTABEN_GESAMT // ANZAHL_BUCHSTABEN} herausgekommen")
assert treffer == 0
'''),
    md("""
Null von 10.000, gegenüber den etwa 385, die wir erwarten würden, wenn die Maschine zufällig wählte. Das ist kein Glück: In der Umkehrwalze und im Steckerbrett sind die Buchstaben **paarweise** verbunden (A mit Y, B mit R ...), und ein Buchstabe kann nicht mit sich selbst verbunden sein. Bei jedem Tastendruck ist die ganze Maschine eine Menge von 13 Vertauschungen zwischen verschiedenen Buchstaben.

### Übung 1: Die Stecker ändern die Regel nicht

Das Ergebnis oben war mit Steckern. Gilt es auch **ohne** (wie bei der Maschine der italienischen Marine, die kein Steckerbrett hatte) und mit **13** Steckern (dem Maximum: Sie verbinden alle 26 Buchstaben)? Schreibe zwei Versuche, in denen du `stecker` änderst, und zähle die Übereinstimmungen.
"""),
    md("""
<details>
<summary>Tipp</summary>

Kopiere die vorige Zelle und ersetze `schluessel["stecker"]`, nachdem du ihn erzeugt hast: Für „keine Stecker“ gilt die leere Zeichenkette `""`; für 13 Paare mischst du das Alphabet und nimmst die Paare mit `range(13)`. Das Ergebnis muss null bleiben.
</details>
"""),
    code('''
# Übung 1: Probiere es hier aus, zum Beispiel mit leeren Steckern
schluessel = zufallsschluessel()
schluessel["stecker"] = ""             # ändere diese Zeile, um andere Steckerbretter auszuprobieren
text = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(1000))
geheim = enigma(text, **schluessel)
print("Übereinstimmungen:", sum(1 for klar, geh in zip(text, geheim) if klar == geh))
'''),
    md("""
## 5. Das wahrscheinliche Wort (*crib*) und die Schwäche der Enigma

Eine Militärnachricht hat oft einen vorhersehbaren Anfang oder feste Formeln („nichts zu melden“, ein Wetterbericht, eine Unterschrift). Wenn wir vermuten, dass irgendwo in der Nachricht ein **wahrscheinliches Wort** steht, können wir versuchen, es an jeder möglichen Stelle unter den Geheimtext zu legen:

```
C: ...  O H T C E I J J E K Y O B ...      Geheimtext
K:          K E I N E ...                   wahrscheinliches Wort, jeweils um einen Buchstaben verschoben
```

Steht in einer Spalte der Buchstabe des Wortes **gleich** dem Geheimbuchstaben darüber, ist diese Stelle **unmöglich**: Die Enigma verschlüsselt nie einen Buchstaben als er selbst. Diesen Fall nennen wir **Übereinstimmung**. Die Arbeit besteht darin, die Stellen mit mindestens einer Übereinstimmung auszusortieren; die übrigen sind die Kandidaten. Die Stelle ist die Nummer des Geheimtext-Buchstabens, unter dem das Wort beginnt, ab 1 gezählt.
"""),
    code('''
def uebereinstimmungen(geheim, wort, stelle):
    """Wie viele Spalten oben und unten denselben Buchstaben haben, wenn das Wort an der `stelle` (ab 1) beginnt."""
    anfang = stelle - 1                               # in Python zählt man ab 0
    stueck = geheim[anfang:anfang + len(wort)]        # die Geheimtext-Buchstaben, die über dem Wort stehen
    # zip legt Geheimbuchstabe und Wortbuchstabe nebeneinander: wir zählen die Spalten mit demselben Buchstaben
    return sum(1 for oben, unten in zip(stueck, wort) if oben == unten)

def stellen_ohne_uebereinstimmung(geheim, wort):
    """Alle Stellen (ab 1), an denen das wahrscheinliche Wort keine Übereinstimmung hat."""
    letzte = len(geheim) - len(wort) + 1              # weiter hinten würde das Wort über die Nachricht hinausragen
    return [p for p in range(1, letzte + 1) if uebereinstimmungen(geheim, wort, p) == 0]

def zeige_verschiebung(geheim, wort):
    """Gibt für jede Stelle die Zahl der Übereinstimmungen aus."""
    letzte = len(geheim) - len(wort) + 1
    for p in range(1, letzte + 1):
        n = uebereinstimmungen(geheim, wort, p)
        print(f"Stelle {p:2d}: {n} Übereinstimmungen" + ("   <-- möglich" if n == 0 else ""))
'''),
    md("""
Probieren wir es an einem Beispiel, das **hier gebaut** wurde, mit einem zufällig gewählten Schlüssel: Wir verschlüsseln einen Bericht und tun so, als hätten wir das Wort `FUNKGERAETDEFEKT` erraten. Die Funktion sortiert einen Teil der falschen Stellen aus, aber **nie** die wahre (an der wahren Stelle ist das Wort wirklich verschlüsselt und hat deshalb keine Übereinstimmung).
"""),
    code('''
bericht = "Abschnitt West Funkgerät defekt Reparatur läuft kein Kontakt"
wort = "FUNKGERAETDEFEKT"
schluessel = zufallsschluessel()
geheim_bsp = enigma(bericht, **schluessel)

wahre_stelle = normalisiere(bericht).index(wort) + 1    # index sagt, wo es beginnt, ab 0: wir addieren 1
print("Geheimtext:", in_gruppen(geheim_bsp))
print("Das Wort steht wirklich an Stelle", wahre_stelle)
zeige_verschiebung(geheim_bsp, wort)
assert wahre_stelle in stellen_ohne_uebereinstimmung(geheim_bsp, wort)   # die wahre Stelle hat nie Übereinstimmungen
'''),
    md("""
Beachte: **Die wahre Stelle kann nie ausgesondert werden**, aber eine falsche Stelle kann durch Zufall überleben. Der Test sortiert aus, er findet nicht: Das sehen wir weiter unten mit Zahlen.

### Übung 2: Wo steht das wahrscheinliche Wort?

Eine neue Nachricht, verschlüsselt mit einem Schlüssel, den wir dir hier **nicht** verraten, und ein wahrscheinliches Wort, von dem wir wissen, dass es im Text steht (wie ein „keine Vorkommnisse“ am Ende eines Berichts): `KEINEVORKOMMNISSE`.
Der Geheimtext lautet (37 Buchstaben):

```
OHTCE IJJEK YOBMD VOCMF FOETE THMSU PYQNS PT
```

Benutze die Funktionen oben, um herauszufinden, wo das Wort steht. Trage dann die Nummer in `meine_stelle` ein und führe die Zelle aus: Sie sagt dir nur, ob du recht hast.
"""),
    md("""
<details>
<summary>Tipp</summary>

Rufe `zeige_verschiebung(GEHEIM_UEB2, WORT_UEB2)` auf und sieh nach, welche Stellen null Übereinstimmungen haben. Bleibt nur eine übrig, ist sie es; bleiben zwei oder mehr, prüfe, ob dir nichts entgangen ist (**eine einzige** Übereinstimmung genügt, um eine Stelle auszusortieren).
</details>
"""),
    code('''
GEHEIM_UEB2 = normalisiere("OHTCE IJJEK YOBMD VOCMF FOETE THMSU PYQNS PT")
WORT_UEB2 = "KEINEVORKOMMNISSE"

# Probiere es hier aus: zum Beispiel zeige_verschiebung(GEHEIM_UEB2, WORT_UEB2)

meine_stelle = None             # schreibe hier die Nummer der Stelle hin (ab 1)

def pruefe(stelle):
    """Sagt nur, ob die Stelle die richtige ist, ohne etwas anderes zu verraten."""
    richtige = stellen_ohne_uebereinstimmung(GEHEIM_UEB2, WORT_UEB2)
    if stelle is None:
        print("Schreibe in meine_stelle die Nummer, die du gefunden hast.")
    elif stelle in richtige and len(richtige) == 1:
        print("Richtig: Das ist die einzige Stelle ohne Übereinstimmung.")
    else:
        print("Das ist sie nicht: Sieh dir die Übereinstimmungen noch einmal an.")

pruefe(meine_stelle)
'''),
    md("""
Wenn du weitermachen willst: Der Schlüssel der Nachricht aus Übung 2 und ihre Entschlüsselung stehen in der letzten Zelle ganz unten im Notebook, nach der Statistik und dem Bonus.

### Wie stark ist der Test? Eine Statistik

Der Test der Übereinstimmungen ist nützlich, aber nicht magisch. Bei einem wahrscheinlichen Wort mit `L` Buchstaben überlebt eine **falsche** Stelle zufällig, wenn in allen `L` Spalten die beiden Buchstaben verschieden sind. Wären die Buchstaben zufällig, ist jeder mit Wahrscheinlichkeit 25/26 verschieden, die Stelle überlebt also mit Wahrscheinlichkeit `(25/26)^L`.

Für `L = 16` ist das etwa 0,53: **Mehr als die Hälfte der falschen Stellen überlebt.** Messen wir es mit der Maschine: Wir verschlüsseln viele zufällige Texte aus 40 Buchstaben mit einem zufälligen Schlüssel, legen ein wahrscheinliches Wort (aus dem Text selbst) an eine zufällige Stelle und sehen, wie viele der **falschen** Stellen den Test bestehen.
"""),
    code('''
NACHRICHTENLAENGE = 40            # Buchstaben pro Nachricht
VERSUCHE = 1000                    # wie viele Nachrichten wir für jede Wortlänge simulieren
WORTLAENGEN = [4, 8, 12, 16, 20]

def anteil_ueberlebende(wortlaenge):
    """Welcher Anteil der falschen Stellen hat keine Übereinstimmung? (zufälliges Wort und zufälliger Text)"""
    ueberlebende = gesamt = 0
    for _ in range(VERSUCHE):
        schluessel = zufallsschluessel()
        # zufälliger Klartext: einzeln gewählte Buchstaben
        klar = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(NACHRICHTENLAENGE))
        letzte = NACHRICHTENLAENGE - wortlaenge + 1               # mögliche Stellen, von 1 bis `letzte`
        wahr = generator.randint(1, letzte)                       # wo wir das wahrscheinliche Wort „verstecken“
        wort = klar[wahr - 1:wahr - 1 + wortlaenge]
        geheim = enigma(klar, **schluessel)
        assert wahr in stellen_ohne_uebereinstimmung(geheim, wort)   # die wahre Stelle wird nie ausgesondert
        # unter den anderen Stellen zählen wir, wie viele ohne Übereinstimmung bleiben
        falsche = [p for p in range(1, letzte + 1) if p != wahr]
        gesamt += len(falsche)
        ueberlebende += sum(1 for p in falsche if uebereinstimmungen(geheim, wort, p) == 0)
    return ueberlebende / gesamt

print("Wortlänge | überlebende falsche Stellen | Vorhersage (25/26)^L")
for L in WORTLAENGEN:
    gemessen = anteil_ueberlebende(L)
    vorhersage = (ANZAHL_BUCHSTABEN - 1) / ANZAHL_BUCHSTABEN
    print(f"{L:9d} | {gemessen:27.1%} | {vorhersage ** L:.1%}")
'''),
    md("""
Die Messung folgt der Vorhersage. Der Test **verringert** also die Zahl der möglichen Stellen, genügt aber bei einem Wort von 16 Buchstaben nicht, um nur eine übrig zu lassen: Bei Übung 2 wurde die Nachricht extra so gewählt, dass nur eine Stelle bleibt. In Wirklichkeit blieben oft viele übrig, und jede mit allen möglichen Schlüsseln zu prüfen war Maschinenarbeit. Turings **Bombe** (die Maschine von Bletchley Park) wurde gebaut, um genau diesen Schritt zu automatisieren: für jede Kandidatenstelle die Einstellungen der Maschine auszusortieren, die zu einem Widerspruch führen.

### Übung 3: kurze und lange Wörter

Beantworte mit der Tabelle oben: Wie lang müsste ein wahrscheinliches Wort sein, damit weniger als eine von zehn falschen Stellen überlebt? (Bei zufälligen Texten ist die Antwort überraschend.) Ändere `WORTLAENGEN` (und verkleinere `VERSUCHE`, falls es langsam ist).
"""),
    md("""
<details>
<summary>Tipp</summary>

Suche das `L`, für das `(25/26)^L` unter 0,10 fällt: Löse es mit einem Logarithmus, `L > log(0,10) / log(25/26)`. Prüfe es dann mit der Funktion.
</details>
"""),
    code('''
# Übung 3: Probiere es hier aus
import math

# kleinste Länge L, für die (25/26)^L unter der Schwelle liegt: die Ungleichung mit Logarithmen lösen
SCHWELLE = 0.10
print("Die Formel legt L >=", math.ceil(math.log(SCHWELLE) / math.log((ANZAHL_BUCHSTABEN - 1) / ANZAHL_BUCHSTABEN)), "nahe")
'''),
    md("""
## 6. Bonus: alle Grundstellungen durchprobieren

Nehmen wir an, wir kennen die Reihenfolge der Walzen und die Ringe, haben **kein** Steckerbrett (wie die Maschine der italienischen Marine) und wissen, wo ein wahrscheinliches Wort steht. Zu finden bleibt die **Grundstellung**: 26 × 26 × 26 = 17.576 Möglichkeiten. Ein Computer probiert alle: Er entschlüsselt die Nachricht mit jeder und prüft, ob an der richtigen Stelle das Wort erscheint.

Wir bauen ein neues Beispiel und sehen, wie lange es dauert.
"""),
    code('''
import itertools
import time

# Eine neue Nachricht, mit einem hier gewählten Schlüssel (der Forscher kennt ihn nicht, außer Walzen und Ringe)
WALZEN_BONUS = ("IV", "I", "III")
RINGE_BONUS = "DKM"
GEHEIME_STELLUNG = "QXB"
NACHRICHT_BONUS = "Nachmittagsbericht nichts Neues an der Nordfront"
WORT_BONUS = "NICHTSNEUES"

klartext = normalisiere(NACHRICHT_BONUS)
geheim_bonus = enigma(klartext, WALZEN_BONUS, RINGE_BONUS, GEHEIME_STELLUNG)   # ohne Stecker
stelle_wort = klartext.index(WORT_BONUS)                                       # wo das Wort steht (ab 0)
print("Geheimtext:", in_gruppen(geheim_bonus))

def alle_stellungen_probieren(geheim, wort, anfang, walzen, ringe):
    """Probiert die 26^3 Grundstellungen und gibt die zurück, bei denen das Wort an der richtigen Stelle erscheint."""
    ende = anfang + len(wort)
    gefunden = []
    # product probiert alle Buchstabentripel AAA, AAB, ..., ZZZ
    for tripel in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3):
        stellungen = "".join(tripel)
        # es genügt, bis zum Ende des Wortes zu entschlüsseln: die Buchstaben danach braucht man nicht
        if enigma(geheim[:ende], walzen, ringe, stellungen)[anfang:] == wort:
            gefunden.append(stellungen)
    return gefunden

start_stoppuhr = time.perf_counter()
gefunden = alle_stellungen_probieren(geheim_bonus, WORT_BONUS, stelle_wort, WALZEN_BONUS, RINGE_BONUS)
sekunden = time.perf_counter() - start_stoppuhr

print(f"Probierte Stellungen: {ANZAHL_BUCHSTABEN ** ANZAHL_WALZEN}; Zeit: {sekunden:.1f} Sekunden")
print("Grundstellungen, bei denen das Wort erscheint:", gefunden)
assert GEHEIME_STELLUNG in gefunden
'''),
    md("""
Wenige Sekunden (auf Colab hängt es von der Maschine ab). Aber **das ist der leichte Fall**: bekannte Walzenreihenfolge und Ringe, kein Stecker.

Was passiert, wenn wir die Vereinfachungen streichen? Wir multiplizieren mit dem, was wir nicht wissen:

- unbekannte Ringe: ×17.576 (aber der linke Ring zählt kaum: Die wirkliche Zahl ist niedriger);
- unbekannte Walzenreihenfolge: ×60;
- mit 10 Steckern: etwa ×150 Billionen (150.738.274.937.250).

Dasselbe Programm bräuchte unrealistische Zeiten.
"""),
    code('''
STECKER_10_KABEL = 150_738_274_937_250     # Möglichkeiten, 10 Buchstabenpaare zu verbinden (theoretischer Wert)
WALZENREIHENFOLGEN = 60                     # 5 x 4 x 3: drei von fünf Walzen, in Reihenfolge
RING_KOMBINATIONEN = ANZAHL_BUCHSTABEN ** (ANZAHL_WALZEN - 1)   # der linke Ring ändert nichts: 26 x 26 = 676

proben_pro_sekunde = ANZAHL_BUCHSTABEN ** ANZAHL_WALZEN / sekunden      # hier gemessene Geschwindigkeit
alles = (ANZAHL_BUCHSTABEN ** ANZAHL_WALZEN) * RING_KOMBINATIONEN * WALZENREIHENFOLGEN * STECKER_10_KABEL
SEKUNDEN_JAHR = 365 * 24 * 3600
print(f"Insgesamt zu probierende Schlüssel: {alles:.2e}")
print(f"Bei dieser Geschwindigkeit ({proben_pro_sekunde:,.0f} pro Sekunde) wären es {alles / proben_pro_sekunde / SEKUNDEN_JAHR:.1e} Jahre")
'''),
    md("""
Darum genügte rohe Gewalt nicht, nicht einmal mit den Computern von heute. Man brauchte die Schwäche „nie er selbst“, das wahrscheinliche Wort und Maschinen wie die Bombe, die mit **Bedingungen** arbeiteten, ohne die Schlüssel einzeln durchzuprobieren.

## 7. Lösung von Übung 2

Wenn du sie gelöst hast, oder wenn du nachsehen willst, öffne hier. **Spoiler für Übung 2.**

<details>
<summary>Lösung (erst am Ende öffnen)</summary>

Die Nachricht aus Übung 2 wurde mit den Walzen V, II, IV (von links nach rechts), Ringen `OVX` und Grundstellung `DEG` verschlüsselt, ohne Stecker. Die Zelle unten entschlüsselt sie mit diesem Schlüssel und zeigt, dass das wahrscheinliche Wort an der gefundenen Stelle beginnt.
</details>
"""),
    code('''
# Lösung von Übung 2: dieselbe Maschine, derselbe Schlüssel, man tippt den Geheimtext ein
schluessel_uebung2 = dict(walzen=("V", "II", "IV"), ringe="OVX", stellungen="DEG")
entschluesselt = enigma(GEHEIM_UEB2, **schluessel_uebung2)
print("Entschlüsselt:", entschluesselt)
print("Stellen ohne Übereinstimmung:", stellen_ohne_uebereinstimmung(GEHEIM_UEB2, WORT_UEB2))
print("Das Wort beginnt an Stelle", entschluesselt.index(WORT_UEB2) + 1)
'''),
    md(f"""
## Zum Weitermachen

- Die Geschichte der Enigma, der anderen Walzenmaschinen und das Rätsel, das du von Hand lösen sollst, stehen im **[Artikel zu Teil 7]({ART})**.
- Alle Folgen der Reihe: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Verdrahtungen der Walzen und der Umkehrwalze: die historischen der Enigma I (Quelle: Crypto Museum). Die Nachrichten in diesem Notebook sind erfunden.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute every code cell in one namespace to validate cells and asserts; keep the clean file unless --keep-outputs.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

nb = json.loads(OUT.read_text(encoding="utf-8"))
ns = {"__name__": "__main__"}
count = 0
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    count += 1
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
    except Exception:
        traceback.print_exc()
        sys.exit(f"execution FAILED in code cell {count}")
    outs = []
    if buf.getvalue():
        outs.append({"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(keepends=True)})
    for num in plt.get_fignums():
        b = io.BytesIO()
        plt.figure(num).savefig(b, format="png", dpi=80)
        outs.append({"output_type": "display_data", "metadata": {},
                     "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
    plt.close("all")
    cell["outputs"], cell["execution_count"] = outs, count
    print(f"--- cell {count}")
    print(buf.getvalue(), end="")
print("execution OK")
if KEEP_OUTPUTS:
    OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("kept outputs in", OUT)
