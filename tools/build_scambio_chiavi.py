"""Build the Italian notebook for 'Crittografia, parte 10' (scambio di chiavi: Diffie-Hellman, RSA, lunghezza delle chiavi).

Usage: python tools/build_scambio_chiavi.py [repo-root] [--keep-outputs]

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
OUT = ROOT / "it/crittografia/10-scambio-chiavi-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/it/blog/edu/crittografia-parte-10/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

# Numbers of the exercises, solved here so that the hidden solutions in the markdown are computed, never typed by hand.
EX1_BASE, EX1_ESP, EX1_MOD = 7, 222, 19
EX1_RIS = pow(EX1_BASE, EX1_ESP, EX1_MOD)
EX2_P, EX2_Q, EX2_E, EX2_MSG = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_MSG < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_CIF = pow(EX2_MSG, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_SEGRETO_A, EX3_SEGRETO_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_SEGRETO_A, EX3_P), pow(EX3_G, EX3_SEGRETO_B, EX3_P)
EX3_K = pow(EX3_B, EX3_SEGRETO_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_SEGRETO_B, EX3_P)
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
            "language": "it",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# Scambio di chiavi in Python: Diffie-Hellman, RSA e la lunghezza delle chiavi

Questo è il laboratorio della **[parte 10 della serie sulla crittografia]({ART})** di CoinBack Edu.
Nell'articolo ci sono la storia e il rompicapo da risolvere a mano: **risolvilo prima lì**, qui non c'è la sua soluzione. In questo notebook usiamo altri numeri.

Lavoriamo in sei passi:

1. l'**aritmetica dell'orologio** (resto e potenze) fatta a mano e con `pow()`;
2. lo **scambio di chiavi di Diffie-Hellman** con numeri piccoli, con i segreti scelti da te;
3. **Eva**, che ascolta sulla linea pubblica, prova tutti gli esponenti: quanto tempo serve al crescere di p, e perché i numeri veri hanno circa 617 cifre;
4. un **RSA in miniatura**: generare le chiavi con primi piccoli, cifrare e decifrare;
5. la **fattorizzazione** per divisione e come cresce il tempo con il numero di cifre;
6. tre **esercizi** per te, con le soluzioni nascoste.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Esegui le celle in ordine. Puoi cambiare qualsiasi riga, non rompi niente. Tutto il notebook gira in meno di mezzo minuto.
"""),
    md("""
## 1. L'aritmetica dell'orologio

Il **resto** di una divisione è quello che avanza: 47 diviso 5 fa 9 con resto 2, perché 47 = 9 × 5 + 2. In Python il resto si scrive con `%`: `47 % 5` vale 2.

Un orologio funziona così: se sono le 9 e aggiungi 5 ore, il quadrante mostra 2, non 14. Il **modulo** è il numero di ore del quadrante (qui 12): dopo ogni giro completo si riparte da 0.

Un **esponente** dice quante volte un numero (la **base**) si moltiplica per sé stesso: 2^4 = 2 × 2 × 2 × 2 = 16. In Python l'elevamento a potenza è `**`.

Un **numero primo** è un numero maggiore di 1 divisibile solo per 1 e per sé stesso (7, 23, 101). Il quadrante dello scambio di chiavi ha un numero primo di ore, che chiamiamo **p**.
"""),
    code('''
# Resto e orologio da 12 ore
DIVIDENDO, DIVISORE = 47, 5
print(f"{DIVIDENDO} = {DIVIDENDO // DIVISORE} x {DIVISORE} + {DIVIDENDO % DIVISORE}")   # // = quoziente intero, % = resto

ORE_QUADRANTE = 12
ORA_DI_PARTENZA, ORE_DA_AGGIUNGERE = 9, 5
print("ore sul quadrante:", (ORA_DI_PARTENZA + ORE_DA_AGGIUNGERE) % ORE_QUADRANTE)


# Potenza modulare "a mano": (base, esponente, modulo) -> base^esponente mod modulo, moltiplicando un passo alla volta
def potenza_mod_a_mano(base, esponente, modulo):
    risultato = 1
    for _ in range(esponente):                      # _ = non ci serve il contatore, solo la ripetizione
        risultato = (risultato * base) % modulo     # si prende il resto a ogni passo: i numeri restano piccoli
    return risultato


# Le potenze di una base su un quadrante da P_ESEMPIO ore: compaiono "alla rinfusa", senza ordine evidente
P_ESEMPIO, BASE_ESEMPIO = 23, 5
potenze = [potenza_mod_a_mano(BASE_ESEMPIO, e, P_ESEMPIO) for e in range(1, P_ESEMPIO)]   # esponenti da 1 a 22
print(f"potenze di {BASE_ESEMPIO} su un quadrante di {P_ESEMPIO} ore:", potenze)
assert sorted(potenze) == list(range(1, P_ESEMPIO))   # le 22 potenze sono tutti i numeri da 1 a 22, ciascuno una volta

# Python ha una funzione già pronta e molto più veloce: pow(base, esponente, modulo)
assert all(potenza_mod_a_mano(BASE_ESEMPIO, e, P_ESEMPIO) == pow(BASE_ESEMPIO, e, P_ESEMPIO) for e in range(1, 200))
print("pow() dà gli stessi risultati")

# Con 3 argomenti pow() non calcola mai il numero enorme: lo fa in poche decine di passi anche con un esponente di 100 cifre
ESPONENTE_ENORME = 10 ** 100
print("pow con esponente di 101 cifre:", pow(BASE_ESEMPIO, ESPONENTE_ENORME, P_ESEMPIO))
'''),
    md("""
Fare la potenza **è facile e veloce** (`pow`, anche con numeri giganti). Tornare indietro, cioè dal risultato risalire all'esponente, non ha una scorciatoia: è il **logaritmo discreto**, e la sicurezza dello scambio di chiavi poggia su questa difficoltà.

Nota anche una cosa: sul quadrante da 23 ore le potenze di 5 toccano **tutti** i numeri da 1 a 22. La base 5 è "scelta bene". Non tutte le basi lo fanno: prova a cambiare `BASE_ESEMPIO` con 2 o con 22 e rilancia (l'`assert` si ferma, e ti dice dove).
"""),
    md("""
## 2. Diffie-Hellman con numeri piccoli

Alice e Bob vogliono mettersi d'accordo su una **chiave** (un numero segreto) parlando su una linea dove ascolta Eva. Procedono così:

1. Rendono pubblici il modulo **p** e la base **g**.
2. Alice sceglie un numero segreto **a** e invia **A = g^a mod p**. Bob sceglie **b** e invia **B = g^b mod p**.
3. Alice calcola **B^a mod p**, Bob calcola **A^b mod p**. Il risultato è lo stesso, perché entrambi ottengono g^(a·b) mod p: è la **chiave condivisa K**.

Eva conosce p, g, A e B, ma né a né b.
"""),
    code('''
P_DH, G_DH = 23, 5              # pubblici: modulo (primo) e base
SEGRETO_ALICE = 9               # il segreto di Alice: cambialo (un numero da 2 a 21)
SEGRETO_BOB = 14                # il segreto di Bob: cambialo anche questo


# Numero pubblico: (base, segreto, modulo) -> base^segreto mod modulo, quello che si può dire ad alta voce
def numero_pubblico(g, segreto, p):
    return pow(g, segreto, p)


A = numero_pubblico(G_DH, SEGRETO_ALICE, P_DH)    # Alice invia A
B = numero_pubblico(G_DH, SEGRETO_BOB, P_DH)      # Bob invia B
print(f"Eva ascolta: p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

chiave_alice = pow(B, SEGRETO_ALICE, P_DH)        # Alice usa il numero di Bob e il proprio segreto
chiave_bob = pow(A, SEGRETO_BOB, P_DH)            # Bob usa il numero di Alice e il proprio segreto
print("chiave di Alice:", chiave_alice)
print("chiave di Bob:  ", chiave_bob)
assert chiave_alice == chiave_bob                 # la stessa chiave, senza che nessun segreto sia mai stato detto

# La chiave si usa con un cifrario ordinario: qui lo spostamento di Cesare (parte 1 della serie).
ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LUNGHEZZA_ALFABETO = len(ALFABETO)


# Cesare: (testo, spostamento) -> testo con ogni lettera spostata in avanti di "spostamento" posti (indietro se negativo)
def cesare(testo, spostamento):
    return "".join(ALFABETO[(ALFABETO.index(c) + spostamento) % LUNGHEZZA_ALFABETO] for c in testo)


PAROLA = "TRAMONTO"
spostamento = chiave_alice % LUNGHEZZA_ALFABETO
assert spostamento != 0, "con spostamento 0 la parola non cambierebbe: scegli altri segreti"
cifrata = cesare(PAROLA, spostamento)             # Alice cifra con la chiave condivisa
print(f"Alice cifra {PAROLA} con spostamento {spostamento}: {cifrata}")
print("Bob decifra:", cesare(cifrata, -chiave_bob % LUNGHEZZA_ALFABETO))   # -K mod 26 = spostarsi all'indietro di K
assert cesare(cifrata, -chiave_bob % LUNGHEZZA_ALFABETO) == PAROLA
'''),
    md("""
Diffie-Hellman **non cifra il messaggio**: serve solo a mettere d'accordo Alice e Bob su una chiave, che poi usano con un cifrario qualsiasi.

Prova a cambiare i due segreti e rilancia. Prova anche con un modulo più grande: **p = 101** e **g = 2** (anche qui le potenze di 2 toccano tutti i numeri da 1 a 100).
"""),
    md("""
## 3. Eva prova tutti gli esponenti

Eva vuole trovare a partendo da A: cerca l'esponente che dà A. Non conoscendo scorciatoie, **prova 1, 2, 3, ...** finché `g^esponente mod p` vale A. Il numero di tentativi è al massimo p − 1.

Con un modulo piccolo basta un istante. Misuriamo quanto tempo serve al **crescere di p**. Scegliamo primi con 3, 4, 5, 6, 7 cifre e, per misurare il caso peggiore, un segreto vicino alla fine del giro (il caso peggiore: Eva deve provarli quasi tutti).
"""),
    code('''
import math
import time
import numpy as np
import matplotlib.pyplot as plt


# Primalità per divisione: n è primo se nessun numero da 2 a radice di n lo divide
def e_primo(n):
    if n < 2:
        return False
    divisore = 2
    while divisore * divisore <= n:         # basta arrivare a radice di n
        if n % divisore == 0:
            return False
        divisore += 1
    return True


# Primo successivo: (n) -> il più piccolo primo maggiore o uguale a n
def primo_da(n):
    while not e_primo(n):
        n += 1
    return n


# Divisori primi di un numero (senza ripetizioni): servono per riconoscere una base "scelta bene"
def divisori_primi(n):
    primi, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            primi.add(d)
            n //= d
        d += 1
    if n > 1:
        primi.add(n)
    return primi


# Base scelta bene: il più piccolo g le cui potenze toccano tutti i numeri da 1 a p-1
def trova_base(p):
    for g in range(2, p):
        # g va bene se g^((p-1)/q) mod p non è 1 per nessun divisore primo q di p-1
        if all(pow(g, (p - 1) // q, p) != 1 for q in divisori_primi(p - 1)):
            return g


# Attacco di Eva: (g, A, p) -> (esponente trovato, numero di tentativi), provando 1, 2, 3, ... uno alla volta
def logaritmo_discreto(g, A, p):
    valore = 1
    for esponente in range(1, p):
        valore = (valore * g) % p           # g^esponente mod p, un passo alla volta
        if valore == A:
            return esponente, esponente


CIFRE_DA_PROVARE = [3, 4, 5, 6, 7]          # quante cifre ha p (ogni riga ne ha una in più: 10 volte più grande)
SCARTO_DALLA_FINE = 2                      # il segreto è p - 2: quasi l'ultimo esponente possibile
righe = []                                  # (cifre, p, tentativi, secondi)
for cifre in CIFRE_DA_PROVARE:
    p = primo_da(10 ** (cifre - 1))         # il più piccolo primo con quel numero di cifre
    g = trova_base(p)
    segreto = p - SCARTO_DALLA_FINE
    A_prova = pow(g, segreto, p)
    t0 = time.perf_counter()                # orologio ad alta risoluzione
    trovato, tentativi = logaritmo_discreto(g, A_prova, p)
    secondi = time.perf_counter() - t0
    assert pow(g, trovato, p) == A_prova    # Eva ha trovato un esponente che funziona
    righe.append((cifre, p, tentativi, secondi))
    print(f"p con {cifre} cifre ({p:>8}): {tentativi:>8} tentativi, {secondi:8.4f} secondi")

cifre_v, p_v, tent_v, sec_v = zip(*righe)   # zip(*...) separa le colonne della tabella
fig, asse = plt.subplots(figsize=(6, 3.8))
asse.loglog(p_v, tent_v, "o-", color="#555555")   # scala logaritmica su entrambi gli assi: 10 volte p = circa 10 volte i tentativi
asse.set_xlabel("p (scala logaritmica)")
asse.set_ylabel("tentativi di Eva (scala logaritmica)")
asse.set_title("Provare tutti gli esponenti")
plt.tight_layout()
plt.show()
'''),
    md("""
Ogni cifra in più in p moltiplica i tentativi (e il tempo) per circa **10**. Il tempo cresce come p, cioè in modo **esponenziale rispetto al numero di cifre**. Facciamo il conto per un p vero.

Un numero a **2048 bit** ha **617 cifre decimali**. Quanto ci metterebbe Eva con lo stesso metodo, supponendo anche un calcolatore molto più veloce del nostro?
"""),
    code('''
CIFRE_P_VERO = 617                          # cifre decimali di un numero a 2048 bit
SECONDI_ANNO = 365 * 24 * 3600
ETA_UNIVERSO_ANNI = 13.8e9                  # circa 13,8 miliardi di anni
FATTORE_VELOCITA = 10 ** 9                  # ipotesi generosa: un miliardo di volte più veloce del nostro codice

secondi_per_tentativo = sec_v[-1] / tent_v[-1]                 # misurato sull'ultima riga
log10_tentativi = CIFRE_P_VERO - 1                              # circa 10^616 tentativi
log10_anni = (log10_tentativi + math.log10(secondi_per_tentativo / FATTORE_VELOCITA)
              - math.log10(SECONDI_ANNO))                      # logaritmi: i numeri sono troppo grandi per i float
print(f"tentativi: circa 10^{log10_tentativi}")
print(f"anni: circa 10^{log10_anni:.0f}")
print(f"età dell'universo: circa 10^{math.log10(ETA_UNIVERSO_ANNI):.0f} anni")
assert log10_anni > 500
'''),
    md("""
Conclusione: provare tutti gli esponenti non è un'opzione. Con p a 7 cifre un portatile si arrangia in pochi secondi; con 617 cifre il tempo supera di centinaia di ordini di grandezza l'età dell'universo.

Una precisazione onesta: provare tutto è il metodo **peggiore**. Per i numeri veri esistono algoritmi molto più furbi, che richiedono meno lavoro. Per questo le dimensioni vere sono scelte molto più grandi di quanto basterebbe contro la sola prova di tutti gli esponenti, e per questo gli enti di standardizzazione come il NIST indicano 2048 bit come minimo.
"""),
    md("""
## 4. RSA in miniatura

RSA (dalle iniziali di Rivest, Shamir e Adleman) è un altro sistema a chiave pubblica: due chiavi diverse, una per **cifrare** (pubblica) e una per **decifrare** (privata). Si genera così:

1. Scegli due numeri primi **p** e **q** e calcola **n = p × q**.
2. Calcola **φ = (p − 1) × (q − 1)**. È il numero segreto di "giri" che serve per costruire la chiave privata.
3. Scegli un esponente pubblico **e** che non abbia divisori in comune con φ.
4. Calcola l'esponente privato **d** tale che **e × d** lasci resto 1 dividendo per φ (`pow(e, -1, phi)` lo fa).

La chiave pubblica è la coppia (n, e). Per cifrare un numero **m** minore di n: **c = m^e mod n**. Per decifrare: **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # i due primi segreti (piccolissimi: è un giocattolo)
E_RSA = 17                      # esponente pubblico
NUMERO_DA_CIFRARE = 1234        # deve essere minore di n

assert e_primo(P_RSA) and e_primo(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # parte pubblica della chiave
phi = (P_RSA - 1) * (Q_RSA - 1)                     # tenuto segreto
assert math.gcd(E_RSA, phi) == 1                    # gcd = massimo comun divisore: e e phi non devono averne
d = pow(E_RSA, -1, phi)                             # esponente privato (inverso di e modulo phi)
print(f"chiave pubblica: n = {n}, e = {E_RSA}")
print(f"chiave privata:  d = {d}   (phi = {phi} resta segreto)")
assert (E_RSA * d) % phi == 1

assert NUMERO_DA_CIFRARE < n
cifrato = pow(NUMERO_DA_CIFRARE, E_RSA, n)          # cifra con la chiave PUBBLICA
decifrato = pow(cifrato, d, n)                      # decifra con la chiave PRIVATA
print(f"{NUMERO_DA_CIFRARE} -> {cifrato} -> {decifrato}")
assert decifrato == NUMERO_DA_CIFRARE

# Un testo corto: ogni lettera diventa un numero (A = 1, ..., Z = 26) e viene cifrata da sola
PAROLA_RSA = "NONNA"
numeri = [ALFABETO.index(c) + 1 for c in PAROLA_RSA]        # +1 perché lo 0 si cifrerebbe in 0
cifrati = [pow(m, E_RSA, n) for m in numeri]
print(PAROLA_RSA, "->", numeri, "->", cifrati)
ritorno = "".join(ALFABETO[pow(c, d, n) - 1] for c in cifrati)
assert ritorno == PAROLA_RSA
print("decifrata:", ritorno)
'''),
    md("""
Attenzione: la N compare tre volte in "NONNA" e **dà ogni volta lo stesso numero cifrato**. Cifrare lettera per lettera è un cifrario di sostituzione, e le frequenze delle lettere (parte 4 della serie) lo rompono in un attimo. RSA vero cifra blocchi grandi, con accorgimenti aggiuntivi. Qui interessa il meccanismo.

La sicurezza sta qui: chi conosce solo (n, e) può ricavare d se riesce a **fattorizzare n**, cioè a ritrovare p e q. Con n = 2773 è facile. Vediamo come cresce la fatica.
"""),
    md("""
## 5. Fattorizzare per divisione

Il metodo più semplice è la **divisione di prova**: si prova a dividere n per 2, 3, 4, ... finché una divisione è esatta. Basta arrivare alla radice quadrata di n. Con numeri di tante cifre il lavoro cresce in fretta. Misuriamo con n = p × q, dove p e q hanno 3, 4, 5, 6, 7 cifre (caso peggiore: i due fattori sono simili).
"""),
    code('''
# Fattorizzazione per divisione: (n) -> (primo fattore trovato, divisioni provate); divisori dispari dopo il 2
def fattorizza(n):
    if n % 2 == 0:
        return 2, 1
    provati = 1
    divisore = 3
    while divisore * divisore <= n:         # oltre la radice di n non può esserci un fattore più piccolo
        provati += 1
        if n % divisore == 0:
            return divisore, provati
        divisore += 2                       # solo numeri dispari
    return n, provati                       # nessun divisore: n è primo


# Eva contro l'RSA in miniatura della sezione precedente: ritrova p e q da n e poi la chiave privata
fattore, _ = fattorizza(n)
assert fattore in (P_RSA, Q_RSA)
phi_di_eva = (fattore - 1) * (n // fattore - 1)
d_di_eva = pow(E_RSA, -1, phi_di_eva)
print(f"Eva ha fattorizzato {n} = {fattore} x {n // fattore} e ricavato d = {d_di_eva}")
assert d_di_eva == d

# Quanto cresce il lavoro con le cifre
righe_f = []                                # (cifre di n, divisioni provate, secondi)
for cifre in [3, 4, 5, 6, 7]:
    primo_p = primo_da(10 ** (cifre - 1))   # fattore più piccolo: il primo con "cifre" cifre
    primo_q = primo_da(primo_p + 1)         # il primo successivo: i due fattori sono vicini
    numero = primo_p * primo_q
    t0 = time.perf_counter()
    trovato, provati = fattorizza(numero)
    secondi = time.perf_counter() - t0
    assert trovato == primo_p
    righe_f.append((len(str(numero)), provati, secondi))
    print(f"n con {len(str(numero)):>2} cifre: {provati:>8} divisioni, {secondi:8.4f} secondi")

cifre_n, divisioni, secondi_f = zip(*righe_f)
fig, asse = plt.subplots(figsize=(6, 3.8))
asse.semilogy(cifre_n, divisioni, "o-", color="#555555")   # scala logaritmica in verticale: una retta = crescita esponenziale
asse.set_xlabel("cifre di n")
asse.set_ylabel("divisioni provate (scala logaritmica)")
asse.set_title("Fattorizzare per divisione")
plt.tight_layout()
plt.show()

rapporto = divisioni[-1] / divisioni[-2]    # quante volte aumenta il lavoro passando da n a n con 2 cifre in più
print(f"con 2 cifre in più in n il lavoro è circa {rapporto:.0f} volte più grande")
assert 5 < rapporto < 20                    # circa 10 volte ogni 2 cifre: il lavoro cresce come la radice di n
'''),
    md("""
Ogni **due** cifre in più in n il lavoro per divisione cresce di circa **10 volte**: cresce come la radice quadrata di n. Per un n di 617 cifre servirebbero circa 10^308 divisioni. Anche qui esistono metodi molto più furbi della divisione di prova, che i ricercatori hanno usato per fattorizzare numeri di centinaia di cifre; ma nessun metodo noto rende facile un n scelto bene di 617 cifre. È per questo che la chiave RSA si allunga negli anni invece di restare quella.
"""),
    md(f"""
## 6. Tre esercizi per te

Prima prova da solo, poi apri la soluzione.

**Esercizio 1: potenza sul quadrante.** Quanto fa {EX1_BASE}^{EX1_ESP} mod {EX1_MOD}? Calcolalo con `pow` e poi, se vuoi, con `potenza_mod_a_mano`.
"""),
    code(f'''
# Esercizio 1
print(pow({EX1_BASE}, {EX1_ESP}, {EX1_MOD}))   # poi prova a cambiare i numeri
'''),
    md(f"""
<details>
<summary>Soluzione dell'esercizio 1</summary>

Il risultato è **{EX1_RIS}**. Il codice `pow({EX1_BASE}, {EX1_ESP}, {EX1_MOD})` lo calcola direttamente. Provando le potenze di {EX1_BASE} sul quadrante da {EX1_MOD} ore con `potenza_mod_a_mano` si vede che si ripetono a giri: per questo anche un esponente enorme dà un numero piccolo.
</details>
"""),
    md(f"""
**Esercizio 2: un RSA tuo.** Con p = {EX2_P}, q = {EX2_Q} ed e = {EX2_E}, trova n, φ e d, poi cifra il numero {EX2_MSG} e verifica che decifrando torni a {EX2_MSG}.
"""),
    code(f'''
# Esercizio 2: scrivi tu il codice, usando le variabili della sezione 4 come modello
P_EX, Q_EX, E_EX, MSG_EX = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_MSG}
# n = ...
# phi = ...
# d = pow(E_EX, -1, phi)
# cifrato = ...
'''),
    md(f"""
<details>
<summary>Soluzione dell'esercizio 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (infatti {EX2_E} × {EX2_D} = {EX2_E * EX2_D} lascia resto 1 dividendo per {EX2_PHI}).
Il numero {EX2_MSG} si cifra in **{EX2_CIF}**, e decifrando con d si torna a {EX2_MSG}.
</details>
"""),
    md(f"""
**Esercizio 3: sei Eva.** Su una linea pubblica senti p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alice) e B = {EX3_B} (Bob). Trova il segreto di Alice con `logaritmo_discreto` e poi calcola la chiave condivisa.
"""),
    code(f'''
# Esercizio 3: usa logaritmo_discreto(g, A, p) della sezione 3 e poi pow(B, a, p)
P_EVA, G_EVA, A_EVA, B_EVA = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Soluzione dell'esercizio 3</summary>

`logaritmo_discreto({EX3_G}, {EX3_A}, {EX3_P})` trova a = **{EX3_SEGRETO_A}**. La chiave è `pow({EX3_B}, {EX3_SEGRETO_A}, {EX3_P})` = **{EX3_K}**. Si può verificare dall'altra parte: il segreto di Bob è {EX3_SEGRETO_B} e `pow({EX3_A}, {EX3_SEGRETO_B}, {EX3_P})` dà lo stesso {EX3_K}.
</details>
"""),
    md(f"""
## Per andare avanti

- La storia e il rompicapo da risolvere a mano sono nell'**[articolo della parte 10]({ART})**.
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. I numeri e le parole sono inventati per questo notebook. Fonti citate: W. Diffie e M. E. Hellman, "New Directions in Cryptography", IEEE Transactions on Information Theory, 1976; R. L. Rivest, A. Shamir e L. Adleman, "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems", Communications of the ACM, 1978; NIST SP 800-57 Part 1 Rev. 5, 2020.*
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
