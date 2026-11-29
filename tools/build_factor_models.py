"""Costruisce il notebook italiano per 'Modelli fattoriali dinamici' (serie Mercati) nel repo edu-lab.

Uso: python tools/build_factor_models.py [repo-root]
Poi eseguirlo: uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py it/mercati/01-modelli-fattoriali-dinamici-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/mercati/01-modelli-fattoriali-dinamici-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/it/blog/edu/modelli-fattoriali-dinamici-crypto/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="lo stesso seme per i tre mercati: differiscono solo per i parametri",
    k_scen_mean="correlazione media tra coppie, senza la diagonale (come nella sezione 2)",
    k_scen_mem="ultimo valore: la memoria a un giorno di ogni moneta, poi la media",
    colon=":",
    c_seed="seme fisso: ogni esecuzione dà gli stessi numeri",
    c_days="giorni simulati",
    c_coins="numero di monete simulate",
    c_burn="giorni iniziali scartati, perché il fattore parte da zero e deve prima 'entrare in regime'",
    c_spec="intensità delle notizie proprie di ogni moneta (parte specifica)",
    c_phi="memoria del fattore: quanto il fattore di oggi dipende da quello di ieri (tra 0 e 1)",
    d_factor="Genera il fattore di mercato giorno per giorno: m di oggi = phi x m di ieri + una scossa casuale.",
    k_shock="la scossa ha un'intensità sqrt(1 - phi^2): così il fattore ha sempre varianza 1, qualunque sia phi",
    k_ar="il pezzo 'dinamico': il valore di oggi ricorda quello di ieri",
    k_burn="si butta via l'avvio",
    d_coins="Rendimento di ogni moneta = peso x fattore + parte specifica. Restituisce una tabella giorni x monete.",
    k_specific="una scossa indipendente per ogni moneta e ogni giorno: la 'storia propria'",
    k_outer="np.outer moltiplica ogni valore del fattore per ogni peso: ne esce una tabella giorni x monete",
    k_rng="il generatore di numeri casuali, avviato col seme: stesso seme, stessi numeri",
    k_loads="un peso per moneta, tra 0,4 (poco sensibile) e 1,6 (molto sensibile)",
    k_names="nomi inventati: sim01, sim02... (sono monete simulate, non esistono)",
    p_simulated="DATI SIMULATI: nessuna moneta vera, nessun dato di mercato.",
    p_shape="(giorni, monete)",
    t_factor="Il fattore di mercato nascosto (simulato)",
    l_load="peso",
    t_two_coins="Due monete simulate: la più sensibile e la meno sensibile al fattore",
    x_day="giorno",
    k_pick="argmax/argmin: la posizione del peso più alto e di quello più basso",
    d_lag1="Correlazione tra la serie di oggi e quella di ieri (memoria a un giorno).",
    k_lag1="x[:-1] sono i giorni da 0 a n-2, x[1:] i giorni da 1 a n-1: ogni valore accanto al successivo",
    k_sameseed="stesso seme a ogni giro: cambia solo phi, così il confronto è equo",
    p_memory="correlazione tra oggi e ieri",
    k_zip="zip abbina ogni grafico (ax) al suo valore di phi",
    k_corr="la tabella delle correlazioni tra tutte le coppie di monete (da -1 a +1)",
    k_offdiag="la diagonale è la correlazione di una moneta con se stessa (sempre 1): la togliamo con ~np.eye",
    k_nofactor="stesso esperimento ma con il fattore spento (tutto a zero): restano solo le storie proprie",
    p_mean_corr="Correlazione media tra due monete, con il fattore",
    p_mean_corr_nofactor="Correlazione media tra due monete, senza il fattore",
    t_with="Con il fattore comune",
    t_without="Senza fattore (solo storie proprie)",
    k_vminmax="la scala dei colori va sempre da -1 a +1, così i due grafici si confrontano",
    l_corr="correlazione",
    d_pca="Ricava dai soli rendimenti le direzioni di movimento comune (componenti principali).",
    k_standardise="ogni moneta viene riportata a media 0 e deviazione 1, così nessuna conta di più solo perché oscilla di più",
    k_cov="matrice di covarianza: come variano insieme le monete (qui, dopo la standardizzazione, coincide con le correlazioni)",
    k_eigh="autovalori e autovettori: gli autovettori sono le direzioni, gli autovalori dicono quanta variabilità ciascuna spiega",
    k_order="np.argsort ordina dal più piccolo; [::-1] rovescia: prima la componente più importante",
    k_scores="proiettare i dati su una direzione dà una serie temporale: il fattore stimato",
    p_shares="Quota di variabilità spiegata dalle prime componenti",
    p_component="componente",
    k_sign="il segno di una componente è arbitrario (+ o - sono la stessa direzione): lo allineiamo al fattore vero, solo per il confronto",
    p_recovered="Correlazione tra fattore stimato e fattore vero",
    t_scree="Quanta variabilità spiega ogni componente",
    x_component="componente",
    y_share="% di variabilità",
    k_lambda="una mini-funzione: riporta una serie a media 0 e deviazione 1",
    l_true="vero",
    l_estimated="stimato",
    t_compare="Fattore vero e fattore stimato (primi 120 giorni)",
    d_loads="Stima il peso di ogni moneta: di quanto si muove, in media, quando il fattore si muove di 1.",
    k_unit="il fattore stimato ha una scala arbitraria: lo portiamo a deviazione 1",
    k_slope="pendenza della retta di regressione = covarianza(moneta, fattore) / varianza(fattore)",
    k_scale="i pesi stimati sono nella scala del fattore stimato (deviazione 1): per confrontarli moltiplichiamo i veri per la deviazione del fattore vero",
    h_true="peso vero",
    h_estimated="peso stimato",
    p_corr_loads="Correlazione tra pesi veri e pesi stimati",
    k_share="quota della variabilità di ogni moneta dovuta al fattore: peso^2 / (peso^2 + parte specifica^2)",
    p_most="Moneta più 'di mercato'",
    p_least="Moneta più 'per conto suo'",
    k_diagonal="la diagonale: se la stima fosse perfetta, tutti i punti starebbero su questa linea",
    t_loads="Pesi stimati e pesi veri",
    d_scenario="Simula un mercato con la memoria phi e pesi moltiplicati per load_scale; restituisce quattro misure.",
    k_scen="tre mercati simulati: tranquillo, sotto stress (più memoria e pesi più alti), e solo più memoria",
    s_calm="tranquillo",
    s_stress="stress",
    s_stress_phi="solo più memoria",
    p_scale="scala pesi",
    p_corr="correlazione media",
    p_pc1="comp. 1",
    p_ac="memoria media",
    k_display="mostra tutte le colonne della tabella, senza i puntini di sospensione",
    c_phi_lag="memoria bassa del fattore: così il picco al ritardo giusto si vede bene",
    c_load_min="estremo basso dei pesi (poco sensibile)",
    c_load_max="estremo alto dei pesi (molto sensibile)",
    c_lag_load="peso con cui la moneta in ritardo segue il fattore",
    c_max_lag="ritardi provati da -MAX_LAG a +MAX_LAG giorni",
    c_delay="giorni di ritardo con cui la moneta reagisce al fattore",
    k_newseed="un seme diverso, per non riusare gli stessi numeri di prima",
    k_delayed="la moneta oggi reagisce al fattore di DELAY giorni fa (togliamo gli ultimi DELAY giorni del fattore)",
    k_today="il fattore, allineato ai giorni della moneta",
    d_cross="Correlazione tra x e y quando y è spostata di 'lag' giorni (lag positivo: y arriva dopo x).",
    k_shift="si accorciano le due serie in modo che i giorni confrontati siano quelli giusti",
    p_lag="ritardo",
    k_best="max con key: il ritardo che dà la correlazione più alta",
    p_best="Ritardo con la correlazione più alta",
    x_lag="ritardo (giorni)",
    t_cross="Correlazione tra fattore e moneta per ogni ritardo",
)

cells = [
    md(f"""
# Modelli fattoriali dinamici in Python: far comparire il fattore nascosto

Questo è il laboratorio dell'**[articolo sui modelli fattoriali dinamici]({ART})** di CoinBack Edu. Nell'articolo c'è l'idea (pochi fattori nascosti che muovono molte serie), la sua storia, un esempio svolto e due enigmi da fare con carta e penna: **leggilo prima, qui non ci sono i suoi numeri né le sue soluzioni**. Qui facciamo esperimenti nuovi.

**Tutti i dati di questo notebook sono simulati**, generati al computer con un seme fisso: non c'è nessuna moneta vera, nessun dato di mercato, e niente di quello che vedrai dice qualcosa su cosa farà un prezzo. Serve solo a vedere un meccanismo dal di dentro, perché in un esperimento simulato **conosciamo la verità** (il fattore e i pesi) e possiamo controllare se i metodi la ritrovano.

Faremo cinque cose:

1. simulare un fattore di mercato con memoria e dodici monete che lo seguono;
2. guardare la tabella delle correlazioni e capire perché «si muovono insieme»;
3. ritrovare il fattore nascosto usando **solo** i rendimenti delle monete;
4. stimare quanto ogni moneta è sensibile al fattore e confrontare con i pesi veri;
5. cambiare le condizioni (mercato tranquillo, mercato sotto stress, reazioni in ritardo) e vedere cosa cambia.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi numero: non rompi niente.

*Questo laboratorio ha scopo educativo: descrive un metodo statistico, non dà consigli finanziari né previsioni di prezzo.*
"""),
    md("""
## 1. Un fattore con memoria e dodici monete simulate

Ripartiamo dall'idea: il rendimento di una moneta in un giorno è

**rendimento = peso × fattore + parte specifica**

Il **fattore** *m* è lo stato del mercato, che non osserviamo. Il **peso** dice quanto la moneta lo sente. La **parte specifica** è la sua storia propria, indipendente dalle altre.

La parola «dinamico» entra qui: il fattore non è un lancio di dado indipendente ogni giorno, ha **memoria**. Usiamo la regola più semplice:

**m di oggi = φ × m di ieri + una scossa casuale**

con φ (la lettera greca *phi*) tra 0 e 1. Con φ vicino a 0 il fattore dimentica ieri; con φ vicino a 1 si trascina a lungo. Nel codice le monete si chiamano `sim01`, `sim02`... e sono inventate.
"""),
    code(SETUP, T),
    md("""
Ogni riga della tabella è un giorno e ogni colonna una moneta simulata: sono numeri come i «rendimenti giornalieri in %» dell'articolo, ma generati dal programma. Disegniamo il fattore (che nella realtà non vedremmo) e due monete: quella con il peso più alto e quella con il più basso.
"""),
    code(PLOT1, T),
    md("""
La moneta con peso alto segue il disegno del fattore, ma con molto «rumore» sopra: è la sua parte specifica. Quella con peso basso lo segue molto meno. Nessuna delle due è identica al fattore.

### La memoria, misurata

Quanto vale φ si vede da una misura semplice: la **correlazione tra oggi e ieri** della serie (la *autocorrelazione* a un giorno). Se è vicina a 0, ieri non dice nulla su oggi; se è vicina a 1, oggi è quasi uguale a ieri. Proviamo con tre valori di φ, a parità di tutto il resto.
"""),
    code(MEMORY, T),
    md("""
Per questa regola, la correlazione tra oggi e ieri è vicina a φ (non identica: abbiamo solo 500 giorni, e un campione finito oscilla). Con φ = 0 il grafico è una nuvola di punti scollegati, con φ = 0,9 ha onde lunghe e lente. **Il fattore è lo stesso tipo di oggetto; cambia solo quanto ricorda.**

## 2. Perché si muovono insieme: la tabella delle correlazioni

La **correlazione** tra due serie va da -1 (si muovono in direzioni opposte) a +1 (sempre nella stessa). Con 12 monete ci sono 66 coppie: le mettiamo in una tabella e la coloriamo (rosso = correlazione positiva, blu = negativa). Accanto mettiamo lo stesso esperimento con il fattore spento.
"""),
    code(CORR, T),
    md("""
Le monete sono costruite con parti specifiche **indipendenti**: tra loro non c'è nessun legame diretto. Eppure, con il fattore acceso, quasi ogni coppia ha una correlazione positiva: l'unica cosa che hanno in comune è il fattore. Con il fattore spento la tabella è quasi vuota: i piccoli valori che restano sono pura casualità di un campione finito.

Ecco la risposta alla domanda dell'articolo: **per vedere «tutto rosso insieme» non servono 12 cause, ne basta una nascosta.**

## 3. Ritrovare il fattore dai soli rendimenti

Nella vita reale non abbiamo il fattore: abbiamo solo la tabella dei rendimenti. Si può risalire al fattore? L'articolo accenna al metodo delle **componenti principali** (Stock e Watson). L'idea: cercare la combinazione delle serie che varia di più; se c'è un fattore comune, quella combinazione gli somiglia.

Il calcolo, in breve: si standardizza ogni serie, si calcola la matrice di covarianza e se ne cercano le direzioni principali con `np.linalg.eigh`. Non serve capire l'algebra: serve vedere che funziona.
"""),
    code(PCA, T),
    md("""
Due cose da notare. Primo: la prima componente spiega da sola una quota molto più grande delle altre, che sono quasi tutte vicine tra loro (è il «rumore» delle storie proprie). Secondo: il fattore stimato è molto vicino al fattore vero, **anche se il metodo non lo ha mai visto**. Il segno è l'unica cosa che abbiamo dovuto allineare a mano, perché +fattore e −fattore descrivono la stessa direzione.

Con dati reali la verità non c'è: per questo, prima di fidarsi di un fattore, si guardano grafici come quello a barre («quanti fattori ci sono?») e si confrontano metodi diversi, come dice l'articolo nei limiti.

## 4. Stimare i pesi: quanto è «di mercato» ogni moneta

Ora che abbiamo un fattore stimato, per ogni moneta possiamo fare una **regressione**: cercare la retta che lega il suo rendimento al fattore. La pendenza della retta è la stima del suo peso. Qui confrontiamo con i pesi veri, che nel mondo simulato conosciamo.
"""),
    code(LOADS, T),
    md("""
I pesi stimati sono vicini ai veri (i punti stanno vicino alla diagonale). Nota la parola «scala»: un fattore nascosto si può moltiplicare per 2 e dividere i pesi per 2 senza cambiare nulla di osservabile, quindi **la sua scala è una convenzione**: noi l'abbiamo fissata a deviazione 1.

L'ultima tabella è la separazione dell'articolo, in formato statistico: per ogni moneta, che parte della variabilità viene dal mercato e che parte è propria. Una moneta con peso alto è «più di mercato»; una con peso basso va di più per conto suo. **Descrive il passato di questo campione, non dice cosa succederà.**

## 5. Cosa cambia se cambiano le condizioni

Due manopole, due effetti diversi:

- i **pesi** (quanto le monete sentono il fattore) decidono quanto sono correlate tra loro;
- la **memoria** φ decide quanto ogni serie somiglia a se stessa il giorno prima.

Simuliamo tre mercati fittizi: uno «tranquillo» (memoria bassa, pesi bassi), uno «sotto stress» (memoria alta e pesi alti: le monete reagiscono tutte molto al fattore) e uno con più memoria ma gli stessi pesi bassi del primo. L'articolo, nei limiti, dice che sotto stress le correlazioni spesso aumentano: qui lo costruiamo a mano.
"""),
    code(REGIMES, T),
    md("""
Confronta le tre righe. Tra «tranquillo» e «solo più memoria» la correlazione media tra le monete **non cambia quasi per niente** (cambia solo la memoria media di ogni serie). Quello che fa salire la correlazione e la quota della prima componente sono i **pesi**: quando tutte le monete sentono di più il fattore, la tabella diventa quasi tutta rossa. È la versione simulata di «sotto stress si muovono tutte insieme».

## 6. Il lato «dinamico» vero: la reazione in ritardo

Finora ogni moneta reagiva al fattore nello stesso giorno. Il modello dinamico dell'articolo permette anche reazioni in ritardo. Per far risaltare l'effetto usiamo un fattore con poca memoria. Costruiamo una moneta che reagisce al fattore **con due giorni di ritardo** e misuriamo la correlazione tra fattore e moneta spostando una serie rispetto all'altra (la **correlazione incrociata**).
"""),
    code(LAG, T),
    md("""
Guardando solo lo «stesso giorno» (ritardo 0) la correlazione è molto bassa: un osservatore ingenuo direbbe che la moneta non c'entra col fattore. Appare invece chiarissima al ritardo giusto. **Se non cerchi il ritardo, non vedi il legame**: è questo il senso di «dinamico» nell'articolo.

Un'avvertenza: qui il ritardo l'abbiamo costruito noi e lo conosciamo con esattezza. Nei dati reali i ritardi non sono fissi e cambiano nel tempo, e niente di tutto questo dice cosa farà un prezzo: serve a descrivere un legame già avvenuto, non è un segnale su cui agire.

## Prova tu

- Cambia `PHI` in 0.1 e poi in 0.95 nella prima cella e riesegui tutto: cosa cambia nel grafico del fattore? E nelle correlazioni tra le monete?
- Porta `N_COINS` a 3 e poi a 100: il fattore stimato diventa più preciso o meno? (Con più serie, il rumore delle storie proprie si media.)
- Nella sezione 6 cambia `DELAY` in 0 e in 4: dove sta il picco?
- Metti `SIGMA_SPEC` a 3: le storie proprie diventano molto più forti. Cosa succede alla quota della prima componente?
"""),
    md(f"""
## Per andare avanti

- L'idea, la storia (dalla psicologia al *nowcasting*), l'esempio svolto e i due enigmi sono nell'**[articolo]({ART})**.
- Altri articoli e laboratori: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Tutti i dati sono simulati con un generatore di numeri casuali a seme fisso; niente in questo notebook è un dato di mercato né un'indicazione di investimento.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "it"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
