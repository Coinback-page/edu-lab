"""Build the German notebook for 'Kryptografie, Teil 9' (digitale Steganografie, niederwertigstes Bit) for the edu-lab repo.

Usage: python tools/build_stego_digitale_de.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/09-digitale-steganografie-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/de/blog/edu/kryptografie-teil-9/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

# Builder-level check of the arithmetic quoted in the markdown (the notebook asserts it again when executed).
assert 1024 * 768 * 3 == 2_359_296 and 2_359_296 // 8 == 294_912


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
# Digitale Steganografie in Python: Bits im niederwertigsten Bit verstecken

Dies ist das Labor zu **[Teil 9 der Kryptografie-Serie]({ART})** von CoinBack Edu.
Im Artikel stehen die Technik, ein Rätsel zum Selbstlösen und eine kurze Geschichte (von der Geheimtinte bis zum Mikropunkt): **Löse das Rätsel zuerst dort**, hier steht seine Lösung nicht. In diesem Notebook benutzen wir andere Daten und andere Wörter.

In Teil 2 haben wir schon eine Nachricht in den Farben eines Bildes versteckt. Hier gehen wir tiefer, in neun Schritten:

1. ein **Pixel ist eine Zahl**;
2. eine Zahl in **8 Bit**, und welchen Wert jedes Bit hat;
3. die **acht Bitebenen** eines Bildes;
4. die **Kapazität**: wie viel man in einem Bild verstecken kann, mit Rechnung;
5. ein **Wort** in die letzte Ebene zeichnen: der visuelle Angriff;
6. einen **verstreuten Text** mit einem Schlüssel verstecken;
7. das **Zählen der Wertepaare**, ein einfacher statistischer Test;
8. **was die Nachricht zerstört**: Runden, Weichzeichnen, JPEG;
9. drei **Übungen** für dich.

Um eine Zelle auszuführen, klicke sie an und drücke **Umschalt + Eingabe**. Führe die Zellen der Reihe nach aus. Du kannst jede Zeile ändern, du machst nichts kaputt.
"""),
    md("""
## 1. Ein Pixel ist eine Zahl

Ein digitales Foto ist ein Raster aus kleinen Quadraten, den **Pixeln**. In einem Schwarzweißbild (mit Grautönen) ist jedes Pixel **eine Zahl von 0 bis 255**: 0 ist schwarz, 255 ist weiß, dazwischen liegen die Grautöne. In einem Farbbild hat jedes Pixel drei Zahlen, eine für Rot, eine für Grün, eine für Blau (RGB).

Damit wir etwas zum Ansehen haben, erzeugen wir eine kleine Landschaft mit Himmel, zwei Hügeln und einer Sonne. Es ist kein echtes Foto: Eine Formel zeichnet sie, mit etwas zufälligem **Rauschen**, wie es der Sensor einer Kamera erzeugt. Der Zufallsgenerator hat einen festen **Startwert** (englisch *seed*), du bekommst also immer dieselbe Landschaft.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

BREITE, HOEHE = 120, 80          # Größe der Landschaft in Pixeln
STARTWERT_LANDSCHAFT = 2024      # der Startwert legt das "Rauschen" fest: gleicher Startwert, gleiches Bild
SIGMA_RAUSCHEN = 2.0             # Stärke des Rauschens (in Graustufen: wie stark der Sensor stört)
SCHWARZ, WEISS = 0, 255          # die beiden Enden der Grautöne
GRAU_SONNE = 250                 # helles Grau der Sonne


# Landschaft: (Breite, Höhe, Startwert, Sigma) -> numpy-Matrix aus ganzen Zahlen 0..255 (uint8)
def landschaft(breite, hoehe, startwert, sigma=SIGMA_RAUSCHEN):
    rng = np.random.default_rng(startwert)                 # reproduzierbarer Zufallsgenerator
    y, x = np.mgrid[0:hoehe, 0:breite]                     # y = Zeilennummer, x = Spaltennummer jedes Pixels
    himmel = 200 - 90 * (y / hoehe)                        # der Himmel wird zum Horizont hin dunkler
    # die Hügellinie: zwei Sinuswellen addiert (eine langsame, eine schnellere)
    huegel = (hoehe * 0.6 + hoehe * 0.10 * np.sin(x / breite * 2 * np.pi * 1.5)
              + hoehe * 0.06 * np.sin(x / breite * 2 * np.pi * 4 + 1))
    erde = 60 + 80 * (y - huegel) / hoehe                  # die Erde wird nach unten hin heller
    bild = np.where(y < huegel, himmel, erde)              # über der Linie Himmel, darunter Erde
    sonne = (x - 0.72 * breite) ** 2 + (y - 0.25 * hoehe) ** 2 < (0.10 * hoehe) ** 2   # ein Kreis
    bild = np.where(sonne, GRAU_SONNE, bild)
    bild = bild + rng.normal(0, sigma, bild.shape)         # Rauschen: Gauß-Rauschen der Stärke sigma
    # auf ganze Zahlen runden und die Werte in 0..255 halten (uint8 = 8-Bit-Ganzzahl ohne Vorzeichen)
    return np.clip(np.rint(bild), SCHWARZ, WEISS).astype(np.uint8)


bild = landschaft(BREITE, HOEHE, STARTWERT_LANDSCHAFT)
print("Form (Zeilen, Spalten):", bild.shape, " Typ:", bild.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(bild, cmap="gray", vmin=SCHWARZ, vmax=WEISS)    # vmin/vmax: 0 = schwarz und 255 = weiß, ohne den Kontrast zu strecken
plt.title("Die Landschaft: ein Raster aus Zahlen")
plt.axis("off")
plt.show()

# Eine Ecke des Rasters: die ersten 6 Zeilen und 10 Spalten. Das sind Zahlen, sonst nichts.
print(bild[:6, :10])   # [:6, :10] = von Zeile 0 bis 5, von Spalte 0 bis 9
'''),
    md("""
Das ist das ganze Bild: **Zahlen**. Mehr nicht. Eine Zahl um 1 zu ändern (von 143 auf 144, zum Beispiel) verändert das Grau dieses Pixels um 1 von 255.
"""),
    md("""
## 2. Eine Zahl in 8 Bit

Der Computer schreibt jede Zahl von 0 bis 255 mit **8 Bit**, also acht Ziffern, die 0 oder 1 sind. Jede Stelle hat einen **Wert**, wie bei den Dezimalziffern (Einer, Zehner, Hunderter), nur in Zweierpotenzen: von links nach rechts **128, 64, 32, 16, 8, 4, 2, 1**. Die Zahl ist die Summe der Werte der Bits, die 1 sind.

Beispiel: `11001000` = 128 + 64 + 8 = **200**.

Das letzte Bit, das ganz rechts, hat den Wert 1: Es ist das **niederwertigste Bit** (englisch *least significant bit*, LSB). Ändert man es, verschiebt sich die Zahl um 1, nie um mehr. Ändert man das erste Bit (links), verschiebt sie sich um 128.
"""),
    code('''
ANZAHL_BITS = 8                                  # Bits pro Zahl (ein Wert von 0 bis 255)
# Die Werte: 1 << k heißt "eine 1, um k Stellen nach links geschoben" = 2 hoch k. Mit k von 7 bis 0 -> 128, 64, ... 1.
WERTE = [1 << k for k in range(ANZAHL_BITS - 1, -1, -1)]
LETZTES_BIT = 0                                  # Ebene/Stelle 0 ist das letzte Bit, das mit dem Wert 1
print("Werte:", WERTE)


# Binär: Zahl 0..255 -> Text aus 8 Ziffern 0/1
def binaer(zahl):
    return format(zahl, "08b")                   # "08b" = binär, links mit Nullen auf 8 Ziffern aufgefüllt


# Ein Bit: (Zahl, Stelle) -> 0 oder 1, wobei Stelle 0 das letzte Bit ist und Stelle 7 das erste
def bit_von(zahl, stelle):
    # >> schiebt die Bits um "stelle" Stellen nach rechts; & 1 behält nur das letzte übrig gebliebene Bit
    return (zahl >> stelle) & 1


# Die Enden und das Paar 200 / 201
for z in (0, 255, 200, 201):
    # zip stellt jedem Wert sein Bit zur Seite; die Summe wert*bit ergibt wieder die Zahl
    zurueck = sum(wert * bit for wert, bit in zip(WERTE, map(int, binaer(z))))
    print(f"{z:3d} = {binaer(z)}   (Summe der Werte der Bits, die 1 sind: {zurueck})")
    assert zurueck == z

assert binaer(200) == "11001000" and binaer(201) == "11001001"
# 200 und 201 unterscheiden sich nur im letzten Bit: das Grau ändert sich um 1 von 255, weniger als 0,4 %
print("Unterschied 200 -> 201:", 201 - 200, "von", WEISS, f"= {100 * 1 / WEISS:.2f} %".replace(".", ","))
print("letztes Bit von 200:", bit_von(200, 0), "  von 201:", bit_von(201, 0))
print("erstes Bit von 200:", bit_von(200, 7), "  von 72:", bit_von(72, 7), "  (72 = 01001000 ist 200 ohne das Bit mit dem Wert 128)")
'''),
    md("""
## 3. Die acht Bitebenen

Nimmt man aus dem ganzen Bild **nur das Bit Nummer 7** (das erste, mit dem Wert 128), erhält man ein neues Bild aus lauter 0 und 1: die **Bitebene 7**. Dann die Ebene 6 und so weiter bis zur Ebene 0, die die letzten Bits aller Pixel sammelt.

Die oberen Ebenen tragen die Form des Bildes; die letzte trägt nur noch das feinste Rauschen. Sehen wir uns alle acht an.
"""),
    code('''
ZEILEN_RASTER, SPALTEN_RASTER = 2, 4             # 8 Ebenen in einem 2 x 4 Raster


# Bitebene: (Bild, Stelle des Bits) -> Matrix aus lauter 0 und 1 mit derselben Form
def ebene(bild_in, stelle):
    return (bild_in >> stelle) & 1               # >> bringt das gewünschte Bit nach hinten, & 1 wirft alle anderen weg


fig, achsen = plt.subplots(ZEILEN_RASTER, SPALTEN_RASTER, figsize=(11, 5))
# achsen.ravel() reiht die 2x4 Diagramme auf; die Ebenen gehen von 7 (die wichtigste) bis 0
for achse, stelle in zip(achsen.ravel(), range(ANZAHL_BITS - 1, -1, -1)):
    achse.imshow(ebene(bild, stelle), cmap="gray", vmin=0, vmax=1)
    achse.set_title(f"Ebene {stelle} (Wert {1 << stelle})", fontsize=9)
    achse.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Oben links zeigt die Ebene 7 schon die Landschaft (oben hell, unten dunkel). Je weiter man hinuntergeht, desto mehr geht das Bild verloren. Die letzte Ebene, die 0, sieht aus wie **Rauschen**: weiße und schwarze Punkte ohne Form. Und genau dort verstecken wir die Nachrichten: Wenn diese Ebene schon wie Rauschen aussieht, hinterlässt eine Änderung keine auffälligen Spuren.
"""),
    md("""
## 4. Kapazität: wie viel man verstecken kann

Jedes Pixel (oder jede Farbe eines Pixels) hat ein letztes Bit, das wir benutzen können. Die Kapazität ist also leicht zu berechnen:

**verfügbare Bits = Breite × Höhe × Kanäle × benutzte Bits pro Kanal**

Die **Kanäle** sind 1 für Grau und 3 für Farbe in RGB. Teilt man durch 8, erhält man die **Bytes**; ein einfaches Textzeichen (ein Buchstabe ohne Umlaut) belegt 1 Byte. Umlaute belegen in UTF-8 zwei.
"""),
    code('''
BITS_PRO_BYTE = 8
KANAELE_GRAU, KANAELE_RGB = 1, 3


# Kapazität: (Breite, Höhe, Kanäle, benutzte Bits pro Kanal) -> Anzahl der versteckbaren Bits
def kapazitaet(breite, hoehe, kanaele, bits_benutzt=1):
    return breite * hoehe * kanaele * bits_benutzt


# Die Rechnung von Hand, für das 1024 x 768 große Farbbild, das auch Johnson und Jajodia in ihrem Artikel von 1998 nehmen
bits_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} Pixel;  x 3 Kanäle = {bits_1024:,} Bit;  / 8 = {bits_1024 // BITS_PRO_BYTE:,} Byte".replace(",", "."))
assert kapazitaet(1024, 768, KANAELE_RGB) == 2_359_296
assert kapazitaet(1024, 768, KANAELE_RGB) // BITS_PRO_BYTE == 294_912

# Die Tabelle für einige Größen
GROESSEN = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'Größe':>12} {'Kanäle':>7} {'Bit':>12} {'Zeichen':>11}")
for breite, hoehe in GROESSEN:
    for kanaele in (KANAELE_GRAU, KANAELE_RGB):
        bits = kapazitaet(breite, hoehe, kanaele)
        # // ist die ganzzahlige Division: wie viele ganze Bytes in "bits" Bits passen
        print(f"{breite:>6} x {hoehe:<4} {kanaele:>7} {bits:>12,} {bits // BITS_PRO_BYTE:>11,}".replace(",", "."))

# 2 Bit pro Kanal verdoppeln die Kapazität, ändern aber die Werte um bis zu 3 (zwei Bits haben die Werte 2 und 1)
print()
print("1024 x 768 RGB, 1 Bit pro Kanal:", kapazitaet(1024, 768, KANAELE_RGB, 1) // BITS_PRO_BYTE, "Byte")
print("1024 x 768 RGB, 2 Bit pro Kanal:", kapazitaet(1024, 768, KANAELE_RGB, 2) // BITS_PRO_BYTE, "Byte (aber die Werte ändern sich um bis zu 3)")
'''),
    md("""
Eine Textseite von etwa 2000 Zeichen passt in ein kleines Bild; in einem Bild mit 294.912 verfügbaren Byte hätten etwa 147 solcher Seiten Platz. Der Preis ist, dass **jedes versteckte Bit (vielleicht) eine Zahl ändert**: Füllt man die ganze Kapazität, ändert man etwa die Hälfte der Werte, und die Statistik des Bildes verändert sich (das sehen wir in Punkt 7).
"""),
    md("""
## 5. Ein Wort in die letzte Ebene zeichnen

Erstes Experiment: Statt eines Textes verstecken wir eine **Zeichnung**. Wir schreiben das Wort **TURM** als Bitmap (ein Bild aus 0 und 1) und legen es, Pixel für Pixel, in das letzte Bit des Bildes. Zum Zeichnen der Buchstaben brauchen wir eine **5×7-Matrixschrift**: Jeder Buchstabe ist ein Raster aus 5 Spalten und 7 Zeilen, `#` = Bit 1, `.` = Bit 0.

Um das letzte Bit zu ändern, benutzen wir zwei Operationen auf Bits:
- `wert & 0b11111110` **löscht** das letzte Bit und lässt die anderen sieben unberührt (die *Maske*);
- `... | bit` **setzt** dann das letzte Bit auf 1, wenn `bit` gleich 1 ist (`|` ist das ODER).
"""),
    code('''
SKALIERUNG = 3                                   # jedes Kästchen des Buchstabens wird ein Block aus 3 x 3 Pixeln
ABSTAND_SPALTEN = 1                              # leere Spalten zwischen zwei Buchstaben (vor der Skalierung)
MASKE_OBEN = 0b11111110                          # behält die sieben oberen Bits und löscht das letzte
WORT = "TURM"                                    # das zu zeichnende Wort

# Die 5 x 7 Schrift: eine Textzeile für jede Zeile des Buchstabens
SCHRIFT = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
}


# Wort als Bitmap: (Wort, Breite, Höhe, Skalierung) -> 0/1-Matrix in der Form des Bildes, Wort in der Mitte
def wort_als_bitmap(wort, breite, hoehe, skalierung=SKALIERUNG):
    zeilen_schrift = 7
    zeilen = []
    # für jede Zeile der Schrift kleben wir die Zeilen aller Buchstaben aneinander, durch leere Spalten getrennt
    for r in range(zeilen_schrift):
        zeile = ("." * ABSTAND_SPALTEN).join(SCHRIFT[buchstabe][r] for buchstabe in wort)
        zeilen.append([1 if c == "#" else 0 for c in zeile])   # Liste aus 0/1: # wird 1, . wird 0
    klein = np.array(zeilen, dtype=np.uint8)
    gross = np.kron(klein, np.ones((skalierung, skalierung), dtype=np.uint8))   # kron vergrößert: jedes Bit wird ein Block skalierung x skalierung
    karte = np.zeros((hoehe, breite), dtype=np.uint8)                          # Hintergrund aus Nullen, so groß wie das Bild
    r0 = (hoehe - gross.shape[0]) // 2                                         # // = ganzzahlige Division: Startzeile zum Zentrieren
    c0 = (breite - gross.shape[1]) // 2
    karte[r0:r0 + gross.shape[0], c0:c0 + gross.shape[1]] = gross              # das Wort in die Mitte kleben
    return karte


# In Ebene 0 schreiben: (Bild, Bit-Matrix) -> neues Bild, bei dem das letzte Bit jedes Pixels ersetzt ist
def schreibe_ebene_0(bild_in, bits):
    return (bild_in & MASKE_OBEN) | bits         # & löscht das letzte Bit, | setzt das neue


karte_wort = wort_als_bitmap(WORT, BREITE, HOEHE)
bild_turm = schreibe_ebene_0(bild, karte_wort)

# Wie stark hat sich das Bild geändert? Wir wandeln in int16 um, damit die Subtraktion nicht unter null "überläuft" (uint8 hat kein Vorzeichen)
unterschied = np.abs(bild_turm.astype(np.int16) - bild.astype(np.int16))
print("größter Unterschied:", unterschied.max(), "  geänderte Pixel:", int((unterschied > 0).sum()), "von", bild.size)
assert unterschied.max() <= 1                   # ein einziges geändertes Bit = höchstens 1 Graustufe

fig, achsen = plt.subplots(1, 3, figsize=(12, 3.4))
achsen[0].imshow(bild, cmap="gray", vmin=SCHWARZ, vmax=WEISS); achsen[0].set_title("Original")
achsen[1].imshow(bild_turm, cmap="gray", vmin=SCHWARZ, vmax=WEISS); achsen[1].set_title("mit verstecktem Wort")
achsen[2].imshow(ebene(bild_turm, LETZTES_BIT), cmap="gray", vmin=0, vmax=1); achsen[2].set_title("Ebene 0 des neuen Bildes")
for achse in achsen:
    achse.axis("off")
plt.tight_layout()
plt.show()
# das Lesen: Ebene 0 des neuen Bildes ist genau die Bitmap, die wir geschrieben haben
assert np.array_equal(ebene(bild_turm, LETZTES_BIT), karte_wort)
'''),
    md("""
Mit bloßem Auge sind die ersten beiden Bilder gleich (der größte Unterschied ist 1 von 255), aber die **Ebene 0** zeigt das Wort. Das ist der **visuelle Angriff**: Wer Verdacht schöpft, muss nur die letzte Ebene ansehen. Hier sieht man das Wort, weil wir die ganze Ebene mit **geordneten** Nullen und Einsen beschrieben haben; eine echte Nachricht aus verstreuten Bits, die zufällig aussehen, sähe nicht so aus. Das machen wir in Punkt 6.
"""),
    md("""
## 6. Ein versteckter Text mit verstreuten Bits

In Teil 2 kamen die Bits der Nachricht in die ersten Pixel, eines nach dem anderen. Hier machen wir es anders: Die Bits kommen an **verstreute** Stellen, in einer zufälligen Reihenfolge, die von einem **Schlüssel** (einer Zahl) abhängt. Wer den Schlüssel nicht hat, weiß nicht, wo er hinsehen soll, und die Ebene 0 zeigt keine Formen mehr.

Vor der Nachricht steht ein **Kopf** aus 16 Bit mit ihrer Länge in Byte, damit der Leser weiß, wann er aufhören muss. Wer schreibt und wer liest, erzeugt dieselbe **Permutation** (dieselbe zufällige Reihenfolge), mit demselben Startwert.
"""),
    code('''
BITS_KOPF = 16                                   # 16 Bit für die Länge des Textes (bis zu 65535 Byte)
SCHLUESSEL = 31415                               # der geheime Startwert: gleicher Startwert, gleiche Permutation
NACHRICHT = "Der Turm leuchtet um neun Uhr."     # eine Testnachricht (sie ist die Lösung keines Rätsels)


# Von Text zu Bits: Text -> Liste aus 0/1 (UTF-8, 8 Bit pro Byte, das wichtigste Bit zuerst)
def text_zu_bits(text):
    daten = text.encode("utf-8")                 # Text -> Bytes
    return [(byte >> k) & 1 for byte in daten for k in range(ANZAHL_BITS - 1, -1, -1)]   # für jedes Byte seine 8 Bits von links nach rechts


# Von Bits zu Text: Liste aus 0/1 -> Text (die Umkehrung)
def bits_zu_text(bits):
    # jede Gruppe aus 8 Bits wird wieder ein Byte: das i-te Bit hat den Wert 2 hoch (7 - i), also addiert man b << (7 - i)
    daten = bytes(sum(b << (ANZAHL_BITS - 1 - i) for i, b in enumerate(bits[n:n + ANZAHL_BITS])) for n in range(0, len(bits), ANZAHL_BITS))
    return daten.decode("utf-8", errors="replace")   # "replace": sind die Bytes kein gültiger Text, steht an ihrer Stelle das Zeichen ?


# Reihenfolge der Pixel: (wie viele Pixel, Schlüssel) -> zufällige Permutation der Indizes 0..n-1, gleich für Schreiber und Leser
def pixel_reihenfolge(anzahl_pixel, schluessel):
    return np.random.default_rng(schluessel).permutation(anzahl_pixel)


# Verstecken: (Bild, Text, Schlüssel) -> neues Bild mit Kopf und Text im letzten Bit verstreut
def verstecke_verstreut(bild_in, text, schluessel):
    bytes_text = len(text.encode("utf-8"))
    bits = [(bytes_text >> k) & 1 for k in range(BITS_KOPF - 1, -1, -1)] + text_zu_bits(text)   # Länge + Text
    flach = bild_in.ravel().copy()               # ravel: die Matrix wird eine einzige Pixelreihe; copy: das Original bleibt unberührt
    assert len(bits) <= flach.size, "Nachricht zu lang für dieses Bild"
    stellen = pixel_reihenfolge(flach.size, schluessel)[:len(bits)]          # die ersten len(bits) Stellen der zufälligen Reihenfolge
    flach[stellen] = (flach[stellen] & MASKE_OBEN) | np.array(bits, dtype=np.uint8)   # dieselbe Maske wie vorhin, aber nur an diesen Stellen
    return flach.reshape(bild_in.shape)


# Lesen: (Bild, Schlüssel) -> Text, gelesen an denselben Stellen
def lese_verstreut(bild_in, schluessel):
    flach = bild_in.ravel()
    stellen = pixel_reihenfolge(flach.size, schluessel)
    letzte = (flach[stellen] & 1).tolist()       # & 1 behält nur das letzte Bit jedes Pixels, in der Reihenfolge des Schlüssels
    bytes_text = sum(b << (BITS_KOPF - 1 - i) for i, b in enumerate(letzte[:BITS_KOPF]))   # die 16 Bits wieder zusammensetzen
    ende = BITS_KOPF + bytes_text * ANZAHL_BITS
    if ende > len(letzte):
        return "(sinnloser Kopf: ist der Schlüssel falsch?)"
    return bits_zu_text(letzte[BITS_KOPF:ende])


bild_verstreut = verstecke_verstreut(bild, NACHRICHT, SCHLUESSEL)
gelesen = lese_verstreut(bild_verstreut, SCHLUESSEL)
print("mit dem richtigen Schlüssel gelesen:", repr(gelesen))
assert gelesen == NACHRICHT
print("mit einem falschen Schlüssel gelesen:", repr(lese_verstreut(bild_verstreut, SCHLUESSEL + 1))[:70])

diff = np.abs(bild_verstreut.astype(np.int16) - bild.astype(np.int16))
print("größter Unterschied:", diff.max(), " geänderte Pixel:", int((diff > 0).sum()), "von", bild.size)
assert diff.max() <= 1

fig, achsen = plt.subplots(1, 2, figsize=(9, 3.4))
achsen[0].imshow(ebene(bild, LETZTES_BIT), cmap="gray", vmin=0, vmax=1); achsen[0].set_title("Ebene 0 Original")
achsen[1].imshow(ebene(bild_verstreut, LETZTES_BIT), cmap="gray", vmin=0, vmax=1); achsen[1].set_title("Ebene 0 mit der Nachricht")
for achse in achsen:
    achse.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Beide Ebenen 0 sehen wie Rauschen aus: Mit bloßem Auge erkennt man nicht, welche die Nachricht enthält. Und wer mit dem falschen Schlüssel liest, findet nur sinnlose Zeichen. Aber Vorsicht: **Gut vor den Augen versteckt heißt nicht, vor Berechnungen versteckt.** Das sehen wir jetzt.
"""),
    md("""
## 7. Wertepaare: ein einfacher statistischer Test

1999 beschrieben **Andreas Westfeld und Andreas Pfitzmann** (*Attacks on Steganographic Systems*) einen statistischen Angriff auf das niederwertigste Bit. Die Idee geht von einer Tatsache aus: Das letzte Bit zu ändern verschiebt einen Wert **innerhalb eines Paares**, `2k` ↔ `2k+1` (zum Beispiel 100 ↔ 101, nie 101 ↔ 102). Das Einbetten mischt also die beiden Zahlen des Paares, und wenn die versteckten Bits zufällig sind (50 % Nullen, 50 % Einsen), kommen am Ende **die beiden Werte jedes Paares fast gleich oft vor**.

Ein unberührtes Foto dagegen hat oft unausgeglichene Paare. Der Test zählt, wie viele Pixel jeden Wert haben, und vergleicht die beiden Glieder jedes Paares.

**Was das Chi-Quadrat (χ²) misst, das wir berechnen.** Für jedes Paar mit *a* Pixeln vom Wert `2k` und *b* vom Wert `2k+1` ist der Term `(a − b)² / (a + b)` klein, wenn die beiden Zählungen fast gleich sind, und groß, wenn sie sehr verschieden sind. Wir summieren die Terme und teilen durch die Anzahl der Paare: Das ergibt die **Punktzahl**. Sind die Paare nur "zufällig" gleich, liegt die Punktzahl nahe **1**; deutlich über 1 heißt, dass die Paare klar unausgeglichen sind, wie in einem unveränderten Bild dieser Art.

Für die Tests brauchen wir ein größeres Bild (320 × 240), in dem alle Werte vorkommen. Wir benutzen zwei Fassungen: eine **glatte** und eine **nachbearbeitete** (mit dem Faktor 0,62 abgedunkelt und gerundet, wie es beim Bearbeiten eines Fotos geschieht: Die Zählungen der Werte werden unregelmäßig).
"""),
    code('''
BREITE_GROSS, HOEHE_GROSS = 320, 240             # ein größeres Bild: für stabile Statistiken braucht man viele Pixel
SIGMA_GROSS = 3.0                                # mehr Rauschen, damit alle Werte vorkommen
FAKTOR_DUNKEL = 0.62                             # die "Nachbearbeitung": jeder Wert wird mit 0,62 multipliziert und gerundet
SCHWELLE_ZAEHLUNG = 10                           # Paare mit insgesamt weniger als 10 Pixeln lassen wir aus (zu kleine Zählungen)
STARTWERT_ZUFALL = 99                            # Startwert der zufälligen Bits, die wir verstecken
ANTEILE = (0.0, 0.25, 0.5, 1.0)                  # welchen Teil der Pixel wir für versteckte Bits benutzen: 0 %, 25 %, 50 %, 100 %

cover_glatt = landschaft(BREITE_GROSS, HOEHE_GROSS, 5, sigma=SIGMA_GROSS)
# Nachbearbeitung: multiplizieren, runden (rint), in 0..255 halten und zurück zu uint8
cover_bearbeitet = np.clip(np.rint(cover_glatt.astype(float) * FAKTOR_DUNKEL), SCHWARZ, WEISS).astype(np.uint8)


# Zählungen: Bild -> Vektor aus 256 Zahlen, wie viele Pixel jeden Wert 0..255 haben
def zaehlungen(bild_in):
    return np.bincount(bild_in.ravel(), minlength=WEISS + 1)


# Punktzahl der Paare: Bild -> Chi-Quadrat geteilt durch die Zahl der benutzten Paare (etwa 1 = Paare nur zufällig gleich)
def punktzahl_paare(bild_in):
    h = zaehlungen(bild_in).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = Zählungen von 0,2,4,... ; h[1::2] = Zählungen von 1,3,5,...
    summe = a + b
    brauchbar = summe >= SCHWELLE_ZAEHLUNG       # nur Paare mit genug Pixeln
    terme = (a - b) ** 2 / np.where(brauchbar, summe, 1)   # np.where vermeidet Division durch null bei den verworfenen Paaren
    return terme[brauchbar].sum() / brauchbar.sum()


# Zufälliges Einbetten: (Bild, Anteil benutzter Pixel, Startwert) -> Bild mit zufälligen Bits im letzten Bit dieses Anteils der Pixel
def klebe_zufallsbits(bild_in, anteil, startwert):
    rng = np.random.default_rng(startwert)
    flach = bild_in.ravel().copy()
    n = int(anteil * flach.size)                 # wie viele Pixel wir ändern
    stellen = rng.permutation(flach.size)[:n]    # n zufällige Stellen
    flach[stellen] = (flach[stellen] & MASKE_OBEN) | rng.integers(0, 2, n).astype(np.uint8)   # zufällige Bits 0/1
    return flach.reshape(bild_in.shape)


print(f"{'benutzter Anteil':>17} {'glatt':>8} {'bearbeitet':>11}")
for anteil in ANTEILE:
    p_glatt = punktzahl_paare(klebe_zufallsbits(cover_glatt, anteil, STARTWERT_ZUFALL))
    p_bearb = punktzahl_paare(klebe_zufallsbits(cover_bearbeitet, anteil, STARTWERT_ZUFALL))
    print(f"{anteil:>16.0%} {p_glatt:>8.2f} {p_bearb:>11.2f}".replace(".", ","))

# Histogramm einiger Paare, vor und nach dem Einbetten zu 100 % (bearbeitetes Bild)
stego_100 = klebe_zufallsbits(cover_bearbeitet, 1.0, STARTWERT_ZUFALL)
ERSTER_WERT, ANZAHL_PAARE_GEZEIGT = 60, 6        # wir zeigen die Werte 60..71, also sechs Paare
werte = np.arange(ERSTER_WERT, ERSTER_WERT + 2 * ANZAHL_PAARE_GEZEIGT)
fig, achsen = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for achse, bild_x, titel in ((achsen[0], cover_bearbeitet, "vorher"), (achsen[1], stego_100, "nachher (100 % zufällige Bits)")):
    h = zaehlungen(bild_x)[werte]
    farben = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in werte]   # % 2: Rest der Division durch 2, 0 = gerade (blau), 1 = ungerade (orange)
    achse.bar(werte, h, color=farben)
    achse.set_title(f"{titel}: gerade (blau) und ungerade (orange)")
    achse.set_xticks(werte)
plt.tight_layout()
plt.show()

assert punktzahl_paare(cover_bearbeitet) > 10 * punktzahl_paare(stego_100)    # der Unterschied ist hier deutlich
'''),
    md("""
Im nachbearbeiteten Bild sind **vorher** die Balken jedes Paares sehr verschieden; **nachher** werden die beiden Farben jedes Paares fast gleich, und die Punktzahl sinkt gegen 1, allmählich, je größer der Anteil wird. Im glatten Bild beginnt die Punktzahl niedriger und sinkt weniger.

Was wir **nicht** gezeigt haben:
- Dies ist ein **einfacher** Test, um die Idee zu verstehen. Sind die Paare im Ausgangsbild schon fast gleich oder versteckt man wenig (der Anteil ist klein), genügt die Punktzahl nicht;
- eine Punktzahl allein sagt nicht "da ist eine Nachricht", sondern nur "dieses Bild hat eine Statistik, die an ein Bild mit zufälligen Bits darin erinnert";
- echte Detektoren, die nach dem Artikel von 1999 entstanden, sind **raffinierter** und funktionieren auch bei kurzen Nachrichten. Diese Zelle soll nur zeigen, dass das Verstecken im letzten Bit **die Statistik verändert**, auch wenn das Auge nichts sieht.
"""),
    md("""
## 8. Was die Nachricht zerstört

Im PNG-Bild bleibt jeder Wert, wie er ist. Aber viele Bilder im Netz sind **JPEG**, ein Format, das Platz spart, indem es **die feinsten Einzelheiten wegwirft**, genau die des letzten Bits. Johnson und Jajodia (1998) warnen deshalb, dass Methoden mit dem letzten Bit verlustbehaftete Kompression nicht überstehen. Messen wir es.

Der Test: Wir schreiben zufällige Bits in die ganze Ebene 0, setzen das Bild dann verschiedenen "Schäden" aus und zählen, **wie viele gelesene Bits von den geschriebenen abweichen**. Würde die Nachricht überleben, wäre der Anteil 0 %. Ein ausgelostes Bit liegt in 50 % der Fälle falsch: ~50 % heißt, dass die Nachricht ganz verloren ist.
"""),
    code('''
import io
from PIL import Image

QUALITAETEN_JPEG = (100, 95, 90, 75, 50)         # zu testende JPEG-Qualitäten (100 = die beste)
STARTWERT_NACHRICHT = 7                          # Startwert der zufälligen Bits des Tests


# Anteil falscher Bits: (geschriebene Bits, gelesenes Bild) -> % der letzten Bits, die von den geschriebenen abweichen
def prozent_fehler(geschriebene_bits, gelesenes_bild):
    return 100 * float(np.mean((gelesenes_bild & 1) != geschriebene_bits))   # != vergleicht Pixel für Pixel; mean aus True/False = Anteil der abweichenden


# Schaden 1: Quantisierung auf Vielfache von 4 (jeder Wert wird auf das nächstkleinere Vielfache von 4 gerundet)
def runde_auf_4(bild_in):
    return (bild_in // 4) * 4                    # // = ganzzahlige Division, dann wieder mal 4: die zwei letzten Bits werden 0


# Schaden 2: Rauschen von +-1 auf der Hälfte der Pixel
def rauschen_plus_minus_1(bild_in, startwert=STARTWERT_NACHRICHT):
    rng = np.random.default_rng(startwert)
    schritt = rng.integers(-1, 2, bild_in.shape) * (rng.random(bild_in.shape) < 0.5)   # -1, 0 oder +1, aber nur auf der Hälfte der Pixel
    return np.clip(bild_in.astype(np.int16) + schritt, SCHWARZ, WEISS).astype(np.uint8)


# Schaden 3: Weichzeichnen 3 x 3 (jedes Pixel wird der Mittelwert aus sich und den 8 Nachbarn)
def weichzeichnen_3x3(bild_in):
    f = np.pad(bild_in.astype(float), 1, mode="edge")   # pad: legt einen Rahmen von 1 Pixel an und kopiert den Rand
    h, w = bild_in.shape
    # addiert die 9 um -1, 0, +1 senkrecht und waagerecht verschobenen Fassungen des Bildes und teilt durch 9
    summe = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(summe / 9).astype(np.uint8)


# Schaden 4: JPEG im Speicher (ohne Datei zu speichern): (Bild, Qualität) -> Bild nach Kompression und erneutem Öffnen
def ueber_jpeg(bild_in, qualitaet):
    puffer = io.BytesIO()                        # eine "Datei", die nur im Speicher lebt
    Image.fromarray(bild_in, "L").save(puffer, format="JPEG", quality=qualitaet)   # "L" = 8-Bit-Grau
    puffer.seek(0)                               # vor dem erneuten Lesen zurück zum Dateianfang
    return np.array(Image.open(puffer))


# Schaden 0 zum Vergleich: PNG im Speicher (verlustfreie Kompression)
def ueber_png(bild_in):
    puffer = io.BytesIO()
    Image.fromarray(bild_in, "L").save(puffer, format="PNG")
    puffer.seek(0)
    return np.array(Image.open(puffer))


geschriebene_bits = np.random.default_rng(STARTWERT_NACHRICHT).integers(0, 2, bild.shape).astype(np.uint8)   # ein zufälliges Bit pro Pixel
stego_voll = schreibe_ebene_0(bild, geschriebene_bits)

ergebnisse = {"PNG (verlustfrei)": prozent_fehler(geschriebene_bits, ueber_png(stego_voll)),
              "auf Vielfache von 4 runden": prozent_fehler(geschriebene_bits, runde_auf_4(stego_voll)),
              "Rauschen +-1 auf halben Pixeln": prozent_fehler(geschriebene_bits, rauschen_plus_minus_1(stego_voll)),
              "Weichzeichnen 3x3": prozent_fehler(geschriebene_bits, weichzeichnen_3x3(stego_voll))}
for q in QUALITAETEN_JPEG:
    ergebnisse[f"JPEG Qualität {q}"] = prozent_fehler(geschriebene_bits, ueber_jpeg(stego_voll, q))

for name, fehler in ergebnisse.items():
    print(f"{name:>31}: {fehler:5.1f} % falsche Bits".replace(".", ","))

assert ergebnisse["PNG (verlustfrei)"] == 0.0                              # das PNG bewahrt alle Bits
assert ergebnisse["JPEG Qualität 100"] > 0                                  # selbst die höchste Qualität bewahrt nicht alle Bits
assert all(ergebnisse[f"JPEG Qualität {q}"] > 40 for q in QUALITAETEN_JPEG if q <= 95)   # ab Qualität 95 abwärts ist die Nachricht verloren

fig, achse = plt.subplots(figsize=(9, 3.6))
achse.barh(list(ergebnisse.keys())[::-1], list(ergebnisse.values())[::-1], color="#555555")   # [::-1] kehrt die Reihenfolge um, damit das erste oben steht
achse.axvline(50, color="#cc3333", linestyle="--")      # 50 % = ausgloste Bits
achse.set_xlabel("falsche Bits (%)  (die rote Linie ist 50 %: Nachricht verloren)")
plt.tight_layout()
plt.show()
'''),
    md("""
Das PNG bewahrt alles (0 %). Runden, Weichzeichnen oder verlustbehaftetes Komprimieren ruinieren die Bits: Beim Runden auf Vielfache von 4, beim Weichzeichnen und bei JPEG von Qualität 95 abwärts liegt der Fehler bei etwa 50 %, die Nachricht verschwindet also; das Rauschen von ±1 verfälscht etwa ein Drittel. Auch JPEG mit Qualität 100 ist nicht exakt: In diesem Bild sind die falschen Bits wenige, aber nicht null, und bei einer Nachricht kann ein einziges falsches Bit einen Buchstaben ändern. Wer eine Nachricht will, die eine erneute Kompression überlebt, muss andere Techniken benutzen (die mit den Koeffizienten des JPEG arbeiten, nicht mit den Pixeln) und Fehler korrigieren. Hier hört dieses Labor auf.
"""),
    md("""
## 9. Drei Übungen für dich

Lösungen gibt es nicht: Du findest sie, indem du den Code ausführst.

**Übung 1: Kapazität.** Eine Buchseite hat etwa 2000 Zeichen ohne Umlaute. Wie viele Seiten könntest du in einem 640 × 480 großen Farbbild verstecken, wenn du 1 Bit pro Kanal benutzt? Und mit 2 Bit? Benutze die Funktion `kapazitaet`.
"""),
    code('''
# Übung 1: wie viele Seiten zu 2000 Zeichen (je 1 Byte) passen in 640 x 480 RGB?
ZEICHEN_PRO_SEITE = 2000
bits_benutzt_probe = 1                           # probiere auch 2
bytes_verfuegbar = kapazitaet(640, 480, KANAELE_RGB, bits_benutzt_probe) // BITS_PRO_BYTE
print("Seiten:", bytes_verfuegbar // ZEICHEN_PRO_SEITE)
'''),
    md("""
**Übung 2: ein anderes Wort.** Die `SCHRIFT` enthält nur vier Buchstaben. Füge das **B** und das **G** hinzu (5 Spalten, 7 Zeilen, `#` und `.`) und zeichne das Wort "BURG" (U und R sind schon da) oder ein anderes, das dir gefällt, indem du die fehlenden Buchstaben definierst. Sieh dir dann die Ebene 0 an.
"""),
    code('''
# Übung 2: füge Buchstaben zur SCHRIFT hinzu und ändere MEIN_WORT
SCHRIFT["B"] = ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."]
SCHRIFT["G"] = [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."]
MEIN_WORT = "BURG"                               # ändere dieses Wort (benutze nur Buchstaben, die in der SCHRIFT stehen)
bild_mein = schreibe_ebene_0(bild, wort_als_bitmap(MEIN_WORT, BREITE, HOEHE))
plt.figure(figsize=(5, 3.4))
plt.imshow(ebene(bild_mein, LETZTES_BIT), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Übung 3: eine andere Ebene.** Wenn wir die Bitmap in der Ebene 3 statt in der Ebene 0 verstecken: Wie stark ändert sich das Bild (größter Unterschied), und ab wann sieht das Auge das Wort an der Oberfläche? Probiere die Ebenen 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Übung 3: schreibe die Bitmap in die Ebene p (nicht nur in die Ebene 0)
EBENE_PROBE = 3                                  # ändere von 0 bis 7 und führe neu aus


# In eine beliebige Ebene schreiben: (Bild, Bits, Stelle) -> Bild, in dem dieses Bit ersetzt ist
def schreibe_in_ebene(bild_in, bits, stelle):
    maske = WEISS ^ (1 << stelle)                # ^ = XOR: 255 mit genau einem gelöschten Bit, dem der Stelle
    return (bild_in & maske) | (bits << stelle)  # ich lösche dieses Bit und setze das neue an seine Stelle


bild_ebene = schreibe_in_ebene(bild, karte_wort, EBENE_PROBE)
diff_ebene = np.abs(bild_ebene.astype(np.int16) - bild.astype(np.int16)).max()
print(f"Ebene {EBENE_PROBE}: größter Unterschied {diff_ebene}")
plt.figure(figsize=(5, 3.4))
plt.imshow(bild_ebene, cmap="gray", vmin=SCHWARZ, vmax=WEISS)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Zum Weitermachen

- Die Technik, das Rätsel zum Selbstlösen und die kurze Geschichte (von der Geheimtinte bis zum Mikropunkt) stehen im **[Artikel zu Teil 9]({ART})**.
- Alle Folgen der Serie: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Landschaft wird von einer Formel erzeugt, die Wörter und Nachrichten sind für dieses Notebook erfunden. Zitierte Quellen: N. F. Johnson und S. Jajodia, "Exploring Steganography: Seeing the Unseen", IEEE Computer, 1998; A. Westfeld und A. Pfitzmann, "Attacks on Steganographic Systems", Information Hiding, 1999.*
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
           "--with", "pillow", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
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
