"""Build the Italian notebook for 'Crittografia, parte 6' (columnar transposition) for the edu-lab repo.

Usage: python tools/build_trasposizione.py [repo-root]
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/crittografia/06-trasposizione-a-colonne-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/italian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/it/blog/edu/crittografia-parte-6/?{UTM}"
ART1 = f"https://coinback.page/it/blog/edu/crittografia-parte-1/?{UTM}"
ART5 = f"https://coinback.page/it/blog/edu/crittografia-parte-5/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/01-cifrario-di-cesare-python.ipynb"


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


# Bigram table (counts from I promessi sposi) embedded in the notebook so it runs standalone on Colab.
BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

cells = [
    md(f"""
# Trasposizione a colonne in Python: cifrare, riconoscerla e romperla

Questo è il laboratorio della **[parte 6 della serie sulla crittografia]({ART})** di CoinBack Edu.
Nell'articolo c'è la storia del telegramma Zimmermann (gennaio 1917), la differenza tra *codice* e *cifrario* e il rompicapo da risolvere a mano:
**risolvilo prima lì**, qui non c'è la soluzione. In questo notebook trovi invece esercizi nuovi, con altri messaggi e altre chiavi.

Il telegramma di Zimmermann viaggiò in un **codice**: parole intere sostituite da gruppi di cifre. Nella serie, però, ci interessa anche l'altra famiglia di tecniche, quella che **non cambia le lettere ma le rimescola**: la trasposizione.

Faremo quattro cose:

1. scrivere la trasposizione a colonne in poche funzioni;
2. capire, dalle frequenze, se un testo cifrato è una trasposizione;
3. romperne una provando tutti gli ordini delle colonne, e poi vedere perché la forza bruta smette di bastare;
4. costruire un piccolo codice e vedere come si può indovinare il significato dei gruppi.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 1. La trasposizione a colonne

Si sceglie una **parola chiave** (per esempio `CASA`). Il messaggio si scrive in righe sotto le lettere della chiave, tante colonne quante sono le lettere.
Poi si leggono le colonne **nell'ordine alfabetico delle lettere della chiave**: prima la colonna sotto la lettera più vicina alla A, poi la successiva, e così via.
Se una lettera compare due volte (le due A di `CASA`) si leggono da sinistra a destra.

Se l'ultima riga è incompleta, le colonne più a sinistra sono quelle più lunghe.

Le lettere restano le stesse, cambia solo **l'ordine**. Cominciamo con le funzioni: `normalizza` toglie accenti, spazi e punteggiatura e passa tutto in maiuscolo.
"""),
    code('''
import unicodedata

def normalizza(testo):
    """Solo lettere A-Z maiuscole: niente accenti, spazi o punteggiatura."""
    # NFD separa la lettera dal suo accento ("è" diventa "e" + accento)...
    scomposto = unicodedata.normalize("NFD", testo)
    # ...così, tenendo solo le lettere tra A e Z, l'accento sparisce insieme a spazi e punteggiatura
    return "".join(c for c in scomposto.upper() if "A" <= c <= "Z")

def ordine_chiave(chiave):
    """Numeri delle colonne nell'ordine in cui vanno lette.
    Lettere uguali: prima quella più a sinistra."""
    chiave = normalizza(chiave)
    # ordiniamo i numeri delle colonne 0, 1, 2... usando come criterio (lettera della chiave, posizione):
    # la lettera decide l'ordine, la posizione risolve la parità tra lettere uguali
    return sorted(range(len(chiave)), key=lambda i: (chiave[i], i))

def cifra(testo, chiave):
    """Scrive il testo in righe sotto la chiave e legge le colonne nell'ordine della chiave."""
    testo = normalizza(testo)
    n = len(normalizza(chiave))    # n = numero di colonne
    # testo[colonna::n] prende una lettera ogni n a partire da `colonna`: è proprio quella colonna della griglia
    return "".join(testo[colonna::n] for colonna in ordine_chiave(chiave))

def decifra_con_ordine(cifrato, ordine):
    """Rimette a posto le colonne, dato l'ordine in cui sono state lette."""
    n = len(ordine)
    # divmod dà quoziente e resto insieme: quante righe piene ci sono e quante colonne hanno una lettera in più
    righe_intere, in_piu = divmod(len(cifrato), n)
    colonne, inizio = {}, 0
    for colonna in ordine:
        lunghezza = righe_intere + (1 if colonna < in_piu else 0)  # le prime colonne sono più lunghe
        colonne[colonna] = cifrato[inizio:inizio + lunghezza]
        inizio += lunghezza
    # si rilegge la griglia per righe: riga per riga, colonna per colonna (saltando i posti vuoti dell'ultima riga)
    return "".join(colonne[c][r] for r in range(righe_intere + 1) for c in range(n) if r < len(colonne[c]))

def decifra(cifrato, chiave):
    """Decifra con la chiave: ricava l'ordine delle colonne dalla chiave e le rimette a posto."""
    return decifra_con_ordine(cifrato, ordine_chiave(chiave))

cifrato = cifra("Il telegramma parte all'alba", "CASA")
print(cifrato)
print(decifra(cifrato, "CASA"))
'''),
    md("""
Il risultato `LEMAALERATLAILAPEATGMRLB` è quello dell'esempio dell'articolo. Per vedere cosa succede, stampiamo la griglia: il testo in righe, le colonne numerate nell'ordine di lettura.
"""),
    code('''
def mostra_griglia(testo, chiave):
    """Stampa la griglia: chiave, numero d'ordine di ogni colonna e testo scritto a righe."""
    testo, chiave = normalizza(testo), normalizza(chiave)
    n = len(chiave)
    # enumerate dà (posizione, colonna) nell'ordine di lettura: ne ricaviamo "la colonna X si legge per X-esima"
    numeri = {col: pos + 1 for pos, col in enumerate(ordine_chiave(chiave))}
    print("  ".join(chiave))
    print("  ".join(str(numeri[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(testo), n):    # si salta di n in n lettere: ogni salto è una riga
        print("  ".join(testo[r:r + n]))

mostra_griglia("Il telegramma parte all'alba", "CASA")
'''),
    md("""
Prova tu: cambia messaggio e chiave. Che cosa succede se la chiave è lunga quanto il messaggio? E se è una sola lettera?
"""),
    code('''
messaggio = "Il generale arriverà domani con i rinforzi"
chiave = "RADIO"

segreto = cifra(messaggio, chiave)
print("Cifrato:  ", segreto)
print("Decifrato:", decifra(segreto, chiave))
'''),
    md("""
## 2. È una trasposizione? Lo dicono le frequenze

Nella parte 1 abbiamo rotto Cesare contando le lettere: ogni lettera veniva sostituita, quindi la sagoma delle frequenze si spostava.
La trasposizione fa il contrario: **le lettere sono quelle di partenza**, quindi le frequenze restano identiche a quelle dell'italiano.
Questo è un indizio prezioso: se un crittogramma ha le frequenze di un testo italiano ma è illeggibile, probabilmente le lettere sono state solo rimescolate.

Confrontiamo tre testi: l'originale, lo stesso testo trasposto e lo stesso testo cifrato con Cesare. Per Cesare ci serve un po' di aritmetica: ogni lettera diventa un numero (A = 0 ... Z = 25; Python dà alle lettere un codice, `ord("A")` = 65, `ord("B")` = 66 e così via, e noi togliamo 65 con `ORD_A`), si somma lo spostamento e il `% 26` fa ricominciare da A dopo la Z. Come misura usiamo il chi quadro della parte 1: più è basso, più il testo ha le frequenze dell'italiano.
"""),
    code('''
from collections import Counter

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ITALIANO = {
    "A": 11.74, "B": 0.92, "C": 4.50, "D": 3.73, "E": 11.79, "F": 0.95, "G": 1.64,
    "H": 1.54, "I": 11.28, "J": 0.01, "K": 0.01, "L": 6.51, "M": 2.51, "N": 6.88,
    "O": 9.83, "P": 3.05, "Q": 0.51, "R": 6.37, "S": 4.98, "T": 5.62, "U": 3.01,
    "V": 2.10, "W": 0.01, "X": 0.01, "Y": 0.01, "Z": 0.49,
}

def frequenze(testo):
    """Percentuale di ciascuna lettera A-Z nel testo -> lista di 26 numeri."""
    lettere = normalizza(testo)
    conteggio = Counter(lettere)    # Counter conta quante volte compare ogni lettera
    return [100 * conteggio[l] / len(lettere) for l in ALFABETO]

def chi_quadro(testo):
    """Distanza tra le frequenze del testo e quelle dell'italiano: più è bassa, più somiglia all'italiano."""
    # per ogni lettera: (osservato - atteso)^2 / atteso; zip affianca la frequenza osservata e la sua lettera
    return sum((o - ITALIANO[l]) ** 2 / ITALIANO[l] for o, l in zip(frequenze(testo), ALFABETO))

def quota_vocali(testo):
    """Percentuale di vocali nel testo."""
    lettere = normalizza(testo)
    # c in "AEIOU" vale True o False; sommando i True (che contano 1) si contano le vocali
    return 100 * sum(c in "AEIOU" for c in lettere) / len(lettere)

ORD_A = ord("A")  # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def lettera_in_numero(lettera):
    """A = 0, B = 1, ... Z = 25."""
    return ord(lettera) - ORD_A

def numero_in_lettera(numero):
    """0 = A, 1 = B, ... 25 = Z. Il % 26 fa ricominciare da A dopo la Z."""
    return chr(numero % 26 + ORD_A)

def cesare(testo, chiave):
    """Sposta ogni lettera di `chiave` posti: Z spostata di 1 diventa A."""
    # lettera -> numero, si aggiunge lo spostamento, numero -> lettera (con il % 26 dentro numero_in_lettera)
    return "".join(numero_in_lettera(lettera_in_numero(c) + chiave) for c in normalizza(testo))

print("Z spostata di 1:", lettera_in_numero("Z"), "+ 1 = 26,  26 % 26 = 0  ->", cesare("Z", 1))

originale = ("Comandante, abbiamo captato questa notte un lungo messaggio della stazione radio nemica. "
             "Il testo parla di navi che lasciano il porto all'alba e di truppe in marcia verso il confine. "
             "Chiediamo istruzioni prima che il nemico cambi frequenza.")

campioni = {
    "in chiaro": normalizza(originale),
    "trasposto (chiave PIROSCAFO)": cifra(originale, "PIROSCAFO"),
    "Cesare (chiave 3)": cesare(originale, 3),
}

print(f"{'testo':32} {'chi quadro':>10} {'vocali %':>9}")
for nome, testo in campioni.items():
    print(f"{nome:32} {chi_quadro(testo):10.1f} {quota_vocali(testo):9.1f}")
'''),
    md("""
Il testo trasposto ha **esattamente** le frequenze dell'originale (stesse lettere, stesso numero), il testo di Cesare no: il suo chi quadro è molto più alto.
Anche la **quota di vocali** lo conferma: in italiano è intorno al 47%, e la trasposizione non la tocca, mentre Cesare la sposta (le vocali diventano altre lettere).
È un test classico dei crittoanalisti: guardare quante lettere sono vocali per capire che tipo di cifrario si ha davanti.

Attenzione però: è un indizio, non una prova. Con pochissimo testo le frequenze oscillano molto, e un cifrario che combina trasposizione e sostituzione nasconde entrambe le tracce.
"""),
    code('''
import matplotlib.pyplot as plt

fig, assi = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
# un grafico sopra l'altro per ciascun testo; zip abbina ogni grafico al suo testo e al suo colore
for asse, (nome, testo), colore in zip(assi, campioni.items(), ["#c9a227", "#444", "#888"]):
    asse.bar(list(ALFABETO), frequenze(testo), color=colore)
    asse.set_title(nome + " (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
## 3. Forza bruta: provare tutti gli ordini delle colonne

Se sappiamo (o intuiamo) quante colonne ci sono, non resta che provare **tutti gli ordini possibili**. Con *n* colonne sono *n!* (fattoriale: 1·2·3·…·*n*).
Per riconoscere l'ordine giusto serve un giudice automatico. Usiamo i **bigrammi**, cioè le coppie di lettere consecutive: in italiano `ER`, `ON`, `RE`, `TO` sono frequentissimi, `QX` o `ZK` non esistono.
Abbiamo contato i bigrammi dei *Promessi sposi* (circa un milione di lettere): ad ogni candidato diamo un punteggio sommando il logaritmo della probabilità di ogni coppia (con un +1 a ogni coppia, così le coppie mai viste non azzerano tutto). Più il punteggio è alto, più il testo «suona» italiano.
"""),
    code(f'''
import math

# Conteggio delle coppie di lettere nei Promessi sposi (A. Manzoni, 1840), circa 820 mila coppie.
BIGRAMMI = {BIGRAM_LITERAL}
TOTALE = {BIGRAM_TOTAL}

def punteggio(testo):
    """Quanto il testo somiglia all'italiano: più il numero è alto (meno negativo), più ci somiglia."""
    # per ogni coppia di lettere vicine: probabilità = (volte viste + 1) / (totale + 676).
    # Il +1 evita probabilità zero per le coppie mai viste. Il logaritmo trasforma
    # il prodotto di tante probabilità in una somma, che il computer gestisce senza arrotondare a zero
    return sum(math.log((BIGRAMMI.get(testo[i:i + 2], 0) + 1) / (TOTALE + 676))
               for i in range(len(testo) - 1))

for prova in ["LASTAZIONERADIO", "IASRTOALZNEIODA", "QXZKWJVBNMPLTRS"]:
    print(f"{{prova:20}} {{punteggio(prova):8.1f}}")
'''),
    md("""
Ora un messaggio intercettato che **non** è quello dell'articolo: è nostro, la chiave ha sei lettere, quindi gli ordini possibili sono 6! = 720. Proviamoli tutti e teniamo i cinque migliori.
"""),
    code('''
from itertools import permutations

intercettato = cifra("La stazione radio ripete il messaggio ogni notte prima dell'alba", "FILTRO")
print(intercettato, len(intercettato), "lettere")

candidati = []
# permutations(range(6)) genera tutti i 720 modi di ordinare le colonne 0..5
for ordine in permutations(range(6)):
    testo = decifra_con_ordine(intercettato, list(ordine))
    candidati.append((punteggio(testo), ordine, testo))
candidati.sort(reverse=True)    # dal punteggio più alto: il primo è l'ordine più "italiano"

print(len(candidati), "ordini provati")
for p, ordine, testo in candidati[:5]:
    print(f"{p:8.1f}  {ordine}  {testo}")
'''),
    md("""
Il primo in classifica è il messaggio giusto, e si legge subito. Gli altri candidati sono quasi-italiano: le lettere ci sono tutte, ma le sillabe sono spezzate.

Funziona con 6 colonne. E con 8, 10, 15?
"""),
    code('''
from math import factorial

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} colonne: {factorial(n):>27,} ordini")

# Quanto ci metterebbe questo computer? Misuriamo la velocità sui 720 ordini di prima.
import time
inizio = time.perf_counter()
for ordine in permutations(range(6)):
    punteggio(decifra_con_ordine(intercettato, list(ordine)))
al_secondo = 720 / (time.perf_counter() - inizio)
print(f"\\nCirca {al_secondo:,.0f} candidati al secondo.")
print(f"15 colonne: circa {factorial(15) / al_secondo / 3600 / 24 / 365:,.0f} anni di calcolo.")
'''),
    md("""
Con 10 colonne sono già 3,6 milioni di ordini, con 15 oltre mille miliardi. La forza bruta si ferma.

C'è però un'altra strada, quella che usavano a mano i crittoanalisti con la carta e le forbici: **sistemare le colonne un pezzo alla volta**, tenendo ogni mossa che migliora il testo.
Il programma fa lo stesso: parte da un ordine a caso, scambia due colonne, **tiene lo scambio solo se il punteggio sale**, e ripete finché nessuno scambio migliora (si chiama *hill climbing*, salita della collina).
Può restare bloccato su un ordine «quasi giusto», quindi lo si rilancia da punti di partenza casuali (*riavvii*). Il seme fisso del generatore casuale rende il risultato ripetibile.

Il messaggio qui sotto ha 198 lettere e una chiave di 9: 9! = 362 880 ordini, ma noi ne proveremo solo alcune decine di migliaia.
"""),
    code('''
import random

lungo = cifra(originale, "PIROSCAFO")
n = 9

def sali(cifrato, n, rnd):
    """Una salita: scambia due colonne, tiene lo scambio se il punteggio migliora."""
    ordine = list(range(n))
    rnd.shuffle(ordine)    # si parte da un ordine a caso: ogni "riavvio" parte da un punto diverso
    migliore = punteggio(decifra_con_ordine(cifrato, ordine))
    migliorato = True
    # si ripetono i giri di scambi finché almeno uno scambio migliora il punteggio (siamo arrivati in cima)
    while migliorato:
        migliorato = False
        for i in range(n):
            for j in range(i + 1, n):
                ordine[i], ordine[j] = ordine[j], ordine[i]    # scambia le colonne i e j
                p = punteggio(decifra_con_ordine(cifrato, ordine))
                if p > migliore:
                    migliore, migliorato = p, True
                else:
                    ordine[i], ordine[j] = ordine[j], ordine[i]  # annulla lo scambio
    return migliore, ordine

rnd = random.Random(42)  # seme fisso: stesso risultato a ogni esecuzione
# La salita può fermarsi su una "collina" bassa (un massimo locale): per questo la rifacciamo 60 volte
# da punti di partenza casuali (riavvii casuali) e teniamo il risultato migliore
migliore_assoluto = (float("-inf"), None)
for riavvio in range(1, 61):
    p, ordine = sali(lungo, n, rnd)
    if p > migliore_assoluto[0]:
        migliore_assoluto = (p, ordine)
        print(f"riavvio {riavvio:2}: punteggio {p:8.1f}  {decifra_con_ordine(lungo, ordine)[:60]}...")

p, ordine = migliore_assoluto
print()
print(decifra_con_ordine(lungo, ordine))
print("Ordine giusto?", ordine == ordine_chiave("PIROSCAFO"))
'''),
    md("""
Alcune salite finiscono in un ordine che ha senso solo a metà (il testo è giusto ma «ruotato», con le colonne in posizione sbagliata); altre arrivano in cima. Per questo servono i riavvii: tra molti tentativi economici, uno ci arriva.

Il metodo non conosce l'italiano: conosce soltanto le coppie di lettere. Basta, se il messaggio è abbastanza lungo. Con messaggi corti il giudice si confonde, e con una **doppia trasposizione** (si traspone due volte, con due chiavi) il problema diventa molto più difficile.
"""),
    md("""
## 4. Codice o cifrario?

Finora abbiamo lavorato sulle **lettere**. Il telegramma Zimmermann non era così: era scritto in un **codice**, un libro in cui a ogni parola (o frase) corrisponde un gruppo di cifre.
Chi scriveva cercava la parola sul libro e copiava il numero; chi riceveva faceva il contrario. Se il libro è segreto, i numeri sembrano privi di senso.

Costruiamo un mini-libro **inventato** (nessun legame con i libri reali di allora): una colonna per cifrare, una per decifrare.
"""),
    code('''
import random

PAROLE = ["STOP", "ARRIVANO", "PARTONO", "SOLDATI", "NAVI", "RIFORNIMENTI", "FERROVIA", "PONTE",
          "NORD", "SUD", "DOMANI", "STANOTTE", "PORTO", "CITTA", "ATTACCO", "ATTENDERE",
          "CONFERMATE", "ORDINE", "URGENTE", "SEGRETO", "SQUADRA", "MESSAGGIO"]

rnd = random.Random(1917)
# sample estrae numeri diversi tra loro (senza ripetizioni), così due parole non avranno mai lo stesso gruppo
gruppi = rnd.sample(range(1000, 10000), len(PAROLE))      # un gruppo di 4 cifre per parola
CODICE = dict(zip(PAROLE, gruppi))                         # parola -> gruppo (per cifrare)
LIBRO_INVERSO = {g: p for p, g in CODICE.items()}          # gruppo -> parola (per decifrare)

def codifica(frase):
    """Frase -> gruppi di 4 cifre, uno per parola."""
    return " ".join(str(CODICE[parola]) for parola in frase.split())

def decodifica(testo):
    """Gruppi di cifre -> frase, con il libro inverso."""
    return " ".join(LIBRO_INVERSO[int(g)] for g in testo.split())

segnale = codifica("NAVI ARRIVANO PORTO DOMANI STOP")
print(segnale)
print(decodifica(segnale))
'''),
    md("""
Un codice ha un grande vantaggio: è breve e rapido da usare. Ha però due punti deboli:

- **non cambia mai**: la stessa parola è sempre lo stesso gruppo, quindi più messaggi si intercettano, più si impara;
- **non contiene tutte le parole**: un nome mancante va scritto a pezzi, lettera per lettera (o sillaba per sillaba), con gruppi speciali.

Il secondo punto è proprio ciò che accadde nel telegramma: nel libro di codice usato per il tratto verso il Messico non c'era la parola *Arizona*, e fu scritta con quattro gruppi, uno per ogni pezzo del nome (*Texas*, invece, ne richiese due).
Facciamolo anche noi, con una tabellina di sillabe inventata.
"""),
    code('''
SILLABE = {}
rnd = random.Random(7)
for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    SILLABE[a] = rnd.randrange(100, 1000)                   # lettera sola
    for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        SILLABE[a + b] = rnd.randrange(10000, 100000)       # coppia di lettere
INVERSA = {g: s for s, g in SILLABE.items()}    # dizionario rovesciato: numero -> pezzo di nome

def spezza(nome):
    """Taglia il nome in coppie di lettere; l'eventuale lettera avanzata resta sola."""
    nome = normalizza(nome)
    # range(0, len, 2) salta di due in due: nome[i:i+2] è la coppia che parte da i
    return [nome[i:i + 2] for i in range(0, len(nome), 2)]

def scrivi_a_pezzi(nome):
    """Nome -> lista dei numeri del libro, uno per pezzo di 1-2 lettere."""
    return [SILLABE[p] for p in spezza(nome)]

pezzi = scrivi_a_pezzi("Caporetto")
print(spezza("Caporetto"), "->", pezzi)
print("Ricostruito:", "".join(INVERSA[g] for g in pezzi))
'''),
    md("""
Il nome ora costa cinque gruppi, e quei gruppi sono rari: chi intercetta i messaggi li nota subito, perché compaiono in un posto in cui di solito c'è una parola «normale».

### Come si indovina il significato di un gruppo

Un codice si rompe come un puzzle: con **frequenze** e **contesto**. Simuliamo 30 messaggi brevi intercettati, scritti con una struttura fissa (luogo, azione, tempo, e in fondo STOP). Non conosciamo il libro: vediamo solo i numeri.
"""),
    code('''
rnd = random.Random(30)
soggetti = ["SOLDATI", "NAVI", "RIFORNIMENTI", "SQUADRA"]
azioni = ["ARRIVANO", "PARTONO", "ATTENDERE"]
luoghi = ["PORTO", "CITTA", "PONTE", "FERROVIA"]
tempi = ["DOMANI", "STANOTTE"]

messaggi = []
for _ in range(30):
    frase = [rnd.choice(soggetti), rnd.choice(azioni), rnd.choice(luoghi), rnd.choice(tempi), "STOP"]
    messaggi.append(codifica(" ".join(frase)).split())     # lista di gruppi

for m in messaggi[:5]:
    print(" ".join(map(str, m)))
print("...")
'''),
    code('''
# un solo Counter su tutti i gruppi di tutti i messaggi (due "for" annidati: prima i messaggi, poi i gruppi)
tutti = Counter(g for m in messaggi for g in m)
print("Gruppi più frequenti:")
for gruppo, volte in tutti.most_common(5):
    print(f"  {gruppo}: {volte} volte")

in_fondo = Counter(m[-1] for m in messaggi)    # m[-1] è l'ultimo elemento della lista
print("\\nUltimo gruppo di ogni messaggio:", dict(in_fondo))
print("Primo gruppo:", Counter(m[0] for m in messaggi).most_common(4))
'''),
    md("""
Un solo gruppo compare 30 volte, esattamente una volta per messaggio, e sempre **in fondo**: è un segno di punteggiatura, quasi certamente STOP.
Allo stesso modo, i quattro gruppi che aprono i messaggi sono i soggetti, e quelli che li seguono sono i verbi. Più messaggi arrivano, più il libro si ricostruisce.
Controlliamo se la nostra ipotesi è giusta (noi, in questo caso, il libro lo abbiamo).
"""),
    code('''
ipotesi = in_fondo.most_common(1)[0][0]
print("Ipotesi: il gruppo", ipotesi, "è", LIBRO_INVERSO[int(ipotesi)])
'''),
    md("""
Questa è la differenza di fondo:

| | Codice | Cifrario |
|---|---|---|
| Che cosa sostituisce | parole intere, con gruppi di cifre | lettere o rimescolamento di lettere |
| Serve | un libro (il «dizionario» segreto) | una regola e una chiave |
| Si rompe con | frequenze dei gruppi e contesto, per ricostruire il libro | frequenze delle lettere, bigrammi, prove sulla chiave |
| Debolezza | tanto traffico = libro scoperto; parole mancanti da scrivere a pezzi | chiavi corte o messaggi lunghi |

Nella storia vera i due sistemi si incontrano: un codice si può rendere più duro sommando poi una chiave segreta ai numeri, e un testo trasposto si può far passare per un secondo giro di cifratura.
"""),
    md(f"""
## Per andare avanti

- La storia completa del telegramma, la trasposizione a colonne e il rompicapo sono nell'**[articolo della parte 6]({ART})**.
- Per ripassare: **[parte 1]({ART1})** (Cesare e l'analisi delle frequenze, con [il suo notebook]({NB1})) e **[parte 5]({ART5})**.
- Nella parte 7 arriva Enigma.
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Le frequenze delle lettere sono valori approssimati; i bigrammi sono contati sui* Promessi sposi *di Manzoni. I libri di codice di questo notebook sono inventati.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
