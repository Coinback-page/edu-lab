"""Build the Italian notebook for 'Crittografia, parte 7' (la macchina Enigma) for the edu-lab repo.

Usage: python tools/build_enigma.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs, like the other notebooks). The builder then executes
a copy of it with nbconvert to check that every cell and every assert runs; with --keep-outputs
the executed copy replaces the clean file.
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
OUT = ROOT / "it/crittografia/07-macchina-enigma-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/it/blog/edu/crittografia-parte-7/?{UTM}"
ART6 = f"https://coinback.page/it/blog/edu/crittografia-parte-6/?{UTM}"
ART3 = f"https://coinback.page/it/blog/edu/crittografia-parte-3/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"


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
# La macchina Enigma in Python: far girare i rotori e sfruttare il suo difetto

Questo è il laboratorio della **[parte 7 della serie sulla crittografia]({ART})** di CoinBack Edu.
Nell'articolo ci sono la storia delle macchine a rotori, di Enigma e dei crittografi che la lessero, e il rompicapo da risolvere a mano:
**risolvilo prima lì**, qui non c'è la sua soluzione. In questo notebook trovi invece esercizi nuovi, con altri messaggi e altre chiavi.

L'idea di Enigma è che l'alfabeto di sostituzione **cambia a ogni lettera**, quindi le frequenze si appiattiscono (la parte 3 e la parte 4 mostravano come si rompe un cifrario che le conserva). Ma la macchina ha un difetto di costruzione: **una lettera non viene mai cifrata come se stessa**. Su questo si basava il lavoro dei decifratori.

Faremo quattro cose:

1. costruire una piccola Enigma I (rotori, riflettore, anelli, spinotti, passo dei rotori) e controllarla con risultati noti;
2. fare esperimenti: tasto premuto tante volte, cifrare e decifrare con la stessa macchina, contare le lettere;
3. scrivere la ricerca della **parola probabile** (in inglese *crib*) e usarla su un messaggio nuovo;
4. (facoltativo) provare tutte le 17.576 posizioni iniziali dei rotori e vedere quanto ci mette un computer.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 1. Le parti della macchina

Enigma I (la versione dell'esercito tedesco) ha:

- una **tastiera** e un **quadro di spinotti** (*Steckerbrett*), che scambia a coppie alcune lettere prima e dopo i rotori;
- **tre rotori** scelti tra cinque (I, II, III, IV, V). Ogni rotore è un disco con 26 contatti sul davanti e 26 sul dietro, collegati da fili in un ordine rimescolato: è una sostituzione fissa delle 26 lettere;
- un **riflettore** (qui il modello B), che rimanda la corrente indietro attraverso gli stessi tre rotori, per un'altra strada. Collega le lettere **a coppie**;
- l'**anello** (*Ringstellung*) di ogni rotore, che sposta il cablaggio rispetto alle lettere stampate, e la **posizione iniziale** vista nelle tre finestrelle.

Ogni rotore ha una **tacca**: quando passa dalla lettera della tacca fa avanzare di uno il rotore a sinistra. I cablaggi sono quelli storici, pubblici: la sicurezza stava nella chiave del giorno (ordine dei rotori, anelli, posizioni, spinotti), non nel segreto della macchina.

Cominciamo dai dati. Per non avere numeri "magici" nel codice diamo un nome alle costanti: `ORD_A` è il codice numerico della lettera A, `N_LETTERE` il numero di lettere dell'alfabeto.
"""),
    code('''
import unicodedata

ORD_A = ord("A")      # codice numerico di "A": sottraendolo, A diventa 0, B diventa 1, ... Z diventa 25
N_LETTERE = 26        # lettere dell'alfabeto usato da Enigma (niente accenti, niente spazi)
N_ROTORI = 3          # rotori in macchina: sinistro, centrale, destro
SINISTRO, CENTRALE, DESTRO = 0, 1, 2   # indici dei tre rotori nelle liste

# Cablaggi storici dei rotori I-V di Enigma I: la lettera in posizione k è quella in cui finisce la k-esima lettera
CABLAGGI = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Lettera della finestrella in cui il rotore fa scattare quello alla sua sinistra
TACCHE = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Riflettore B: 13 coppie di lettere, una lettera è sempre collegata a un'altra diversa
RIFLETTORE_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# Per il ritorno della corrente serve il cablaggio al contrario: in quale posizione c'è una certa lettera
CABLAGGI_INVERSI = {
    nome: [cablaggio.index(chr(ORD_A + k)) for k in range(N_LETTERE)]
    for nome, cablaggio in CABLAGGI.items()
}

def normalizza(testo):
    """Solo lettere A-Z maiuscole: niente accenti, spazi o punteggiatura (come si faceva davvero)."""
    # NFD separa la lettera dal suo accento ("è" diventa "e" + accento)...
    scomposto = unicodedata.normalize("NFD", testo)
    # ...così tenendo solo le lettere tra A e Z l'accento sparisce con spazi e punteggiatura
    return "".join(c for c in scomposto.upper() if "A" <= c <= "Z")

def a_gruppi(testo, grandezza=5):
    """Scrive il testo a gruppi di cinque lettere, come nei messaggi radio."""
    # range con passo `grandezza` salta di cinque in cinque: ogni salto è l'inizio di un gruppo
    return " ".join(testo[i:i + grandezza] for i in range(0, len(testo), grandezza))

print("Rotori disponibili:", ", ".join(CABLAGGI))
print("Riflettore B collega A con", RIFLETTORE_B[0], "e", RIFLETTORE_B[0], "con", RIFLETTORE_B[ord(RIFLETTORE_B[0]) - ORD_A])
'''),
    md("""
## 2. Il passo dei rotori

Prima di cifrare **ogni** lettera i rotori avanzano. La regola è come il contachilometri di un'auto, con una stranezza:

- il rotore **destro** avanza sempre;
- il **centrale** avanza se il destro sta lasciando la sua tacca, **oppure** se si trova lui stesso sulla propria tacca;
- il **sinistro** avanza solo se il centrale si trova sulla propria tacca.

L'ultima condizione porta al **doppio passo** (*double stepping*): quando il rotore centrale arriva sulla tacca, al tasto successivo trascina il sinistro e **avanza insieme a lui**, quindi il centrale si muove in due tasti consecutivi. È un difetto meccanico, ma la macchina storica lo aveva, e se non lo riproduciamo non otteniamo gli stessi testi cifrati.
"""),
    code('''
def avanza(posizioni, rotori):
    """Fa avanzare i rotori di un passo e restituisce le nuove posizioni (liste di tre numeri 0-25)."""
    sinistro, centrale, destro = posizioni
    # numeri delle tacche dei rotori centrale e destro (A = 0, ..., Z = 25)
    tacca_centrale = ord(TACCHE[rotori[CENTRALE]]) - ORD_A
    tacca_destra = ord(TACCHE[rotori[DESTRO]]) - ORD_A
    centrale_sulla_tacca = (centrale == tacca_centrale)
    # il centrale avanza se è trascinato dal destro o se è lui stesso sulla tacca (doppio passo)
    avanza_centrale = (destro == tacca_destra) or centrale_sulla_tacca
    # il sinistro viene trascinato solo dal centrale che sta sulla tacca
    avanza_sinistro = centrale_sulla_tacca
    return [
        (sinistro + avanza_sinistro) % N_LETTERE,
        (centrale + avanza_centrale) % N_LETTERE,
        (destro + 1) % N_LETTERE,              # il destro avanza sempre
    ]

def finestrelle(posizioni):
    """Trasforma [0, 3, 14] nella scritta delle tre finestrelle: 'ADO'."""
    return "".join(chr(ORD_A + p) for p in posizioni)

def numeri(lettere):
    """Trasforma 'ADO' nella lista [0, 3, 14]."""
    return [ord(c) - ORD_A for c in lettere]
'''),
    md("""
## 3. Il percorso del segnale e la funzione `enigma`

Per ogni lettera:

1. si fanno avanzare i rotori;
2. la lettera passa dal quadro di spinotti (se è collegata, viene scambiata);
3. attraversa i tre rotori da destra a sinistra;
4. entra nel riflettore, che la cambia in un'altra;
5. ripercorre i tre rotori da sinistra a destra, per la via inversa;
6. passa di nuovo dal quadro di spinotti e si accende la lampadina.

L'anello sposta il cablaggio rispetto alla lettera mostrata nella finestrella: se un rotore è in posizione `p` con anello `a`, il cablaggio è ruotato di `p - a`. Lo si vede nella funzione `passa_rotore`.
"""),
    code('''
def passa_rotore(lettera, rotore, posizione, anello, andata):
    """Fa passare un numero 0-25 attraverso un rotore, all'andata (verso il riflettore) o al ritorno."""
    spostamento = posizione - anello     # di quanto il cablaggio è ruotato rispetto all'entrata fissa
    # si entra nel cablaggio con la lettera spostata...
    ingresso = (lettera + spostamento) % N_LETTERE
    if andata:
        uscita = ord(CABLAGGI[rotore][ingresso]) - ORD_A       # all'andata si legge il cablaggio
    else:
        uscita = CABLAGGI_INVERSI[rotore][ingresso]            # al ritorno si legge il cablaggio al contrario
    # ...e si toglie lo spostamento all'uscita
    return (uscita - spostamento) % N_LETTERE

def tabella_spinotti(spinotti):
    """Da 'OZ XA PU' a un dizionario di scambi {'O':'Z', 'Z':'O', ...}; le lettere non collegate restano se stesse."""
    scambi = {}
    for coppia in spinotti.split():       # split() separa le coppie scritte con spazi
        a, b = coppia
        scambi[a], scambi[b] = b, a       # lo scambio vale nei due sensi
    return scambi

def enigma(testo, rotori, anelli, posizioni, spinotti=""):
    """Cifra (o decifra: è la stessa operazione) un testo con una Enigma I.

    rotori:    ordine da sinistra a destra, per esempio ("I", "II", "III")
    anelli:    lettere degli anelli da sinistra a destra, per esempio "AAA"
    posizioni: lettere iniziali delle finestrelle, per esempio "AAA"
    spinotti:  coppie di lettere scambiate, per esempio "AB CD EF"
    """
    scambi = tabella_spinotti(spinotti)
    anelli_num = numeri(anelli)           # gli anelli come numeri 0-25
    pos = numeri(posizioni)               # le posizioni correnti come numeri 0-25
    risultato = []
    for lettera in normalizza(testo):
        pos = avanza(pos, rotori)                        # 1. prima i rotori avanzano, poi la corrente passa
        lettera = scambi.get(lettera, lettera)           # 2. quadro di spinotti (all'andata)
        n = ord(lettera) - ORD_A
        for i in (DESTRO, CENTRALE, SINISTRO):           # 3. andata: da destra a sinistra
            n = passa_rotore(n, rotori[i], pos[i], anelli_num[i], andata=True)
        n = ord(RIFLETTORE_B[n]) - ORD_A                 # 4. riflettore
        for i in (SINISTRO, CENTRALE, DESTRO):           # 5. ritorno: da sinistra a destra
            n = passa_rotore(n, rotori[i], pos[i], anelli_num[i], andata=False)
        lettera = chr(ORD_A + n)
        risultato.append(scambi.get(lettera, lettera))   # 6. quadro di spinotti (al ritorno)
    return "".join(risultato)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Controlliamo che sia davvero Enigma

Non basta che "funzioni": una macchina sbagliata di un solo filo dà testi diversi dall'originale. Confrontiamo con risultati pubblicati, da trattare come **test**: se anche uno solo non torna, `assert` ferma la cella con un errore.

- con rotori I-II-III, anelli `AAA`, posizione `AAA`, cinque pressioni del tasto A danno `BDZGO`;
- con gli anelli `BBB` danno `EWTYX`;
- la sequenza delle finestrelle (rotori III-II-I, partendo da `ADO`) mostra il doppio passo: `ADP ADQ AER BFS BFT BFU`. Notare il salto da `ADQ` a `AER`, e poi da `AER` a `BFS`, dove il centrale si muove due volte di fila.
"""),
    code('''
# Test 1 e 2: i due risultati noti, con gli anelli AAA e BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Test 3: la sequenza delle finestrelle con il doppio passo
rotori_prova = ("III", "II", "I")           # sinistro III, centrale II, destro I
pos = numeri("ADO")                          # partiamo da ADO e premiamo sei tasti
sequenza = []
for _ in range(6):
    pos = avanza(pos, rotori_prova)          # un tasto = un passo
    sequenza.append(finestrelle(pos))
print("Finestrelle:", " ".join(sequenza))
assert sequenza == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("Tutti i test sono passati.")
'''),
    md("""
## 4. Esperimenti

### 4.1 Lo stesso tasto premuto tante volte

In una sostituzione semplice (Cesare, parte 1) la stessa lettera dà sempre la stessa lettera. Qui no: a ogni pressione cambia l'alfabeto. Premiamo 10.000 volte il tasto `A` e contiamo che cosa si accende.
"""),
    code('''
from collections import Counter

PRESSIONI = 10_000                  # quante volte premiamo lo stesso tasto
chiave = dict(rotori=("II", "I", "V"), anelli="FQM", posizioni="DKT", spinotti="AB CD")

# stesso tasto "A" ripetuto: "A" * PRESSIONI è una stringa di PRESSIONI lettere A
uscite = enigma("A" * PRESSIONI, **chiave)
conteggio = Counter(uscite)         # quante volte è uscita ciascuna lettera

print("Lettere diverse uscite:", len(conteggio))
print("Quante volte è uscita la A:", conteggio["A"])
print("Meno frequente / più frequente:", min(conteggio.values()), "/", max(conteggio.values()))
print("Se fossero tutte uguali sarebbero circa", PRESSIONI // (N_LETTERE - 1), "ciascuna (le altre 25 lettere)")
assert conteggio["A"] == 0           # la A non esce mai: la lettera non si cifra come se stessa
'''),
    code('''
import matplotlib.pyplot as plt

# un istogramma con le 26 lettere: la barra della A è alta zero, le altre sono quasi tutte alla stessa altezza
lettere = [chr(ORD_A + k) for k in range(N_LETTERE)]
plt.figure(figsize=(9, 3))
plt.bar(lettere, [conteggio[c] for c in lettere], color="#888")
plt.title(f"Cosa si accende premendo {PRESSIONI} volte il tasto A")
plt.ylabel("volte")
plt.show()
'''),
    md("""
Le altre 25 lettere escono con frequenze quasi uguali: **le frequenze sono appiattite**, e l'analisi delle frequenze (parti 1, 3 e 4) qui non serve. Ma una barra è a zero: la `A`.

### 4.2 Cifrare e decifrare: la stessa macchina

Il riflettore rende la macchina **reciproca**: se con una certa impostazione la lettera `X` diventa `Y`, con la stessa impostazione `Y` diventa `X`. Perciò per decifrare basta rimettere le stesse impostazioni e scrivere il testo cifrato.
"""),
    code('''
messaggio = "Rapporto del mattino: tutto tranquillo, nessun movimento"
chiave = dict(rotori=("V", "III", "II"), anelli="KAW", posizioni="MEZ", spinotti="AF BG CS DX EK")

cifrato = enigma(messaggio, **chiave)
decifrato = enigma(cifrato, **chiave)           # stessa macchina, stessa chiave, si scrive il cifrato

print("Messaggio:", a_gruppi(normalizza(messaggio)))
print("Cifrato:  ", a_gruppi(cifrato))
print("Decifrato:", a_gruppi(decifrato))
assert decifrato == normalizza(messaggio)       # ritroviamo il messaggio
'''),
    md("""
### 4.3 Mai se stessa, su 10.000 lettere casuali

Per essere sicuri che non sia un caso di quella chiave: scegliamo **chiavi a caso** (ordine dei rotori, anelli, posizioni e 10 spinotti) e lettere a caso, e contiamo quante volte la lettera cifrata coincide con quella di partenza. Il generatore ha un seme fisso, così il risultato è sempre lo stesso.
"""),
    code('''
import random

generatore = random.Random(2026)     # seme fisso: stessi numeri casuali a ogni esecuzione
N_SPINOTTI = 10                      # le istruzioni tedesche prevedevano 10 cavi

def chiave_casuale():
    """Una chiave di Enigma I a caso: rotori, anelli, posizioni e 10 spinotti."""
    alfabeto = [chr(ORD_A + k) for k in range(N_LETTERE)]
    mescolato = alfabeto[:]
    generatore.shuffle(mescolato)    # alfabeto in ordine casuale: lo useremo per formare le coppie
    # prendiamo le prime 20 lettere (10 coppie) del mazzo mescolato
    coppie = [mescolato[2 * k] + mescolato[2 * k + 1] for k in range(N_SPINOTTI)]
    return dict(
        rotori=tuple(generatore.sample(list(CABLAGGI), N_ROTORI)),       # 3 rotori su 5, in ordine
        anelli="".join(generatore.choice(alfabeto) for _ in range(N_ROTORI)),
        posizioni="".join(generatore.choice(alfabeto) for _ in range(N_ROTORI)),
        spinotti=" ".join(coppie),
    )

LETTERE_TOTALI = 10_000
PEZZI = 100                          # 100 chiavi diverse da 100 lettere ciascuna
coincidenze = 0
for _ in range(PEZZI):
    chiave = chiave_casuale()
    # testo di 100 lettere casuali (join unisce le lettere scelte una per una)
    testo = "".join(generatore.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(LETTERE_TOTALI // PEZZI))
    cifrato = enigma(testo, **chiave)
    # zip affianca lettera chiara e lettera cifrata: contiamo i casi in cui sono uguali
    coincidenze += sum(1 for chiara, cifrata in zip(testo, cifrato) if chiara == cifrata)

print(f"Lettere cifrate: {LETTERE_TOTALI}; lettere cifrate come se stesse: {coincidenze}")
print(f"Con un cifrario a caso ne sarebbero uscite circa {LETTERE_TOTALI // N_LETTERE}")
assert coincidenze == 0
'''),
    md("""
Zero su 10.000, contro le circa 385 che ci aspetteremmo se la macchina scegliesse a caso. Non è una fortuna: nel riflettore e nel quadro di spinotti le lettere sono collegate **a coppie** (A con Y, B con R...), e una lettera non può essere collegata a se stessa. A ogni tasto, la macchina intera è un insieme di 13 scambi tra lettere diverse.

### Esercizio 1: gli spinotti non cambiano la regola

Il risultato qui sopra era con spinotti. Funziona anche **senza** (come la macchina della marina italiana, che non aveva il quadro) e con **13** spinotti (il massimo: collegano tutte le 26 lettere)? Scrivi due prove in cui cambi `spinotti` e conta le coincidenze.
"""),
    md("""
<details>
<summary>Suggerimento</summary>

Copia la cella precedente e sostituisci `chiave["spinotti"]` dopo averla generata: per "nessuno spinotto" vale la stringa vuota `""`; per 13 coppie, mescola l'alfabeto e prendine le coppie con `range(13)`. Il risultato deve restare zero.
</details>
"""),
    code('''
# Esercizio 1: prova qui, per esempio con spinotti vuoti
chiave = chiave_casuale()
chiave["spinotti"] = ""             # cambia questa riga per provare altri quadri di spinotti
testo = "".join(generatore.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(1000))
cifrato = enigma(testo, **chiave)
print("Coincidenze:", sum(1 for chiara, cifrata in zip(testo, cifrato) if chiara == cifrata))
'''),
    md("""
## 5. La parola probabile (*crib*) e il difetto di Enigma

Un messaggio militare ha spesso un inizio o una formula prevedibili ("nulla da segnalare", un rapporto del tempo, una firma). Se immaginiamo che una **parola probabile** si trovi da qualche parte nel messaggio, possiamo provare a metterla sotto il testo cifrato in ogni posizione possibile:

```
C: ...  Z J V B R O X L D O E W A A ...      testo cifrato
K:         N U L L A ...                       parola probabile, scorsa di una lettera alla volta
```

Se in una colonna la lettera della parola è **uguale** a quella cifrata sopra, quella posizione è **impossibile**: Enigma non cifra mai una lettera come se stessa. Chiamiamo quel caso **scontro**. Il lavoro è eliminare le posizioni con almeno uno scontro; quelle che restano sono le candidate. La posizione è il numero della lettera del cifrato sotto cui comincia la parola, contando da 1.
"""),
    code('''
def scontri(cifrato, parola, posizione):
    """Quante colonne hanno la stessa lettera sopra e sotto, se la parola comincia alla `posizione` (da 1)."""
    inizio = posizione - 1                               # in Python si conta da 0
    segmento = cifrato[inizio:inizio + len(parola)]      # le lettere del cifrato che stanno sopra la parola
    # zip affianca lettera cifrata e lettera della parola: contiamo le colonne con la stessa lettera
    return sum(1 for sopra, sotto in zip(segmento, parola) if sopra == sotto)

def posizioni_senza_scontri(cifrato, parola):
    """Tutte le posizioni (da 1) in cui la parola probabile non ha nessuno scontro."""
    ultima = len(cifrato) - len(parola) + 1              # oltre questa posizione la parola uscirebbe dal messaggio
    return [p for p in range(1, ultima + 1) if scontri(cifrato, parola, p) == 0]

def mostra_scorrimento(cifrato, parola):
    """Stampa, per ogni posizione, il numero di scontri."""
    ultima = len(cifrato) - len(parola) + 1
    for p in range(1, ultima + 1):
        n = scontri(cifrato, parola, p)
        print(f"posizione {p:2d}: {n} scontri" + ("   <-- possibile" if n == 0 else ""))
'''),
    md("""
Proviamo su un esempio **costruito qui**, con una chiave scelta a caso: cifriamo un rapporto, e supponiamo di indovinare la parola `RADIOGUASTA`. La funzione scarta una parte delle posizioni sbagliate, ma **mai** quella vera (nella vera la parola è cifrata davvero, e quindi non ha scontri).
"""),
    code('''
rapporto = "ZONA OVEST RADIO GUASTA RIPARAZIONE IN CORSO NESSUN CONTATTO"
parola = "RADIOGUASTA"
chiave = chiave_casuale()
cifrato_es = enigma(rapporto, **chiave)

posizione_vera = normalizza(rapporto).index(parola) + 1    # index dice dove comincia, da 0: aggiungiamo 1
print("Cifrato:", a_gruppi(cifrato_es))
print("La parola è davvero alla posizione", posizione_vera)
mostra_scorrimento(cifrato_es, parola)
assert posizione_vera in posizioni_senza_scontri(cifrato_es, parola)   # la posizione vera non ha mai scontri
'''),
    md("""
Nota: **la posizione vera non può mai essere scartata**, ma una posizione sbagliata può sopravvivere per fortuna. Il test elimina, non trova: lo vediamo più avanti con i numeri.

### Esercizio 2: dove sta la parola probabile?

Un messaggio nuovo, cifrato con una chiave che qui **non** ti diciamo, e una parola probabile che sappiamo essere nel testo (come un "nulla da segnalare" in coda a un rapporto): `NIENTEDINUOVO`.
Il testo cifrato è questo (35 lettere):

```
LIYNX MOEDN VNFEO NDCQE KNXDE JDFCR OBJTT
```

Usa le funzioni qui sopra per trovare dove sta la parola. Poi inserisci il numero in `la_mia_posizione` ed esegui la cella: ti dice solo se hai ragione.
"""),
    md("""
<details>
<summary>Suggerimento</summary>

Chiama `mostra_scorrimento(CIFRATO_ES2, CRIB_ES2)` e guarda quali posizioni hanno zero scontri. Se ne resta una sola è lei; se restano due o più, controlla che non ti sia sfuggito niente (basta **un** solo scontro per scartare una posizione).
</details>
"""),
    code('''
CIFRATO_ES2 = normalizza("LIYNX MOEDN VNFEO NDCQE KNXDE JDFCR OBJTT")
CRIB_ES2 = "NIENTEDINUOVO"

# Prova qui: per esempio mostra_scorrimento(CIFRATO_ES2, CRIB_ES2)

la_mia_posizione = None             # scrivi qui il numero della posizione (da 1)

def verifica(posizione):
    """Dice solo se la posizione è quella giusta, senza rivelare altro."""
    giuste = posizioni_senza_scontri(CIFRATO_ES2, CRIB_ES2)
    if posizione is None:
        print("Scrivi in la_mia_posizione il numero che hai trovato.")
    elif posizione in giuste and len(giuste) == 1:
        print("Giusto: è l'unica posizione senza scontri.")
    else:
        print("Non è questa: riguarda gli scontri.")

verifica(la_mia_posizione)
'''),
    md("""
Se vuoi andare avanti: la chiave del messaggio dell'esercizio 2 e la sua decifratura sono nella cella finale, in fondo al notebook, dopo la statistica e il bonus.

### Quanto è forte il test? Una statistica

Il test degli scontri è utile, ma non è magico. Con una parola probabile di `L` lettere, una posizione **sbagliata** a caso sopravvive quando in tutte le `L` colonne le due lettere sono diverse. Se le lettere fossero casuali, ognuna è diversa con probabilità 25/26, quindi sopravvive con probabilità `(25/26)^L`.

Per `L = 16` questo vale circa 0,53: **più di metà delle posizioni sbagliate sopravvive**. Misuriamolo con la macchina: cifriamo molti testi casuali di 40 lettere con una chiave casuale, mettiamo una parola probabile (presa dal testo stesso) in una posizione casuale, e vediamo quante delle posizioni **sbagliate** superano il test.
"""),
    code('''
LUNGHEZZA_MESSAGGIO = 40            # lettere per messaggio
PROVE = 1000                         # quanti messaggi simuliamo per ogni lunghezza della parola
LUNGHEZZE_PAROLA = [4, 8, 12, 16, 20]

def frazione_sopravvissute(lunghezza_parola):
    """Tra le posizioni sbagliate, che frazione non ha nessuno scontro? (parola e testo casuali)"""
    sopravvissute = totali = 0
    for _ in range(PROVE):
        chiave = chiave_casuale()
        # testo chiaro casuale: lettere scelte una per una
        chiaro = "".join(generatore.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(LUNGHEZZA_MESSAGGIO))
        ultima = LUNGHEZZA_MESSAGGIO - lunghezza_parola + 1       # posizioni possibili, da 1 a `ultima`
        vera = generatore.randint(1, ultima)                      # dove "nascondiamo" la parola probabile
        parola = chiaro[vera - 1:vera - 1 + lunghezza_parola]
        cifrato = enigma(chiaro, **chiave)
        assert vera in posizioni_senza_scontri(cifrato, parola)   # la posizione vera non è mai scartata
        # tra le altre posizioni contiamo quante restano senza scontri
        sbagliate = [p for p in range(1, ultima + 1) if p != vera]
        totali += len(sbagliate)
        sopravvissute += sum(1 for p in sbagliate if scontri(cifrato, parola, p) == 0)
    return sopravvissute / totali

print("lunghezza parola | sbagliate che sopravvivono | previsione (25/26)^L")
for L in LUNGHEZZE_PAROLA:
    misurata = frazione_sopravvissute(L)
    previsione = (N_LETTERE - 1) / N_LETTERE
    print(f"{L:16d} | {misurata:26.1%} | {previsione ** L:.1%}")
'''),
    md("""
La misura segue la previsione. Il test quindi **riduce** il numero di posizioni possibili ma non basta, con una parola di 16 lettere, a indicarne una sola: sul puzzle dell'esercizio 2 il messaggio è stato scelto apposta perché rimanga una sola posizione. Nella realtà ne restavano spesso molte, e controllare ciascuna con tutte le chiavi possibili era un lavoro da macchina. La **bomba** di Turing (la macchina di Bletchley Park) fu costruita per automatizzare proprio questo passo: per ogni posizione candidata, scartare le impostazioni della macchina che portano a una contraddizione.

### Esercizio 3: parole corte e parole lunghe

Con la tabella qui sopra rispondi: quanto dovrebbe essere lunga una parola probabile perché meno di una posizione sbagliata su dieci sopravviva? (Su testi casuali la risposta è sorprendente.) Cambia `LUNGHEZZE_PAROLA` (e prova anche a ridurre `PROVE` se è lento).
"""),
    md("""
<details>
<summary>Suggerimento</summary>

Cerca la `L` per cui `(25/26)^L` scende sotto 0,10: risolvi con un logaritmo, `L > log(0,10) / log(25/26)`. Poi verificala con la funzione.
</details>
"""),
    code('''
# Esercizio 3: prova qui
import math

# lunghezza minima L per cui (25/26)^L è sotto la soglia: risolvi la disuguaglianza con i logaritmi
SOGLIA = 0.10
print("La formula suggerisce L >=", math.ceil(math.log(SOGLIA) / math.log((N_LETTERE - 1) / N_LETTERE)))
'''),
    md("""
## 6. Bonus: provare tutte le posizioni iniziali

Supponiamo di conoscere l'ordine dei rotori, gli anelli, e di **non avere** il quadro di spinotti (come la macchina della marina italiana), e di sapere dove si trova una parola probabile. Resta da scoprire la **posizione iniziale**: 26 × 26 × 26 = 17.576 possibilità. Un computer le prova tutte: decifra il messaggio con ciascuna e controlla se al posto giusto compare la parola.

Costruiamo un esempio nuovo e vediamo quanto tempo serve.
"""),
    code('''
import itertools
import time

# Un messaggio nuovo, con una chiave scelta qui (il ricercatore non la conosce, tranne rotori e anelli)
ROTORI_BONUS = ("IV", "I", "III")
ANELLI_BONUS = "DKM"
POSIZIONE_SEGRETA = "QXB"
MESSAGGIO_BONUS = "Rapporto del pomeriggio nessuna novita sul fronte nord"
PAROLA_BONUS = "NESSUNANOVITA"

chiaro = normalizza(MESSAGGIO_BONUS)
cifrato_bonus = enigma(chiaro, ROTORI_BONUS, ANELLI_BONUS, POSIZIONE_SEGRETA)   # senza spinotti
posizione_parola = chiaro.index(PAROLA_BONUS)                                    # dove sta la parola (da 0)
print("Cifrato:", a_gruppi(cifrato_bonus))

def prova_tutte_le_posizioni(cifrato, parola, inizio, rotori, anelli):
    """Prova le 26^3 posizioni iniziali e restituisce quelle che fanno comparire la parola al posto giusto."""
    fine = inizio + len(parola)
    trovate = []
    # product prova tutte le terne di lettere AAA, AAB, ..., ZZZ
    for terna in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3):
        posizioni = "".join(terna)
        # basta decifrare fino alla fine della parola: le lettere dopo non servono
        if enigma(cifrato[:fine], rotori, anelli, posizioni)[inizio:] == parola:
            trovate.append(posizioni)
    return trovate

inizio_cronometro = time.perf_counter()
trovate = prova_tutte_le_posizioni(cifrato_bonus, PAROLA_BONUS, posizione_parola, ROTORI_BONUS, ANELLI_BONUS)
secondi = time.perf_counter() - inizio_cronometro

print(f"Posizioni provate: {N_LETTERE ** N_ROTORI}; tempo: {secondi:.1f} secondi")
print("Posizioni iniziali che fanno comparire la parola:", trovate)
assert POSIZIONE_SEGRETA in trovate
'''),
    md("""
Pochi secondi (su Colab dipende dalla macchina). Ma **questo è il caso facile**: ordine dei rotori e anelli noti, nessuno spinotto.

Che cosa succede se togliamo le semplificazioni? Moltiplicando per quello che non sappiamo:

- anelli sconosciuti: ×17.576 (ma l'anello sinistro conta poco: il numero reale è più basso);
- ordine dei rotori sconosciuto: ×60;
- con 10 spinotti: ×150 mila miliardi circa (150.738.274.937.250).

Lo stesso programma impiegherebbe tempi non realistici.
"""),
    code('''
SPINOTTI_10_CAVI = 150_738_274_937_250     # modi di collegare 10 coppie di lettere (valore teorico)
ORDINI_ROTORI = 60                          # 5 x 4 x 3: tre rotori scelti tra cinque, in ordine
COMBINAZIONI_ANELLI = N_LETTERE ** (N_ROTORI - 1)   # l'anello sinistro non cambia nulla: 26 x 26 = 676

provate_al_secondo = N_LETTERE ** N_ROTORI / secondi      # velocità misurata qui
tutto = (N_LETTERE ** N_ROTORI) * COMBINAZIONI_ANELLI * ORDINI_ROTORI * SPINOTTI_10_CAVI
SECONDI_ANNO = 365 * 24 * 3600
print(f"Chiavi totali da provare: {tutto:.2e}")
print(f"A questa velocità ({provate_al_secondo:,.0f} al secondo) servirebbero {tutto / provate_al_secondo / SECONDI_ANNO:.1e} anni")
'''),
    md("""
Ecco perché la forza bruta non bastava, nemmeno con i computer di oggi. Servivano il difetto "mai se stessa", la parola probabile e macchine come la bomba che lavoravano su **vincoli**, senza provare le chiavi una a una.

## 7. Soluzione dell'esercizio 2

Se hai risolto, o se vuoi controllare, apri qui. **Spoiler per l'esercizio 2.**

<details>
<summary>Soluzione (apri solo alla fine)</summary>

Il messaggio dell'esercizio 2 è stato cifrato con rotori II, III, I (da sinistra a destra), anelli `OLK`, posizione iniziale `GWT`, senza spinotti. La cella sotto lo decifra con quella chiave e mostra che la parola probabile parte dalla posizione trovata.
</details>
"""),
    code('''
# Soluzione dell'esercizio 2: stessa macchina, stessa chiave, si scrive il cifrato
chiave_es2 = dict(rotori=("II", "III", "I"), anelli="OLK", posizioni="GWT")
decifrato = enigma(CIFRATO_ES2, **chiave_es2)
print("Decifrato:", decifrato)
print("Posizioni senza scontri:", posizioni_senza_scontri(CIFRATO_ES2, CRIB_ES2))
print("La parola comincia alla posizione", decifrato.index(CRIB_ES2) + 1)
'''),
    md(f"""
## Per andare avanti

- La storia di Enigma, delle altre macchine a rotori e il rompicapo da risolvere a mano sono nell'**[articolo della parte 7]({ART})**.
- Per ripassare: la **[parte 6]({ART6})** (codici e cifrari, trasposizione a colonne) e la **[parte 3]({ART3})** (Vigenère, un cifrario che cambia alfabeto a ogni lettera come Enigma, ma con una regola molto più semplice).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Cablaggi dei rotori e del riflettore: quelli storici di Enigma I (fonte: Crypto Museum). I messaggi di questo notebook sono inventati.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib",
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
