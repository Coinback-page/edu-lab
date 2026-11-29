"""Build and execute the Italian notebook for 'Crittografia, parte 4' (come è caduto Vigenère: Kasiski, indice di coincidenza, colonne).

Usage: python tools/build_kasiski.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
The language-neutral code lives in tools/kasiski_core.py; this file holds everything written in Italian.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/crittografia/04-metodo-kasiski-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/it/blog/edu/crittografia-parte-4/?{UTM}"
ART5 = f"https://coinback.page/it/blog/edu/crittografia-parte-5/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/03-cifrario-di-vigenere-python.ipynb"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/01-cifrario-di-cesare-python.ipynb"

# Frequenze delle lettere in italiano: le stesse (valori approssimati) del notebook della parte 1.
FREQ = {
    "A": 11.74, "B": 0.92, "C": 4.50, "D": 3.73, "E": 11.79, "F": 0.95, "G": 1.64,
    "H": 1.54, "I": 11.28, "J": 0.01, "K": 0.01, "L": 6.51, "M": 2.51, "N": 6.88,
    "O": 9.83, "P": 3.05, "Q": 0.51, "R": 6.37, "S": 4.98, "T": 5.62, "U": 3.01,
    "V": 2.10, "W": 0.01, "X": 0.01, "Y": 0.01, "Z": 0.49,
}

# Carlo Collodi, Le avventure di Pinocchio (1883), capitolo I: l'inizio. Pubblico dominio; testo di it.wikisource.org.
TESTO = ("— C’era una volta.... — Un re! — diranno subito i miei piccoli lettori. — No, ragazzi, avete sbagliato. "
         "C’era una volta un pezzo di legno. Non era un legno di lusso, ma un semplice pezzo da catasta, di quelli che "
         "d’inverno si mettono nelle stufe e nei caminetti per accendere il fuoco e per riscaldare le stanze. "
         "Non so come andasse, ma il fatto gli è che un bel giorno questo pezzo di legno capitò nella bottega di un "
         "vecchio falegname, il quale aveva nome mastr’Antonio, se non che tutti lo chiamavano maestro Ciliegia, per via "
         "della punta del suo naso, che era sempre lustra e paonazza, come una ciliegia matura. Appena maestro Ciliegia "
         "ebbe visto quel pezzo di legno, si rallegrò tutto; e dandosi una fregatina di mani per la contentezza, "
         "borbottò a mezza voce: — Questo legno è capitato a tempo; voglio servirmene per fare una gamba di tavolino. —")

V = {
    # --- attrezzi
    "c_ord_a": 'in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "le lettere dell'alfabeto che usiamo, da A a Z",
    "c_group": "il testo cifrato si scrive a gruppi di 5 lettere, come nei messaggi di una volta",
    "f_normalize": "normalizza", "a_text": "testo", "a_letter": "lettera", "a_number": "numero",
    "d_normalize": "Testo qualunque -> solo lettere A-Z maiuscole, senza accenti, spazi o punteggiatura.",
    "normalize_body": (
        "    # NFD separa la lettera dal suo accento (\"è\" diventa \"e\" + accento)...\n"
        "    scomposto = unicodedata.normalize(\"NFD\", testo.upper())\n"
        "    # ...così, tenendo solo i caratteri tra A e Z, l'accento sparisce insieme a spazi e punteggiatura\n"
        "    return \"\".join(c for c in scomposto if \"A\" <= c <= \"Z\")"),
    "f_to_num": "lettera_in_numero", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "numero_in_lettera",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. Il % 26 fa ricominciare da A dopo la Z.",
    "c_mod": "il resto della divisione per 26 riporta sempre il numero tra 0 e 25, anche se è negativo",
    "f_encrypt": "cifra", "a_key": "chiave", "a_shift": "spostamento",
    "d_encrypt": "Testo in chiaro + chiave -> testo cifrato (Vigenère): ogni lettera si sposta di tante posizioni quanto vale la lettera della chiave.",
    "c_enumerate": "enumerate dà la posizione i insieme alla lettera",
    "c_key_cycle": "il % fa ricominciare la chiave dalla prima lettera dopo l'ultima",
    "f_decrypt": "decifra",
    "d_decrypt": "Testo cifrato + chiave -> testo in chiaro: stesso conto, ma con il meno.",
    "c_minus": "togliere lo spostamento annulla quello fatto cifrando",
    "f_groups": "a_gruppi",
    "d_groups": "Testo -> lo stesso testo diviso in gruppi di 5 lettere, per leggerlo meglio.",
    "c_groups": "range(0, len, 5) dà le posizioni 0, 5, 10, ...: da ognuna si taglia un pezzo di 5 lettere",
    "c_smoke": "prova veloce: ABC con la chiave BCD dà BDF, e al contrario si torna ad ABC",
    # --- messaggio
    "c_source": "# Collodi, Le avventure di Pinocchio (1883), capitolo I, l'inizio. Pubblico dominio (it.wikisource.org).",
    "v_text": "testo", "v_plain": "in_chiaro", "v_cipher": "cifrato",
    "text": TESTO, "key": "ORTICA",
    "c_key": "6 lettere, una parola che il lettore non conosce",
    "w_letters": "lettere", "preview": "96",
    "c_roundtrip": "se la cifratura è giusta, decifrare restituisce il testo di partenza (altrimenti Python si ferma)",
    # --- Kasiski
    "c_min_seq": "cerchiamo sequenze di almeno 3 lettere",
    "c_max_key": "proviamo lunghezze della chiave da 2 a 12",
    "long_seq": "5", "c_long_seq": "una ripetizione di 5 lettere non nasce quasi mai per caso",
    "c_shown": "ne mostriamo al massimo 5",
    "w_long_found": "ripetizioni di 5 lettere (ne mostriamo al massimo 5)",
    "c_list_slice": "list(...)[:5] prende solo i primi 5 elementi",
    "w_right_letters": "Lettere di chiave giuste:",
    "c_right_short": "quante lettere della chiave trovata coincidono con quelle vere",
    "f_repeated": "sequenze_ripetute",
    "d_repeated": "Testo -> dizionario {sequenza: posizioni} per le sequenze che compaiono almeno due volte (posizioni contate da 1).",
    "c_defaultdict": "dizionario che crea da solo una lista vuota per ogni sequenza nuova",
    "c_window": "una finestra che scorre di una lettera alla volta lungo il testo",
    "c_pos1": "si conta da 1, come nell'articolo",
    "c_keep2": "teniamo solo le sequenze viste almeno due volte",
    "f_distances": "distanze", "a_repeated": "ripetute",
    "d_distances": "Dizionario delle ripetizioni -> lista di tutte le distanze tra due occorrenze della stessa sequenza.",
    "c_pairs": "tutte le coppie di occorrenze: se una sequenza compare 3 volte, le coppie sono 3",
    "f_multiples": "multipli", "a_dists": "dist",
    "d_multiples": "Lista di distanze -> {L: quante distanze sono multipli di L}, per L da 2 a 12.",
    "c_multiples": "d % L == 0 vuol dire che d si divide per L senza resto; sum(1 for ...) conta i casi in cui succede",
    "v_repeated": "ripetute", "v_dists": "dist",
    "w_seq3": "sequenze di 3 lettere ripetute", "w_dists": "distanze",
    "c_long_repeats": "Le ripetizioni lunghe non nascono quasi mai per caso: guardiamo prima quelle.",
    "v_long": "lunghe", "w_positions": "posizioni", "w_distances": "distanze", "c_one_seq": "distanze tra tutte le coppie di questa sola sequenza",
    "v_counts": "conteggi",
    "f_estimate": "lunghezza_kasiski",
    "d_estimate": "Lista di distanze -> la lunghezza che divide più distanze di quante ne dividerebbe il caso.",
    "c_excess": "una distanza a caso è multipla di L con probabilità 1/L: dividono per caso len/L distanze. Conta l'eccedenza sul caso.",
    "c_max_key_fn": "max con key= sceglie la L con l'eccedenza più alta",
    "c_chance": "quante distanze ci aspetteremmo divisibili per L se fossero numeri a caso",
    "w_header": "lunghezza | divisibili | per caso | eccedenza",
    "c_bar": "una barra di # lunga come l'eccedenza",
    "w_estimate": "Lunghezza stimata con Kasiski:",
    # --- IC
    "f_ic": "indice_coincidenza",
    "d_ic": "Testo -> probabilità che due lettere prese a caso (senza rimettere) siano uguali.",
    "c_counter": "Counter conta quante volte compare ogni lettera",
    "c_ic_formula": "per ogni lettera: c coppie ordinate (c * (c - 1)); si divide per tutte le coppie possibili, n * (n - 1)",
    "f_mean_ic": "indice_medio",
    "d_mean_ic": "Testo e lunghezza L -> media dell'indice di coincidenza delle L colonne.",
    "c_columns": "testo[i::L] prende una lettera ogni L, partendo dalla i-esima: è la colonna i",
    "v_freq": "ITALIANO",
    "c_total_freq": "le percentuali della tabella sommano a circa 100: dividiamo per il totale per averle come probabilità",
    "c_lang_ic": "somma dei quadrati delle probabilità: due lettere uguali in un testo italiano",
    "c_random_ic": "se tutte le 26 lettere avessero la stessa probabilità",
    "w_lang_ic": "Indice dell'italiano:", "w_random_ic": "lettere a caso:",
    "c_zip": "zip affianca ogni lunghezza al suo valore",
    "c_bar_ic": "una barra più lunga per un indice più alto",
    "c_line": "linea tratteggiata: l'indice di un testo italiano vero",
    "w_lang_line": "italiano", "w_random_line": "lettere a caso",
    "w_x_label": "lunghezza provata per la chiave", "w_y_label": "indice di coincidenza medio",
    "c_close": "\"vicino al massimo\" vuol dire almeno il 90% del valore più alto",
    "c_highest": "l'indice più alto trovato tra tutte le lunghezze provate",
    "c_next": "next prende la prima lunghezza (la più corta) il cui indice è vicino al massimo",
    "w_first_high": "Prima lunghezza con indice vicino al massimo:",
    # --- chi quadro
    "f_chi": "distanza_chi", "a_column": "colonna",
    "d_chi": "Colonna e spostamento -> distanza dall'italiano (chi quadro): più è piccola, più la colonna, spostata indietro, somiglia all'italiano.",
    "c_observed": "quante volte compare nella colonna la lettera che, spostata indietro, diventerebbe plain_letter",
    "c_expected": "quante volte ci aspetteremmo plain_letter in una colonna italiana lunga così",
    "c_chi_term": "ogni lettera contribuisce con (osservate - attese)^2 / attese: tante differenze grandi = poco italiano",
    "f_best_shift": "miglior_spostamento",
    "d_best_shift": "Colonna -> (miglior spostamento, le due distanze più piccole).",
    "c_all_shifts": "proviamo tutti i 26 spostamenti possibili",
    "c_index_min": "index trova la posizione del valore più piccolo; sorted(...)[:2] tiene i due migliori",
    "f_find_key": "trova_chiave",
    "d_find_key": "Testo cifrato e lunghezza L -> la chiave di L lettere (una lettera per colonna).",
    "c_column_i": "la colonna i è fatta dalle lettere cifrate con la i-esima lettera della chiave",
    "v_estimate": "lunghezza",
    "w_column": "colonna", "w_letter_key": "lettera della chiave", "w_distance_best": "distanza migliore",
    "w_distance_second": "seconda",
    "v_found": "chiave_trovata", "w_found_key": "Chiave trovata:", "w_real_key": "chiave vera:",
    "read_len": "120", "w_all_good": "Il testo decifrato è identico all'originale?",
    # --- fallimenti
    "c_short_len": "36 lettere = solo 6 lettere per colonna",
    "w_rep_short": "Sequenze ripetute trovate:",
    "c_rep_short": "con così poco testo non ce n'è nessuna: Kasiski non ha materiale",
    "c_tell_length": "Aiutiamo il metodo: gli diciamo noi la lunghezza giusta. Le colonne sono troppo corte lo stesso.",
    "c_long_key": "# Ora cambiamo la chiave: una frase intera (il primo verso della Divina Commedia), cioè una chiave lunga.",
    "long_key": "NELMEZZODELCAMMINDINOSTRAVITA", "w_letters_key": "lettere di chiave",
    "f_best_ic_length": "lunghezza_con_indice",
    "d_best_ic": "Testo -> la lunghezza (da 2 a 40) con l'indice di coincidenza medio più alto.",
    "c_best_ic": "max con key= sceglie la L per cui indice_medio è più grande",
    "c_sizes": "stesso testo, ma tagliato a lunghezze diverse: sempre meno lettere per colonna",
    "c_kasiski_best": "la lunghezza che divide più distanze (\"--\" se non ci sono ripetizioni)",
    "c_right": "quante lettere della chiave trovata coincidono con quelle vere",
    "w_kasiski_says": "Kasiski dice", "w_ic_says": "indice dice", "w_key_letters_ok": "lettere di chiave giuste",
    "c_given_length": "diamo al metodo la lunghezza giusta, 29",
    "c_bar_scale": "ogni # vale 0.0025 di indice (indice × 400): così le barre stanno in una riga",
    "c_max_tried": "proviamo lunghezze fino a 40: con una chiave lunga la lunghezza giusta non è piccola",
    "freq_table": K.freq_literal(FREQ, "ITALIANO"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# Il metodo di Kasiski in Python: come cade il cifrario di Vigenère

Questo è il laboratorio della **[parte 4 della serie sulla crittografia]({ART4})** di CoinBack Edu.
Nell'articolo ci sono Babbage, Kasiski e due enigmi da risolvere con gli strumenti interattivi: **risolvili prima lì**, qui non ci sono i loro messaggi né le loro chiavi.
In questo notebook c'è un messaggio nuovo, cifrato con una chiave nuova, e il lavoro lo fa il computer: tu guardi come procede.

Una piccola mappa dei termini (ritroverai ognuno definito man mano):

- **testo in chiaro** e **testo cifrato**: il messaggio prima e dopo la cifratura;
- **chiave**: la parola che decide di quanto si sposta ogni lettera; si ripete in giro, quindi ha una **lunghezza**;
- **colonna**: le lettere del cifrato cifrate con la *stessa* lettera della chiave (sono un cifrario di Cesare);
- **sequenza ripetuta** e **distanza**: un pezzo di cifrato che ricompare, e quante lettere ci sono tra le due apparizioni.

Faremo quattro cose:

1. **Kasiski in automatico**: il computer cerca le sequenze ripetute, misura le distanze e propone la lunghezza della chiave;
2. **indice di coincidenza**: una seconda misura, indipendente, per confermare la lunghezza;
3. **colonne e chi quadro**: divisione in colonne, una per lettera della chiave, e ogni colonna si rompe come un Cesare: la chiave e il testo escono da soli;
4. **quando il metodo perde la presa**: un messaggio troppo corto, una chiave troppo lunga.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
        K.md("""
## 0. Gli attrezzi: lettere come numeri

Come nella parte 3, ogni lettera è un numero: A = 0, B = 1, … Z = 25. Cifrare con la chiave vuol dire **sommare** lettera per lettera il messaggio e la chiave (la chiave si ripete in giro);
se si supera 25 si ricomincia da 0 (si dice «modulo 26»). Decifrare vuol dire **sottrarre**.
Le funzioni qui sotto fanno questo e si chiamano `cifra` e `decifra`. Tutte le altre funzioni del notebook le costruiremo man mano.
"""),
        K.code(tools),
        K.md("""
### Il conto, passo per passo

Python conosce le lettere come codici numerici (Unicode): `ord("A")` vale 65, `ord("B")` 66 e così fino a `ord("Z")` = 90. Noi vogliamo A = 0, quindi sottraiamo `ORD_A`.
Il `% 26` («resto della divisione per 26») fa ricominciare da A dopo la Z. Proviamo i casi estremi: due A, due Z (la somma supera 25 e deve «girare»), e A meno Z, che va sotto zero:
in Python il `%` dà sempre un risultato da 0 a 25, anche con un numero negativo.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Due Z sommate fanno 50, e 50 % 26 = 24, cioè Y. A meno Z fa −25, e −25 % 26 = 1, cioè B: cifrare è un'addizione che gira in tondo.
"""),
        K.md(f"""
## 1. Un messaggio nuovo

Il testo da cifrare è l'inizio di *Le avventure di Pinocchio* di Carlo Collodi (1883, pubblico dominio, testo di it.wikisource.org): 664 lettere una volta ripulito.
La chiave ha sei lettere ed è nuova (non è una di quelle dell'articolo). La mettiamo in una costante `KEY` solo per cifrare: **da qui in poi il computer deve comportarsi come un nemico** che ha in mano soltanto `cifrato`, senza sapere né il testo né la chiave.
Il testo vero ci serve alla fine, per controllare se abbiamo indovinato.
"""),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, in automatico

L'idea dell'articolo, ripetuta in una riga: se la stessa sequenza di lettere del testo in chiaro cade due volte nella stessa fase della chiave, viene cifrata allo stesso modo, e nel cifrato ricompare uguale.
La **distanza** tra le due apparizioni è allora un **multiplo della lunghezza della chiave**. Qui il computer cerca *tutte* le sequenze di 3 lettere che si ripetono, calcola tutte le distanze e conta, per ogni lunghezza da 2 a 12, quante distanze la hanno come divisore.

Due avvertenze. Una sequenza di 3 lettere può ripetersi anche per puro caso: sono «distanze rumore» e dividono a caso. E le lunghezze piccole (2, 3) dividono molte distanze solo perché sono piccole.
Le ripetizioni di 5 lettere invece sono quasi sempre vere: le stampiamo a parte.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
Il computer ha trovato 41 sequenze di 3 lettere che si ripetono, per 64 distanze in tutto. Le ripetizioni di 5 lettere sono due: `CEHVG` con distanza 72 e `TGGBF` tre volte, con distanze 186, 498 e 312. Sono tutte multiple di 6: 72 = 6 × 12, 186 = 6 × 31, 498 = 6 × 83, 312 = 6 × 52.

Come si legge la tabella: «divisibili» è quante delle 64 distanze sono multiple di quella lunghezza; «per caso» quante ce ne aspetteremmo se le distanze fossero numeri qualunque (64 diviso la lunghezza); «eccedenza» è la differenza, cioè quanto la lunghezza spiega *oltre il caso*.
Il 2 divide `59` distanze, più del 6 (`50`), ma per un numero qualunque ne avremmo viste `32.0`: l'eccedenza è `27.0`. Il 6 ne divide `50` contro le `10.7` del caso: eccedenza `39.3`, la più alta. Anche il 3 (divisore di 6) e il 12 (multiplo di 6) hanno eccedenze alte, `28.7` e `18.7`: è lo stesso fenomeno per cui nell'articolo il 4 vince sul 2. La lunghezza stimata è 6.
"""),
        K.md("""
## 3. L'indice di coincidenza: una seconda opinione

Kasiski guarda le *ripetizioni*. C'è una misura diversa che guarda le *frequenze*: l'**indice di coincidenza** (William Friedman, 1922). È una probabilità: se pesco a caso due lettere dallo stesso testo, qual è la probabilità che siano uguali?

- In un testo **italiano** alcune lettere sono molto più comuni delle altre (E, A, I, O), quindi capita spesso di pescare due lettere uguali: l'indice è alto.
- In un testo **cifrato con più alfabeti** le lettere sono mescolate e tutte più o meno ugualmente probabili: l'indice si avvicina a 1/26, cioè a quello di lettere a caso.

Se dividiamo il cifrato in colonne con la **lunghezza giusta**, ogni colonna è un solo cifrario di Cesare: ha di nuovo la forma dell'italiano, e l'indice della colonna torna alto. Con una lunghezza sbagliata ogni colonna mescola spostamenti diversi e l'indice resta basso.
Calcoliamo allora la media dell'indice sulle colonne, per ogni lunghezza provata, e lo guardiamo in un grafico. Per il riferimento «italiano» usiamo la stessa tabella di frequenze del notebook della parte 1.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
Come si legge: l'italiano ha indice `0.076`, le lettere a caso `0.038`. Con la lunghezza 6 l'indice medio delle colonne sale a `0.071`, vicino all'italiano; lo stesso succede con il 12 (`0.071`), che è un multiplo di 6: dividere ancora le colonne in due non le mescola con spostamenti diversi.
Le lunghezze 2 e 3, che per Kasiski avevano un'eccedenza alta, qui restano basse, `0.048` e `0.053`: ogni loro colonna mescola ancora più spostamenti. La regola «la prima lunghezza il cui indice è almeno il 90% del massimo» dà 6.
Kasiski e indice di coincidenza sono due misure indipendenti, una guarda le ripetizioni e l'altra le frequenze, e qui concordano: la chiave ha 6 lettere.
"""),
        K.md("""
## 4. Colonne e chi quadro: la chiave esce da sola

Con la lunghezza in mano, ogni colonna è un cifrario di Cesare e se ne occupa l'analisi delle frequenze, come nella parte 1, qui fatta dal computer.
Per ogni spostamento possibile (26) confrontiamo la colonna, spostata indietro, con le frequenze dell'italiano. Il confronto si chiama **chi quadro** (χ²): per ogni lettera si prende la differenza tra quante volte compare e quante volte *ci aspetteremmo* di vederla in un testo italiano di quella lunghezza,
la si eleva al quadrato (così le differenze in più e in meno contano uguale e quelle grandi pesano molto) e si divide per le volte attese (così lo stesso scarto pesa di più su una lettera rara che su una frequente). Si sommano le 26 lettere. **Più il totale è piccolo, più la colonna somiglia all'italiano.** Lo spostamento col totale più piccolo dà la lettera della chiave. Nel programma chiamiamo questo totale «distanza» dall'italiano: non è la distanza tra due ripetizioni vista prima.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
Per ogni colonna lo spostamento migliore ha una distanza piccola (da `16.2` a `46.2`), mentre la seconda migliore è molto più lontana (almeno `699.2`): non c'è dubbio. La chiave trovata è `ORTICA`, uguale a quella vera, e il testo decifrato inizia con `CERAUNAVOLTAUNREDIRANNOSUBITO`: «c'era una volta un re, diranno subito…», senza spazi perché li avevamo tolti.
Il computer ha rotto il cifrario di Vigenère in quattro passi (ripetizioni, indice, colonne, chi quadro) senza conoscere né la chiave né la lingua oltre la tabella delle frequenze.
"""),
        K.md("""
## 5. Quando il metodo perde la presa

Finora tutto va liscio perché il messaggio è abbastanza lungo e la chiave abbastanza corta. Proviamo a toglierci le due comodità, una alla volta.

**Messaggio troppo corto.** Teniamo soltanto le prime 36 lettere del cifrato.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
Con 36 lettere il computer non trova nessuna sequenza ripetuta: Kasiski non ha niente da misurare. Anche regalandogli la lunghezza giusta, le colonne hanno 6 lettere e il chi quadro sceglie quasi a caso: la chiave trovata è `XETIDA`, e di sei lettere ne sono giuste tre (T, I, A). Il testo che ne esce non si legge.
"""),
        K.md("""
**Chiave troppo lunga.** Ora la chiave non è una parola ma un verso intero, 29 lettere, e il testo (664 lettere) è lo stesso di prima.
Per vedere come si perde la presa, tagliamo il messaggio a lunghezze diverse e ogni volta chiediamo a Kasiski, all'indice di coincidenza (che questa volta proviamo fino a 40) e al chi quadro che cosa ne pensano.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Leggiamo le colonne. **Kasiski** dà risposte diverse a ogni taglio (6, 4, 6, 11) e non indovina mai 29: con una chiave di 29 lettere il giro si ripete una volta ogni 29 lettere, in 664 lettere ce ne stanno meno di 23, e quasi tutte le ripetizioni che trova sono casuali.
L'**indice di coincidenza**, provato fino a 40, dice 29 a ogni taglio: guardare le frequenze di tutte le colonne insieme è più robusto che cercare ripetizioni. Ma sapere la lunghezza non basta: il **chi quadro** ha bisogno di colonne con abbastanza lettere. Con 150 lettere (circa 5 per colonna) le lettere di chiave giuste sono `16/29`, con 300 sono `22/29`, con 450 sono `27/29` e con tutto il testo `28/29`.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
La prima riga è quello che il computer legge con 300 lettere e la lunghezza giusta, la seconda è il testo vero. Si riconosce l'italiano (`CNRAUNAV…` invece di `CERAUNAV…`), ma ogni lettera sbagliata nella chiave rovina una lettera ogni 29: il testo è pieno di errori.
Per rompere una chiave lunga servono più lettere di messaggio, o una frase probabile da indovinare a mano (la parola probabile della parte 5).
"""),
        K.md(f"""
### Che cosa portarsi a casa

| Passo | Che cosa misura | Quando regge | Quando cede |
|---|---|---|---|
| Kasiski | distanze tra sequenze ripetute | testo lungo, chiave corta | testo corto, chiave lunga: poche ripetizioni vere |
| Indice di coincidenza | quanto una colonna somiglia alla lingua | anche con colonne corte, purché si provi un intervallo largo di lunghezze | colonne di una o due lettere: i valori diventano troppo ballerini |
| Chi quadro | lo spostamento che rende la colonna «italiana» | circa 15-20 lettere per colonna o più | meno lettere per colonna: la lettera di chiave è un tiro a indovinare |

In una riga: il cifrario di Vigenère resiste finché il testo è corto *rispetto alla chiave*. Per non avere più nessuna ripetizione basta una chiave lunga quanto il messaggio: è la parte 5.
"""),
        K.md(f"""
## Per andare avanti

- La storia di Babbage e Kasiski, gli strumenti e i due enigmi sono nell'**[articolo della parte 4]({ART4})**.
- Nella **[parte 5]({ART5})**: che cosa succede quando la chiave è lunga quanto il messaggio e non si ripete mai (chiave libro, one-time pad).
- Per ripassare Cesare e l'analisi delle frequenze: [il notebook della parte 1]({NB1}); per il cifrario di Vigenère passo per passo: [il notebook della parte 3]({NB3}).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Il messaggio d'esempio è l'inizio di* Le avventure di Pinocchio *di Carlo Collodi (1883, pubblico dominio, it.wikisource.org); la chiave lunga è il primo verso della* Divina Commedia *di Dante. Le frequenze delle lettere italiane sono valori approssimati, arrotondati, gli stessi della parte 1.*
"""),
    ]
    return cells


if __name__ == "__main__":
    cells = build()
    nb = K.notebook(cells, "it")
    CHECKS = ["41 sequenze", "64 distanze", "CEHVG: posizioni [97, 169], distanze [72]", "TGGBF: posizioni [106, 292, 604], distanze [186, 498, 312]",
              "59", "32.0", "27.0", " 50 ", "10.7", "39.3", "28.7", "18.7", "Lunghezza stimata con Kasiski: 6",
              "0.076", "0.038", "0.071", "0.048", "0.053", "Prima lunghezza con indice vicino al massimo: 6",
              "16.2", "46.2", "699.2", "Chiave trovata: ORTICA", "CERAUNAVOLTAUNREDIRANNOSUBITO", "True",
              "Sequenze ripetute trovate: 0", "Chiave trovata: XETIDA",
              "Kasiski dice  6 | indice dice 29 | lettere di chiave giuste 16/29", "Kasiski dice  4 | indice dice 29 | lettere di chiave giuste 22/29",
              "Kasiski dice  6 | indice dice 29 | lettere di chiave giuste 27/29", "Kasiski dice 11 | indice dice 29 | lettere di chiave giuste 28/29",
              "CNRAUNAV"]
    K.finish(nb, OUT, CHECKS)
