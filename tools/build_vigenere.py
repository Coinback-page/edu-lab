"""Build and execute the Italian notebook for 'Crittografia, parte 3' (cifrario di Vigenère).

Usage: python tools/build_vigenere.py [repo-root]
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
OUT = ROOT / "it/crittografia/03-cifrario-di-vigenere-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/italian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/it/blog/edu/crittografia-parte-3/?{UTM}"
ART4 = f"https://coinback.page/it/blog/edu/crittografia-parte-4/?{UTM}"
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

TESTO_LUNGO = (
    "Ogni mattina, prima che il sole sorgesse sopra i tetti del paese, Marco scendeva verso il porto con la "
    "sua vecchia bicicletta e il cappotto di lana. Il mercato del pesce apriva presto: i pescatori scaricavano "
    "le cassette ancora bagnate, i gabbiani giravano sopra le barche e nell'aria c'era un odore di sale e di "
    "caffè. Marco comprava sempre le stesse cose, tre sogliole e un po' di calamari, ma si fermava volentieri a "
    "parlare con tutti. Sapeva chi aveva avuto una buona pesca e chi era tornato con le reti vuote, e sapeva "
    "anche che il vento che viene da nord, in autunno, porta le giornate più brevi e le notti più fredde. Dopo il "
    "mercato passava dal forno, dove il panettiere gli teneva sempre un filone ancora tiepido, e poi tornava verso "
    "casa lungo la strada che costeggia il vecchio faro. Lassù, dalla finestra della cucina, guardava il mare "
    "cambiare tinta: prima grigio, poi verde, e alla fine celeste come il cielo dopo un temporale. Preparava il "
    "pranzo senza fretta, perché nel pomeriggio sarebbero venuti i nipoti e la casa, che per tutta la settimana "
    "restava silenziosa, si sarebbe riempita di voci, di giochi e di risate. Quando il sole cominciava a calare, "
    "Marco accendeva la lampada sul tavolo, apriva il quaderno nel quale da tempo scriveva i suoi ricordi e "
    "raccontava la giornata come se la stesse spiegando a un vecchio amico che vive lontano. Non c'era nessuna "
    "fretta di finire, e nessuno lo aspettava: le parole venivano da sole, una dopo l'altra, come le onde che da "
    "sempre arrivano sulla spiaggia."
)

cells = [
    md(f"""
# Quando Cesare non basta più: il laboratorio sul cifrario di Vigenère

Questo è il laboratorio della **[parte 3 della serie sulla crittografia]({ART3})** di CoinBack Edu.
Nell'articolo ci sono la storia di Alberti, Bellaso e Vigenère, la tabella e due enigmi da risolvere con carta e penna: **risolvili prima lì**, qui non ci sono le loro soluzioni.
In questo notebook il lavoro lo fa il computer, con esempi nuovi: altre chiavi, altri messaggi.

Una piccola mappa dei termini (li ritroverai definiti man mano):

- **testo in chiaro**: il messaggio prima di cifrarlo; **testo cifrato**: dopo;
- **chiave**: la parola che decide *di quanto* spostare ogni lettera (in Cesare era un solo numero, qui è una parola);
- **frequenza**: quante volte, su cento lettere, compare una certa lettera.

Faremo cinque cose:

1. cifrare e decifrare con una parola chiave, con lo stesso conto che si fa sulla tabella;
2. stampare la **tabella di Vigenère** e controllare che dia gli stessi risultati del conto;
3. vedere con un grafico **perché il conteggio delle lettere non funziona più**;
4. provare **tutte** le chiavi corte, e contare perché con una chiave lunga non si può;
5. intravedere il trucco che userà la parte 4: una chiave di 4 lettere fa **quattro cifrari di Cesare mescolati**.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 0. Gli attrezzi: lettere come numeri

Per far fare i conti al computer, ogni lettera diventa un numero: A = 0, B = 1, … Z = 25. Cifrare vuol dire **sommare** al numero della lettera il numero della lettera-chiave; se si supera 25 si ricomincia da 0 (si dice «modulo 26»). Decifrare vuol dire **sottrarre**.

Il messaggio si «ripulisce» sempre allo stesso modo: tutto maiuscolo, niente accenti, spazi o punteggiatura. `normalizza` fa questo.
"""),
    code('''
import unicodedata

def normalizza(testo):
    """Testo qualsiasi -> solo lettere A-Z maiuscole, senza accenti, spazi o punteggiatura."""
    # NFD separa la lettera dal suo accento ("è" diventa "e" + accento)...
    scomposto = unicodedata.normalize("NFD", testo)
    # ...così, tenendo solo le lettere tra A e Z, l'accento sparisce insieme a spazi e punteggiatura
    return "".join(c for c in scomposto.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
LETTERE = 26      # le lettere dell'alfabeto che usiamo: da A a Z

def lettera_in_numero(lettera):
    """Lettera -> numero: A = 0, B = 1, ... Z = 25."""
    return ord(lettera) - ORD_A

def numero_in_lettera(numero):
    """Numero -> lettera: 0 = A, 1 = B, ... Il % 26 fa ricominciare da A dopo la Z."""
    return chr(numero % LETTERE + ORD_A)

print(normalizza("Ciao, è l'una!"))
print(lettera_in_numero("D"), numero_in_lettera(3))
'''),
    md("""
### Il conto, passo per passo

Python conosce le lettere come codici numerici (Unicode): `ord("A")` vale 65, `ord("B")` 66 e così fino a `ord("Z")` = 90. Noi vogliamo A = 0, quindi sottraiamo `ORD_A`. Per tornare indietro, da numero a lettera, si riaggiunge `ORD_A`.
Il `% 26` («resto della divisione per 26») fa ricominciare da A dopo la Z.
Proviamo con i casi estremi: A + A (non si sposta niente), Z + Z (supera 25 e deve «girare»), e le sottrazioni, compresa una che va sotto zero. In Python il `%` dà sempre un risultato da 0 a 25, anche con un numero negativo.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = lettera_in_numero(x) + lettera_in_numero(y)
    print(f"{x} + {y}:  {lettera_in_numero(x)} + {lettera_in_numero(y)} = {n},  {n} % 26 = {n % LETTERE}  ->  {numero_in_lettera(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = lettera_in_numero(x) - lettera_in_numero(y)
    print(f"{x} - {y}:  {lettera_in_numero(x)} - {lettera_in_numero(y)} = {n},  {n} % 26 = {n % LETTERE}  ->  {numero_in_lettera(n)}")
'''),
    md("""
## 1. Cifrare e decifrare con una parola chiave

Il cifrario di Vigenère è un Cesare in cui lo spostamento **cambia a ogni lettera**: la parola chiave si scrive sotto il messaggio, ripetuta quante volte serve, e ogni lettera del messaggio si sposta di quanto vale la lettera-chiave sotto di lei (A = 0 posti, B = 1 posto, C = 2 posti, …).

- `ripeti_chiave` allunga la chiave fino alla lunghezza del messaggio;
- `cifra` somma lettera per lettera; `decifra` sottrae.
"""),
    code('''
def ripeti_chiave(chiave, n):
    """Chiave corta -> chiave lunga n lettere, ripetendola in giro (FARO diventa FAROFAROFARO...)."""
    # si copia la chiave abbastanza volte da coprire n lettere e poi si taglia il pezzo in più con [:n]
    return (chiave * (n // len(chiave) + 1))[:n]

def cifra(testo, chiave):
    """Cifra con Vigenère: ogni lettera si sposta di quanto vale la lettera-chiave sotto di lei."""
    lunga = ripeti_chiave(chiave, len(testo))
    # zip(testo, lunga) affianca le lettere nella stessa posizione: (testo[0], lunga[0]), (testo[1], lunga[1]), ...
    return "".join(numero_in_lettera(lettera_in_numero(t) + lettera_in_numero(k)) for t, k in zip(testo, lunga))

def decifra(cifrato, chiave):
    """Decifra con Vigenère: l'operazione inversa, cioè si sottrae invece di sommare."""
    lunga = ripeti_chiave(chiave, len(cifrato))
    # il % 26 dentro numero_in_lettera rimette a posto anche i risultati negativi
    return "".join(numero_in_lettera(lettera_in_numero(c) - lettera_in_numero(k)) for c, k in zip(cifrato, lunga))

messaggio = normalizza("Il treno parte alle sette dal binario due")
chiave = "FARO"
cifrato = cifra(messaggio, chiave)

# stampiamo i tre testi uno sotto l'altro, a gruppi di 20 lettere, così si vede quale chiave cade sotto quale lettera
lunga = ripeti_chiave(chiave, len(messaggio))
for i in range(0, len(messaggio), 20):
    print("Chiaro: ", messaggio[i:i + 20])
    print("Chiave: ", lunga[i:i + 20])
    print("Cifrato:", cifrato[i:i + 20])
    print()

print("Decifrato:", decifra(cifrato, chiave))
print("Torna al messaggio?", decifra(cifrato, chiave) == messaggio)
'''),
    md("""
**Un caso speciale.** Se la chiave ha **una lettera sola**, ogni lettera si sposta sempre della stessa quantità: è proprio il cifrario di Cesare. Il Vigenère è quindi un Cesare «a più marce».
Con la chiave `D` (D = 3) otteniamo il Cesare con spostamento 3; con la chiave `A` (A = 0) non cambia niente.
"""),
    code('''
print(cifra("CIAOMONDO", "D"))   # Cesare con spostamento 3: ogni lettera avanza di 3 posti
print(cifra("CIAOMONDO", "A"))   # A = 0 posti: il testo resta uguale
print(cifra("CIAOMONDO", "DA"))  # due lettere: ci si sposta di 3, poi di 0, poi di 3, poi di 0...
'''),
    md("""
## 2. La tabella di Vigenère, stampata dal computer

Nell'articolo la tabella è uno strumento da toccare. Qui la **costruiamo**: la riga della lettera-chiave `K` è l'alfabeto che parte da `K`. Si cifra cercando la lettera in chiaro nella colonna in alto, la lettera-chiave nella riga a sinistra, e leggendo l'incrocio.

La costruiamo con il conto di prima: nella riga `K` e nella colonna `T` c'è la lettera `T + K`. Poi controlliamo, su **tutte** le 26 × 26 = 676 caselle, che leggere la tabella e fare la somma diano lo stesso risultato.
"""),
    code('''
ALFABETO = "".join(numero_in_lettera(n) for n in range(LETTERE))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# una riga per ogni lettera-chiave: la riga K contiene, in ordine, T + K per ogni lettera T dell'alfabeto
tabella = {k: "".join(numero_in_lettera(lettera_in_numero(t) + lettera_in_numero(k)) for t in ALFABETO) for k in ALFABETO}

print("    " + " ".join(ALFABETO))          # l'intestazione: le lettere in chiaro, in colonna
for k in ALFABETO:
    print(f"{k}   " + " ".join(tabella[k]))   # a sinistra la lettera-chiave, poi la sua riga

# controllo: la casella (riga k, colonna t) è sempre uguale al risultato di cifra(t, k)
tutto_uguale = all(tabella[k][lettera_in_numero(t)] == cifra(t, k) for k in ALFABETO for t in ALFABETO)
print("\\nTabella e conto danno sempre lo stesso risultato?", tutto_uguale)
'''),
    md("""
Una cosa da notare: ogni riga è un cifrario di Cesare (l'alfabeto spostato), e ogni lettera compare **una volta sola** per riga e per colonna. Per questo la lettera in chiaro non si «perde»: sapendo la lettera-chiave, la si ritrova nella riga.
"""),
    md("""
## 3. Perché il conteggio delle lettere non funziona più

Con Cesare la lettera più frequente del testo cifrato è quella in cui si è trasformata la lettera più frequente della lingua (in italiano la **E**): basta contare, ed è il metodo di al-Kindi. Vediamolo su un testo vero, poi cifriamo lo stesso testo con Vigenère e confrontiamo.

Il testo è un racconto breve **scritto per questo laboratorio** (circa 1200 lettere). Calcoliamo la frequenza di ogni lettera, in percentuale.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TESTO = normalizza("""@@TESTO@@""")
print(len(TESTO), "lettere")

def frequenze(testo):
    """Per ogni lettera A-Z, la percentuale di volte in cui compare nel testo."""
    # Counter conta quante volte compare ogni lettera; .get(l, 0) dà 0 per le lettere che non compaiono mai
    conteggio = Counter(testo)
    return [100 * conteggio.get(l, 0) / len(testo) for l in ALFABETO]

def lettera_piu_frequente(testo):
    """La lettera che compare più spesso e la sua percentuale."""
    f = frequenze(testo)
    # max con key=... cerca l'indice della percentuale più alta; poi si torna dall'indice alla lettera
    i = max(range(LETTERE), key=lambda n: f[n])
    return ALFABETO[i], f[i]

cesare = cifra(TESTO, "K")           # chiave di una lettera sola: è un Cesare (K = 10 posti)
vigenere = cifra(TESTO, "VELIERO")   # chiave di 7 lettere: Vigenère vero

for nome, testo in [("in chiaro", TESTO), ("Cesare (K)", cesare), ("Vigenère (VELIERO)", vigenere)]:
    lettera, percentuale = lettera_piu_frequente(testo)
    print(f"{nome:20} lettera più frequente: {lettera}  {percentuale:.1f}%")
print(f"Se tutte le lettere fossero uguali sarebbero {100 / LETTERE:.1f}% ciascuna.")
'''),
    code('''
fig, assi = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # tre grafici uno sopra l'altro, con la stessa scala verticale
for asse, (titolo, testo) in zip(assi, [("Testo in chiaro", TESTO),
                                        ("Cifrato con Cesare (chiave K)", cesare),
                                        ("Cifrato con Vigenère (chiave VELIERO)", vigenere)]):
    f = frequenze(testo)
    massimo = max(f)
    # le barre più alte in oro, le altre in grigio: così si vede dove stanno i picchi
    asse.bar(list(ALFABETO), f, color=["#c9a227" if v == massimo else "#999" for v in f])
    asse.set_title(titolo, fontsize=10)
    asse.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
Nel primo grafico ci sono picchi netti (le vocali, la **E**, la **A**…) e lettere quasi assenti. Con Cesare il disegno è **identico ma spostato**: i picchi sono gli stessi, in altre posizioni. Con Vigenère i picchi si **appiattiscono**, perché la stessa lettera in chiaro finisce, a seconda della posizione, in lettere diverse.

Il conteggio funziona solo se ogni lettera cifrata dipende da **un solo** spostamento. Lo mettiamo alla prova nella sezione successiva.
"""),
    md(f"""
## 4. Provare tutte le chiavi

Se la chiave è corta, un computer può **provare tutte le chiavi**. Per riconoscere quale tentativo dà un testo italiano usiamo i **bigrammi**: le coppie di lettere consecutive. In italiano `ER`, `ON`, `RE` sono frequentissime, `QX` non esiste.
Abbiamo contato i bigrammi dei *Promessi sposi* (oltre un milione di lettere; si contano solo le coppie dentro una parola). A ogni testo diamo un punteggio sommando il logaritmo della probabilità di ogni coppia (con un +1 a ogni coppia, così le coppie mai viste non azzerano tutto).
Più il punteggio è alto (meno negativo), più il testo «suona» italiano. Dividiamo per il numero di coppie: così si possono confrontare testi di lunghezza diversa.
"""),
    code('''
import math

# Conteggio delle coppie di lettere nei Promessi sposi (A. Manzoni, 1840), circa 820 mila coppie.
BIGRAMMI = @@BIGRAMMI@@
TOTALE = @@TOTALE@@
COPPIE_POSSIBILI = LETTERE * LETTERE   # 26 x 26 = 676 coppie di lettere possibili

def punteggio(testo):
    """Quanto il testo somiglia all'italiano: più il numero è alto (meno negativo), più ci somiglia."""
    # per ogni coppia di lettere vicine: probabilità = (volte viste + 1) / (totale + 676).
    # Il +1 evita probabilità zero per le coppie mai viste. Il logaritmo trasforma
    # il prodotto di tante probabilità in una somma, che il computer gestisce senza arrotondare a zero
    somma_log = sum(math.log((BIGRAMMI.get(testo[i:i + 2], 0) + 1) / (TOTALE + COPPIE_POSSIBILI))
                    for i in range(len(testo) - 1))
    return somma_log / (len(testo) - 1)    # media per coppia

for prova in ["ILTRENOPARTEALLE", "RLENTOPAITERLEAL", "QXZKWJVBNMPLTRSX"]:
    print(f"{prova:18} {punteggio(prova):6.2f}")
'''),
    md("""
Il primo è una frase italiana, il secondo ha le **stesse lettere** rimescolate e ha già un punteggio un po' più basso, il terzo è a caso e ha un punteggio molto più basso.

**Prima prova: Cesare contro Vigenère.** Con Cesare le chiavi possibili sono solo 26 (una per lettera): le proviamo tutte e teniamo quella che dà il punteggio migliore. Facciamolo sui due testi cifrati della sezione 3, quello con Cesare (chiave `K`) e quello con Vigenère (chiave `VELIERO`), applicando **una sola** lettera-chiave a tutto il testo.
"""),
    code('''
def rompi_cesare(cifrato):
    """Prova le 26 lettere-chiave su tutto il testo: ritorna (punteggio, lettera, testo) del tentativo migliore."""
    # per ogni lettera dell'alfabeto decifriamo tutto il testo con quella sola lettera e calcoliamo il punteggio;
    # max sceglie la tupla con il primo elemento (il punteggio) più alto
    return max((punteggio(decifra(cifrato, k)), k, decifra(cifrato, k)) for k in ALFABETO)

for nome, testo in [("Cesare (K)", cesare), ("Vigenère (VELIERO)", vigenere)]:
    p, k, letto = rompi_cesare(testo)
    print(f"{nome:20} migliore: {k}  punteggio {p:.2f}  {letto[:45]}...")
'''),
    md("""
Con Cesare il metodo ritrova la chiave `K` e il testo si legge, con un punteggio da italiano vero. Con Vigenère la **migliore** delle 26 lettere dà lettere senza senso e un punteggio molto più basso: nessuna lettera sola può decifrare un testo in cui lo spostamento cambia a ogni posizione.
Questo è il motivo per cui il cifrario resistette per circa tre secoli.

**Seconda prova: tutte le chiavi di 3 lettere.** Ora un messaggio nuovo, cifrato con una chiave di **3 lettere** che «dimentichiamo»: da qui in poi la variabile `intercettato` è tutto ciò che vede chi spia.
`itertools.product(ALFABETO, repeat=3)` produce, una dopo l'altra, **tutte** le combinazioni di tre lettere (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

intercettato = cifra(normalizza("Domani porto il pane al vecchio mulino vicino al fiume prima che arrivi la pioggia"), "SOL")
print("Intercettato:", intercettato, len(intercettato), "lettere")

def prova_tutte_le_chiavi(cifrato, lunghezza):
    """Prova ogni chiave di quella lunghezza: ritorna la lista (punteggio, chiave), dalla migliore."""
    risultati = []
    # product(ALFABETO, repeat=lunghezza) dà tutte le sequenze di quella lunghezza; "".join le trasforma in parole
    for lettere_chiave in product(ALFABETO, repeat=lunghezza):
        chiave_prova = "".join(lettere_chiave)
        risultati.append((punteggio(decifra(cifrato, chiave_prova)), chiave_prova))
    # le tuple si ordinano dal primo elemento (il punteggio); reverse=True mette il più alto in cima
    return sorted(risultati, reverse=True)

classifica = prova_tutte_le_chiavi(intercettato, 3)
print(len(classifica), "chiavi provate (26 x 26 x 26)")
print(f"{'chiave':>7} {'punteggio':>10}  inizio del testo decifrato")
for p, k in classifica[:5]:
    print(f"{k:>7} {p:10.2f}  {decifra(intercettato, k)[:40]}")
'''),
    md("""
Al primo posto c'è un punteggio nettamente più alto degli altri, e il testo decifrato **si legge**: la chiave è trovata, senza sapere nulla di lei.

**E con una chiave più lunga?** Ogni lettera in più moltiplica il numero di chiavi per 26. Contiamo, e stimiamo quanto ci vorrebbe se il computer provasse **un miliardo di chiavi al secondo** (un'ipotesi generosa: ogni prova richiede anche decifrare e dare il punteggio).
"""),
    code('''
PROVE_AL_SECONDO = 1_000_000_000   # ipotesi: un miliardo di chiavi al secondo
SECONDI_IN_UN_ANNO = 60 * 60 * 24 * 365

print(f"{'lettere':>8} {'chiavi possibili':>28}  tempo a un miliardo di prove al secondo")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    chiavi = LETTERE ** n    # per ogni posto, 26 scelte indipendenti
    secondi = chiavi / PROVE_AL_SECONDO
    if secondi < 1:
        tempo = "meno di un secondo"
    elif secondi < 3600:
        tempo = f"{secondi / 60:.1f} minuti"
    elif secondi < 3600 * 24:
        tempo = f"{secondi / 3600:.1f} ore"
    elif secondi < SECONDI_IN_UN_ANNO:
        tempo = f"{secondi / 86400:.1f} giorni"
    else:
        tempo = f"{secondi / SECONDI_IN_UN_ANNO:,.0f} anni"
    print(f"{n:8} {chiavi:28,}  {tempo}")
'''),
    md("""
Con 3 o 4 lettere il computer finisce in un lampo; con 8 lettere servono pochi minuti, con 10 qualche giorno, con 12 lettere circa tre anni, con 20 lettere centinaia di miliardi di anni, decine di volte l'età dell'universo (circa 13,8 miliardi di anni).
**Attenzione:** questo non vuol dire che il Vigenère con chiave lunga sia sicuro. La forza bruta è il metodo più ingenuo: nella **parte 4** vedremo come si trova la lunghezza della chiave *senza* provarle tutte, e il cifrario cade lo stesso.
"""),
    md("""
## 5. Un indizio per la parte 4: quattro Cesare mescolati

Una chiave di 4 lettere usa la prima lettera sulle posizioni 1, 5, 9, 13… la seconda sulle posizioni 2, 6, 10, 14… e così via. Se **sappiamo** che la chiave è lunga 4, possiamo ordinare il testo cifrato in **4 colonne**: nella prima colonna mettiamo le lettere alle posizioni 1, 5, 9…, nella seconda quelle alle posizioni 2, 6, 10… E in ogni colonna lo spostamento è sempre lo stesso: **è un cifrario di Cesare**.

Qui la chiave è nota; come si scopre la lunghezza quando non lo è, lo vediamo nella parte 4.
"""),
    code('''
CHIAVE_5 = "MURA"    # una chiave di 4 lettere
LUNGHEZZA = len(CHIAVE_5)
cifrato_lungo = cifra(TESTO, CHIAVE_5)

def colonne(testo, quante):
    """Divide il testo in `quante` colonne: la prima ha le lettere 1, 1+quante, ..., la seconda 2, 2+quante, ..."""
    # testo[j::quante] parte dalla lettera j e salta di `quante` in `quante`
    return [testo[j::quante] for j in range(quante)]

colonne_cifrate = colonne(cifrato_lungo, LUNGHEZZA)
colonne_chiare = colonne(TESTO, LUNGHEZZA)

for j in range(LUNGHEZZA):
    # la colonna j del cifrato è il Cesare della colonna j del chiaro con la sola lettera-chiave j?
    e_un_cesare = cifra(colonne_chiare[j], CHIAVE_5[j]) == colonne_cifrate[j]
    print(f"colonna {j + 1}: {colonne_cifrate[j][:30]}...   è un Cesare con la lettera-chiave {CHIAVE_5[j]}? {e_un_cesare}")
'''),
    code('''
COLONNE_PROVA = 4    # quante colonne facciamo: qui sappiamo che la chiave è lunga 4

colonne_prova = colonne(cifrato_lungo, COLONNE_PROVA)
fig, assi = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, asse in enumerate(assi.flat):    # .flat scorre le quattro caselle del 2x2 una dopo l'altra
    f = frequenze(colonne_prova[j])
    massimo = max(f)
    asse.bar(list(ALFABETO), f, color=["#c9a227" if v == massimo else "#999" for v in f])
    asse.set_title(f"colonna {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

lettera, percentuale = lettera_piu_frequente(cifrato_lungo)
print(f"Nel testo cifrato intero la lettera più frequente è {lettera} con {percentuale:.1f}%.")
for j in range(COLONNE_PROVA):
    lettera, percentuale = lettera_piu_frequente(colonne_prova[j])
    print(f"Nella colonna {j + 1}: {lettera} con {percentuale:.1f}%.")
'''),
    md("""
Nel testo intero la distribuzione è piatta, ma **colonna per colonna** i picchi tornano: ogni colonna ha un solo spostamento, quindi i suoi picchi sono quelli dell'italiano, soltanto spostati. Basta spezzare il testo nel modo giusto e ognuno dei quattro pezzi si rompe come un Cesare.

**Prova tu.** Nella cella qui sopra cambia `COLONNE_PROVA` da 4 a 3 (o a 5) e riesegui: le colonne non corrispondono più ai giri della chiave e le barre tornano basse e uniformi. Resta una domanda: se la lunghezza della chiave non la sappiamo, come la si scopre? Ci arriva la parte 4.
"""),
    md(f"""
## Per andare avanti

- La storia completa, la tabella e i due enigmi sono nell'**[articolo della parte 3]({ART3})**.
- Nella **[parte 4]({ART4})** vediamo come si rompe il Vigenère senza provare tutte le chiavi.
- Per ripassare Cesare e l'analisi delle frequenze: [il notebook della parte 1]({NB1}).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Il racconto e i messaggi di questo notebook sono inventati; i bigrammi sono contati sui* Promessi sposi *di Alessandro Manzoni (1840, capitoli I-XXXVIII, it.wikisource.org, pubblico dominio).*
"""),
]

# i segnaposto @@...@@ dei blocchi di codice si riempiono con i dati veri
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TESTO@@", TESTO_LUNGO).replace("@@BIGRAMMI@@", BIGRAM_LITERAL).replace("@@TOTALE@@", str(BIGRAM_TOTAL))
        cell["source"] = src.splitlines(keepends=True)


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
