"""Build the German notebook for 'Kryptografie, Teil 10' (Schlüsselaustausch: Diffie-Hellman, RSA, Schlüssellänge).

Usage: python tools/build_scambio_chiavi_de.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
Numbers deliberately differ from the article (its puzzle, its worked example and its 3 x 5 example).
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/10-schluesselaustausch-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/de/blog/edu/kryptografie-teil-10/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

# Numbers of the exercises, solved here so that the hidden solutions in the markdown are computed, never typed by hand.
EX1_BASIS, EX1_EXP, EX1_MODUL = 7, 222, 19
EX1_ERG = pow(EX1_BASIS, EX1_EXP, EX1_MODUL)
EX2_P, EX2_Q, EX2_E, EX2_MSG = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_MSG < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_CHIFFRE = pow(EX2_MSG, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_GEHEIMNIS_A, EX3_GEHEIMNIS_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_GEHEIMNIS_A, EX3_P), pow(EX3_G, EX3_GEHEIMNIS_B, EX3_P)
EX3_K = pow(EX3_B, EX3_GEHEIMNIS_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_GEHEIMNIS_B, EX3_P)
# the three exercises must not reuse the article's numbers
assert EX3_P not in (13, 53) and EX2_N != 15 and EX3_A not in (7, 12)
assert len(str(2 ** 2048)) == 617   # a 2048-bit number has 617 decimal digits (used in the text)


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
# Schlüsselaustausch in Python: Diffie-Hellman, RSA und die Schlüssellänge

Das ist das Labor zu **[Teil 10 der Kryptografie-Serie]({ART})** von CoinBack Edu.
Im Artikel stehen die Geschichte und das Rätsel, das du von Hand löst: **Löse es zuerst dort**, seine Lösung steht hier nicht. In diesem Notebook benutzen wir andere Zahlen.

Wir arbeiten in sechs Schritten:

1. die **Uhrenarithmetik** (Rest und Potenzen), von Hand und mit `pow()`;
2. der **Diffie-Hellman-Schlüsselaustausch** mit kleinen Zahlen und Geheimzahlen, die du selbst wählst;
3. **Eva**, die auf der öffentlichen Leitung mithört und alle Exponenten ausprobiert: wie lange das dauert, wenn *p* wächst, und warum echte Zahlen rund 617 Stellen haben;
4. ein **RSA im Kleinen**: Schlüssel mit kleinen Primzahlen erzeugen, verschlüsseln und entschlüsseln;
5. die **Faktorisierung** durch Probedivision und wie die Zeit mit der Stellenzahl wächst;
6. drei **Übungen** für dich, mit versteckten Lösungen.

Um eine Zelle auszuführen, klicke sie an und drücke **Umschalt + Eingabe**. Führe die Zellen der Reihe nach aus. Du kannst jede Zeile ändern, du machst nichts kaputt. Das ganze Notebook läuft in weniger als einer halben Minute.
"""),
    md("""
## 1. Die Uhrenarithmetik

Der **Rest** einer Division ist das, was übrig bleibt: 47 geteilt durch 5 ergibt 9 Rest 2, denn 47 = 9 × 5 + 2. In Python schreibt man den Rest mit `%`: `47 % 5` ergibt 2.

Eine Uhr funktioniert so: Es ist 9 Uhr, und du addierst 5 Stunden. Das Zifferblatt zeigt 2, nicht 14. Der **Modul** ist die Zahl der Stunden auf dem Zifferblatt (hier 12): Nach jeder vollen Runde beginnt man wieder bei 0.

Ein **Exponent** sagt, wie oft sich eine Zahl (die **Basis**) mit sich selbst multipliziert: 2^4 = 2 × 2 × 2 × 2 = 16. In Python schreibt man die Potenz mit `**`.

Eine **Primzahl** ist eine Zahl größer als 1, die nur durch 1 und durch sich selbst teilbar ist (7, 23, 101). Das Zifferblatt des Schlüsselaustauschs hat eine Primzahl von Stunden, die wir **p** nennen.
"""),
    code('''
# Rest und Zifferblatt mit 12 Stunden
DIVIDEND, DIVISOR = 47, 5
print(f"{DIVIDEND} = {DIVIDEND // DIVISOR} x {DIVISOR} + {DIVIDEND % DIVISOR}")   # // = ganzzahliger Quotient, % = Rest

STUNDEN_ZIFFERBLATT = 12
START_UHRZEIT, STUNDEN_DAZU = 9, 5
print("Stunden auf dem Zifferblatt:", (START_UHRZEIT + STUNDEN_DAZU) % STUNDEN_ZIFFERBLATT)


# Modulare Potenz "von Hand": (Basis, Exponent, Modul) -> Basis^Exponent mod Modul, Schritt für Schritt multipliziert
def potenz_mod_von_hand(basis, exponent, modul):
    ergebnis = 1
    for _ in range(exponent):                       # _ = den Zähler brauchen wir nicht, nur die Wiederholung
        ergebnis = (ergebnis * basis) % modul       # in jedem Schritt wird der Rest genommen: die Zahlen bleiben klein
    return ergebnis


# Die Potenzen einer Basis auf einem Zifferblatt mit P_BEISPIEL Stunden: sie erscheinen ohne erkennbare Ordnung
P_BEISPIEL, BASIS_BEISPIEL = 23, 5
potenzen = [potenz_mod_von_hand(BASIS_BEISPIEL, e, P_BEISPIEL) for e in range(1, P_BEISPIEL)]   # Exponenten von 1 bis 22
print(f"Potenzen von {BASIS_BEISPIEL} auf einem Zifferblatt mit {P_BEISPIEL} Stunden:", potenzen)
assert sorted(potenzen) == list(range(1, P_BEISPIEL))   # die 22 Potenzen sind alle Zahlen von 1 bis 22, jede genau einmal

# Python hat eine fertige und viel schnellere Funktion: pow(Basis, Exponent, Modul)
assert all(potenz_mod_von_hand(BASIS_BEISPIEL, e, P_BEISPIEL) == pow(BASIS_BEISPIEL, e, P_BEISPIEL) for e in range(1, 200))
print("pow() liefert dieselben Ergebnisse")

# Mit 3 Argumenten berechnet pow() nie die riesige Zahl: Es braucht nur wenige Dutzend Schritte, auch bei einem Exponenten mit 100 Stellen
RIESIGER_EXPONENT = 10 ** 100
print("pow mit einem Exponenten von 101 Stellen:", pow(BASIS_BEISPIEL, RIESIGER_EXPONENT, P_BEISPIEL))
'''),
    md("""
Die Potenz zu berechnen ist **leicht und schnell** (`pow`, auch mit riesigen Zahlen). Den Weg zurück, vom Ergebnis zum Exponenten, kann man nicht abkürzen: Das ist der **diskrete Logarithmus**, und auf seiner Schwierigkeit beruht die Sicherheit des Schlüsselaustauschs.

Beachte noch etwas: Auf dem Zifferblatt mit 23 Stunden berühren die Potenzen von 5 **alle** Zahlen von 1 bis 22. Die Basis 5 ist "gut gewählt". Nicht jede Basis tut das: Ersetze `BASIS_BEISPIEL` durch 2 oder 22 und führe die Zelle neu aus (das `assert` bricht ab und zeigt dir, wo).
"""),
    md("""
## 2. Diffie-Hellman mit kleinen Zahlen

Alice und Bob wollen sich auf einen **Schlüssel** (eine Geheimzahl) einigen, während Eva die Leitung abhört. Sie gehen so vor:

1. Sie machen den Modul **p** und die Basis **g** öffentlich.
2. Alice wählt eine Geheimzahl **a** und sendet **A = g^a mod p**. Bob wählt **b** und sendet **B = g^b mod p**.
3. Alice berechnet **B^a mod p**, Bob berechnet **A^b mod p**. Das Ergebnis ist dasselbe, denn beide erhalten g^(a·b) mod p: den **gemeinsamen Schlüssel K**.

Eva kennt p, g, A und B, aber weder a noch b.
"""),
    code('''
P_DH, G_DH = 23, 5              # öffentlich: Modul (Primzahl) und Basis
GEHEIMNIS_ALICE = 9             # Alices Geheimnis: ändere es (eine Zahl von 2 bis 21)
GEHEIMNIS_BOB = 14              # Bobs Geheimnis: ändere auch dieses


# Öffentliche Zahl: (Basis, Geheimnis, Modul) -> Basis^Geheimnis mod Modul, das, was man laut sagen darf
def oeffentliche_zahl(g, geheimnis, p):
    return pow(g, geheimnis, p)


A = oeffentliche_zahl(G_DH, GEHEIMNIS_ALICE, P_DH)    # Alice sendet A
B = oeffentliche_zahl(G_DH, GEHEIMNIS_BOB, P_DH)      # Bob sendet B
print(f"Eva hört: p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

schluessel_alice = pow(B, GEHEIMNIS_ALICE, P_DH)      # Alice nimmt Bobs Zahl und ihr eigenes Geheimnis
schluessel_bob = pow(A, GEHEIMNIS_BOB, P_DH)          # Bob nimmt Alices Zahl und sein eigenes Geheimnis
print("Alices Schlüssel:", schluessel_alice)
print("Bobs Schlüssel:  ", schluessel_bob)
assert schluessel_alice == schluessel_bob             # derselbe Schlüssel, ohne dass je ein Geheimnis gesagt wurde

# Den Schlüssel benutzt man mit einer gewöhnlichen Chiffre: hier die Verschiebung von Caesar (Teil 1 der Serie).
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABET_LAENGE = len(ALPHABET)


# Caesar: (Text, Verschiebung) -> Text, in dem jeder Buchstabe um "Verschiebung" Stellen vorwärts rückt (rückwärts, wenn negativ)
def caesar(text, verschiebung):
    return "".join(ALPHABET[(ALPHABET.index(c) + verschiebung) % ALPHABET_LAENGE] for c in text)


WORT = "SEEROSE"
verschiebung = schluessel_alice % ALPHABET_LAENGE
assert verschiebung != 0, "bei Verschiebung 0 würde sich das Wort nicht ändern: wähle andere Geheimnisse"
chiffre = caesar(WORT, verschiebung)                  # Alice verschlüsselt mit dem gemeinsamen Schlüssel
print(f"Alice verschlüsselt {WORT} mit Verschiebung {verschiebung}: {chiffre}")
print("Bob entschlüsselt:", caesar(chiffre, -schluessel_bob % ALPHABET_LAENGE))   # -K mod 26 = um K Stellen zurück
assert caesar(chiffre, -schluessel_bob % ALPHABET_LAENGE) == WORT
'''),
    md("""
Diffie-Hellman **verschlüsselt die Nachricht nicht**: Es dient nur dazu, Alice und Bob auf einen Schlüssel einzustimmen, den sie dann mit einer beliebigen Chiffre benutzen.

Ändere die beiden Geheimnisse und führe die Zelle neu aus. Probiere auch einen größeren Modul: **p = 101** und **g = 2** (auch hier berühren die Potenzen von 2 alle Zahlen von 1 bis 100).
"""),
    md("""
## 3. Eva probiert alle Exponenten aus

Eva will aus A das Geheimnis a finden: Sie sucht den Exponenten, der A ergibt. Eine Abkürzung kennt sie nicht, also **probiert sie 1, 2, 3, ...**, bis `g^Exponent mod p` gleich A ist. Die Zahl der Versuche beträgt höchstens p − 1.

Bei kleinem Modul dauert das einen Augenblick. Wir messen, wie viel Zeit es braucht, wenn **p wächst**. Wir wählen Primzahlen mit 3, 4, 5, 6 und 7 Stellen und, um den schlimmsten Fall zu messen, ein Geheimnis kurz vor dem Ende der Runde (Eva muss fast alle Exponenten probieren).
"""),
    code('''
import math
import time
import numpy as np
import matplotlib.pyplot as plt


# Primzahltest durch Division: n ist prim, wenn keine Zahl von 2 bis zur Wurzel von n es teilt
def ist_prim(n):
    if n < 2:
        return False
    teiler = 2
    while teiler * teiler <= n:             # es genügt, bis zur Wurzel von n zu gehen
        if n % teiler == 0:
            return False
        teiler += 1
    return True


# Nächste Primzahl: (n) -> die kleinste Primzahl, die größer oder gleich n ist
def prim_ab(n):
    while not ist_prim(n):
        n += 1
    return n


# Primteiler einer Zahl (ohne Wiederholungen): man braucht sie, um eine "gut gewählte" Basis zu erkennen
def primteiler(n):
    teiler_menge, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            teiler_menge.add(d)
            n //= d
        d += 1
    if n > 1:
        teiler_menge.add(n)
    return teiler_menge


# Gut gewählte Basis: das kleinste g, dessen Potenzen alle Zahlen von 1 bis p-1 berühren
def finde_basis(p):
    for g in range(2, p):
        # g passt, wenn g^((p-1)/q) mod p für keinen Primteiler q von p-1 gleich 1 ist
        if all(pow(g, (p - 1) // q, p) != 1 for q in primteiler(p - 1)):
            return g


# Evas Angriff: (g, A, p) -> (gefundener Exponent, Zahl der Versuche), indem sie 1, 2, 3, ... einzeln probiert
def diskreter_logarithmus(g, A, p):
    wert = 1
    for exponent in range(1, p):
        wert = (wert * g) % p               # g^Exponent mod p, ein Schritt nach dem anderen
        if wert == A:
            return exponent, exponent


STELLEN_ZUM_PROBIEREN = [3, 4, 5, 6, 7]     # wie viele Stellen p hat (jede Zeile eine mehr: zehnmal größer)
ABSTAND_VOM_ENDE = 2                        # das Geheimnis ist p - 2: fast der letzte mögliche Exponent
zeilen = []                                 # (Stellen, p, Versuche, Sekunden)
for stellen in STELLEN_ZUM_PROBIEREN:
    p = prim_ab(10 ** (stellen - 1))        # die kleinste Primzahl mit dieser Stellenzahl
    g = finde_basis(p)
    geheimnis = p - ABSTAND_VOM_ENDE
    A_probe = pow(g, geheimnis, p)
    t0 = time.perf_counter()                # Uhr mit hoher Auflösung
    gefunden, versuche = diskreter_logarithmus(g, A_probe, p)
    sekunden = time.perf_counter() - t0
    assert pow(g, gefunden, p) == A_probe   # Eva hat einen Exponenten gefunden, der funktioniert
    zeilen.append((stellen, p, versuche, sekunden))
    print(f"p mit {stellen} Stellen ({p:>8}): {versuche:>8} Versuche, {sekunden:8.4f} Sekunden")

stellen_v, p_v, versuche_v, sek_v = zip(*zeilen)   # zip(*...) trennt die Spalten der Tabelle
fig, achse = plt.subplots(figsize=(6, 3.8))
achse.loglog(p_v, versuche_v, "o-", color="#555555")   # logarithmische Skala auf beiden Achsen: 10-mal p = etwa 10-mal so viele Versuche
achse.set_xlabel("p (logarithmische Skala)")
achse.set_ylabel("Evas Versuche (logarithmische Skala)")
achse.set_title("Alle Exponenten probieren")
plt.tight_layout()
plt.show()
'''),
    md("""
Jede Stelle mehr in p vervielfacht die Versuche (und die Zeit) etwa mit **10**. Die Zeit wächst wie p, also **exponentiell in der Stellenzahl**. Rechnen wir das für ein echtes p aus.

Eine Zahl mit **2048 Bit** hat **617 Dezimalstellen**. Wie lange bräuchte Eva mit derselben Methode, selbst wenn ein Rechner viel schneller wäre als unserer?
"""),
    code('''
STELLEN_ECHTES_P = 617                      # Dezimalstellen einer Zahl mit 2048 Bit
SEKUNDEN_JAHR = 365 * 24 * 3600
ALTER_UNIVERSUM_JAHRE = 13.8e9              # etwa 13,8 Milliarden Jahre
GESCHWINDIGKEITSFAKTOR = 10 ** 9            # großzügige Annahme: eine Milliarde Mal schneller als unser Code

sekunden_pro_versuch = sek_v[-1] / versuche_v[-1]               # an der letzten Zeile gemessen
log10_versuche = STELLEN_ECHTES_P - 1                           # etwa 10^616 Versuche
log10_jahre = (log10_versuche + math.log10(sekunden_pro_versuch / GESCHWINDIGKEITSFAKTOR)
               - math.log10(SEKUNDEN_JAHR))                     # Logarithmen: die Zahlen sind zu groß für float
print(f"Versuche: etwa 10^{log10_versuche}")
print(f"Jahre: etwa 10^{log10_jahre:.0f}")
print(f"Alter des Universums: etwa 10^{math.log10(ALTER_UNIVERSUM_JAHRE):.0f} Jahre")
assert log10_jahre > 500
'''),
    md("""
Fazit: Alle Exponenten zu probieren ist keine Option. Bei einem p mit 7 Stellen kommt ein Laptop in einem Bruchteil einer Sekunde zurecht; bei 617 Stellen übersteigt die Zeit das Alter des Universums um Hunderte von Größenordnungen.

Eine ehrliche Anmerkung: Alles zu probieren ist die **schlechteste** Methode. Für echte Zahlen gibt es viel schlauere Algorithmen, die weniger Arbeit brauchen. Deshalb wählt man die echten Größen viel größer, als gegen reines Durchprobieren nötig wäre: Für neue RSA- oder Diffie-Hellman-Schlüssel gelten heute 3072 oder 4096 Bit als sinnvoll, und 2048 Bit sind das untere Ende dessen, was noch erlaubt ist.
"""),
    md("""
## 4. RSA im Kleinen

RSA (nach den Anfangsbuchstaben von Rivest, Shamir und Adleman) ist ein weiteres Public-Key-Verfahren: zwei verschiedene Schlüssel, einer zum **Verschlüsseln** (öffentlich) und einer zum **Entschlüsseln** (privat). Man erzeugt sie so:

1. Wähle zwei Primzahlen **p** und **q** und berechne **n = p × q**.
2. Berechne **φ = (p − 1) × (q − 1)**. Das ist die geheime Zahl, die man braucht, um den privaten Schlüssel zu bauen.
3. Wähle einen öffentlichen Exponenten **e**, der mit φ keinen gemeinsamen Teiler hat.
4. Berechne den privaten Exponenten **d** so, dass **e × d** bei der Division durch φ den Rest 1 lässt (`pow(e, -1, phi)` macht das).

Der öffentliche Schlüssel ist das Paar (n, e). Um eine Zahl **m** kleiner als n zu verschlüsseln: **c = m^e mod n**. Zum Entschlüsseln: **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # die beiden geheimen Primzahlen (winzig: es ist ein Spielzeug)
E_RSA = 17                      # öffentlicher Exponent
ZAHL_ZUM_VERSCHLUESSELN = 1234  # muss kleiner als n sein

assert ist_prim(P_RSA) and ist_prim(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # öffentlicher Teil des Schlüssels
phi = (P_RSA - 1) * (Q_RSA - 1)                     # bleibt geheim
assert math.gcd(E_RSA, phi) == 1                    # gcd = größter gemeinsamer Teiler: e und phi dürfen keinen haben
d = pow(E_RSA, -1, phi)                             # privater Exponent (Inverses von e modulo phi)
print(f"öffentlicher Schlüssel: n = {n}, e = {E_RSA}")
print(f"privater Schlüssel:     d = {d}   (phi = {phi} bleibt geheim)")
assert (E_RSA * d) % phi == 1

assert ZAHL_ZUM_VERSCHLUESSELN < n
verschluesselt = pow(ZAHL_ZUM_VERSCHLUESSELN, E_RSA, n)   # verschlüsselt mit dem ÖFFENTLICHEN Schlüssel
entschluesselt = pow(verschluesselt, d, n)                # entschlüsselt mit dem PRIVATEN Schlüssel
print(f"{ZAHL_ZUM_VERSCHLUESSELN} -> {verschluesselt} -> {entschluesselt}")
assert entschluesselt == ZAHL_ZUM_VERSCHLUESSELN

# Ein kurzer Text: Jeder Buchstabe wird eine Zahl (A = 1, ..., Z = 26) und einzeln verschlüsselt
WORT_RSA = "ANANAS"
zahlen = [ALPHABET.index(c) + 1 for c in WORT_RSA]          # +1, weil die 0 zu 0 verschlüsselt würde
chiffren = [pow(m, E_RSA, n) for m in zahlen]
print(WORT_RSA, "->", zahlen, "->", chiffren)
zurueck = "".join(ALPHABET[pow(c, d, n) - 1] for c in chiffren)
assert zurueck == WORT_RSA
print("entschlüsselt:", zurueck)
'''),
    md("""
Achtung: Das A kommt in "ANANAS" dreimal vor und **ergibt jedes Mal dieselbe verschlüsselte Zahl**. Buchstabe für Buchstabe zu verschlüsseln ist eine Substitutionschiffre, und die Buchstabenhäufigkeiten (Teil 4 der Serie) knacken sie im Nu. Echtes RSA verschlüsselt große Blöcke, mit zusätzlichen Vorkehrungen. Hier geht es um den Mechanismus.

Die Sicherheit liegt hier: Wer nur (n, e) kennt, kann d berechnen, wenn er **n faktorisieren** kann, also p und q wiederfindet. Bei n = 2773 ist das leicht. Sehen wir, wie der Aufwand wächst.
"""),
    md("""
## 5. Faktorisieren durch Probedivision

Die einfachste Methode ist die **Probedivision**: Man versucht, n durch 2, 3, 4, ... zu teilen, bis eine Division aufgeht. Man muss nur bis zur Quadratwurzel von n gehen. Bei Zahlen mit vielen Stellen wächst die Arbeit schnell. Wir messen mit n = p × q, wobei p und q 3, 4, 5, 6 und 7 Stellen haben (schlimmster Fall: die beiden Faktoren sind ähnlich).
"""),
    code('''
# Faktorisierung durch Division: (n) -> (erster gefundener Faktor, Zahl der probierten Divisionen); nach der 2 nur ungerade Teiler
def faktorisiere(n):
    if n % 2 == 0:
        return 2, 1
    probiert = 1
    teiler = 3
    while teiler * teiler <= n:             # jenseits der Wurzel von n kann es keinen kleineren Faktor geben
        probiert += 1
        if n % teiler == 0:
            return teiler, probiert
        teiler += 2                         # nur ungerade Zahlen
    return n, probiert                      # kein Teiler: n ist prim


# Eva gegen das RSA im Kleinen aus dem vorigen Abschnitt: Sie findet p und q aus n und dann den privaten Schlüssel
faktor, _ = faktorisiere(n)
assert faktor in (P_RSA, Q_RSA)
phi_von_eva = (faktor - 1) * (n // faktor - 1)
d_von_eva = pow(E_RSA, -1, phi_von_eva)
print(f"Eva hat {n} = {faktor} x {n // faktor} faktorisiert und d = {d_von_eva} berechnet")
assert d_von_eva == d

# Wie die Arbeit mit den Stellen wächst
zeilen_f = []                               # (Stellen von n, probierte Divisionen, Sekunden)
for stellen in [3, 4, 5, 6, 7]:
    prim_p = prim_ab(10 ** (stellen - 1))   # kleinerer Faktor: die erste Primzahl mit "stellen" Stellen
    prim_q = prim_ab(prim_p + 1)            # die nächste Primzahl: die beiden Faktoren liegen nah beieinander
    zahl = prim_p * prim_q
    t0 = time.perf_counter()
    gefunden, probiert = faktorisiere(zahl)
    sekunden = time.perf_counter() - t0
    assert gefunden == prim_p
    zeilen_f.append((len(str(zahl)), probiert, sekunden))
    print(f"n mit {len(str(zahl)):>2} Stellen: {probiert:>8} Divisionen, {sekunden:8.4f} Sekunden")

stellen_n, divisionen, sekunden_f = zip(*zeilen_f)
fig, achse = plt.subplots(figsize=(6, 3.8))
achse.semilogy(stellen_n, divisionen, "o-", color="#555555")   # logarithmische Skala senkrecht: eine Gerade = exponentielles Wachstum
achse.set_xlabel("Stellen von n")
achse.set_ylabel("probierte Divisionen (logarithmische Skala)")
achse.set_title("Faktorisieren durch Division")
plt.tight_layout()
plt.show()

verhaeltnis = divisionen[-1] / divisionen[-2]   # wievielmal die Arbeit steigt, wenn n zwei Stellen mehr hat
print(f"mit 2 Stellen mehr in n ist die Arbeit etwa {verhaeltnis:.0f}-mal so groß")
assert 5 < verhaeltnis < 20                 # etwa 10-mal je 2 Stellen: die Arbeit wächst wie die Wurzel von n
'''),
    md("""
Mit jeweils **zwei** Stellen mehr in n wächst die Arbeit der Probedivision auf etwa das **Zehnfache**: Sie wächst wie die Quadratwurzel von n. Für ein n mit 617 Stellen wären es rund 10^308 Divisionen. Auch hier gibt es viel schlauere Methoden als die Probedivision, mit denen Forscher Zahlen mit Hunderten von Stellen faktorisiert haben; aber keine bekannte Methode macht ein gut gewähltes n mit 617 Stellen leicht. Deshalb wird der RSA-Schlüssel mit den Jahren länger, statt gleich zu bleiben.
"""),
    md(f"""
## 6. Drei Übungen für dich

Probiere zuerst selbst, dann öffne die Lösung.

**Übung 1: Potenz auf dem Zifferblatt.** Was ist {EX1_BASIS}^{EX1_EXP} mod {EX1_MODUL}? Berechne es mit `pow` und, wenn du magst, danach mit `potenz_mod_von_hand`.
"""),
    code(f'''
# Übung 1
print(pow({EX1_BASIS}, {EX1_EXP}, {EX1_MODUL}))   # ändere danach die Zahlen
'''),
    md(f"""
<details>
<summary>Lösung zu Übung 1</summary>

Das Ergebnis ist **{EX1_ERG}**. Der Code `pow({EX1_BASIS}, {EX1_EXP}, {EX1_MODUL})` berechnet es direkt. Wenn du die Potenzen von {EX1_BASIS} auf dem Zifferblatt mit {EX1_MODUL} Stunden mit `potenz_mod_von_hand` ausgibst, siehst du, dass sie sich in Runden wiederholen: Deshalb ergibt auch ein riesiger Exponent eine kleine Zahl.
</details>
"""),
    md(f"""
**Übung 2: dein eigenes RSA.** Finde mit p = {EX2_P}, q = {EX2_Q} und e = {EX2_E} die Zahlen n, φ und d, verschlüssele dann die Zahl {EX2_MSG} und prüfe, dass du beim Entschlüsseln wieder {EX2_MSG} erhältst.
"""),
    code(f'''
# Übung 2: schreibe den Code selbst, mit den Variablen aus Abschnitt 4 als Vorlage
P_UEB, Q_UEB, E_UEB, NACHRICHT_UEB = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_MSG}
# n = ...
# phi = ...
# d = pow(E_UEB, -1, phi)
# verschluesselt = ...
'''),
    md(f"""
<details>
<summary>Lösung zu Übung 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (tatsächlich ist {EX2_E} × {EX2_D} = {EX2_E * EX2_D}, und das lässt bei der Division durch {EX2_PHI} den Rest 1).
Die Zahl {EX2_MSG} wird zu **{EX2_CHIFFRE}** verschlüsselt, und beim Entschlüsseln mit d erhältst du wieder {EX2_MSG}.
</details>
"""),
    md(f"""
**Übung 3: Du bist Eva.** Auf einer öffentlichen Leitung hörst du p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alice) und B = {EX3_B} (Bob). Finde Alices Geheimnis mit `diskreter_logarithmus` und berechne dann den gemeinsamen Schlüssel.
"""),
    code(f'''
# Übung 3: benutze diskreter_logarithmus(g, A, p) aus Abschnitt 3 und dann pow(B, a, p)
P_EVA, G_EVA, A_EVA, B_EVA = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Lösung zu Übung 3</summary>

`diskreter_logarithmus({EX3_G}, {EX3_A}, {EX3_P})` findet a = **{EX3_GEHEIMNIS_A}**. Der Schlüssel ist `pow({EX3_B}, {EX3_GEHEIMNIS_A}, {EX3_P})` = **{EX3_K}**. Du kannst es von der anderen Seite prüfen: Bobs Geheimnis ist {EX3_GEHEIMNIS_B}, und `pow({EX3_A}, {EX3_GEHEIMNIS_B}, {EX3_P})` ergibt ebenfalls {EX3_K}.
</details>
"""),
    md(f"""
## Zum Weitermachen

- Die Geschichte und das Rätsel zum Selbstlösen stehen im **[Artikel zu Teil 10]({ART})**.
- Alle Folgen der Serie: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Zahlen und Wörter sind für dieses Notebook erfunden. Zitierte Quellen: W. Diffie und M. E. Hellman, "New Directions in Cryptography", IEEE Transactions on Information Theory, 1976; R. L. Rivest, A. Shamir und L. Adleman, "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems", Communications of the ACM, 1978; NIST SP 800-57 Part 1 Rev. 5, 2020; BSI TR-02102-1, Version 2026-01.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT, "cells:", len(cells))

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
    t0 = time.time()
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print(f"execution OK ({time.time() - t0:.1f} s including startup)")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
