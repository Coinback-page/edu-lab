"""Build and execute the Italian notebook for 'Crittografia, parte 5' (chiave libro, one-time pad, riuso della chiave).

Usage: python tools/build_vernam.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/crittografia/05-cifrario-di-vernam-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/italian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART5 = f"https://coinback.page/it/blog/edu/crittografia-parte-5/?{UTM}"
ART6 = f"https://coinback.page/it/blog/edu/crittografia-parte-6/?{UTM}"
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


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

LIBRO_TESTO = ("Quel ramo del lago di Como, che volge a mezzogiorno, tra due catene non interrotte di monti, "
               "tutto a seni e a golfi, a seconda dello sporgere e del rientrare di quelli, vien, quasi a un tratto, "
               "a ristringersi, e a prender corso e figura di fiume, tra un promontorio a destra, e un’ampia "
               "costiera dall’altra parte; e il ponte, che ivi congiunge le due rive, par che renda ancor "
               "più sensibile all’occhio questa trasformazione, e segni il punto in cui il lago cessa, "
               "e l’Adda rincomincia, per ripigliar poi nome di lago dove le rive, allontanandosi di nuovo, "
               "lascian l’acqua distendersi e rallentarsi in nuovi golfi e in nuovi seni.")

cells = [
    md(f"""
# Chiave libro, one-time pad e chiave riusata: il laboratorio

Questo è il laboratorio della **[parte 5 della serie sulla crittografia]({ART5})** di CoinBack Edu.
Nell'articolo ci sono la storia di Vernam, la segretezza perfetta di Shannon, il progetto Venona e due enigmi da risolvere con gli strumenti interattivi:
**risolvili prima lì**, qui non ci sono le loro soluzioni. In questo notebook trovi invece esempi nuovi, con altri messaggi e altre chiavi, e il lavoro lo fa il computer.

Una piccola mappa dei termini che useremo (li ritroverai definiti man mano):

- **testo in chiaro**: il messaggio prima di cifrarlo; **testo cifrato**: dopo;
- **chiave**: la sequenza di lettere che si somma al messaggio per cifrarlo;
- **parola probabile** (in inglese *crib*): una parola che *pensiamo* sia nel messaggio, anche se non lo possiamo leggere.

Faremo cinque cose:

1. cifrare con una **chiave presa da un libro** e vedere sparire le ripetizioni che tradivano la chiave corta;
2. far scorrere al computer una parola probabile lungo un messaggio cifrato così, e lasciare che il computer riconosca la posizione giusta;
3. cifrare con un **one-time pad fatto bene**, con lettere e con byte;
4. vedere con i numeri che cosa vuol dire **segretezza perfetta**;
5. rompere due messaggi cifrati con la **stessa chiave**, come nel progetto Venona.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 0. Gli attrezzi: lettere come numeri

Come nella parte 3, ogni lettera è un numero: A = 0, B = 1, … Z = 25. Cifrare vuol dire **sommare** lettera per lettera il messaggio e la chiave;
se si supera 25 si ricomincia da 0 (si dice «modulo 26»). Decifrare vuol dire **sottrarre**.

Il messaggio si «ripulisce» sempre allo stesso modo: tutto maiuscolo, niente accenti, spazi o punteggiatura (come nell'articolo). `normalizza` fa questo.
"""),
    code('''
import unicodedata

def normalizza(testo):
    """Solo lettere A-Z maiuscole: niente accenti, spazi o punteggiatura."""
    # NFD separa la lettera dal suo accento ("è" diventa "e" + accento)...
    scomposto = unicodedata.normalize("NFD", testo)
    # ...così, tenendo solo le lettere tra A e Z, l'accento sparisce insieme a spazi e punteggiatura
    return "".join(c for c in scomposto.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def lettera_in_numero(lettera):
    """A = 0, B = 1, ... Z = 25."""
    return ord(lettera) - ORD_A

def numero_in_lettera(numero):
    """0 = A, 1 = B, ... 25 = Z. Il % 26 fa ricominciare da A dopo la Z."""
    return chr(numero % 26 + ORD_A)

def somma(a, b):
    """Somma lettera per lettera (A = 0 ... Z = 25), ricominciando da A dopo la Z."""
    # zip(a, b) affianca le lettere nella stessa posizione dei due testi: (a[0], b[0]), (a[1], b[1]), ...
    return "".join(numero_in_lettera(lettera_in_numero(x) + lettera_in_numero(y)) for x, y in zip(a, b))

def sottrai(a, b):
    """Differenza lettera per lettera: a meno b. Se il risultato è negativo, il % 26 di Python lo riporta tra 0 e 25."""
    # stesso schema della somma, ma con il meno: decifrare è l'operazione inversa di cifrare
    return "".join(numero_in_lettera(lettera_in_numero(x) - lettera_in_numero(y)) for x, y in zip(a, b))

print(somma("CIAO", "BCDE"))    # C+B, I+C, A+D, O+E
print(sottrai("DKDS", "BCDE"))  # e indietro
'''),
    md("""
### Il conto, passo per passo

Python conosce le lettere come codici numerici (Unicode): `ord("A")` vale 65, `ord("B")` 66 e così fino a `ord("Z")` = 90. Noi vogliamo A = 0, quindi sottraiamo `ORD_A` e otteniamo il nostro numero da 0 a 25.
Per tornare indietro, da numero a lettera, si riaggiunge `ORD_A`. Il `% 26` («resto della divisione per 26») fa ricominciare da A dopo la Z.
Proviamo con i casi estremi: la somma di due A, la somma di due Z (che supera 25 e deve «girare»), le sottrazioni, e una sottrazione che va sotto zero. In Python il `%` dà sempre un risultato da 0 a 25, anche con un numero negativo.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = lettera_in_numero(x) + lettera_in_numero(y)
    print(f"{x} + {y}:  {lettera_in_numero(x)} + {lettera_in_numero(y)} = {n},  {n} % 26 = {n % 26}  ->  {numero_in_lettera(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = lettera_in_numero(x) - lettera_in_numero(y)
    print(f"{x} - {y}:  {lettera_in_numero(x)} - {lettera_in_numero(y)} = {n},  {n} % 26 = {n % 26}  ->  {numero_in_lettera(n)}")
'''),
    md(f"""
## 1. Chiave libro: lunga abbastanza, ma non casuale

Due corrispondenti hanno la stessa copia di un libro. Usano le lettere del libro, dall'inizio, come chiave: è la **chiave libro** (*running key*, «chiave in corso»).
Il nostro libro è l'inizio dei *Promessi sposi* di Alessandro Manzoni (edizione del 1840, testo di it.wikisource.org). Il libro è nel pubblico dominio e la chiave non si ripete mai, finché il libro non finisce.

Confronto da fare: lo stesso messaggio cifrato con una chiave corta che si ripete (`MURO`, la **chiave corta**) e con la chiave libro.
Il metodo di Kasiski della parte 4 cerca nel testo cifrato le **sequenze ripetute**: se la stessa sequenza di lettere compare a distanze che sono multipli della lunghezza della chiave, il giro della chiave la tradisce.
"""),
    code(f'''
LIBRO = normalizza("""{LIBRO_TESTO}""")
print(len(LIBRO), "lettere di chiave disponibili")
print(LIBRO[:40], "...")

messaggio = normalizza("Il vento porta la pioggia sul lago e il vento porta la nebbia sul monte, "
                       "ma il vento non porta mai il sole sul bosco. "
                       "Il vento porta anche la sera, e la sera porta il silenzio sul lago.")
n = len(messaggio)
print(n, "lettere di messaggio")

def ripeti_chiave(chiave, n):
    """Chiave corta -> chiave lunga n lettere, ripetendola in giro (MURO diventa MUROMUROMURO...)."""
    # si copia la chiave abbastanza volte da coprire n lettere e poi si taglia il pezzo in più con [:n]
    return (chiave * (n // len(chiave) + 1))[:n]

cifrato_corto = somma(messaggio, ripeti_chiave("MURO", n))
cifrato_libro = somma(messaggio, LIBRO[:n])
print("chiave MURO :", cifrato_corto[:60], "...")
print("chiave libro:", cifrato_libro[:60], "...")
'''),
    code('''
from math import gcd
from functools import reduce
from collections import defaultdict

def sequenze_ripetute(testo, lunghezza=4):
    """Sequenze di `lunghezza` lettere che compaiono più di una volta, con le posizioni (da 1)."""
    posizioni = defaultdict(list)    # dizionario che crea da solo una lista vuota per ogni nuova sequenza
    for i in range(len(testo) - lunghezza + 1):    # una finestra che scorre di una lettera alla volta
        posizioni[testo[i:i + lunghezza]].append(i + 1)
    # teniamo solo le sequenze viste almeno due volte
    return {s: p for s, p in posizioni.items() if len(p) > 1}

def distanze(ripetute):
    """Distanze tra tutte le coppie di posizioni di una stessa sequenza, senza doppioni e in ordine."""
    # le graffe {...} con una sola espressione formano un insieme: i doppioni spariscono da soli
    return sorted({b - a for p in ripetute.values() for a in p for b in p if b > a})

for nome, testo in [("chiave MURO (4 lettere)", cifrato_corto), ("chiave libro", cifrato_libro)]:
    ripetute = sequenze_ripetute(testo)
    d = distanze(ripetute)
    print(f"{nome}: {len(ripetute)} sequenze ripetute")
    for s, p in list(ripetute.items())[:4]:
        print("   ", s, "alle posizioni", p)
    if d:
        # reduce applica gcd (massimo comun divisore) a tutta la lista; con la chiave corta darà un multiplo di 4
        print("    distanze:", d, "-> massimo comun divisore:", reduce(gcd, d))
    else:
        print("    nessuna distanza da analizzare")
'''),
    md("""
Con `MURO` ci sono molte sequenze ripetute, le distanze sono tutte multipli di 4 (il massimo comun divisore è 4: la lunghezza della chiave, **tradita**).
Con la chiave libro non c'è niente da misurare: la chiave non gira, quindi nessuna ripetizione del messaggio si ripete anche nel cifrato. Il metodo di Kasiski qui non vede nulla.

(Se qualche sequenza comparisse comunque, sarebbe un caso: lettere cifrate che coincidono senza che il messaggio si ripeta. Cambia il messaggio e riprova.)

Ma la chiave è **lingua italiana**, e la lingua ha regolarità che una chiave casuale non ha. Lo sfruttiamo adesso.
"""),
    md("""
## 2. Parola probabile su un testo cifrato con chiave libro

Mettiamoci dalla parte di chi intercetta. Ha un testo cifrato con la chiave libro. Sa (o sospetta) quale sia il libro, ma **non sa da dove** parta la chiave: i due corrispondenti si sono accordati su un punto di partenza, e lui non lo conosce.

Ha però una **parola probabile**: per esempio pensa che il messaggio parli di una PATTUGLIA. Allora prova ogni posizione del testo cifrato:

- sottrae la parola dal tratto di testo cifrato che comincia lì: *cifrato meno messaggio = chiave*;
- se la posizione è sbagliata, la «chiave» che ne esce è lettere a caso;
- se è giusta, esce un **pezzo di libro**, cioè italiano.

Chi giudica? Il computer, con i **bigrammi**: le coppie di lettere consecutive. In italiano `ER`, `ON`, `RE` sono frequentissime, `QX` non esiste.
Abbiamo contato i bigrammi dei *Promessi sposi* (oltre un milione di lettere; si contano solo le coppie dentro una parola, non quelle a cavallo di due parole). Ad ogni pezzo di chiave diamo un punteggio sommando il logaritmo della probabilità di ogni coppia
(con un +1 a ogni coppia, così le coppie mai viste non azzerano tutto). Più il punteggio è alto (si avvicina a zero), più il pezzo «suona» italiano.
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

for prova in ["ITUTTOASE", "QXZKWJVBN", "XPQLMDSWK"]:
    print(f"{{prova:12}} {{punteggio(prova):7.1f}}")
'''),
    md("""
Il primo pezzo viene da una frase italiana, gli altri due sono lettere a caso: il punteggio li separa (più è vicino a zero, più «suona» italiano).

Ora creiamo il messaggio intercettato. Lo cifriamo noi, ma da qui in poi **fingiamo di non conoscerlo**: la variabile `intercettato` è tutto ciò che vede chi spia. La chiave parte da un punto del libro (`INIZIO`) che chi spia non conosce.
"""),
    code('''
INIZIO = 57   # posizione di partenza della chiave nel libro (da 0): il segreto dei due corrispondenti
segreto = normalizza("Domani all'alba la pattuglia raggiungerà il ponte e attenderà gli ordini del capitano")
intercettato = somma(segreto, LIBRO[INIZIO:INIZIO + len(segreto)])
print(intercettato, len(intercettato), "lettere")
'''),
    code('''
def scorri_parola(cifrato, parola):
    """Prova la parola in ogni posizione: ritorna (punteggio, posizione da 1, pezzo di chiave), dal migliore."""
    risultati = []
    for i in range(len(cifrato) - len(parola) + 1):
        # se la parola fosse qui, cifrato - parola darebbe il pezzo di chiave usato in quel punto
        pezzo_di_chiave = sottrai(cifrato[i:i + len(parola)], parola)
        risultati.append((punteggio(pezzo_di_chiave), i + 1, pezzo_di_chiave))
    # le tuple si ordinano dal primo elemento (il punteggio); reverse=True mette il più alto in cima
    return sorted(risultati, reverse=True)

classifica = scorri_parola(intercettato, "PATTUGLIA")
print("Parola probabile: PATTUGLIA")
print(f"{'posizione':>9} {'pezzo di chiave':>16} {'punteggio':>10}")
for p, pos, pezzo in classifica[:5]:
    print(f"{pos:9} {pezzo:>16} {p:10.1f}")
'''),
    md("""
Al primo posto c'è un pezzo di chiave che si legge: `ITUTTOASE`, cioè «(mont)i tutto a se(ni)», dal libro, e il suo punteggio è molto sopra agli altri.
Vediamo i punteggi di tutte le posizioni in un grafico: la posizione giusta emerge dal rumore.
"""),
    code('''
import matplotlib.pyplot as plt

punti = sorted(classifica, key=lambda r: r[1])    # rimettiamo in ordine di posizione (r[1]) per il grafico
migliore = classifica[0][1]
plt.figure(figsize=(10, 3.5))
plt.bar([r[1] for r in punti], [r[0] for r in punti],
        color=["#c9a227" if r[1] == migliore else "#999" for r in punti])    # una barra oro per la posizione migliore, le altre grigie
plt.xlabel("posizione della parola PATTUGLIA nel testo cifrato")
plt.ylabel("punteggio (bigrammi)")
plt.title("Quale posizione dà un pezzo di chiave in italiano?")
plt.tight_layout()
plt.show()
'''),
    md("""
**Ma e se la parola probabile fosse sbagliata?** Proviamo BATTAGLIA, che nel messaggio non c'è: il pezzo di chiave migliore non si legge, e non si stacca dal resto: il distacco dal secondo è piccolo, mentre con la parola giusta è grande. Dal distacco si capisce se la scommessa è buona.
"""),
    code('''
sbagliata = scorri_parola(intercettato, "BATTAGLIA")
for nome, r in [("PATTUGLIA", classifica), ("BATTAGLIA", sbagliata)]:
    print(f"Con {nome}: primo {r[0][0]:.1f} ({r[0][2]}), secondo {r[1][0]:.1f}: distacco {r[0][0] - r[1][0]:.1f}")
'''),
    md("""
Adesso **allunghiamo**. Il pezzo di chiave è italiano, quindi è un pezzo del libro: cerchiamolo nel libro (è un libro famoso, e chi spia può provare a cercare lì dentro).
Se lo troviamo, sappiamo dove parte la chiave e possiamo decifrare **tutto il messaggio**, non solo la parola.
"""),
    code('''
pezzo = classifica[0][2]
posizione_nel_libro = LIBRO.find(pezzo)    # find dà la posizione (da 0) della prima volta che il pezzo compare nel libro
print("Il pezzo", pezzo, "compare nel libro alla posizione", posizione_nel_libro + 1,
      "- quante volte?", LIBRO.count(pezzo))

# La parola è alla posizione 'classifica[0][1]' del cifrato: la chiave parte quel tanto prima.
inizio_chiave = posizione_nel_libro - (classifica[0][1] - 1)
chiave = LIBRO[inizio_chiave:inizio_chiave + len(intercettato)]
print("La chiave parte dalla lettera", inizio_chiave + 1, "del libro")
print(sottrai(intercettato, chiave))
print("Indovinato?", sottrai(intercettato, chiave) == segreto, "(il punto di partenza vero era la lettera", INIZIO + 1, ")")
'''),
    md("""
Il messaggio è letto per intero. **La chiave libro cade** perché è lingua: bastano una parola probabile e un libro per ritrovarla. Qui non c'era niente di segreto, una volta noto il libro.

Per questo Vernam chiedeva una chiave **davvero casuale**.
"""),
    md("""
## 3. One-time pad fatto bene

La ricetta del cifrario di Vernam (*one-time pad*, «blocco usato una volta»):

1. una chiave **casuale** (ogni lettera estratta con la stessa probabilità, indipendente dalle altre);
2. lunga **quanto il messaggio**;
3. usata **una volta sola** e poi buttata.

«Casuale» non vuol dire «che sembra scritto a caso» e non si ottiene con `random`, il generatore dei giochi: è prevedibile se si conosce il suo stato.
Per la crittografia Python mette a disposizione il modulo **`secrets`**, che chiede i numeri casuali al sistema operativo.
"""),
    code('''
import secrets

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def chiave_casuale(n):
    """n lettere estratte a caso dal generatore sicuro del sistema."""
    # secrets (e non random) chiede il caso al sistema operativo: non è prevedibile.
    # Il trattino basso `_` dice che il numero del giro non ci serve, conta solo ripetere n volte
    return "".join(secrets.choice(ALFABETO) for _ in range(n))

testo = normalizza("Ci vediamo domani davanti alla biblioteca comunale")
chiave = chiave_casuale(len(testo))
cifrato = somma(testo, chiave)

print("Messaggio:", testo)
print("Chiave:   ", chiave, "  (cambia a ogni esecuzione)")
print("Cifrato:  ", cifrato)
print("Decifrato:", sottrai(cifrato, chiave))
'''),
    md("""
Eseguendo ancora la cella la chiave cambia, quindi cambia anche il testo cifrato; il messaggio, decifrato con la chiave giusta, torna sempre.

### Con i byte e lo XOR

I computer lavorano con i **byte**, numeri da 0 a 255 (8 bit). Il cifrario di Vernam originale lavorava sui bit del telegrafo, con l'**or esclusivo** (*XOR*, `^` in Python):
il risultato è 1 se i due bit sono diversi, 0 se sono uguali. Con lo XOR cifrare e decifrare sono **la stessa operazione**: rifarla con la stessa chiave annulla tutto.
Qui possiamo cifrare qualunque testo, anche con accenti e spazi, perché lavoriamo sui byte.
"""),
    code('''
def xor(dati, chiave):
    """XOR byte per byte tra dati e chiave (stessa lunghezza) -> nuovi byte."""
    # a ^ b è l'XOR: ogni bit del risultato è 1 solo se i due bit sono diversi
    return bytes(a ^ b for a, b in zip(dati, chiave))

# encode trasforma il testo in byte (la "è" occupa due byte in UTF-8); i byte sono ciò che il computer cifra davvero
messaggio_byte = "Ci vediamo domani, è tutto pronto!".encode("utf-8")
chiave_byte = secrets.token_bytes(len(messaggio_byte))     # byte casuali dal sistema
cifrato_byte = xor(messaggio_byte, chiave_byte)

# .hex() scrive ogni byte con due cifre esadecimali (0-9 e a-f), così lo possiamo leggere
print("Chiave (esadecimale): ", chiave_byte.hex())
print("Cifrato (esadecimale):", cifrato_byte.hex())

# Cifrare due volte con la stessa chiave riporta al messaggio.
indietro = xor(cifrato_byte, chiave_byte)
print("Cifrato due volte:    ", indietro.decode("utf-8"))    # decode: dai byte di nuovo al testo
print("Uguale all'originale?", indietro == messaggio_byte)

# Un byte, bit per bit
a, k = ord("C"), 0b10110010    # 0b... è un numero scritto in binario; qui ord("C") è il codice della lettera C
print(f"\\n  C    = {a:08b}\\n  chiave = {k:08b}\\n  XOR  = {a ^ k:08b}   (dove i bit sono diversi, 1)")
'''),
    md("""
## 4. Segretezza perfetta, con i numeri

Perché questo cifrario è «perfetto»? Prendiamo un testo cifrato intercettato di 8 lettere. Per **qualunque** messaggio di 8 lettere esiste una chiave che lo trasforma in quel testo cifrato: basta sottrarlo (cifrato meno messaggio = chiave).
Se la chiave è stata estratta a caso, nessuna di queste chiavi è più credibile delle altre.
"""),
    code('''
cifrato8 = somma("ARRIVANO", chiave_casuale(8))     # la chiave vera si perde qui, come se non l'avessimo mai vista
print("Testo cifrato intercettato:", cifrato8)
print()

for ipotesi in ["ARRIVANO", "SCAPPATE", "AVANZARE", "TRATTARE", "QWERTYUI"]:
    chiave_ipotesi = sottrai(cifrato8, ipotesi)
    controllo = somma(ipotesi, chiave_ipotesi) == cifrato8
    print(f"se il messaggio è {ipotesi}  la chiave sarebbe {chiave_ipotesi}  (torna: {controllo})")

print()
print(f"I messaggi possibili di 8 lettere sono 26^8 = {26**8:,}: ognuno ha la sua chiave, una sola.")
'''),
    md("""
Per ogni ipotesi esce una chiave diversa, tutte «a caso» come ogni altra: il testo cifrato non dice quale messaggio sia giusto. Questa è la **segretezza perfetta** di Shannon:
chi intercetta impara la lunghezza del messaggio e basta.

Vediamolo con la forza bruta su un messaggio più corto, di 4 lettere: proviamo **tutte** le 26^4 = 456 976 chiavi e vediamo quali parole italiane saltano fuori.
"""),
    code('''
from itertools import product

PAROLE4 = set("""ALBA ARMI BAIA BUIO CASA CENA COSA DONO FARO FIDO FUGA IDEA LAGO LUNA MARE MURO
NAVE NEVE NOTE ORTO OSSO PACE PANE PESO RETE ROSA SALE SERA SOLE UOVO VELA VINO VOCE ZERO""".split())

cifrato4 = somma("NAVE", chiave_casuale(4))
print("Testo cifrato:", cifrato4)

trovate = {}
# product(ALFABETO, repeat=4) genera tutte le combinazioni di 4 lettere (AAAA, AAAB, ... ZZZZ)
for lettere in product(ALFABETO, repeat=4):          # tutte le 456.976 chiavi
    chiave4 = "".join(lettere)    # da tupla di lettere a stringa
    candidato = sottrai(cifrato4, chiave4)
    if candidato in PAROLE4:    # un insieme (set) controlla l'appartenenza in un attimo
        trovate[candidato] = chiave4

print(f"Chiavi provate: {26**4:,}. Parole della lista ottenute: {len(trovate)} su {len(PAROLE4)}.")
for parola, chiave4 in list(trovate.items())[:6]:
    print(f"   chiave {chiave4} -> {parola}")
'''),
    md("""
Compaiono **tutte** le parole della lista, una volta sola ciascuna, e tutte con la stessa dignità: NAVE, FUGA, VINO, ZERO. Chi intercetta non ha modo di scegliere.
Con la chiave libro era diverso: potevamo scartare le chiavi che non somigliavano all'italiano. Con una chiave casuale non c'è niente da scartare.
"""),
    md("""
## 5. Chiave riusata: i due messaggi si intrecciano

Ora violiamo la terza condizione: **la chiave si usa una volta sola**. Cifriamo due messaggi nuovi, `M1` e `M2` (di 40 lettere), con la **stessa** chiave casuale `K`:

`C1 = M1 + K`  e  `C2 = M2 + K`.

Chi li intercetta li sottrae: `C1 − C2 = (M1 + K) − (M2 + K) = M1 − M2`. **La chiave è sparita**, senza che nessuno l'abbia trovata,
e resta la differenza dei due messaggi: due testi in italiano intrecciati, non più rumore. È l'errore che costò caro ai servizi segreti sovietici nel progetto Venona (vedi l'articolo).
"""),
    code('''
M1 = normalizza("Spedite il carico al porto prima di mezzogiorno")
M2 = normalizza("Il colonnello arriva alla stazione con il treno")
assert len(M1) == len(M2)    # il controllo si ferma con un errore se i messaggi non sono lunghi uguale
K = chiave_casuale(len(M1))              # una sola chiave casuale, usata due volte: l'errore

C1 = somma(M1, K)
C2 = somma(M2, K)
print("C1:", C1)
print("C2:", C2)

D = sottrai(C1, C2)                      # quello che vede chi intercetta
print("C1 - C2:  ", D)
print("M1 - M2:  ", sottrai(M1, M2))
print("Uguali (la chiave è sparita)?", D == sottrai(M1, M2))
print("Dove i due messaggi hanno la stessa lettera, la differenza è A. Quante A in D:", D.count("A"))
'''),
    md("""
Da qui in poi chi spia vede solo `C1`, `C2` e la loro differenza `D`. Ha una **parola probabile**: pensa che in uno dei due messaggi compaia STAZIONE.
Scorre la parola lungo `D`, in tutte le posizioni, con due ipotesi:

- se STAZIONE è nel messaggio 1, allora il messaggio 2 è STAZIONE **meno** il pezzo di `D` (perché `M2 = M1 − D`);
- se STAZIONE è nel messaggio 2, allora il messaggio 1 è STAZIONE **più** il pezzo di `D` (perché `M1 = M2 + D`).

Come nella sezione 2, il computer dà un punteggio con i bigrammi al pezzo che esce **nell'altro** messaggio: dove è italiano, abbiamo trovato la posizione.
"""),
    code('''
def scorri_su_due(D, parola):
    """Prova la parola in ogni posizione di D, nei due messaggi.
    Ritorna (punteggio, posizione da 1, in quale messaggio, pezzo dell'altro messaggio), dal migliore."""
    risultati = []
    for i in range(len(D) - len(parola) + 1):
        pezzo = D[i:i + len(parola)]
        nel_primo = sottrai(parola, pezzo)       # M2 = M1 - D
        nel_secondo = somma(parola, pezzo)       # M1 = M2 + D
        risultati.append((punteggio(nel_primo), i + 1, 1, nel_primo))
        risultati.append((punteggio(nel_secondo), i + 1, 2, nel_secondo))
    return sorted(risultati, reverse=True)

classifica2 = scorri_su_due(D, "STAZIONE")
print("Parola probabile: STAZIONE")
print(f"{'posizione':>9} {'è nel messaggio':>16} {'e nell altro si legge':>22} {'punteggio':>10}")
for p, pos, nel, pezzo in classifica2[:5]:
    print(f"{pos:9} {nel:16} {pezzo:>22} {p:10.1f}")
'''),
    md("""
Il primo in classifica è `PRIMADIM`, con un distacco netto: il computer ha trovato che STAZIONE è nel messaggio 2 alla posizione 23 e che, nello stesso punto, il messaggio 1 dice «prima di m…». Le altre posizioni danno rumore.

Adesso si procede a pezzi: ogni parola che indoviniamo in un messaggio ne svela il pezzo corrispondente nell'altro. La scelta della parola successiva tocca a noi (il computer fa la sottrazione).
Teniamo il conto di ciò che sappiamo con due righe, `?` dove non sappiamo ancora. La funzione `prova(parola, posizione, messaggio)` scrive la parola nel messaggio indicato e ricava dall'altro il pezzo corrispondente.
"""),
    code('''
# due liste di "?" lunghe come il messaggio: man mano che indoviniamo pezzi, li scriviamo al posto dei punti interrogativi
nota1 = ["?"] * len(D)
nota2 = ["?"] * len(D)

def prova(parola, posizione, messaggio):
    """Mette `parola` nel messaggio 1 o 2 alla posizione (da 1) e ricava il pezzo dell'altro dalla differenza D."""
    i = posizione - 1
    pezzo = D[i:i + len(parola)]
    if messaggio == 1:
        altra = sottrai(parola, pezzo)
        # assegniamo a un intervallo (slice) della lista la stringa: Python la scompone lettera per lettera
        nota1[i:i + len(parola)], nota2[i:i + len(parola)] = parola, altra
    else:
        altra = somma(parola, pezzo)
        nota2[i:i + len(parola)], nota1[i:i + len(parola)] = parola, altra
    print("messaggio 1:", "".join(nota1))
    print("messaggio 2:", "".join(nota2))

prova("STAZIONE", 23, 2)
'''),
    md("""
**Primo passo.** Il messaggio 1 dice «prima di m…»: una parola lunga e comune che comincia con M è *mezzogiorno*, e ci sta proprio fino alla fine dei 40 caratteri (da 23 ne restano 18). Scriviamo PRIMADIMEZZOGIORNO nel messaggio 1: se l'ipotesi è giusta, nell'altro messaggio deve uscire italiano.
"""),
    code('''
prova("PRIMADIMEZZOGIORNO", 23, 1)
'''),
    md("""
Nel messaggio 2, dopo STAZIONE, si legge `CONILTRENO`: «con il treno». L'ipotesi regge.

**Secondo passo.** Davanti a STAZIONE ci sta bene ALLA («alla stazione»). Proviamolo, alla posizione 19.
"""),
    code('''
prova("ALLA", 19, 2)
'''),
    md("""
Nel messaggio 1, davanti a PRIMA, esce `ORTO`: «…orto prima di mezzogiorno». La parola intera è PORTO, che comincia una lettera prima (posizione 18).
"""),
    code('''
prova("PORTO", 18, 1)
'''),
    md("""
**Terzo passo.** Nel messaggio 2, PORTO ha svelato una A prima di ALLA: la fine di un verbo, «…a alla stazione». Un verbo che regge «alla stazione» e finisce in -A: ARRIVA. Proviamolo alla posizione 13 del messaggio 2.
"""),
    code('''
prova("ARRIVA", 13, 2)
'''),
    md("""
Nel messaggio 1 esce `ICOALP`: la fine di una parola in -ICO, poi AL e l'inizio di PORTO. La parola che finisce in -ICO e viene prima di «al porto» è CARICO: scriviamo CARICOAL nel messaggio 1 (posizione 10).
"""),
    code('''
prova("CARICOAL", 10, 1)
'''),
    md("""
**Ultimo passo.** Nel messaggio 2 si legge ora `…LLOARRIVA`: «…llo arriva». Chi arriva? Una persona il cui nome finisce in -LLO, e il messaggio comincia proprio lì: «il colonnello», cioè ILCOLONNELLO, 12 lettere dall'inizio. Lo scriviamo nel messaggio 2.
"""),
    code('''
prova("ILCOLONNELLO", 1, 2)
'''),
    md("""
Tutte le 40 lettere dei due messaggi sono ricostruite. Verifichiamo con la chiave: sottraendo ciascun messaggio dal suo testo cifrato deve uscire **la stessa sequenza di 40 lettere**, senza senso, ed è la chiave `K`.
"""),
    code('''
m1_trovato, m2_trovato = "".join(nota1), "".join(nota2)    # da lista di lettere a stringa
# con un messaggio noto la chiave si ricava subito: chiave = cifrato - messaggio
k_da_1 = sottrai(C1, m1_trovato)
k_da_2 = sottrai(C2, m2_trovato)

print("Messaggio 1:", m1_trovato)
print("Messaggio 2:", m2_trovato)
print("Chiave dal messaggio 1:", k_da_1)
print("Chiave dal messaggio 2:", k_da_2)
print("La stessa chiave?", k_da_1 == k_da_2, "- ed era K?", k_da_1 == K)
print("Messaggi giusti?", m1_trovato == M1 and m2_trovato == M2)
'''),
    md("""
Un solo riuso della chiave ha dato a chi spia **entrambi** i messaggi e anche la chiave. Era la regola n. 3: *una volta sola*. Nel progetto Venona la chiave era stata stampata in doppia copia su migliaia di fogli, e i fogli duplicati finirono per cifrare messaggi diversi: chi li intercettava poteva fare esattamente questa sottrazione (l'articolo racconta la storia).

### Che cosa portarsi a casa

| Condizione del one-time pad | Se cade | Che cosa abbiamo visto |
|---|---|---|
| chiave lunga quanto il messaggio | la chiave si ripete | Kasiski trova il giro (parte 4) |
| chiave casuale | la chiave è lingua, per esempio un libro | parola probabile + bigrammi trovano la chiave (sezione 2) |
| chiave usata una volta sola | due messaggi con la stessa chiave | la differenza dei cifrati cancella la chiave, e si leggono entrambi (sezione 5) |

Se le tre condizioni reggono, la segretezza è perfetta (sezione 4). Il prezzo è che ogni messaggio vuole una chiave nuova, da consegnare prima, di persona: nella parte 6 vediamo che cosa succede quando, in guerra, questo prezzo è troppo alto.
"""),
    md(f"""
## Per andare avanti

- La storia completa, Shannon, Venona e i due enigmi sono nell'**[articolo della parte 5]({ART5})**.
- Nella **[parte 6]({ART6})**: il telegramma Zimmermann, la differenza tra codice e cifrario, la trasposizione a colonne.
- Per ripassare Cesare e l'analisi delle frequenze: [il notebook della parte 1]({NB1}).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Il testo della chiave libro è l'inizio dei* Promessi sposi *di Alessandro Manzoni (1840, it.wikisource.org); i bigrammi sono contati sui* Promessi sposi *(capitoli I-XXXVIII, it.wikisource.org). I messaggi di questo notebook sono inventati.*
"""),
]


def run_cells(nb):
    ns = {"__name__": "__main__"}
    count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        count += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout",
                         "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"], cell["execution_count"] = outs, count
        print(f"--- cell {count}")
        print(buf.getvalue())


nb = notebook(cells)
run_cells(nb)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
