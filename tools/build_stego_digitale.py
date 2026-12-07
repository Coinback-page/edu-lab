"""Build the Italian notebook for 'Crittografia, parte 9' (steganografia digitale, bit meno significativo) for the edu-lab repo.

Usage: python tools/build_stego_digitale.py [repo-root] [--keep-outputs]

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
OUT = ROOT / "it/crittografia/09-steganografia-digitale-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/it/blog/edu/crittografia-parte-9/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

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
            "language": "it",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# Steganografia digitale in Python: nascondere bit nel bit meno significativo

Questo è il laboratorio della **[parte 9 della serie sulla crittografia]({ART})** di CoinBack Edu.
Nell'articolo ci sono la storia (dall'inchiostro invisibile al micropunto) e il rompicapo da risolvere a mano: **risolvilo prima lì**, qui non c'è la sua soluzione. In questo notebook usiamo altri dati e altre parole.

Nella parte 2 abbiamo già nascosto un messaggio nei colori di un'immagine. Qui andiamo più a fondo, in nove passi:

1. un **pixel è un numero**;
2. un numero scritto in **8 bit**, e quanto pesa ogni bit;
3. gli **otto piani di bit** di un'immagine;
4. la **capacità**: quanto si può nascondere in un'immagine, con i conti;
5. disegnare una **parola** nell'ultimo piano: l'attacco visivo;
6. nascondere un **testo sparpagliato** con una chiave;
7. il **conteggio delle coppie di valori**, un test statistico semplice;
8. **cosa lo rompe**: arrotondamenti, sfocatura, JPEG;
9. tre **esercizi** per te.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Esegui le celle in ordine. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 1. Un pixel è un numero

Una fotografia digitale è una griglia di quadratini, i **pixel**. In un'immagine in bianco e nero (a toni di grigio) ogni pixel è **un numero da 0 a 255**: 0 è nero, 255 è bianco, in mezzo i grigi. In un'immagine a colori ogni pixel ha tre numeri, uno per il rosso, uno per il verde, uno per il blu (RGB).

Per avere qualcosa da guardare, generiamo un piccolo paesaggio con un cielo, due colline e un sole. Non è una foto vera: lo disegna una formula, con un po' di **grana** casuale come quella del sensore di una macchina fotografica. Il generatore casuale ha un **seme** (*seed*) fisso, quindi ottieni sempre lo stesso paesaggio.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

LARGHEZZA, ALTEZZA = 120, 80     # dimensioni del paesaggio, in pixel
SEME_PAESAGGIO = 2024            # il seme fissa la "grana": stesso seme, stessa immagine
SIGMA_GRANA = 2.0                # ampiezza della grana (quanto vale, in livelli di grigio, il disturbo del sensore)
NERO, BIANCO = 0, 255            # i due estremi dei toni di grigio
LIVELLO_SOLE = 250               # grigio chiaro del sole


# Paesaggio: (larghezza, altezza, seme, sigma) -> matrice numpy di numeri interi 0..255 (uint8)
def paesaggio(larghezza, altezza, seme, sigma=SIGMA_GRANA):
    rng = np.random.default_rng(seme)                      # generatore casuale riproducibile
    y, x = np.mgrid[0:altezza, 0:larghezza]                # y = numero di riga, x = numero di colonna, di ogni pixel
    cielo = 200 - 90 * (y / altezza)                       # il cielo è più scuro scendendo verso l'orizzonte
    # la linea delle colline: due onde seno sommate (una lenta, una più veloce)
    colline = (altezza * 0.6 + altezza * 0.10 * np.sin(x / larghezza * 2 * np.pi * 1.5)
               + altezza * 0.06 * np.sin(x / larghezza * 2 * np.pi * 4 + 1))
    terra = 60 + 80 * (y - colline) / altezza              # la terra è più chiara scendendo verso il basso
    img = np.where(y < colline, cielo, terra)              # sopra la linea cielo, sotto terra
    sole = (x - 0.72 * larghezza) ** 2 + (y - 0.25 * altezza) ** 2 < (0.10 * altezza) ** 2   # un cerchio
    img = np.where(sole, LIVELLO_SOLE, img)
    img = img + rng.normal(0, sigma, img.shape)            # grana: rumore gaussiano di ampiezza sigma
    # arrotondiamo a interi e teniamo i valori dentro 0..255 (uint8 = intero a 8 bit senza segno)
    return np.clip(np.rint(img), NERO, BIANCO).astype(np.uint8)


img = paesaggio(LARGHEZZA, ALTEZZA, SEME_PAESAGGIO)
print("forma (righe, colonne):", img.shape, " tipo:", img.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(img, cmap="gray", vmin=NERO, vmax=BIANCO)    # vmin/vmax: 0 = nero e 255 = bianco, senza stirare i contrasti
plt.title("Il paesaggio: una griglia di numeri")
plt.axis("off")
plt.show()

# Un angolo della griglia: le prime 6 righe e 10 colonne. Sono numeri, e basta.
print(img[:6, :10])   # [:6, :10] = dalla riga 0 alla 5, dalla colonna 0 alla 9
'''),
    md("""
Quella è tutta l'immagine: **numeri**. Niente di più. Cambiare un numero di 1 (da 143 a 144, per dire) cambia il grigio di quel pixel di 1 parte su 255.
"""),
    md("""
## 2. Un numero in 8 bit

Il computer scrive ogni numero da 0 a 255 con **8 bit**, cioè otto cifre che valgono 0 o 1. Ogni posizione ha un **peso**, come nelle cifre decimali (unità, decine, centinaia) ma in potenze di 2: da sinistra a destra **128, 64, 32, 16, 8, 4, 2, 1**. Il numero è la somma dei pesi dei bit accesi.

Esempio: `11001000` = 128 + 64 + 8 = **200**.

L'ultimo bit, quello a destra, pesa 1: è il **bit meno significativo** (in inglese *least significant bit*, LSB). Cambiarlo sposta il numero di 1, mai di più. Cambiare il primo bit (a sinistra) lo sposta di 128.
"""),
    code('''
N_BIT = 8                                        # bit per ogni numero (un valore da 0 a 255)
# I pesi: 1 << k significa "un 1 spostato a sinistra di k posti" = 2 elevato a k. Con k da 7 a 0 -> 128, 64, ... 1.
PESI = [1 << k for k in range(N_BIT - 1, -1, -1)]
BIT_MENO_SIGNIFICATIVO = 0                       # il piano/posizione 0 è l'ultimo bit, quello che pesa 1
print("pesi:", PESI)


# In binario: numero 0..255 -> stringa di 8 cifre 0/1
def in_binario(valore):
    return format(valore, "08b")                 # "08b" = binario, riempito con zeri a sinistra fino a 8 cifre


# Un bit: (numero, posizione) -> 0 o 1, dove la posizione 0 è l'ultimo bit e la 7 il primo
def bit_di(valore, posizione):
    # >> sposta i bit a destra di "posizione" posti; & 1 tiene solo l'ultimo bit rimasto
    return (valore >> posizione) & 1


# Gli estremi e la coppia 200 / 201
for v in (0, 255, 200, 201):
    # zip mette in coppia ogni peso con il suo bit; sommando peso*bit si ritrova il numero
    ricostruito = sum(peso * bit for peso, bit in zip(PESI, map(int, in_binario(v))))
    print(f"{v:3d} = {in_binario(v)}   (somma dei pesi dei bit accesi: {ricostruito})")
    assert ricostruito == v

assert in_binario(200) == "11001000" and in_binario(201) == "11001001"
# 200 e 201 differiscono solo nell'ultimo bit: il grigio cambia di 1 su 255, meno dello 0,4%
print("differenza 200 -> 201:", 201 - 200, "su", BIANCO, f"= {100 * 1 / BIANCO:.2f}%")
print("ultimo bit di 200:", bit_di(200, 0), "  di 201:", bit_di(201, 0))
print("primo bit di 200:", bit_di(200, 7), "  di 72:", bit_di(72, 7), "  (72 = 01001000 è 200 senza il bit da 128)")
'''),
    md("""
## 3. Gli otto piani di bit

Se prendiamo da tutta l'immagine **solo il bit numero 7** (il primo, quello da 128) otteniamo una nuova immagine di soli 0 e 1: il **piano di bit 7**. Poi il piano 6, e così via fino al piano 0, che raccoglie gli ultimi bit di tutti i pixel.

I piani alti portano la forma dell'immagine; l'ultimo porta soltanto il disturbo più fine. Guardiamoli tutti e otto.
"""),
    code('''
N_RIGHE_GRIGLIA, N_COLONNE_GRIGLIA = 2, 4        # 8 piani in una griglia 2 x 4


# Piano di bit: (immagine, posizione del bit) -> matrice di soli 0 e 1 della stessa forma
def piano(immagine, posizione):
    return (immagine >> posizione) & 1           # >> porta il bit voluto in fondo, & 1 scarta tutti gli altri


fig, assi = plt.subplots(N_RIGHE_GRIGLIA, N_COLONNE_GRIGLIA, figsize=(11, 5))
# assi.ravel() mette i 2x4 grafici in fila; i piani vanno dal 7 (il più importante) allo 0
for asse, posizione in zip(assi.ravel(), range(N_BIT - 1, -1, -1)):
    asse.imshow(piano(img, posizione), cmap="gray", vmin=0, vmax=1)
    asse.set_title(f"piano {posizione} (peso {1 << posizione})", fontsize=9)
    asse.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
In alto a sinistra il piano 7 mostra già il paesaggio (chiaro sopra, scuro sotto). Più si scende, più l'immagine si perde. L'ultimo piano, il 0, sembra **rumore**: puntini bianchi e neri senza forma. Ed è esattamente lì che nasconderemo i messaggi: se quel piano sembra già rumore, cambiarlo non lascia tracce evidenti.
"""),
    md("""
## 4. Capacità: quanto si può nascondere

Ogni pixel (o ogni colore di un pixel) ha un ultimo bit che possiamo usare. Quindi la capacità è semplice da calcolare:

**bit disponibili = larghezza × altezza × canali × bit usati per canale**

I **canali** sono 1 per il grigio e 3 per il colore RGB. Dividendo per 8 si ottengono i **byte**; un carattere di testo semplice (una lettera senza accento) occupa 1 byte. Le lettere accentate in UTF-8 ne occupano 2.
"""),
    code('''
BIT_PER_BYTE = 8
CANALI_GRIGIO, CANALI_RGB = 1, 3


# Capacità: (larghezza, altezza, canali, bit usati per canale) -> numero di bit nascondibili
def capacita(larghezza, altezza, canali, bit_usati=1):
    return larghezza * altezza * canali * bit_usati


# Il conto fatto a mano, per l'immagine 1024 x 768 a colori che usa anche Johnson e Jajodia nell'articolo del 1998
bit_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} pixel;  x 3 canali = {bit_1024:,} bit;  / 8 = {bit_1024 // BIT_PER_BYTE:,} byte".replace(",", "."))
assert capacita(1024, 768, CANALI_RGB) == 2_359_296
assert capacita(1024, 768, CANALI_RGB) // BIT_PER_BYTE == 294_912

# La tabella per alcune dimensioni
DIMENSIONI = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'dimensioni':>12} {'canali':>7} {'bit':>12} {'caratteri':>11}")
for larghezza, altezza in DIMENSIONI:
    for canali in (CANALI_GRIGIO, CANALI_RGB):
        bit = capacita(larghezza, altezza, canali)
        # // è la divisione intera: quanti byte interi stanno in "bit" bit
        print(f"{larghezza:>6} x {altezza:<4} {canali:>7} {bit:>12,} {bit // BIT_PER_BYTE:>11,}".replace(",", "."))

# Usare 2 bit per canale raddoppia la capacità, ma cambia i valori fino a 3 (due bit valgono 2 e 1)
print()
print("1024 x 768 RGB, 1 bit per canale:", capacita(1024, 768, CANALI_RGB, 1) // BIT_PER_BYTE, "byte")
print("1024 x 768 RGB, 2 bit per canale:", capacita(1024, 768, CANALI_RGB, 2) // BIT_PER_BYTE, "byte (ma i valori cambiano fino a 3)")
'''),
    md("""
Una pagina di testo di circa 2000 caratteri sta in una piccola immagine; un'immagine con 294.912 byte disponibili ne conterrebbe circa 147 di quelle pagine. Il prezzo è che **ogni bit nascosto cambia (forse) un numero**: se riempiamo tutta la capacità cambiamo circa la metà dei valori, e la statistica dell'immagine cambia (lo vedremo al punto 7).
"""),
    md("""
## 5. Disegnare una parola nell'ultimo piano

Primo esperimento: invece di un testo, nascondiamo un **disegno**. Scriviamo la parola **FARO** come bitmap (un'immagine di 0 e 1) e la mettiamo, pixel per pixel, nell'ultimo bit dell'immagine. Per disegnare le lettere ci serve un **carattere a matrice 5×7**: ogni lettera è una griglia di 5 colonne e 7 righe, `#` = bit 1, `.` = bit 0.

Per cambiare l'ultimo bit useremo due operazioni sui bit:
- `valore & 0b11111110` **azzera** l'ultimo bit e lascia intatti gli altri sette (la *maschera*);
- `... | bit` poi **accende** l'ultimo bit se `bit` vale 1 (`|` è l'OR).
"""),
    code('''
SCALA = 3                                        # ogni quadratino della lettera diventa un blocco 3 x 3 pixel
SPAZIO_COLONNE = 1                               # colonne vuote tra una lettera e l'altra (prima della scala)
MASCHERA_ALTI = 0b11111110                       # tiene i sette bit alti e azzera l'ultimo
PAROLA = "FARO"                                  # la parola da disegnare

# Il carattere 5 x 7: una riga di testo per ogni riga della lettera
FONT = {
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}


# Parola in bitmap: (parola, larghezza, altezza, scala) -> matrice 0/1 della forma dell'immagine, parola al centro
def parola_in_bitmap(parola, larghezza, altezza, scala=SCALA):
    righe_font = 7
    colonne_lettera = 5
    # per ogni riga del font incolliamo le righe di tutte le lettere, separate da colonne vuote
    righe = []
    for r in range(righe_font):
        riga = ("." * SPAZIO_COLONNE).join(FONT[lettera][r] for lettera in parola)
        righe.append([1 if c == "#" else 0 for c in riga])   # lista di 0/1: # diventa 1, . diventa 0
    piccola = np.array(righe, dtype=np.uint8)
    grande = np.kron(piccola, np.ones((scala, scala), dtype=np.uint8))   # kron ingrandisce: ogni bit diventa un blocco scala x scala
    mappa = np.zeros((altezza, larghezza), dtype=np.uint8)               # fondo di zeri grande come l'immagine
    r0 = (altezza - grande.shape[0]) // 2                                # // = divisione intera: riga di partenza per centrare
    c0 = (larghezza - grande.shape[1]) // 2
    mappa[r0:r0 + grande.shape[0], c0:c0 + grande.shape[1]] = grande     # incolla la parola al centro
    return mappa


# Scrivi nel piano 0: (immagine, matrice di bit) -> nuova immagine con l'ultimo bit di ogni pixel sostituito
def scrivi_piano_0(immagine, bit):
    return (immagine & MASCHERA_ALTI) | bit      # & azzera l'ultimo bit, | ci mette il nuovo


mappa_parola = parola_in_bitmap(PAROLA, LARGHEZZA, ALTEZZA)
img_faro = scrivi_piano_0(img, mappa_parola)

# Di quanto è cambiata l'immagine? Convertiamo in int16 per poter sottrarre senza "giri" sotto zero (uint8 non ha segno)
differenza = np.abs(img_faro.astype(np.int16) - img.astype(np.int16))
print("differenza massima:", differenza.max(), "  pixel cambiati:", int((differenza > 0).sum()), "su", img.size)
assert differenza.max() <= 1                    # un solo bit cambiato = al massimo 1 livello di grigio

fig, assi = plt.subplots(1, 3, figsize=(12, 3.4))
assi[0].imshow(img, cmap="gray", vmin=NERO, vmax=BIANCO); assi[0].set_title("originale")
assi[1].imshow(img_faro, cmap="gray", vmin=NERO, vmax=BIANCO); assi[1].set_title("con la parola nascosta")
assi[2].imshow(piano(img_faro, BIT_MENO_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); assi[2].set_title("piano 0 dell'immagine nuova")
for asse in assi:
    asse.axis("off")
plt.tight_layout()
plt.show()
# la lettura: il piano 0 dell'immagine nuova è esattamente la bitmap che avevamo scritto
assert np.array_equal(piano(img_faro, BIT_MENO_SIGNIFICATIVO), mappa_parola)
'''),
    md("""
A occhio le prime due immagini sono uguali (la differenza massima è 1 su 255), ma il **piano 0** mostra la parola. Questo è l'**attacco visivo**: a chi sospetta basta guardare l'ultimo piano. Qui la parola si vede perché abbiamo scritto tutto il piano con zeri e uni **ordinati**; un messaggio vero, di bit sparpagliati e dall'aspetto casuale, non si vedrebbe così. È quello che facciamo nel punto 6.
"""),
    md("""
## 6. Un testo nascosto, con i bit sparpagliati

Nella parte 2 i bit del messaggio andavano nei primi pixel, uno dopo l'altro. Qui facciamo diversamente: i bit vanno in posti **sparpagliati**, in un ordine casuale che dipende da una **chiave** (un numero). Chi non ha la chiave non sa dove guardare, e il piano 0 non mostra più forme.

Il messaggio è preceduto da un'**intestazione** di 16 bit con la sua lunghezza in byte, così chi legge sa quando fermarsi. Chi scrive e chi legge generano la **stessa permutazione** (lo stesso ordine casuale) usando lo stesso seme.
"""),
    code('''
BIT_INTESTAZIONE = 16                            # 16 bit per scrivere la lunghezza del testo (fino a 65535 byte)
CHIAVE = 31415                                   # il seme segreto: stesso seme, stessa permutazione
MESSAGGIO = "Il faro si accende alle nove."      # un messaggio di prova (non è la soluzione di nessun rompicapo)


# Da testo a bit: stringa -> lista di 0/1 (UTF-8, 8 bit per byte, bit più pesante per primo)
def testo_a_bit(testo):
    dati = testo.encode("utf-8")                 # stringa -> byte
    return [(byte >> k) & 1 for byte in dati for k in range(N_BIT - 1, -1, -1)]   # per ogni byte, i suoi 8 bit da sinistra a destra


# Da bit a testo: lista di 0/1 -> stringa (l'operazione inversa)
def bit_a_testo(bit):
    # ogni gruppo di 8 bit torna un byte: il bit i-esimo vale 2 elevato a (7 - i), quindi si somma b << (7 - i)
    dati = bytes(sum(b << (N_BIT - 1 - i) for i, b in enumerate(bit[n:n + N_BIT])) for n in range(0, len(bit), N_BIT))
    return dati.decode("utf-8", errors="replace")   # "replace": se i byte non sono testo valido, mette il simbolo ? al loro posto


# Ordine dei pixel: (quanti pixel, chiave) -> permutazione casuale degli indici 0..n-1, uguale per chi scrive e per chi legge
def ordine_pixel(n_pixel, chiave):
    return np.random.default_rng(chiave).permutation(n_pixel)


# Nascondi: (immagine, testo, chiave) -> nuova immagine con intestazione e testo sparpagliati nell'ultimo bit
def nascondi_sparso(immagine, testo, chiave):
    byte_testo = len(testo.encode("utf-8"))
    bit = [(byte_testo >> k) & 1 for k in range(BIT_INTESTAZIONE - 1, -1, -1)] + testo_a_bit(testo)   # lunghezza + testo
    piatta = immagine.ravel().copy()             # ravel: la matrice diventa una fila unica di pixel; copy: non tocchiamo l'originale
    assert len(bit) <= piatta.size, "messaggio troppo lungo per questa immagine"
    posti = ordine_pixel(piatta.size, chiave)[:len(bit)]          # i primi len(bit) posti dell'ordine casuale
    piatta[posti] = (piatta[posti] & MASCHERA_ALTI) | np.array(bit, dtype=np.uint8)   # stessa maschera di prima, ma solo in quei posti
    return piatta.reshape(immagine.shape)


# Leggi: (immagine, chiave) -> testo letto negli stessi posti
def leggi_sparso(immagine, chiave):
    piatta = immagine.ravel()
    posti = ordine_pixel(piatta.size, chiave)
    ultimi = (piatta[posti] & 1).tolist()        # & 1 tiene solo l'ultimo bit di ogni pixel, nell'ordine della chiave
    byte_testo = sum(b << (BIT_INTESTAZIONE - 1 - i) for i, b in enumerate(ultimi[:BIT_INTESTAZIONE]))   # rimetto insieme i 16 bit
    fine = BIT_INTESTAZIONE + byte_testo * N_BIT
    if fine > len(ultimi):
        return "(intestazione senza senso: la chiave è sbagliata?)"
    return bit_a_testo(ultimi[BIT_INTESTAZIONE:fine])


img_sparsa = nascondi_sparso(img, MESSAGGIO, CHIAVE)
letto = leggi_sparso(img_sparsa, CHIAVE)
print("letto con la chiave giusta:", repr(letto))
assert letto == MESSAGGIO
print("letto con una chiave sbagliata:", repr(leggi_sparso(img_sparsa, CHIAVE + 1))[:70])

diff = np.abs(img_sparsa.astype(np.int16) - img.astype(np.int16))
print("differenza massima:", diff.max(), " pixel cambiati:", int((diff > 0).sum()), "su", img.size)
assert diff.max() <= 1

fig, assi = plt.subplots(1, 2, figsize=(9, 3.4))
assi[0].imshow(piano(img, BIT_MENO_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); assi[0].set_title("piano 0 originale")
assi[1].imshow(piano(img_sparsa, BIT_MENO_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); assi[1].set_title("piano 0 con il messaggio")
for asse in assi:
    asse.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
I due piani 0 sembrano entrambi rumore: a occhio non si distingue quale contiene il messaggio. E chi legge con la chiave sbagliata trova solo caratteri senza senso. Attenzione però: **nascondere bene alla vista non vuol dire nascondere ai calcoli**. Lo vediamo adesso.
"""),
    md("""
## 7. Le coppie di valori: un test statistico semplice

Nel 1999 **Andreas Westfeld e Andreas Pfitzmann** (*Attacks on Steganographic Systems*) descrissero un attacco statistico al bit meno significativo. L'idea parte da un fatto: cambiare l'ultimo bit sposta un valore **all'interno di una coppia**, `2k` ↔ `2k+1` (per esempio 100 ↔ 101, mai 101 ↔ 102). Quindi l'embedding mescola i due numeri della coppia, e se i bit nascosti sono casuali (50% zeri, 50% uni) alla fine **i due valori di ogni coppia compaiono quasi lo stesso numero di volte**.

Una foto non toccata, invece, spesso ha coppie sbilanciate. Il test conta quanti pixel hanno ogni valore e confronta i due membri di ogni coppia.

**Cosa misura il chi-quadro (χ²) che calcoliamo.** Per ogni coppia con *a* pixel di valore `2k` e *b* di valore `2k+1`, il termine `(a − b)² / (a + b)` è piccolo se i due conteggi sono quasi uguali e grande se sono molto diversi. Sommiamo i termini e dividiamo per il numero di coppie: ottieni il **punteggio**. Con coppie uguali "per caso" il punteggio sta vicino a **1**; molto sopra 1 vuol dire coppie nettamente sbilanciate, come in un'immagine non modificata di questo tipo.

Per i test serve un'immagine più grande (320 × 240) e con tutti i valori presenti. Ne usiamo due versioni: una **liscia** e una **ritoccata** (scurita con un fattore 0,62 e arrotondata, come succede ritoccando una foto: i conteggi dei valori diventano irregolari).
"""),
    code('''
LARGHEZZA_GRANDE, ALTEZZA_GRANDE = 320, 240      # un'immagine più grande: servono molti pixel per avere statistiche stabili
SIGMA_GRANDE = 3.0                               # più grana, così compaiono tutti i valori
FATTORE_SCURO = 0.62                             # il "ritocco": ogni valore viene moltiplicato per 0,62 e arrotondato
SOGLIA_CONTEGGIO = 10                            # saltiamo le coppie con meno di 10 pixel in tutto (conteggi troppo piccoli)
SEME_RANDOM = 99                                 # seme dei bit casuali che nascondiamo
QUOTE = (0.0, 0.25, 0.5, 1.0)                    # quanta parte dei pixel useriamo per i bit nascosti: 0%, 25%, 50%, 100%

cover_liscia = paesaggio(LARGHEZZA_GRANDE, ALTEZZA_GRANDE, 5, sigma=SIGMA_GRANDE)
# ritocco: moltiplico, arrotondo (rint), tengo in 0..255 e torno a uint8
cover_ritoccata = np.clip(np.rint(cover_liscia.astype(float) * FATTORE_SCURO), NERO, BIANCO).astype(np.uint8)


# Conteggi: immagine -> vettore di 256 numeri, quanti pixel hanno ciascun valore 0..255
def conteggi(immagine):
    return np.bincount(immagine.ravel(), minlength=BIANCO + 1)


# Punteggio delle coppie: immagine -> chi-quadro diviso il numero di coppie usate (circa 1 = coppie uguali per caso)
def punteggio_coppie(immagine):
    h = conteggi(immagine).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = conteggi di 0,2,4,... ; h[1::2] = conteggi di 1,3,5,...
    totale = a + b
    usabili = totale >= SOGLIA_CONTEGGIO         # solo le coppie con abbastanza pixel
    termini = (a - b) ** 2 / np.where(usabili, totale, 1)   # np.where evita divisioni per zero nelle coppie scartate
    return termini[usabili].sum() / usabili.sum()


# Embedding casuale: (immagine, quota di pixel usati, seme) -> immagine con bit casuali nell'ultimo bit di quella quota di pixel
def incolla_bit_casuali(immagine, quota, seme):
    rng = np.random.default_rng(seme)
    piatta = immagine.ravel().copy()
    n = int(quota * piatta.size)                 # quanti pixel cambiamo
    posti = rng.permutation(piatta.size)[:n]     # n posti a caso
    piatta[posti] = (piatta[posti] & MASCHERA_ALTI) | rng.integers(0, 2, n).astype(np.uint8)   # bit casuali 0/1
    return piatta.reshape(immagine.shape)


print(f"{'quota usata':>12} {'liscia':>8} {'ritoccata':>10}")
for quota in QUOTE:
    p_liscia = punteggio_coppie(incolla_bit_casuali(cover_liscia, quota, SEME_RANDOM))
    p_ritoc = punteggio_coppie(incolla_bit_casuali(cover_ritoccata, quota, SEME_RANDOM))
    print(f"{quota:>11.0%} {p_liscia:>8.2f} {p_ritoc:>10.2f}")

# Istogramma di alcune coppie, prima e dopo l'embedding al 100% (immagine ritoccata)
stego_100 = incolla_bit_casuali(cover_ritoccata, 1.0, SEME_RANDOM)
PRIMO_VALORE, N_COPPIE_MOSTRATE = 60, 6          # mostriamo i valori 60..71, cioè sei coppie
valori = np.arange(PRIMO_VALORE, PRIMO_VALORE + 2 * N_COPPIE_MOSTRATE)
fig, assi = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for asse, immagine, titolo in ((assi[0], cover_ritoccata, "prima"), (assi[1], stego_100, "dopo (100% bit casuali)")):
    h = conteggi(immagine)[valori]
    colori = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in valori]   # % 2: resto della divisione per 2, 0 = pari (blu), 1 = dispari (arancio)
    asse.bar(valori, h, color=colori)
    asse.set_title(f"{titolo}: pari (blu) e dispari (arancio)")
    asse.set_xticks(valori)
plt.tight_layout()
plt.show()

assert punteggio_coppie(cover_ritoccata) > 10 * punteggio_coppie(stego_100)    # la differenza qui è netta
'''),
    md("""
Nell'immagine ritoccata, **prima** le barre di ogni coppia sono molto diverse; **dopo** i due colori di ogni coppia diventano quasi uguali e il punteggio scende verso 1, in modo graduale al crescere della quota. Nell'immagine liscia il punteggio parte più basso e scende meno.

Cosa **non** abbiamo dimostrato:
- questo è un test **semplice**, per capire l'idea. Se l'immagine di partenza ha coppie già quasi uguali, o se si nasconde poco (la quota è bassa), il punteggio non basta;
- un punteggio da solo non dice "c'è un messaggio", dice solo "questa immagine ha una statistica che ricorda quella di un'immagine con bit casuali dentro";
- i rilevatori veri, nati dopo l'articolo del 1999, sono **più raffinati** e funzionano anche con messaggi corti. Lo scopo di questa cella è mostrare che nascondere nell'ultimo bit **cambia la statistica**, anche se l'occhio non vede niente.
"""),
    md("""
## 8. Cosa rompe il messaggio

Nell'immagine PNG ogni valore resta com'è. Ma molte immagini online sono **JPEG**, un formato che riduce lo spazio **buttando via i dettagli più fini**, proprio quelli dell'ultimo bit. Johnson e Jajodia (1998) avvertono infatti che i metodi sull'ultimo bit non resistono alla compressione con perdita. Misuriamolo.

Il test: scriviamo bit casuali in tutto il piano 0, poi sottoponiamo l'immagine a vari "danni" e contiamo **quanti bit letti sono diversi da quelli scritti**. Se il messaggio si salvasse, la percentuale sarebbe 0%. Un bit casuale tirato a sorte sbaglia nel 50% dei casi: ~50% significa che il messaggio è perso del tutto.
"""),
    code('''
import io
from PIL import Image

QUALITA_JPEG = (100, 95, 90, 75, 50)             # qualità JPEG da provare (100 = la migliore)
SEME_MESSAGGIO = 7                               # seme dei bit casuali del test


# Percentuale di bit sbagliati: (bit scritti, immagine letta) -> % di ultimi bit diversi da quelli scritti
def percentuale_errori(bit_scritti, immagine_letta):
    return 100 * float(np.mean((immagine_letta & 1) != bit_scritti))   # != confronta pixel per pixel; mean di True/False = la quota di diversi


# Danno 1: quantizzazione a multipli di 4 (arrotonda ogni valore al multiplo di 4 più vicino verso il basso)
def arrotonda_a_4(immagine):
    return (immagine // 4) * 4                   # // = divisione intera, poi di nuovo x4: i due ultimi bit diventano 0


# Danno 2: rumore di +-1 sulla metà dei pixel
def rumore_piu_meno_1(immagine, seme=SEME_MESSAGGIO):
    rng = np.random.default_rng(seme)
    passo = rng.integers(-1, 2, immagine.shape) * (rng.random(immagine.shape) < 0.5)   # -1, 0 o +1, ma solo nella metà dei pixel
    return np.clip(immagine.astype(np.int16) + passo, NERO, BIANCO).astype(np.uint8)


# Danno 3: sfocatura 3 x 3 (ogni pixel diventa la media di sé e degli 8 vicini)
def sfoca_3x3(immagine):
    f = np.pad(immagine.astype(float), 1, mode="edge")   # pad: aggiunge una cornice di 1 pixel copiando il bordo
    h, w = immagine.shape
    # somma le 9 versioni dell'immagine spostate di -1, 0, +1 in verticale e in orizzontale, poi divide per 9
    somma = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(somma / 9).astype(np.uint8)


# Danno 4: JPEG in memoria (senza salvare file): (immagine, qualità) -> immagine dopo compressione e riapertura
def passa_da_jpeg(immagine, qualita):
    buffer = io.BytesIO()                        # un "file" che vive solo nella memoria
    Image.fromarray(immagine, "L").save(buffer, format="JPEG", quality=qualita)   # "L" = grigio a 8 bit
    buffer.seek(0)                               # torniamo all'inizio del file prima di rileggerlo
    return np.array(Image.open(buffer))


# Danno 0, per confronto: PNG in memoria (compressione senza perdita)
def passa_da_png(immagine):
    buffer = io.BytesIO()
    Image.fromarray(immagine, "L").save(buffer, format="PNG")
    buffer.seek(0)
    return np.array(Image.open(buffer))


bit_scritti = np.random.default_rng(SEME_MESSAGGIO).integers(0, 2, img.shape).astype(np.uint8)   # un bit casuale per pixel
stego_piena = scrivi_piano_0(img, bit_scritti)

risultati = {"PNG (senza perdita)": percentuale_errori(bit_scritti, passa_da_png(stego_piena)),
             "arrotonda a multipli di 4": percentuale_errori(bit_scritti, arrotonda_a_4(stego_piena)),
             "rumore +-1 su metà pixel": percentuale_errori(bit_scritti, rumore_piu_meno_1(stego_piena)),
             "sfocatura 3x3": percentuale_errori(bit_scritti, sfoca_3x3(stego_piena))}
for q in QUALITA_JPEG:
    risultati[f"JPEG qualità {q}"] = percentuale_errori(bit_scritti, passa_da_jpeg(stego_piena, q))

for nome, errori in risultati.items():
    print(f"{nome:>28}: {errori:5.1f}% di bit sbagliati")

assert risultati["PNG (senza perdita)"] == 0.0                              # il PNG conserva tutti i bit
assert risultati["JPEG qualità 100"] > 0                                     # anche la qualità massima non conserva tutti i bit
assert all(risultati[f"JPEG qualità {q}"] > 40 for q in QUALITA_JPEG if q <= 95)   # da qualità 95 in giù il messaggio è perso

fig, asse = plt.subplots(figsize=(9, 3.6))
asse.barh(list(risultati.keys())[::-1], list(risultati.values())[::-1], color="#555555")   # [::-1] inverte l'ordine, così il primo sta in alto
asse.axvline(50, color="#cc3333", linestyle="--")      # 50% = bit tirati a sorte
asse.set_xlabel("bit sbagliati (%)  (la linea rossa è il 50%: messaggio perso)")
plt.tight_layout()
plt.show()
'''),
    md("""
Il PNG conserva tutto (0%). Arrotondare, sfocare o comprimere con perdita rovina i bit: con l'arrotondamento a multipli di 4, la sfocatura e il JPEG da qualità 95 in giù l'errore è attorno al 50%, cioè il messaggio sparisce; il rumore di ±1 ne sbaglia circa un terzo. Anche il JPEG con qualità 100 non è esatto: in questa immagine i bit sbagliati sono pochi ma non zero, e per un messaggio un solo bit sbagliato può cambiare una lettera. Chi vuole un messaggio che sopravviva a una ricompressione deve usare altre tecniche (che lavorano sui coefficienti del JPEG, non sui pixel) e correggere gli errori. Questo laboratorio si ferma qui.
"""),
    md("""
## 9. Tre esercizi per te

Le soluzioni non ci sono: le trovi eseguendo il codice.

**Esercizio 1: capacità.** Una pagina di un libro ha circa 2000 caratteri senza accenti. Quante pagine nasconderesti in un'immagine 640 × 480 a colori usando 1 bit per canale? E con 2 bit? Usa la funzione `capacita`.
"""),
    code('''
# Esercizio 1: quante pagine da 2000 caratteri (1 byte l'uno) stanno in 640 x 480 RGB?
CARATTERI_PER_PAGINA = 2000
bit_usati_prova = 1                              # prova anche 2
byte_disponibili = capacita(640, 480, CANALI_RGB, bit_usati_prova) // BIT_PER_BYTE
print("pagine:", byte_disponibili // CARATTERI_PER_PAGINA)
'''),
    md("""
**Esercizio 2: un'altra parola.** Il carattere `FONT` contiene solo quattro lettere. Aggiungi la **L** (5 colonne, 7 righe, `#` e `.`) e disegna la parola "LORA" (le altre tre lettere ci sono già) o un'altra che ti piace, definendo le lettere che mancano. Poi guarda il piano 0.
"""),
    code('''
# Esercizio 2: aggiungi lettere a FONT e cambia PAROLA_MIA
FONT["L"] = ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]
PAROLA_MIA = "LORA"                              # cambia questa parola (usa solo lettere che sono nel FONT)
img_mia = scrivi_piano_0(img, parola_in_bitmap(PAROLA_MIA, LARGHEZZA, ALTEZZA))
plt.figure(figsize=(5, 3.4))
plt.imshow(piano(img_mia, BIT_MENO_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Esercizio 3: un altro piano.** Se nascondiamo la bitmap nel piano 3 invece che nel piano 0, di quanto cambia l'immagine (differenza massima) e a che punto l'occhio comincia a vedere la parola in superficie? Prova con i piani 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Esercizio 3: scrivi la bitmap nel piano p (non solo nel piano 0)
PIANO_PROVA = 3                                  # cambia da 0 a 7 e rilancia


# Scrivi in un piano qualsiasi: (immagine, bit, posizione) -> immagine con quel bit sostituito
def scrivi_in_piano(immagine, bit, posizione):
    maschera = BIANCO ^ (1 << posizione)         # ^ = XOR: 255 con un solo bit spento, quello della posizione
    return (immagine & maschera) | (bit << posizione)   # azzero quel bit e ci metto il nuovo, spostato al suo posto


img_piano = scrivi_in_piano(img, mappa_parola, PIANO_PROVA)
diff_piano = np.abs(img_piano.astype(np.int16) - img.astype(np.int16)).max()
print(f"piano {PIANO_PROVA}: differenza massima {diff_piano}")
plt.figure(figsize=(5, 3.4))
plt.imshow(img_piano, cmap="gray", vmin=NERO, vmax=BIANCO)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Per andare avanti

- La storia (dall'inchiostro invisibile al micropunto) e il rompicapo da risolvere a mano sono nell'**[articolo della parte 9]({ART})**.
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Il paesaggio è generato da una formula, le parole e i messaggi sono inventati per questo notebook. Fonti citate: N. F. Johnson e S. Jajodia, "Exploring Steganography: Seeing the Unseen", IEEE Computer, 1998; A. Westfeld e A. Pfitzmann, "Attacks on Steganographic Systems", Information Hiding, 1999.*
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
