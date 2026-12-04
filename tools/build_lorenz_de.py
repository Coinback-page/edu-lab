"""Build the German notebook for 'Kryptografie, Teil 8' (die Lorenz-Maschine und Colossus) for the edu-lab repo.

Usage: python tools/build_lorenz_de.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy replaces the clean file.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/08-lorenz-maschine-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/de/blog/edu/kryptografie-teil-8/?{UTM}"
ART5 = f"https://coinback.page/de/blog/edu/kryptografie-teil-5/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Data for the exercises, computed here with fixed seeds (the notebook shows only the results).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 as in Tutte (impulse 1 on the left, x = cross = 1)
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


# Exercise 1: a short German word, a key of six letters, the cipher the reader must decrypt
EX1_PLAIN = "BREMEN"
EX1_KEY = "QJTKZG"
EX1_CIPHER_SIGNS = [
    "".join("x" if (a ^ b) else "." for a, b in zip(to_bits(p), to_bits(k))) for p, k in zip(EX1_PLAIN, EX1_KEY)
]
EX1_CIPHER_LETTERS = "".join(INV.get(s, "?") for s in EX1_CIPHER_SIGNS)
assert "?" not in EX1_CIPHER_LETTERS, EX1_CIPHER_SIGNS

# Exercise 2: a toy tape. One "chi" wheel of EX2_P pins + noise from a slower wheel that steps only now and then
EX2_P = 17
EX2_ROWS = 14
rng = random.Random(8128)
ex2_chi = [rng.randint(0, 1) for _ in range(EX2_P)]
ex2_noise_wheel = [1 if rng.random() < 0.3 else 0 for _ in range(19)]   # 19 pins, 30% crosses
ex2_motor = [rng.randint(0, 1) for _ in range(11)]
ex2_bits, c, n, m = [], 0, 0, 0
for _ in range(EX2_P * EX2_ROWS):
    ex2_bits.append(ex2_chi[c] ^ ex2_noise_wheel[n])
    if ex2_motor[m]:
        n = (n + 1) % 19
    m = (m + 1) % 11
    c = (c + 1) % EX2_P
EX2_BITS = "".join("x" if b else "." for b in ex2_bits)
EX2_PATTERN = "".join("x" if b else "." for b in ex2_chi)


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
# Die Lorenz-Maschine in Python: Vernam mit Rädern und Tuttes Zeilenverfahren

Das ist das Labor zu **[Teil 8 der Kryptografie-Serie]({ART})** von CoinBack Edu.
Im Artikel stehen die Geschichte der Lorenz-Maschine (die Briten nannten sie *Tunny*), von William Tutte und von Colossus sowie das Rätsel, das du von Hand lösen kannst:
**Löse es zuerst dort**, hier steht seine Lösung nicht. In diesem Notebook findest du dafür neue Aufgaben mit anderen Daten.

Die Lorenz ist das Vernam-Verfahren aus [Teil 5]({ART5}) mit einem einzigen Unterschied: Der Schlüssel ist kein zufälliger Streifen, sondern wird **von einer Maschine erzeugt**, mit zwölf Rädern. Ein von einer Maschine erzeugter Schlüssel wiederholt sich, wenn auch erst nach langer Zeit, und hat eine Struktur. Tutte fand sie, indem er eine einzige Reihe aus Punkten und Kreuzen ansah.

Wir machen sechs Dinge:

1. den **5-Bit-Code** der Fernschreiber und die **XOR**;
2. eine kleine **Lorenz-Maschine** mit zwölf Rädern in den echten Maßen (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37);
3. die **Tiefe**: zwei fast gleiche Nachrichten mit demselben Schlüssel;
4. das **Zeilenverfahren**: die Periode eines Rades finden, indem man den Schlüssel in Zeilen verschiedener Breite schreibt;
5. die **Zählung „1+2“**, um zu verstehen, warum man eine Maschine brauchte (Colossus);
6. Aufgaben mit neuen Daten.

Eine Zelle führst du aus, indem du sie anklickst und **Umschalt + Eingabe** drückst. Du kannst jede Zeile ändern, du machst nichts kaputt.
"""),
    md("""
## 1. Fünf Bits pro Buchstabe, und die XOR

Ein Fernschreiber überträgt keine Buchstaben, sondern **fünf Signale** an/aus, denn mit 5 Bits gibt es 2⁵ = 32 Kombinationen: 26 Buchstaben und 6 Sonderzeichen (Leerzeichen, Zeilenwechsel ...). Auf einem Papierstreifen ist jedes Signal ein Loch (**Kreuz**, `x`, bedeutet 1) oder nichts (**Punkt**, `.`, bedeutet 0). Die fünf Signale heißen **Impulse** und werden **von links** von 1 bis 5 nummeriert, wie es Tutte tat: Der Impuls 1 ist der ganz links.

Achtung: Moderne Tabellen dieses Codes (ITA2) schreiben die Bits in umgekehrter Reihenfolge. Hier benutzen wir die Reihenfolge von Tutte.

Die Addition von Signalen ist die **XOR**: Kreuz mit Kreuz ergibt Punkt, Punkt mit Punkt ergibt Punkt, Kreuz mit Punkt (oder Punkt mit Kreuz) ergibt Kreuz. Es ist eine Addition „ohne Übertrag“: `1 + 1 = 0`. Der Geheimtext ist der Klartext plus der Schlüssel, Signal für Signal. Da `(M + K) + K = M`, ver- und entschlüsselt **dieselbe** Operation.
"""),
    code('''
import random

N_IMPULSE = 5          # Signale (Impulse) pro Buchstabe des Fernschreibers
PUNKT, KREUZ = ".", "x"   # Streifen ohne Loch (0) und mit Loch (1), wie auf den Blättern von Bletchley

# Der 5-Bit-Code (ITA2) in Tuttes Reihenfolge: Impuls 1 links. Das Leerzeichen zwischen Wörtern wird als "9" geschrieben.
TABELLE = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# Die übrigen fünf 5-Bit-Zeichen (Wagenrücklauf, Zeilenvorschub, Umschaltung, lauter Punkte) sind Dienstzeichen.
# Wir geben ihnen hier Behelfsnamen, damit wir jeden verschlüsselten Schlüsseltext ausdrucken können.
DIENSTZEICHEN = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
VON_ZEICHEN_ZU_BUCHSTABE = {zeichen: buchstabe for buchstabe, zeichen in TABELLE.items()}
VON_ZEICHEN_ZU_BUCHSTABE.update(DIENSTZEICHEN)
assert len(VON_ZEICHEN_ZU_BUCHSTABE) == 2 ** N_IMPULSE      # alle 32 Kombinationen haben einen Namen
VON_BUCHSTABE_ZU_ZEICHEN = {buchstabe: zeichen for zeichen, buchstabe in VON_ZEICHEN_ZU_BUCHSTABE.items()}   # die Gegenrichtung

def zu_bits(text):
    """Verwandelt einen Text (Großbuchstaben und 9 für das Leerzeichen) in eine Liste von 5-Bit-Gruppen."""
    return [[1 if c == KREUZ else 0 for c in VON_BUCHSTABE_ZU_ZEICHEN[buchstabe]] for buchstabe in text]

def zu_text(gruppen):
    """Das Gegenteil von zu_bits: von 5-Bit-Gruppen zu Buchstaben (Dienstzeichen erscheinen als 3 4 + 8 /)."""
    return "".join(VON_ZEICHEN_ZU_BUCHSTABE["".join(KREUZ if b else PUNKT for b in g)] for g in gruppen)

def xor_texte(a, b):
    """Signal für Signal addiert (XOR): zwei Listen von 5-Bit-Gruppen gleicher Länge."""
    # zip stellt jede Gruppe von a neben die entsprechende Gruppe von b; ^ ist die XOR zweier Bits
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def zeichen_zeile(gruppen):
    """Schreibt die 5-Bit-Gruppen als Punkte und Kreuze, durch Leerzeichen getrennt (zum besseren Lesen)."""
    return " ".join("".join(KREUZ if b else PUNKT for b in g) for g in gruppen)

# Ein Beispiel mit erfundenem Wort und Schlüssel: Jeder Klartextbuchstabe wird zu einem Schlüsselbuchstaben addiert
klartext = "KASSEL"
schluessel = "PMQAWZ"
geheimtext = xor_texte(zu_bits(klartext), zu_bits(schluessel))
print("Klartext   :", zeichen_zeile(zu_bits(klartext)), "  ", klartext)
print("Schlüssel  :", zeichen_zeile(zu_bits(schluessel)), "  ", schluessel)
print("Geheimtext :", zeichen_zeile(geheimtext), "  ", zu_text(geheimtext))

# Addiert man denselben Schlüssel zweimal, kommt man zum Klartext zurück
zurueck = xor_texte(geheimtext, zu_bits(schluessel))
print("noch einmal mit dem Schlüssel:", zu_text(zurueck))
assert zu_text(zurueck) == klartext
'''),
    md("""
Beachte, dass der Geheimtext auf ein Dienstzeichen fallen kann (`3`, `4`, `+`, `8`, `/`): Die Fernschreiber übertrugen es wie jedes andere. Deshalb tauchen in den von der Lorenz verschlüsselten Nachrichten auch diese Symbole auf.

Wäre der Schlüssel zufällig und nur einmal benutzt, wären wir beim Vernam-Verfahren aus Teil 5, das sich nicht brechen lässt. Die Lorenz leitet den Schlüssel aber von **zwölf Rädern** ab, die sich drehen: Sehen wir, wie.

## 2. Eine kleine Lorenz

Die Maschine hat zwölf Räder, jedes mit einer bestimmten Zahl von **Stiften** (*pins*), die hochgestellt (Kreuz) oder heruntergestellt (Punkt) sein können. Sie haben alle verschiedene Längen, die **teilerfremd** sind (kein Paar hat gemeinsame Teiler, deshalb ist der volle Umlauf riesig lang):

- fünf **Chi**-Räder (Perioden 41, 31, 29, 26, 23), eines pro Impuls, die **bei jedem Buchstaben** um einen Schritt weiterrücken;
- fünf **Psi**-Räder (Perioden 43, 47, 51, 53, 59), eines pro Impuls, die **nur manchmal** weiterrücken;
- zwei **Motorräder** (61 und 37), die entscheiden, wann: Das Rad mit 61 rückt bei jedem Buchstaben weiter; das Rad mit 37 rückt weiter, wenn die 61 ein Kreuz zeigt; die fünf Psi-Räder rücken weiter, wenn die 37 ein Kreuz zeigt.

Für jeden Impuls ist das Schlüsselbit **Chi plus Psi** (XOR). Fünf Schlüsselbits ergeben einen Schlüsselbuchstaben, der zum Nachrichtenbuchstaben addiert wird. In diesem Notebook wählen wir die Stifte zufällig (mit festem Startwert, damit immer dieselben Ergebnisse herauskommen): In der echten Maschine änderten sie sich jeden Tag. Eine Einzelheit, die wir brauchen: Die Psi-Stifte machen wir mit **wenigen Kreuzen** (15 %), weil Tutte bemerkte, dass die Deutschen sie mit zu vielen Folgen von drei oder mehr gleichen Zeichen hintereinander einstellten: ein Ungleichgewicht, das unser Modell übertreibt, damit die Wirkung sichtbar wird.
"""),
    code('''
PERIODEN_CHI = (41, 31, 29, 26, 23)     # Stifte der fünf Chi-Räder (Impulse 1..5)
PERIODEN_PSI = (43, 47, 51, 53, 59)     # Stifte der fünf Psi-Räder (Impulse 1..5)
PERIODE_MOTOR_A = 61                    # Motorrad, das bei jedem Buchstaben weiterrückt
PERIODE_MOTOR_B = 37                    # Motorrad, das die Psi-Räder steuert
P_KREUZ_CHI = 0.5                       # die Chi-Räder haben Kreuze und Punkte zu gleichen Teilen
P_KREUZ_PSI = 0.15                      # die Psi-Räder haben wenige Kreuze (siehe oben)
P_KREUZ_MOTOR = 0.5                     # auch die Motoren: halb Kreuze, halb Punkte

# Die zwölf Räder haben paarweise teilerfremde Perioden: Wir prüfen es mit dem größten gemeinsamen Teiler
from math import gcd
ALLE_PERIODEN = PERIODEN_CHI + PERIODEN_PSI + (PERIODE_MOTOR_A, PERIODE_MOTOR_B)
assert len(ALLE_PERIODEN) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(ALLE_PERIODEN) for b in ALLE_PERIODEN[i + 1:])

def zufaellige_stifte(generator, laenge, p_kreuz):
    """Ein Rad: Liste von Stiften, 1 (Kreuz) mit Wahrscheinlichkeit p_kreuz, sonst 0 (Punkt)."""
    return [1 if generator.random() < p_kreuz else 0 for _ in range(laenge)]

def baue_raeder(startwert, p_kreuz_psi=P_KREUZ_PSI):
    """Wählt zufällig (mit dem gegebenen Startwert) die Stifte aller zwölf Räder."""
    g = random.Random(startwert)        # Generator mit Startwert: bei jedem Lauf dieselben Zahlen
    return {
        "chi": [zufaellige_stifte(g, p, P_KREUZ_CHI) for p in PERIODEN_CHI],
        "psi": [zufaellige_stifte(g, p, p_kreuz_psi) for p in PERIODEN_PSI],
        "motor_a": zufaellige_stifte(g, PERIODE_MOTOR_A, P_KREUZ_MOTOR),
        "motor_b": zufaellige_stifte(g, PERIODE_MOTOR_B, P_KREUZ_MOTOR),
    }

def anfangsstellungen(startwert):
    """Die Ausgangsstellungen der zwölf Räder (in der echten Maschine der 'geheime' Teil jeder Nachricht)."""
    g = random.Random(startwert)
    return {
        "chi": [g.randrange(p) for p in PERIODEN_CHI],
        "psi": [g.randrange(p) for p in PERIODEN_PSI],
        "motor_a": g.randrange(PERIODE_MOTOR_A),
        "motor_b": g.randrange(PERIODE_MOTOR_B),
    }

def schluesselstrom(raeder, laenge, anfang=None, psi_immer=False):
    """Erzeugt `laenge` Schlüsselbuchstaben (5-Bit-Gruppen). Mit psi_immer=True rücken die Psi bei jedem Buchstaben vor."""
    chi = list(anfang["chi"]) if anfang else [0] * N_IMPULSE        # Stellung jedes Chi-Rades
    psi = list(anfang["psi"]) if anfang else [0] * N_IMPULSE        # Stellung jedes Psi-Rades
    a = anfang["motor_a"] if anfang else 0                          # Stellung des Motorrads mit 61
    b = anfang["motor_b"] if anfang else 0                          # Stellung des Motorrads mit 37
    schluessel = []
    for _ in range(laenge):
        # das Bit jedes Impulses ist Chi XOR Psi, gelesen an den aktuellen Stellungen
        schluessel.append([raeder["chi"][i][chi[i]] ^ raeder["psi"][i][psi[i]] for i in range(N_IMPULSE)])
        # die Psi rücken weiter, wenn das Motorrad mit 37 ein Kreuz zeigt
        if psi_immer or raeder["motor_b"][b]:
            psi = [(psi[i] + 1) % PERIODEN_PSI[i] for i in range(N_IMPULSE)]
        # das Rad mit 37 rückt weiter, wenn das Rad mit 61 ein Kreuz zeigt
        if raeder["motor_a"][a]:
            b = (b + 1) % PERIODE_MOTOR_B
        a = (a + 1) % PERIODE_MOTOR_A                               # das Rad mit 61 rückt immer weiter
        chi = [(chi[i] + 1) % PERIODEN_CHI[i] for i in range(N_IMPULSE)]    # die Chi rücken immer weiter
    return schluessel

RAEDER = baue_raeder(startwert=42)
ANFANG = anfangsstellungen(startwert=7)
NACHRICHT = "TREFFEN9UM9ACHT9UHR9AM9NORDTOR9DES9HAFENS"
schluessel = schluesselstrom(RAEDER, len(NACHRICHT), ANFANG)
geheimtext = zu_text(xor_texte(zu_bits(NACHRICHT), schluessel))
entschluesselt = zu_text(xor_texte(zu_bits(geheimtext), schluesselstrom(RAEDER, len(NACHRICHT), ANFANG)))

print("Nachricht     :", NACHRICHT)
print("Geheimtext    :", geheimtext)
print("Entschlüsselt :", entschluesselt)
assert entschluesselt == NACHRICHT
'''),
    md("""
Wer empfängt, hat eine gleiche Maschine mit denselben Stiften und denselben Ausgangsstellungen: Sie erzeugt denselben Schlüssel, und er addiert noch einmal. Wer die Einstellungen nicht hat, sieht nur sinnlose Buchstaben (und ein paar Dienstzeichen).

Wie viele Umläufe braucht es, bis sich der Schlüssel **wiederholt**? Für die Chi-Räder allein (die immer weiterrücken) sind es die Produkte der Perioden, und das rechnet Python:
"""),
    code('''
from math import prod

UMLAUF_CHI = prod(PERIODEN_CHI)         # nach so vielen Buchstaben sind alle fünf Chi wieder in der Ausgangsstellung
UMLAUF_PSI = prod(PERIODEN_PSI)         # dasselbe für die fünf Psi, wenn sie bei jedem Buchstaben vorrückten
punkt_chi = f"{UMLAUF_CHI:,}".replace(",", ".")   # Tausenderpunkt wie im Deutschen
punkt_psi = f"{UMLAUF_PSI:,}".replace(",", ".")
print(f"Chi: {punkt_chi} Buchstaben, bevor sie sich wiederholen")
print(f"Psi (wenn sie immer vorrückten): {punkt_psi} Buchstaben")
assert UMLAUF_CHI == 41 * 31 * 29 * 26 * 23
'''),
    md("""
Mehr als 22 Millionen Buchstaben allein für die Chi: für die damalige Zeit und für diese Nachrichten praktisch ein Schlüssel, der sich nie wiederholt. Und doch wurde er gebrochen. Der Grund steht im folgenden Teil.

## 3. Tiefe: zwei Nachrichten, derselbe Schlüssel

Werden zwei Nachrichten mit **demselben Schlüssel** verschlüsselt (gleiche Einstellung der Räder), sagt man, sie stehen „in Tiefe“. Es ist der Fehler der Wiederverwendung des Streifens, den wir in [Teil 5]({ART5}) gesehen haben: Addiert man die beiden Geheimtexte, **verschwindet der Schlüssel**, denn `(M1 + K) + (M2 + K) = M1 + M2`.

Hier sehen wir es an zwei fast gleichen Fassungen desselben Berichts: In der zweiten sind zwei Wörter geändert. Wo die beiden Texte gleich sind, ergibt die Summe „lauter Punkte“ (das Zeichen `/`).
"""),
    code('''
M1 = "FLOTTE9LAEUFT9UM9VIER9UHR9AUS9ROSTOCK9AUS9KURS9SUED9KEIN9KONTAKT9MIT9FEIND"
M2 = "FLOTTE9LAEUFT9UM9VIER9UHR9AUS9ROSTOCK9AUS9KURS9WEST9KEIN9KONTAKT9MIT9BOOTE"
assert len(M1) == len(M2)

# Dieselbe Einstellung der Räder (derselbe Schlüssel) für beide: das ist der Fehler
schluessel_tiefe = schluesselstrom(RAEDER, len(M1), ANFANG)
C1 = xor_texte(zu_bits(M1), schluessel_tiefe)
C2 = xor_texte(zu_bits(M2), schluessel_tiefe)

summe = xor_texte(C1, C2)               # = M1 + M2: der Schlüssel ist verschwunden
print("C1 + C2 :", zu_text(summe))
assert summe == xor_texte(zu_bits(M1), zu_bits(M2))
'''),
    md("""
Die Zeichen `/` sind die Stellen, an denen die beiden Nachrichten übereinstimmen; die anderen Zeichen zeigen, **wo** sie sich unterscheiden. Wer entziffert, errät nun ein Wort in der ersten Nachricht, hier `SUED`, und die Summe liefert ihm das entsprechende Wort der zweiten. Aus `C1` und dem Wort gewinnt er auch Stücke des Schlüssels: Es ist der Trick aus Teil 5.
"""),
    code('''
POSITION = M1.index("SUED")             # wo das Wort beginnt (man fände es, indem man alle Positionen ausprobiert)
ERRATEN = "SUED"
summen_stueck = summe[POSITION:POSITION + len(ERRATEN)]
# M2 = (C1 + C2) + M1: wir addieren zur Summe das erratene Wort
m2_stueck = zu_text(xor_texte(summen_stueck, zu_bits(ERRATEN)))
# der Schlüssel an dieser Stelle = Geheimtext 1 + erratenes Wort
schluessel_stueck = xor_texte(C1[POSITION:POSITION + len(ERRATEN)], zu_bits(ERRATEN))
print("Wenn das Wort in der ersten", ERRATEN, "ist, steht in der zweiten", m2_stueck)
print("Zurückgewonnenes Schlüsselstück:", zeichen_zeile(schluessel_stueck))
assert m2_stueck == "WEST"
assert schluessel_stueck == schluessel_tiefe[POSITION:POSITION + len(ERRATEN)]
'''),
    md("""
Mit einigen Schlüsselstücken in der Hand kann man nach der Struktur der Maschine suchen. Im August 1941 hatten die Briten genau das: Ein deutscher Funker hatte fast dieselbe Nachricht zweimal mit derselben Einstellung gesendet, und aus dem Vergleich gewann man etwa 4000 Buchstaben Schlüssel. Der nächste Schritt, der von Tutte, steht im folgenden Teil.

## 4. Das Zeilenverfahren: Der Schlüssel hat eine verborgene Periode

Nehmen wir **nur den Impuls 1** eines langen Schlüssels: Es ist eine einzige Reihe aus Punkten und Kreuzen, `chi1 + psi1`. Das Bit `chi1` wiederholt sich alle 41 Buchstaben (das Rad hat 41 Stifte). Das Bit `psi1` bewegt sich nur hin und wieder und hat wenige Kreuz-Stifte. Wir schreiben die Reihe **in Zeilen der Breite `w`** untereinander: Ist `w` gleich 41 (oder ein Vielfaches), sieht jede Spalte immer denselben Chi-Stift, und die Spalten werden von oben nach unten fast gleich. Bei falschen Breiten sind die Spalten ein Gemisch.

Um es zu messen, zählen wir für jede Breite `w` zwei Dinge:

- die **Übereinstimmung im Abstand** `w`: der Anteil der Positionen `i`, an denen das Bit `i` und das Bit `i + w` gleich sind (bei einem zufälligen Schlüssel: 50 %);
- den **Mehrheitsanteil**: In jeder Spalte nehmen wir das häufigste Zeichen und zählen, wie viele Bits es teilen (bei zufälligen Spalten sind es etwa 50 %, und etwas mehr, wenn es wenige Zeilen gibt).
"""),
    code('''
import time

LAENGE_SCHLUESSEL = 4000                # bekannte Schlüsselbuchstaben (Tutte hatte etwa 4000)
BREITEN = range(2, 61)                  # Zeilenbreiten zum Ausprobieren
STARTWERT_STROM = 1                     # Startwert der Stifte dieses Experiments

raeder_strom = baue_raeder(STARTWERT_STROM)
langer_schluessel = schluesselstrom(raeder_strom, LAENGE_SCHLUESSEL)
# Impuls 1 = erste Position jeder 5-Bit-Gruppe: eine einzige Reihe von 4000 Bits
impuls1 = [gruppe[0] for gruppe in langer_schluessel]

def uebereinstimmung_im_abstand(bits, d):
    """Anteil der Positionen i, an denen bits[i] gleich bits[i + d] ist (Autokorrelation im Abstand d)."""
    gleich = sum(1 for i in range(len(bits) - d) if bits[i] == bits[i + d])
    return gleich / (len(bits) - d)

def mehrheitsanteil(bits, w):
    """Schreibt die Bits in Zeilen der Breite w; zählt je Spalte die Bits, die gleich dem häufigsten Zeichen sind."""
    volle_zeilen = len(bits) // w                   # die letzte Zeile verwerfen wir, wenn sie unvollständig ist
    spalten = [bits[c:volle_zeilen * w:w] for c in range(w)]    # Spalte c: Bit c, c+w, c+2w ...
    # in jeder Spalte hat das siegreiche Zeichen so viele Bits wie max(Kreuze, Punkte)
    gleich = sum(max(sum(sp), len(sp) - sum(sp)) for sp in spalten)
    return gleich / (volle_zeilen * w)

uebereinstimmungen = {w: uebereinstimmung_im_abstand(impuls1, w) for w in BREITEN}
anteile = {w: mehrheitsanteil(impuls1, w) for w in BREITEN}
beste = sorted(BREITEN, key=uebereinstimmungen.get, reverse=True)[:5]
print("Breiten mit der größten Übereinstimmung (w, Übereinstimmung, Mehrheitsanteil):")
for w in beste:
    print(f"  w={w:2d}  Übereinstimmung {uebereinstimmungen[w]:.3f}  Anteil {anteile[w]:.3f}")
andere = [uebereinstimmungen[w] for w in BREITEN if w != 41]
print(f"Mittel der Übereinstimmung bei den anderen Breiten: {sum(andere) / len(andere):.3f}   (Maximum: {max(andere):.3f})")
assert beste[0] == 41                   # 41 ist die Periode des Chi-Rades von Impuls 1
assert uebereinstimmungen[41] > max(andere) + 0.1   # und sie hebt sich deutlich von allen anderen ab
'''),
    code('''
import matplotlib.pyplot as plt

fig, achsen = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, daten, titel in ((achsen[0], uebereinstimmungen, "Übereinstimmung im Abstand w"), (achsen[1], anteile, "Mehrheitsanteil")):
    ax.bar(list(daten), list(daten.values()), color=["#c8a24a" if w == 41 else "#888888" for w in daten])
    ax.axhline(0.5, color="black", linewidth=0.6)
    ax.set_xlabel("Zeilenbreite w")
    ax.set_title(titel)
    ax.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
Der Gipfel liegt bei 41, **der** Periode des Chi-Rades von Impuls 1. Der Schlüssel wiederholt sich nicht genau (das Psi stört), aber „öfter als der Zufall“, und das genügte Tutte.

Sehen wir uns auch die Zeilen an, wie er sie gesehen hätte: die ersten 8 Zeilen zu 41 Zeichen. Die Spalten der Chi-Stifte mit Kreuz oder Punkt bleiben ausgerichtet:
"""),
    code('''
BREITE_TUTTE = 41
for nummer in range(8):
    zeile = impuls1[nummer * BREITE_TUTTE:(nummer + 1) * BREITE_TUTTE]
    print("".join(KREUZ if b else PUNKT for b in zeile))
'''),
    md("""
In Tuttes Erzählung war der erste Versuch aber mit Zeilen zu **575** Zeichen (23 × 25), die Wiederholungen *in der Diagonale* zeigten; die Diagonale deutete auf 574, und 574 = 2 × 7 × 41. Unser Programm bestätigt es: Der Abstand 574 ist ein Vielfaches von 41 und die Übereinstimmung ist hoch, während 575 und 573 (die bei jeder Zeile um eine Position verschieben) nahe am Zufall liegen:
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    hinweis = "Vielfaches von 41" if d % 41 == 0 else "kein Vielfaches von 41"
    print(f"Abstand {d:3d}: Übereinstimmung {uebereinstimmung_im_abstand(impuls1, d):.3f}   ({hinweis})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert uebereinstimmung_im_abstand(impuls1, 574) > uebereinstimmung_im_abstand(impuls1, 575) + 0.1
'''),
    md("""
Also sind **die Vielfachen der Periode** (82, 123, 574 ...) genauso gut wie die Periode selbst, und die wahre Periode ist **die kleinste**, die funktioniert.

Ein ehrlicher Hinweis. Unser Experiment funktioniert gut, weil wir die Psi-Stifte mit wenigen Kreuzen gewählt haben (in der echten Maschine gab es, schrieb Tutte, zu viele Folgen gleicher Stifte: ein Ungleichgewicht, das man an den Daten sieht). In Aufgabe 3 siehst du, was bei ausgeglichenen Psi-Stiften geschieht.

## 5. Die Zählung „1+2“ und warum man Colossus brauchte

Das Zeilenverfahren verlangt einen **bereits bekannten** Schlüssel. Bei einer neuen Nachricht hat man nur den Geheimtext `Z = M + chi + psi`. Um die Chi-Räder zu entfernen, muss man alle ihre Ausgangsstellungen ausprobieren. Tutte fand einen Weg, das auch nur für die Impulse 1 und 2 zu tun:

1. von der Folge jedes Impulses bildet man die **Differenz zwischen benachbarten Buchstaben** (`Δ`: das Bit `i` plus das Bit `i + 1`); die Differenzen der Psi-Räder sind fast immer Punkte, weil das Rad oft stillsteht;
2. man addiert `Δ` des Impulses 1 mit `Δ` des Impulses 2: ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂);
3. man probiert jede Ausgangsstellung des Chi-Rades 1 (41) und des Chi-Rades 2 (31): **41 × 31 = 1271 Kombinationen**. Für jede berechnet man Δχ₁ + Δχ₂ und zählt, bei wie vielen Buchstaben es mit ΔZ₁ + ΔZ₂ übereinstimmt. Die richtige Kombination stimmt etwas **öfter** als in der Hälfte der Fälle überein, die anderen in etwa der Hälfte.

Das „etwas“ hängt von Text und Psi ab. Im echten Verkehr hatte der Klartext viele wiederholte Zeichen (Leerzeichen, Zeilenwechsel, Ziffern), daher besteht ΔM₁ + ΔM₂ vor allem aus Punkten. Wir bilden das mit einem Text aus **Doppelbuchstaben** nach (`RRAADDIIOO`, wie in Telegrammen mit zur Sicherheit wiederholten Zeichen): Es ist eine Entscheidung unseres Modells, damit das Signal sichtbar wird. Danach probieren wir einen normalen Text.
"""),
    code('''
import numpy as np

BUCHSTABEN_EINS_PLUS_ZWEI = 3000        # Länge der zu analysierenden Nachricht
WOERTER = "DIE FLOTTE LAEUFT UM VIER UHR AUS ROSTOCK BEI GUTEM WETTER KEIN KONTAKT MIT DEM FEIND MELDUNG VOM MORGEN SCHIFF HAFEN WEST".split()

def zufallstext(startwert, laenge, doppelt):
    """Ein deutscher Text aus zufälligen Wörtern, `laenge` Zeichen lang; mit doppelt=True ist jedes Zeichen verdoppelt."""
    g = random.Random(startwert)
    zeichen = []
    while len(zeichen) < laenge:
        wort = g.choice(WOERTER) + "9"
        # im Modus doppelt wird jedes Zeichen zweimal geschrieben (RADIO wird zu RRAADDIIOO)
        zeichen += [c for s in wort for c in (s, s)] if doppelt else list(wort)
    return "".join(zeichen[:laenge])

def delta_summe(bits1, bits2):
    """ΔZ1 + ΔZ2: für jedes Paar benachbarter Buchstaben (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bits1[:-1] ^ bits1[1:]) ^ (bits2[:-1] ^ bits2[1:])

def zaehle_1_plus_2(text):
    """Verschlüsselt den Text mit unseren Rädern und probiert alle 41 x 31 Stellungen der Chi-Räder 1 und 2."""
    schluessel_text = schluesselstrom(RAEDER, len(text))        # die Räder starten in diesem Experiment bei null
    geheim_bits = np.array(xor_texte(zu_bits(text), schluessel_text))
    dz = delta_summe(geheim_bits[:, 0], geheim_bits[:, 1])      # ΔZ1 + ΔZ2 des Geheimtextes
    chi1, chi2 = np.array(RAEDER["chi"][0]), np.array(RAEDER["chi"][1])
    positionen = np.arange(len(text))
    punkte = {}
    for a in range(PERIODEN_CHI[0]):                            # alle Ausgangsstellungen des Chi-Rades 1
        x1 = chi1[(a + positionen) % PERIODEN_CHI[0]]
        for b in range(PERIODEN_CHI[1]):                        # und des Chi-Rades 2
            x2 = chi2[(b + positionen) % PERIODEN_CHI[1]]
            punkte[(a, b)] = float((delta_summe(x1, x2) == dz).mean())   # Anteil der Übereinstimmungen
    return punkte

beginn_zaehlung = time.perf_counter()
punkte = zaehle_1_plus_2(zufallstext(3, BUCHSTABEN_EINS_PLUS_ZWEI, doppelt=True))
sekunden = time.perf_counter() - beginn_zaehlung

KOMBINATIONEN = PERIODEN_CHI[0] * PERIODEN_CHI[1]
assert len(punkte) == KOMBINATIONEN == 1271
rangliste = sorted(punkte, key=punkte.get, reverse=True)
mittel = sum(punkte.values()) / KOMBINATIONEN
print(f"Probierte Kombinationen: {KOMBINATIONEN} (= 41 x 31), auf {BUCHSTABEN_EINS_PLUS_ZWEI} Buchstaben, in {sekunden:.2f} Sekunden")
print("Die ersten drei:", [(k, round(punkte[k], 3)) for k in rangliste[:3]], f"  Mittel: {mittel:.3f}")
assert rangliste[0] == (0, 0)           # die wahre Stellung (die Räder starten bei null)
assert punkte[rangliste[0]] > punkte[rangliste[1]] + 0.05
'''),
    md("""
Die richtige Stellung `(0, 0)` taucht unter 1271 auf. Bei einem normalen Text, ohne Doppelbuchstaben, verschwindet der Vorsprung fast ganz (der Unterschied bei der Summe der beiden Text-Δ liegt bei etwa 50 %), und deshalb hing die Stärke des Angriffs davon ab, wie die Nachrichten geschrieben wurden:
"""),
    code('''
punkte_normal = zaehle_1_plus_2(zufallstext(3, BUCHSTABEN_EINS_PLUS_ZWEI, doppelt=False))
rangliste_normal = sorted(punkte_normal, key=punkte_normal.get, reverse=True)
print("Normaler Text: Punktzahl der wahren Stellung", round(punkte_normal[(0, 0)], 3),
      "- beste Punktzahl", round(punkte_normal[rangliste_normal[0]], 3),
      "- Platz der wahren in der Rangliste:", rangliste_normal.index((0, 0)) + 1)
'''),
    md("""
**Warum Colossus.** Wir haben nur die 1271 Fälle der ersten beiden Impulse ausprobiert, an einer Nachricht von 3000 Buchstaben, und der Computer brauchte einen Bruchteil einer Sekunde. Aber mit **allen zehn** Chi- und Psi-Rädern und den zwei Motorrädern, und bei Nachrichten, die jeden Tag die Einstellung wechselten, werden es Millionen Fälle, jeder auf Tausenden von Buchstaben zu zählen. Von Hand oder mit Relais war es zu langsam: Colossus tat es mit **Elektronenröhren**, las den Geheimtextstreifen mit 5000 Zeichen pro Sekunde und druckte nur die besten Punktzahlen. Er war nicht klüger: Er war **blitzschnell beim Zählen**.

Wenn du eine Vorstellung von der Arbeit von Hand bekommen willst: Einen einzigen Fall auf 3000 Buchstaben mit einem Buchstaben pro Sekunde zu zählen, würde etwa 50 Minuten dauern. Für 1271 Fälle wären es mehr als 44 Tage (Rechnung unten).
"""),
    code('''
SEKUNDEN_PRO_BUCHSTABE_VON_HAND = 1     # Annahme: ein Buchstabe pro Sekunde (großzügig)
sekunden_von_hand = KOMBINATIONEN * BUCHSTABEN_EINS_PLUS_ZWEI * SEKUNDEN_PRO_BUCHSTABE_VON_HAND
print(f"Von Hand: {sekunden_von_hand / 3600:.0f} Stunden, also {sekunden_von_hand / 86400:.1f} Arbeitstage ohne Pause")
print(f"Unser Programm: {sekunden:.2f} Sekunden ({sekunden_von_hand / sekunden:,.0f}-mal schneller)".replace(",", "."))
assert KOMBINATIONEN * BUCHSTABEN_EINS_PLUS_ZWEI == 3_813_000
'''),
    md(f"""
## 6. Aufgaben

Die Daten unten sind **neu**: Es sind nicht die des Rätsels im [Artikel]({ART}).

### Aufgabe 1: Entschlüssle mit der XOR

Der verschlüsselte Text (sechs Buchstaben) ist `{EX1_CIPHER_LETTERS}`. Der Schlüssel, sechs Buchstaben im selben Code, ist `{EX1_KEY}`. Es ist eine deutsche Stadt. Benutze die Funktionen aus Abschnitt 1.
"""),
    code(f'''
GEHEIMTEXT_A1 = "{EX1_CIPHER_LETTERS}"
SCHLUESSEL_A1 = "{EX1_KEY}"

# Schreibe hier die Entschlüsselung (Tipp: xor_texte, zu_bits, zu_text)
meine_antwort = ""

print("Richtig!" if meine_antwort == zu_text(xor_texte(zu_bits(GEHEIMTEXT_A1), zu_bits(SCHLUESSEL_A1))) else "Noch nicht: versuch es noch einmal.")
'''),
    md(f"""
### Aufgabe 2: Finde die Periode und lies die Stifte ab

Ein Streifen von **{len(EX2_BITS)} Zeichen**, erzeugt von einem Spielzeug: **ein** Chi-Rad mit einer bestimmten Zahl von Stiften, plus eine Störung durch ein zweites Rad, das nur hin und wieder weiterrückt, wie das Psi. Die Spalten stimmen also **fast** immer überein, nicht immer. Finde mit den Funktionen aus Abschnitt 4:

a) die Periode (die **kleinste** Breite, bei der sich die Spalten ausrichten);
b) das Muster der Stifte des Rades: für jede Spalte das Zeichen, das überwiegt.
"""),
    code(f'''
STREIFEN_A2 = "{EX2_BITS}"
bits_a2 = [1 if c == KREUZ else 0 for c in STREIFEN_A2]

# Tipp: berechne mehrheitsanteil(bits_a2, w) und uebereinstimmung_im_abstand(bits_a2, w) für w von 2 bis 40
# und sieh dir das Diagramm an, oder drucke die Zeilen wie in Abschnitt 4.
meine_periode = None                     # schreibe hier die Breite, die du gefunden hast
mein_muster = ""                         # die Stifte des Rades, zum Beispiel "x...x." (x = Kreuz, . = Punkt)

print("Periode richtig!" if meine_periode == {EX2_P} else "Periode: noch nicht.")
print("Stifte richtig!" if mein_muster == "{EX2_PATTERN}" else "Stifte: noch nicht.")
'''),
    md("""
### Aufgabe 3: Und wenn die Psi-Stifte ausgeglichen wären?

Wiederhole das Experiment aus Abschnitt 4 mit `p_kreuz_psi=0.5` (ebenso viele Kreuz- wie Punkt-Stifte) und sieh nach, ob der Gipfel bei 41 bleibt. Probiere mehrere Werte von `STARTWERT_STROM` (1, 2, 3 ...). Was schließt du daraus über den Fehler der Deutschen, den Tutte ausnutzte?
"""),
    code('''
# Aufgabe 3: ausgeglichene Psi-Stifte
P_PSI_PROBE = 0.5                       # ändere diesen Wert (zum Beispiel 0.15 oder 0.5) und starte neu
for startwert in (1, 2, 3):
    raeder_probe = baue_raeder(startwert, p_kreuz_psi=P_PSI_PROBE)
    bits_probe = [g[0] for g in schluesselstrom(raeder_probe, LAENGE_SCHLUESSEL)]
    ue = {w: uebereinstimmung_im_abstand(bits_probe, w) for w in BREITEN}
    erste = max(ue, key=ue.get)
    print(f"Startwert {startwert}: Breite mit der größten Übereinstimmung {erste}, Übereinstimmung bei 41 = {ue[41]:.3f}, bei {erste} = {ue[erste]:.3f}")
'''),
    md("""
## 7. Lösungen der Aufgaben 2 und 3

**Spoiler.** Öffne es erst am Schluss.

<details>
<summary>Lösungen (erst am Schluss öffnen)</summary>

Aufgabe 1: Die Stadt ist Bremen; mit dem Schlüssel `QJTKZG` ist die Entschlüsselung die Summe, Buchstabe für Buchstabe. Die Zelle unten berechnet sie.
Aufgabe 2: Die Zelle berechnet Periode und Stifte aus dem Streifen und vergleicht sie mit den wahren.
Aufgabe 3: Mit ausgeglichenen Psi-Stiften **verschwindet** der Gipfel bei 41 meistens oder bleibt schwach (je nach Startwert). Ist das Psi ausgeglichen, ist seine Störung so stark wie das Signal des Chi, und im Abstand 41 bleibt die Übereinstimmung nahe bei 0,5; erst das Ungleichgewicht der Psi-Stifte (zu viele Folgen gleicher Zeichen) hinterlässt einen Rest. Tutte nannte es als einen der beiden deutschen Fehler, der andere war die Tiefe von zwei Nachrichten.
</details>
"""),
    code(f'''
# Lösung 1
print("Aufgabe 1:", zu_text(xor_texte(zu_bits(GEHEIMTEXT_A1), zu_bits(SCHLUESSEL_A1))))
assert zu_text(xor_texte(zu_bits(GEHEIMTEXT_A1), zu_bits(SCHLUESSEL_A1))) == "{EX1_PLAIN}"

# Lösung 2: die (kleinste) Breite mit dem höchsten Mehrheitsanteil, dann das siegreiche Zeichen je Spalte
anteile_a2 = {{w: mehrheitsanteil(bits_a2, w) for w in range(2, 41)}}
maximum = max(anteile_a2.values())
# die Periode ist die kleinste Breite, die nahe ans Maximum kommt (die Vielfachen erreichen es genauso)
periode_a2 = min(w for w, q in anteile_a2.items() if q >= maximum - 0.02)
spalten_a2 = [bits_a2[c::periode_a2] for c in range(periode_a2)]
muster_a2 = "".join(KREUZ if 2 * sum(sp) > len(sp) else PUNKT for sp in spalten_a2)
print("Aufgabe 2: Periode", periode_a2, "Stifte", muster_a2)
assert periode_a2 == {EX2_P}
assert muster_a2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Zum Weitermachen

- Die Geschichte der Lorenz, von Tutte und von Colossus sowie das Rätsel zum Lösen von Hand stehen im **[Artikel von Teil 8]({ART})**.
- Zum Wiederholen: **[Teil 5]({ART5})** (das Vernam-Verfahren und die Wiederverwendung des Schlüssels).
- Alle Folgen der Serie: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Perioden der zwölf Räder und die Bewegungsregeln sind die der Lorenz SZ42, wie Tutte sie beschrieben hat; die Stifte und die Nachrichten in diesem Notebook sind erfunden und so gewählt, dass die Wirkungen sichtbar werden.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=600", str(copy)]
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print("execution OK")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
