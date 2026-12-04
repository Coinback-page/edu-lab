"""Build the Italian notebook for 'Crittografia, parte 8' (la macchina Lorenz e Colossus) for the edu-lab repo.

Usage: python tools/build_lorenz.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs, like the other notebooks). The builder then executes
a copy of it with nbconvert to check that every cell and every assert runs; with --keep-outputs
the executed copy replaces the clean file.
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
OUT = ROOT / "it/crittografia/08-macchina-lorenz-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/it/blog/edu/crittografia-parte-8/?{UTM}"
ART5 = f"https://coinback.page/it/blog/edu/crittografia-parte-5/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Data for the exercises, computed here with fixed seeds (the notebook shows only the results).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 as in Tutte (impulse 1 on the left, x = cross = 1); same table as the notebook
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


def from_bits(bits):
    s = "".join("x" if b else "." for b in bits)
    return INV.get(s, "?")


# Exercise 1: a short Italian word, a key of five letters, the cipher the reader must decrypt
EX1_PLAIN = "MILANO"
EX1_KEY = "KBJTZG"
# cipher letters (may fall on codes that are not letters; keep it as a list of dot/cross strings)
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
            "language": "it",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# La macchina Lorenz in Python: il Vernam a ruote e il metodo a righe di Tutte

Questo è il laboratorio della **[parte 8 della serie sulla crittografia]({ART})** di CoinBack Edu.
Nell'articolo ci sono la storia della macchina Lorenz (i britannici la chiamavano *Tunny*), di William Tutte e di Colossus, e il rompicapo da risolvere a mano:
**risolvilo prima lì**, qui non c'è la sua soluzione. In questo notebook trovi invece esercizi nuovi, con altri dati.

La Lorenz è il cifrario di Vernam della [parte 5]({ART5}) con un'unica differenza: la chiave non è un nastro casuale, la **produce una macchina** con dodici ruote. Una chiave prodotta da una macchina si ripete, anche se dopo molto tempo, e ha una struttura. Tutte la trovò guardando una sola riga di punti e croci.

Faremo sei cose:

1. il **codice a 5 bit** dei telescriventi e lo **XOR**;
2. una piccola **macchina Lorenz** con dodici ruote dalle misure vere (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37);
3. la **profondità**: due messaggi quasi uguali con la stessa chiave;
4. il **metodo a righe**: trovare il periodo di una ruota scrivendo la chiave su righe di larghezza diversa;
5. il **conteggio "1+2"**, per capire perché servì una macchina (Colossus);
6. esercizi con dati nuovi.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 1. Cinque bit per lettera, e lo XOR

Un telescrivente non trasmette le lettere ma **cinque segnali** acceso/spento, perché con 5 bit si fanno 2⁵ = 32 combinazioni: 26 lettere e 6 segni speciali (spazio, a capo...). Su un nastro di carta ogni segnale è un foro (**croce**, `x`, vale 1) o niente (**punto**, `.`, vale 0). I cinque segnali si chiamano **impulsi** e si numerano da 1 a 5 **da sinistra**, come faceva Tutte: l'impulso 1 è quello a sinistra.

Attenzione: le tabelle moderne di questo codice (ITA2) scrivono i bit in ordine opposto. Qui usiamo l'ordine di Tutte.

L'addizione tra segnali è lo **XOR**: croce con croce dà punto, punto con punto dà punto, croce con punto (o punto con croce) dà croce. È una somma "senza riporto": `1 + 1 = 0`. Il cifrato è il chiaro più la chiave, segnale per segnale. Siccome `(M + K) + K = M`, la **stessa** operazione cifra e decifra.
"""),
    code('''
import random

N_IMPULSI = 5          # segnali (impulsi) per ogni lettera del telescrivente
PUNTO, CROCE = ".", "x"   # nastro senza foro (0) e con foro (1), come sui fogli di Bletchley

# Il codice a 5 bit (ITA2) nell'ordine di Tutte: impulso 1 a sinistra. Lo spazio tra le parole è scritto "9".
TABELLA = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# Gli altri cinque segni a 5 bit (ritorno a capo, nuova riga, cambio cifre/lettere, tutti punti): sono segni di
# servizio. Qui li chiamiamo con nomi di comodo per poter stampare qualsiasi chiave cifrata.
SEGNI_DI_SERVIZIO = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
DA_SEGNO_A_LETTERA = {segno: lettera for lettera, segno in TABELLA.items()}
DA_SEGNO_A_LETTERA.update(SEGNI_DI_SERVIZIO)
assert len(DA_SEGNO_A_LETTERA) == 2 ** N_IMPULSI      # tutte e 32 le combinazioni hanno un nome
DA_LETTERA_A_SEGNO = {lettera: segno for segno, lettera in DA_SEGNO_A_LETTERA.items()}   # il verso opposto

def a_bit(testo):
    """Trasforma un testo (lettere maiuscole e 9 per lo spazio) in una lista di gruppi di 5 bit."""
    return [[1 if c == CROCE else 0 for c in DA_LETTERA_A_SEGNO[lettera]] for lettera in testo]

def a_testo(gruppi):
    """Il contrario di a_bit: da gruppi di 5 bit alle lettere (i segni di servizio compaiono come 3 4 + 8 /)."""
    return "".join(DA_SEGNO_A_LETTERA["".join(CROCE if b else PUNTO for b in g)] for g in gruppi)

def xor_testi(a, b):
    """Somma segnale per segnale (XOR) di due liste di gruppi di 5 bit della stessa lunghezza."""
    # zip affianca un gruppo di a con il gruppo corrispondente di b; ^ è lo XOR su due bit
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def segni(gruppi):
    """Scrive i gruppi di 5 bit come punti e croci, separati da spazi (per leggerli bene)."""
    return " ".join("".join(CROCE if b else PUNTO for b in g) for g in gruppi)

# Un esempio con parola e chiave inventate: ogni lettera del chiaro si somma a una lettera della chiave
chiaro = "TORINO"
chiave = "KMQAWZ"
cifrato = xor_testi(a_bit(chiaro), a_bit(chiave))
print("chiaro :", segni(a_bit(chiaro)), "  ", chiaro)
print("chiave :", segni(a_bit(chiave)), "  ", chiave)
print("cifrato:", segni(cifrato), "  ", a_testo(cifrato))

# Sommando due volte la stessa chiave si torna al chiaro
indietro = xor_testi(cifrato, a_bit(chiave))
print("di nuovo con la chiave:", a_testo(indietro))
assert a_testo(indietro) == chiaro
'''),
    md("""
Nota che il cifrato può cadere su un segno di servizio (`3`, `4`, `+`, `8`, `/`): i telescriventi lo trasmettevano come qualsiasi altro. Per questo nei messaggi cifrati dalla Lorenz compaiono anche quei simboli.

Se la chiave fosse casuale e usata una volta sola, saremmo nel Vernam della parte 5, che non si può rompere. La Lorenz però ricava la chiave da **dodici ruote** che girano: vediamo come.

## 2. Una piccola Lorenz

La macchina ha dodici ruote, ognuna con un certo numero di **perni** (*pin*) che possono essere alzati (croce) o abbassati (punto). Sono tutte di lunghezze diverse, **prime tra loro** (nessuna coppia ha divisori in comune, quindi il giro completo è lunghissimo):

- cinque ruote **chi** (periodi 41, 31, 29, 26, 23), una per impulso, che avanzano di un passo **a ogni lettera**;
- cinque ruote **psi** (periodi 43, 47, 51, 53, 59), una per impulso, che avanzano **solo qualche volta**;
- due ruote **motore** (61 e 37) che decidono quando: la ruota da 61 avanza a ogni lettera; la ruota da 37 avanza quando la 61 mostra una croce; le cinque psi avanzano quando la 37 mostra una croce.

Per ogni impulso il bit della chiave è il **chi più lo psi** (XOR). Cinque bit di chiave danno una lettera di chiave, che si somma alla lettera del messaggio. In questo notebook i perni li scegliamo a caso (con un seme fisso, per ottenere sempre gli stessi risultati): nella macchina vera cambiavano ogni giorno. Un dettaglio che ci servirà: i perni psi li facciamo con **poche croci** (15%), perché Tutte notò che i tedeschi li impostavano con troppe sequenze di tre o più segni uguali di fila: è uno squilibrio che il nostro modello esagera, per rendere visibile l'effetto.
"""),
    code('''
PERIODI_CHI = (41, 31, 29, 26, 23)     # perni delle cinque ruote chi (impulsi 1..5)
PERIODI_PSI = (43, 47, 51, 53, 59)     # perni delle cinque ruote psi (impulsi 1..5)
PERIODO_MOTORE_A = 61                  # ruota motore che gira a ogni lettera
PERIODO_MOTORE_B = 37                  # ruota motore che comanda le psi
PROB_CROCE_CHI = 0.5                   # le ruote chi hanno croci e punti in parti uguali
PROB_CROCE_PSI = 0.15                  # le ruote psi hanno poche croci (vedi sopra)
PROB_CROCE_MOTORE = 0.5                # anche i motori: metà croci, metà punti

# Le dodici ruote hanno periodi a due a due coprimi: lo verifichiamo con il massimo comun divisore
from math import gcd
TUTTI_I_PERIODI = PERIODI_CHI + PERIODI_PSI + (PERIODO_MOTORE_A, PERIODO_MOTORE_B)
assert len(TUTTI_I_PERIODI) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(TUTTI_I_PERIODI) for b in TUTTI_I_PERIODI[i + 1:])

def perni_casuali(generatore, lunghezza, prob_croce):
    """Una ruota: lista di perni, 1 (croce) con probabilità prob_croce, 0 (punto) altrimenti."""
    return [1 if generatore.random() < prob_croce else 0 for _ in range(lunghezza)]

def costruisci_ruote(seme, prob_croce_psi=PROB_CROCE_PSI):
    """Sceglie a caso (con il seme dato) i perni di tutte e dodici le ruote."""
    g = random.Random(seme)             # generatore con seme: stessi numeri a ogni esecuzione
    return {
        "chi": [perni_casuali(g, p, PROB_CROCE_CHI) for p in PERIODI_CHI],
        "psi": [perni_casuali(g, p, prob_croce_psi) for p in PERIODI_PSI],
        "motore_a": perni_casuali(g, PERIODO_MOTORE_A, PROB_CROCE_MOTORE),
        "motore_b": perni_casuali(g, PERIODO_MOTORE_B, PROB_CROCE_MOTORE),
    }

def posizioni_iniziali(seme):
    """Le posizioni di partenza delle dodici ruote (nella macchina vera erano la parte 'segreta' di ogni messaggio)."""
    g = random.Random(seme)
    return {
        "chi": [g.randrange(p) for p in PERIODI_CHI],
        "psi": [g.randrange(p) for p in PERIODI_PSI],
        "motore_a": g.randrange(PERIODO_MOTORE_A),
        "motore_b": g.randrange(PERIODO_MOTORE_B),
    }

def flusso_chiave(ruote, lunghezza, inizio=None, psi_sempre=False):
    """Genera `lunghezza` lettere di chiave (gruppi di 5 bit). Con psi_sempre=True le psi avanzano a ogni lettera."""
    chi = list(inizio["chi"]) if inizio else [0] * N_IMPULSI       # posizione di ogni ruota chi
    psi = list(inizio["psi"]) if inizio else [0] * N_IMPULSI       # posizione di ogni ruota psi
    a = inizio["motore_a"] if inizio else 0                        # posizione del motore da 61
    b = inizio["motore_b"] if inizio else 0                        # posizione del motore da 37
    chiave = []
    for _ in range(lunghezza):
        # il bit di ogni impulso è chi XOR psi, letti nelle posizioni attuali
        chiave.append([ruote["chi"][i][chi[i]] ^ ruote["psi"][i][psi[i]] for i in range(N_IMPULSI)])
        # le psi avanzano se la ruota motore da 37 mostra una croce
        if psi_sempre or ruote["motore_b"][b]:
            psi = [(psi[i] + 1) % PERIODI_PSI[i] for i in range(N_IMPULSI)]
        # la ruota da 37 avanza quando la ruota da 61 mostra una croce
        if ruote["motore_a"][a]:
            b = (b + 1) % PERIODO_MOTORE_B
        a = (a + 1) % PERIODO_MOTORE_A                              # la ruota da 61 avanza sempre
        chi = [(chi[i] + 1) % PERIODI_CHI[i] for i in range(N_IMPULSI)]   # le chi avanzano sempre
    return chiave

RUOTE = costruisci_ruote(seme=42)
INIZIO = posizioni_iniziali(seme=7)
MESSAGGIO = "ATTACCO9ALL9ALBA9DAL9LATO9NORD9DEL9PORTO"
chiave = flusso_chiave(RUOTE, len(MESSAGGIO), INIZIO)
cifrato = a_testo(xor_testi(a_bit(MESSAGGIO), chiave))
decifrato = a_testo(xor_testi(a_bit(cifrato), flusso_chiave(RUOTE, len(MESSAGGIO), INIZIO)))

print("Messaggio:", MESSAGGIO)
print("Cifrato  :", cifrato)
print("Decifrato:", decifrato)
assert decifrato == MESSAGGIO
'''),
    md("""
Chi riceve ha una macchina uguale, con gli stessi perni e le stesse posizioni di partenza: rigenera la stessa chiave e somma di nuovo. Chi non ha le impostazioni vede solo lettere (e qualche segno di servizio) senza senso.

Quanti giri servono perché la chiave **si ripeta**? Per le sole ruote chi (che avanzano sempre) sono i prodotti dei periodi, e il conto lo fa Python:
"""),
    code('''
from math import prod

GIRO_CHI = prod(PERIODI_CHI)           # dopo tante lettere le cinque chi tornano tutte alla posizione iniziale
GIRO_PSI = prod(PERIODI_PSI)           # lo stesso per le cinque psi, se si muovessero a ogni lettera
print(f"Chi: {GIRO_CHI:,} lettere prima di ripetersi".replace(",", "."))
print(f"Psi (se avanzassero sempre): {GIRO_PSI:,} lettere".replace(",", "."))
assert GIRO_CHI == 41 * 31 * 29 * 26 * 23
'''),
    md("""
Più di 22 milioni di lettere per le sole chi: per l'epoca, e per quei messaggi, praticamente una chiave che non si ripete mai. Eppure fu rotta. Il motivo è nella parte seguente.

## 3. Profondità: due messaggi, stessa chiave

Se due messaggi vengono cifrati con **la stessa chiave** (stessa impostazione delle ruote), si dice che sono "in profondità". È l'errore del riuso del nastro che vedemmo nella [parte 5]({ART5}): sommando i due cifrati **la chiave sparisce**, perché `(M1 + K) + (M2 + K) = M1 + M2`.

Qui lo vediamo con due versioni quasi uguali dello stesso rapporto: nella seconda cambiano due parole. Dove i due testi sono uguali la somma dà "tutti punti" (il segno `/`).
"""),
    code('''
M1 = "FLOTTA9PARTE9DA9TARANTO9ALLE9QUATTRO9ROTTA9SUD9NESSUN9CONTATTO9NEMICO"
M2 = "FLOTTA9PARTE9DA9TARANTO9ALLE9QUATTRO9ROTTA9EST9NESSUN9CONTATTO9NAVALE"
assert len(M1) == len(M2)

# La stessa impostazione delle ruote (stessa chiave) per entrambi: ecco l'errore
chiave_profondita = flusso_chiave(RUOTE, len(M1), INIZIO)
C1 = xor_testi(a_bit(M1), chiave_profondita)
C2 = xor_testi(a_bit(M2), chiave_profondita)

somma = xor_testi(C1, C2)               # = M1 + M2: la chiave è sparita
print("C1 + C2 :", a_testo(somma))
assert somma == xor_testi(a_bit(M1), a_bit(M2))
'''),
    md("""
I segni `/` sono i punti in cui i due messaggi coincidono; gli altri segni rivelano **dove** differiscono. Un crittoanalista ora indovina una parola nel primo messaggio, qui `SUD`, e la somma gli restituisce la parola corrispondente nel secondo. Da `C1` e dalla parola ricava anche i pezzi di chiave: è il trucco della parte 5.
"""),
    code('''
POSIZIONE = M1.index("SUD")             # dove la parola comincia (la troverebbe provando tutte le posizioni)
INDOVINATA = "SUD"
pezzo_somma = somma[POSIZIONE:POSIZIONE + len(INDOVINATA)]
# M2 = (C1 + C2) + M1 : sommiamo alla somma la parola indovinata
M2_pezzo = a_testo(xor_testi(pezzo_somma, a_bit(INDOVINATA)))
# la chiave in quel punto = cifrato 1 + parola indovinata
chiave_pezzo = xor_testi(C1[POSIZIONE:POSIZIONE + len(INDOVINATA)], a_bit(INDOVINATA))
print("Se la parola nel primo è", INDOVINATA, "allora nel secondo c'è", M2_pezzo)
print("Pezzo di chiave recuperato:", segni(chiave_pezzo))
assert M2_pezzo == "EST"
assert chiave_pezzo == chiave_profondita[POSIZIONE:POSIZIONE + len(INDOVINATA)]
'''),
    md("""
Con un po' di pezzi di chiave in mano si può cercare la struttura della macchina. Nell'agosto 1941 i britannici ebbero esattamente questo: un operatore tedesco aveva inviato due volte quasi lo stesso messaggio, con la stessa impostazione, e dal confronto si ricavarono circa 4000 lettere di chiave. Il passo successivo, quello di Tutte, è nella parte seguente.

## 4. Il metodo a righe: la chiave ha un periodo nascosto

Prendiamo **solo l'impulso 1** di una lunga chiave: è una sola riga di punti e croci, `chi1 + psi1`. Il bit `chi1` si ripete ogni 41 lettere (la ruota ha 41 perni). Il bit `psi1` si muove solo ogni tanto e ha pochi perni a croce. Scriviamo la riga **a righe di larghezza `w`** una sotto l'altra: se `w` vale 41 (o un suo multiplo) ogni colonna vede sempre lo stesso perno chi, e le colonne diventano quasi uguali dall'alto in basso. Con le larghezze sbagliate le colonne sono un miscuglio.

Per misurarlo contiamo, per ogni larghezza `w`, due cose:

- l'**accordo a distanza** `w`: la frazione di posizioni `i` in cui il bit `i` e il bit `i + w` sono uguali (con una chiave casuale: 50%);
- la **quota della maggioranza**: in ogni colonna prendiamo il segno più frequente e contiamo quanti bit lo condividono (con colonne casuali è circa il 50%, e un po' di più quando le righe sono poche).
"""),
    code('''
import time

LUNGHEZZA_CHIAVE = 4000                 # lettere di chiave note (Tutte ne ebbe circa 4000)
LARGHEZZE = range(2, 61)                # larghezze di riga da provare
SEME_STREAM = 1                         # seme dei perni di questo esperimento

ruote_stream = costruisci_ruote(SEME_STREAM)
chiave_lunga = flusso_chiave(ruote_stream, LUNGHEZZA_CHIAVE)
# impulso 1 = prima posizione di ogni gruppo di 5 bit: una sola riga di 4000 bit
impulso1 = [gruppo[0] for gruppo in chiave_lunga]

def accordo_a_distanza(bit, d):
    """Frazione di posizioni i in cui bit[i] è uguale a bit[i + d] (autocorrelazione allo scarto d)."""
    uguali = sum(1 for i in range(len(bit) - d) if bit[i] == bit[i + d])
    return uguali / (len(bit) - d)

def quota_maggioranza(bit, w):
    """Scrive i bit a righe di larghezza w; per ogni colonna conta i bit uguali al segno più frequente."""
    righe_complete = len(bit) // w                  # scartiamo l'ultima riga se incompleta
    colonne = [bit[c:righe_complete * w:w] for c in range(w)]    # la colonna c: bit c, c+w, c+2w...
    # per ogni colonna, il segno vincente ha tanti bit quanti max(croci, punti)
    uguali = sum(max(sum(col), len(col) - sum(col)) for col in colonne)
    return uguali / (righe_complete * w)

accordi = {w: accordo_a_distanza(impulso1, w) for w in LARGHEZZE}
quote = {w: quota_maggioranza(impulso1, w) for w in LARGHEZZE}
migliori = sorted(LARGHEZZE, key=accordi.get, reverse=True)[:5]
print("Larghezze con più accordo (w, accordo, quota maggioranza):")
for w in migliori:
    print(f"  w={w:2d}  accordo {accordi[w]:.3f}  quota {quote[w]:.3f}")
altri = [accordi[w] for w in LARGHEZZE if w != 41]
print(f"Media dell'accordo sulle altre larghezze: {sum(altri) / len(altri):.3f}   (massimo: {max(altri):.3f})")
assert migliori[0] == 41                # 41 è il periodo della ruota chi dell'impulso 1
assert accordi[41] > max(altri) + 0.1   # e si stacca nettamente da tutte le altre
'''),
    code('''
import matplotlib.pyplot as plt

fig, assi = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, dati, titolo in ((assi[0], accordi, "Accordo a distanza w"), (assi[1], quote, "Quota della maggioranza")):
    ax.bar(list(dati), list(dati.values()), color=["#c8a24a" if w == 41 else "#888888" for w in dati])
    ax.axhline(0.5, color="black", linewidth=0.6)
    ax.set_xlabel("larghezza di riga w")
    ax.set_title(titolo)
    ax.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
Il picco è a 41, **la** periodicità della ruota chi dell'impulso 1. La chiave non ripete esattamente (lo psi disturba) ma "più spesso del caso", ed è quello che bastava a Tutte.

Guardiamo anche le righe, come le avrebbe viste lui: i primi 8 giri di 41 segni. Le colonne dei perni chi a croce o a punto restano allineate:
"""),
    code('''
LARGHEZZA_TUTTE = 41
for numero in range(8):
    riga = impulso1[numero * LARGHEZZA_TUTTE:(numero + 1) * LARGHEZZA_TUTTE]
    print("".join(CROCE if b else PUNTO for b in riga))
'''),
    md("""
Nel racconto di Tutte, però, la prima prova fu con righe di **575** segni (23 × 25), che mostravano ripetizioni *in diagonale*; la diagonale suggerì 574, e 574 = 2 × 7 × 41. Il nostro programma lo conferma: lo scarto 574 è un multiplo di 41 e l'accordo è alto, mentre 575 e 573 (che sfasano di una posizione a ogni riga) tornano vicini al caso:
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    nota = "multiplo di 41" if d % 41 == 0 else "non multiplo di 41"
    print(f"scarto {d:3d}: accordo {accordo_a_distanza(impulso1, d):.3f}   ({nota})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert accordo_a_distanza(impulso1, 574) > accordo_a_distanza(impulso1, 575) + 0.1
'''),
    md("""
Quindi **i multipli del periodo** (82, 123, 574...) vanno bene quanto il periodo stesso, e il periodo vero è **il più piccolo** che funziona.

Un'avvertenza onesta. Il nostro esperimento funziona bene perché abbiamo scelto i perni psi con poche croci (nella macchina reale, scrisse Tutte, c'erano troppe sequenze di perni uguali: uno squilibrio che si vede nei dati). Nell'esercizio 3 vedrai che cosa succede con perni psi equilibrati.

## 5. Il conteggio "1+2" e perché servì Colossus

Il metodo a righe richiede una chiave **già nota**. Con un messaggio nuovo si ha solo il cifrato `Z = M + chi + psi`. Per togliere le ruote chi bisogna provare tutte le loro posizioni iniziali. Tutte trovò un modo per farlo anche per i soli impulsi 1 e 2:

1. della sequenza di ogni impulso si fa la **differenza tra lettere vicine** (`Δ`: il bit `i` più il bit `i + 1`); le differenze delle ruote psi sono quasi sempre punti, perché la ruota spesso resta ferma;
2. si somma `Δ` dell'impulso 1 con `Δ` dell'impulso 2: ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂);
3. si prova ogni posizione di partenza della ruota chi 1 (41) e della chi 2 (31): **41 × 31 = 1271 combinazioni**. Per ognuna si calcola Δχ₁ + Δχ₂ e si conta in quante lettere coincide con ΔZ₁ + ΔZ₂. La combinazione giusta coincide un po' **più** di metà volte, le altre circa metà.

Il "po'" dipende da testo e psi. Nel traffico vero il testo in chiaro aveva molti segni ripetuti (spazi, ritorni a capo, cifre), quindi ΔM₁ + ΔM₂ è soprattutto punti. Noi lo riproduciamo con un testo **a lettere doppie** (`RRAADDIIOO`, come nei telegrammi con segni ripetuti per sicurezza): è una scelta del nostro modello, serve a rendere il segnale visibile. Poi proveremo con un testo normale.
"""),
    code('''
import numpy as np

LETTERE_UNO_PIU_DUE = 3000              # lunghezza del messaggio da analizzare
PAROLE = "LA FLOTTA PARTE DA TARANTO CON IL BUON TEMPO E NESSUN CONTATTO NEMICO RAPPORTO DEL MATTINO NAVE PORTO OVEST".split()

def testo_casuale(seme, lunghezza, doppie):
    """Un testo italiano fatto di parole casuali, lungo `lunghezza` segni; con doppie=True ogni segno è ripetuto."""
    g = random.Random(seme)
    segni_testo = []
    while len(segni_testo) < lunghezza:
        parola = g.choice(PAROLE) + "9"
        # in modalità doppie ogni segno viene scritto due volte (RADIO diventa RRAADDIIOO)
        segni_testo += [c for s in parola for c in (s, s)] if doppie else list(parola)
    return "".join(segni_testo[:lunghezza])

def delta_somma(bit1, bit2):
    """ΔZ1 + ΔZ2: per ogni coppia di lettere vicine, (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bit1[:-1] ^ bit1[1:]) ^ (bit2[:-1] ^ bit2[1:])

def conta_1_piu_2(testo):
    """Cifra il testo con le nostre ruote e prova tutte le 41 x 31 posizioni delle ruote chi 1 e chi 2."""
    chiave_testo = flusso_chiave(RUOTE, len(testo))           # le ruote partono da zero in questo esperimento
    cifrato_bit = np.array(xor_testi(a_bit(testo), chiave_testo))
    dz = delta_somma(cifrato_bit[:, 0], cifrato_bit[:, 1])    # ΔZ1 + ΔZ2 del cifrato
    chi1, chi2 = np.array(RUOTE["chi"][0]), np.array(RUOTE["chi"][1])
    posizioni = np.arange(len(testo))
    punteggi = {}
    for a in range(PERIODI_CHI[0]):                           # tutte le posizioni di partenza della chi 1
        x1 = chi1[(a + posizioni) % PERIODI_CHI[0]]
        for b in range(PERIODI_CHI[1]):                       # e della chi 2
            x2 = chi2[(b + posizioni) % PERIODI_CHI[1]]
            punteggi[(a, b)] = float((delta_somma(x1, x2) == dz).mean())   # frazione di coincidenze
    return punteggi

inizio_conteggio = time.perf_counter()
punteggi = conta_1_piu_2(testo_casuale(3, LETTERE_UNO_PIU_DUE, doppie=True))
secondi = time.perf_counter() - inizio_conteggio

COMBINAZIONI = PERIODI_CHI[0] * PERIODI_CHI[1]
assert len(punteggi) == COMBINAZIONI == 1271
classifica = sorted(punteggi, key=punteggi.get, reverse=True)
medio = sum(punteggi.values()) / COMBINAZIONI
print(f"Combinazioni provate: {COMBINAZIONI} (= 41 x 31), su {LETTERE_UNO_PIU_DUE} lettere, in {secondi:.2f} secondi")
print("Prime tre:", [(k, round(punteggi[k], 3)) for k in classifica[:3]], f"  media: {medio:.3f}")
assert classifica[0] == (0, 0)          # la posizione vera (le ruote partono da zero)
assert punteggi[classifica[0]] > punteggi[classifica[1]] + 0.05
'''),
    md("""
La posizione giusta `(0, 0)` emerge in mezzo a 1271. Con un testo normale, senza lettere doppie, il vantaggio sparisce quasi del tutto (la differenza sulla somma delle due Δ di testo è circa 50%), ed è per questo che la forza dell'attacco dipendeva da come venivano scritti i messaggi:
"""),
    code('''
punteggi_normali = conta_1_piu_2(testo_casuale(3, LETTERE_UNO_PIU_DUE, doppie=False))
classifica_normale = sorted(punteggi_normali, key=punteggi_normali.get, reverse=True)
print("Testo normale: punteggio della posizione vera", round(punteggi_normali[(0, 0)], 3),
      "- miglior punteggio", round(punteggi_normali[classifica_normale[0]], 3),
      "- posto in classifica della vera:", classifica_normale.index((0, 0)) + 1)
'''),
    md("""
**Perché Colossus.** Abbiamo provato solo i 1271 casi dei primi due impulsi, su un messaggio di 3000 lettere, e il computer ci ha messo una frazione di secondo. Ma con **tutte e dieci** le ruote chi e psi, e le due motore, e per messaggi che cambiavano impostazione ogni giorno, i casi diventano milioni, ognuno da contare su migliaia di lettere. Fatto a mano o con relè era troppo lento: Colossus lo faceva con **valvole elettroniche** leggendo il nastro cifrato a 5000 caratteri al secondo, e stampava solo i punteggi migliori. Non era più furbo: era **velocissimo a contare**.

Se vuoi dare un'idea del lavoro a mano: contare un solo caso su 3000 lettere a una lettera al secondo richiederebbe circa 50 minuti. Per 1271 casi sarebbero più di 44 giorni (calcolo qui sotto).
"""),
    code('''
SECONDI_PER_LETTERA_A_MANO = 1          # ipotesi: una lettera al secondo (generosa)
secondi_a_mano = COMBINAZIONI * LETTERE_UNO_PIU_DUE * SECONDI_PER_LETTERA_A_MANO
print(f"A mano: {secondi_a_mano / 3600:.0f} ore, cioè {secondi_a_mano / 86400:.1f} giorni di lavoro senza pause")
print(f"Il nostro programma: {secondi:.2f} secondi ({secondi_a_mano / secondi:,.0f} volte più veloce)".replace(",", "."))
assert COMBINAZIONI * LETTERE_UNO_PIU_DUE == 3_813_000
'''),
    md(f"""
## 6. Esercizi

I dati qui sotto sono **nuovi**: non sono quelli del rompicapo dell'[articolo]({ART}).

### Esercizio 1: decifra con lo XOR

Il messaggio cifrato (sei lettere) è `{EX1_CIPHER_LETTERS}`. La chiave, sei lettere nello stesso codice, è `{EX1_KEY}`. È una città italiana. Usa le funzioni della sezione 1.
"""),
    code(f'''
CIFRATO_ES1 = "{EX1_CIPHER_LETTERS}"
CHIAVE_ES1 = "{EX1_KEY}"

# Scrivi qui la decifratura (suggerimento: xor_testi, a_bit, a_testo)
la_mia_risposta = ""

print("Giusto!" if la_mia_risposta == a_testo(xor_testi(a_bit(CIFRATO_ES1), a_bit(CHIAVE_ES1))) else "Non ancora: riprova.")
'''),
    md(f"""
### Esercizio 2: trova il periodo e leggi i perni

Un nastro di **{len(EX2_BITS)} segni** prodotto da un giocattolo: **una** ruota chi con un certo numero di perni, più un disturbo da una seconda ruota che avanza solo ogni tanto, come lo psi. Le colonne combaciano quindi **quasi** sempre, non sempre. Con le funzioni della sezione 4 trova:

a) il periodo (la larghezza **più piccola** a cui le colonne si allineano);
b) il disegno dei perni della ruota: per ogni colonna, il segno che vince.
"""),
    code(f'''
NASTRO_ES2 = "{EX2_BITS}"
bit_es2 = [1 if c == CROCE else 0 for c in NASTRO_ES2]

# Suggerimento: calcola quota_maggioranza(bit_es2, w) e accordo_a_distanza(bit_es2, w) per w da 2 a 40
# e guarda il grafico, oppure stampa le righe come nella sezione 4.
mio_periodo = None                       # scrivi qui la larghezza che hai trovato
mio_disegno = ""                         # i perni della ruota, per esempio "x...x." (x = croce, . = punto)

print("Periodo giusto!" if mio_periodo == {EX2_P} else "Periodo: non ancora.")
print("Perni giusti!" if mio_disegno == "{EX2_PATTERN}" else "Perni: non ancora.")
'''),
    md("""
### Esercizio 3: e se i perni psi fossero equilibrati?

Rifai l'esperimento della sezione 4 con `prob_croce_psi=0.5` (tanti perni a croce quanti a punto) e guarda se il picco di 41 resta. Prova più valori di `SEME_STREAM` (1, 2, 3...). Che cosa ne concludi sull'errore dei tedeschi che Tutte sfruttò?
"""),
    code('''
# Esercizio 3: perni psi equilibrati
PROB_PSI_PROVA = 0.5                    # cambia questo valore (per esempio 0.15 o 0.5) e rilancia
for seme in (1, 2, 3):
    ruote_prova = costruisci_ruote(seme, prob_croce_psi=PROB_PSI_PROVA)
    bit_prova = [g[0] for g in flusso_chiave(ruote_prova, LUNGHEZZA_CHIAVE)]
    acc = {w: accordo_a_distanza(bit_prova, w) for w in LARGHEZZE}
    primo = max(acc, key=acc.get)
    print(f"seme {seme}: larghezza con più accordo {primo}, accordo a 41 = {acc[41]:.3f}, a {primo} = {acc[primo]:.3f}")
'''),
    md("""
## 7. Soluzioni degli esercizi 2 e 3

**Spoiler.** Apri solo alla fine.

<details>
<summary>Soluzioni (apri solo alla fine)</summary>

Esercizio 1: la città è Milano; con la chiave `KBJTZG` la decifratura è la somma, lettera per lettera. La cella qui sotto la calcola.
Esercizio 2: la cella calcola periodo e perni dal nastro e li confronta con quelli veri.
Esercizio 3: con perni psi equilibrati il picco di 41 di solito **sparisce** o resta debole (a seconda del seme). Se lo psi è equilibrato, il suo disturbo è forte quanto il segnale della chi e a distanza 41 l'accordo resta vicino a 0,5; è lo squilibrio dei perni psi (troppe sequenze di segni uguali) che lascia un residuo. Tutte lo indicò come uno dei due errori tedeschi, l'altro la profondità di due messaggi.
</details>
"""),
    code(f'''
# Soluzione 1
print("Esercizio 1:", a_testo(xor_testi(a_bit(CIFRATO_ES1), a_bit(CHIAVE_ES1))))
assert a_testo(xor_testi(a_bit(CIFRATO_ES1), a_bit(CHIAVE_ES1))) == "{EX1_PLAIN}"

# Soluzione 2: la larghezza (più piccola) con la quota di maggioranza più alta, poi il segno vincente per colonna
quote_es2 = {{w: quota_maggioranza(bit_es2, w) for w in range(2, 41)}}
massimo = max(quote_es2.values())
# il periodo è la più piccola larghezza che arriva vicino al massimo (i multipli lo raggiungono uguale)
periodo_es2 = min(w for w, q in quote_es2.items() if q >= massimo - 0.02)
colonne_es2 = [bit_es2[c::periodo_es2] for c in range(periodo_es2)]
disegno_es2 = "".join(CROCE if 2 * sum(col) > len(col) else PUNTO for col in colonne_es2)
print("Esercizio 2: periodo", periodo_es2, "perni", disegno_es2)
assert periodo_es2 == {EX2_P}
assert disegno_es2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Per andare avanti

- La storia della Lorenz, di Tutte e di Colossus, e il rompicapo da risolvere a mano sono nell'**[articolo della parte 8]({ART})**.
- Per ripassare: la **[parte 5]({ART5})** (il cifrario di Vernam e il riuso della chiave).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. I periodi delle dodici ruote e le regole di movimento sono quelli della Lorenz SZ42 descritti da Tutte; i perni e i messaggi di questo notebook sono inventati e scelti per rendere visibili gli effetti.*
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
