"""Build and execute the Italian notebook for the Edu article 'Dopamina e day trading' (errore di predizione, incertezza, passeggiata casuale).

Usage: python tools/build_dopamine.py [repo-root]
The code cells are shared with the other languages (tools/dopamine_core.py); this file holds the Italian text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dopamine_core
from dopamine_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/neuroscienze/01-dopamina-errore-di-previsione-python.ipynb"
ART = f"https://coinback.page/it/blog/edu/dopamina-day-trading/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

L = {
    "lang": "it",
    "check": ["0.960", "0.040", "0.972", "+0.028", "-0.972", "+1.028", "29 prove", "9 prove", "4 prove", "0.099", "0.718",
              "-1.000", "0.250", "0.497", "0.175", "positive   3", "74", "80", "132 su 250", "+0.10", "seed 5: sorprese positive  73   negative  82"],

    "md_intro": f"""
# Dopamina: l'errore di predizione, l'incertezza e un prezzo a caso (laboratorio in Python)

Questo è il laboratorio dell'articolo **[«Dopamina e day trading: perché una candela verde fa stare bene»]({ART})** di CoinBack Edu.
L'articolo racconta la scimmia e il succo, il segnale che sta più forte a 50 e 50 e i due enigmi da fare a mano.
Qui non ripetiamo le spiegazioni: **le proviamo con piccole simulazioni**, con numeri nuovi, e il lavoro lo fa il computer.

Piccola mappa dei termini (li trovi spiegati man mano):

- **aspettativa**: quanta ricompensa ci aspettiamo, in numeri;
- **errore di predizione** (δ, la lettera greca «delta»): ricompensa ottenuta meno aspettativa. È la «sorpresa» dell'articolo, scritta come un calcolo;
- **tasso di apprendimento** (α, «alfa»): un numero tra 0 e 1 che dice quanta parte dell'errore ci portiamo dietro ogni volta;
- **incertezza**: quanto l'esito può cambiare da una volta all'altra.

Faremo tre esperimenti:

1. imparare un'aspettativa passo dopo passo e vedere l'errore spegnersi;
2. rifare la scimmia: la sorpresa si sposta dal succo alla luce e, se il succo manca, l'errore diventa negativo;
3. guardare l'incertezza (perché 50 e 50 è il caso più incerto) e un grafico di prezzi **inventato**, per capire perché la casualità tiene viva la sorpresa.

Questo laboratorio parla di come funziona il segnale, non di come si guadagna: non contiene consigli di trading né indicazioni mediche. Tutti i dati sono simulati.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi numero, non rompi niente.
""",
    "md_s0": """
## 0. Preparazione

Importiamo due librerie: **numpy** (calcoli con serie di numeri) e **matplotlib** (grafici). Il **seed** (seme) fa sì che i numeri «a caso» siano sempre gli stessi: chi riesegue il notebook vede gli stessi risultati.
""",
    "md_s1": """
## 1. L'errore di predizione e come si impara l'aspettativa

L'idea dell'articolo in una riga: **δ = ricompensa − aspettativa**. Se arriva più di quanto ci aspettavamo δ è positivo, se arriva meno è negativo, se arriva proprio quello che ci aspettavamo è zero.

Ma come nasce l'aspettativa? Si impara. La regola più semplice (la chiamano regola di Rescorla e Wagner, 1972) è: **nuova aspettativa = vecchia aspettativa + α × δ**. Con α = 0,3, per esempio, a ogni prova l'aspettativa si avvicina al risultato di un 30% della distanza che li separa.

Simuliamo una scimmia che riceve per dieci volte la stessa goccia di succo. Misuriamo la goccia in «unità»: una goccia vale 1. L'aspettativa parte da 0, perché all'inizio la scimmia non sa niente.
""",
    "md_s1b": """
La prima volta l'errore è 1: tutta la goccia è una sorpresa. A ogni prova l'errore si riduce del 30%: 1, poi 0,7, poi 0,49... Dopo dieci prove l'aspettativa è quasi 1 e l'errore è 0,040: il succo non è più una notizia.

Ora mettiamo alla prova l'aspettativa imparata, con tre risultati diversi.
""",
    "md_s1c": """
Il succo atteso dà un errore quasi nullo (+0,028). Il succo che manca dà un errore quasi uguale a una goccia intera ma **negativo** (−0,972); una goccia doppia dà un errore appena sopra 1.

Un avviso: questo calcolo è simmetrico, un neurone vero no. Nell'articolo ricordavamo che i neuroni della dopamina sparano piano anche a riposo, quindi hanno poco spazio per scendere: per loro il «meno» è un silenzio, non un grande numero negativo.

E il tasso α? Proviamo tre valori e contiamo quante prove servono perché l'errore scenda sotto 0,05.
""",
    "md_s1d": """
Con α = 0,1 servono 29 prove, con α = 0,3 ne bastano 9, con α = 0,6 solo 4. Un α alto impara in fretta, ma ha un prezzo: segue ogni singolo risultato, anche quelli dovuti al caso. Con un α piccolo l'aspettativa fa una specie di media su molte prove. Nella sezione 3 useremo un α piccolo (0,05) proprio per questo.
""",
    "md_s2": """
## 2. La scimmia e il succo, passo dopo passo

Nell'articolo la dopamina «si sposta»: prima scatta al succo, poi alla luce. Un modello semplice riesce a riprodurre questo spostamento. Si chiama apprendimento per **differenze temporali** (in inglese *temporal difference*, TD) e Schultz, Dayan e Montague lo hanno collegato ai neuroni nel 1997.

Dividiamo ogni prova in 12 **passi** di tempo (da 0 a 11). La luce si accende al passo 3 e il succo arriva al passo 8. A ogni passo teniamo un **valore**: quanto succo ci aspettiamo da lì in avanti. L'errore a un passo è:

**δ = ricompensa appena arrivata + valore di questo passo − valore del passo precedente**

(il «peso» GAMMA = 1 dice che un succo che arriva più tardi conta quanto uno che arriva subito). I valori prima della luce restano a 0: la scimmia non può sapere quando la luce si accenderà. Dopo ogni passo si aggiorna il valore del passo precedente, sempre con la regola della sezione 1.

La tabella mostra l'errore al passo della luce e al passo del succo, in alcune prove.
""",
    "md_s2b": """
La prima volta l'errore è tutto sul succo (1,000) e la luce non fa niente. Poi la sorpresa **si sposta all'indietro**: alla prova 10 il succo non sorprende quasi più (0,040) mentre l'errore alla luce sta ancora crescendo (0,099); alla prova 20 la luce è a 0,718 e alla 60 a 1,000, mentre il succo è a 0,000.

Se dopo l'apprendimento la luce si accende e il succo **non arriva**, l'errore al passo del succo è −1,000: la barra rossa del terzo grafico è la «mancata promessa» dell'articolo.

Attenzione a non esagerare: è un modello da manuale, che riproduce lo schema, non una tabella che i neuroni custodiscono. Serve a capire l'idea, non a descrivere ogni dettaglio del cervello.
""",
    "md_s3": """
## 3. L'incertezza: perché 50 e 50 è il caso più difficile

Nell'articolo un secondo segnale, più lento, è più forte quando la probabilità del succo è una su due. Vediamo da dove viene la forma di quella curva.

Una ricompensa che arriva con **probabilità p** vale 1 (la goccia) oppure 0 (niente). Quanto cambia da una volta all'altra? La misura classica è la **varianza**, che per un esito sì/no si calcola con una formula brevissima: **p × (1 − p)**. Proviamo con undici probabilità, da 0 a 1.
""",
    "md_s3b": """
La varianza è 0 quando l'esito è sicuro (p = 0 o p = 1), cresce verso il centro e raggiunge il massimo, 0,250, a p = 0,5. È simmetrica: 0,1 e 0,9 danno lo stesso valore (0,090).

Ma questo è solo il calcolo. Facciamo vedere che cosa succede a un apprendista: per ogni p simuliamo 4000 prove, lasciamo che l'aspettativa si assesti (α = 0,05) e misuriamo, nella seconda metà, la **dimensione media dell'errore** (senza segno).
""",
    "md_s3c": """
Anche qui il picco è a p = 0,5 (0,497) e l'errore sparisce agli estremi, dove l'esito è sicuro. A p = 0,1 vale 0,175. Anche l'apprendista migliore, davanti a una moneta onesta, non può azzerare la sorpresa: può solo indovinare la media, e ogni lancio resta una sorpresa di circa mezza goccia.

Un'avvertenza onesta: non stiamo simulando i neuroni. Disegniamo la formula p × (1 − p) e l'errore medio di un apprendista, e la forma ricorda la curva illustrativa dell'articolo. Il segnale lento che Fiorillo, Tobler e Schultz hanno misurato nelle scimmie è un'altra cosa.
""",
    "md_s4": """
## 4. Un grafico di prezzi inventato: la casualità tiene viva la sorpresa

Ultimo esperimento. Un **prezzo che si muove a caso** (in inglese *random walk*, «passeggiata casuale») cambia ogni giorno di una quantità estratta a caso, senza alcun legame con i giorni prima. Qui non c'è nessun mercato vero: i prezzi sono **inventati** e partono da 100.

Il nostro apprendista si aspetta, per il giorno dopo, la variazione che ha imparato dai giorni passati (stessa regola della sezione 1, con α = 0,2). Una **sorpresa** è un giorno in cui il suo errore supera 0,5 in valore assoluto, positiva se il prezzo è salito più del previsto, negativa se è salito meno (o è sceso). Confrontiamo due serie di 250 giorni: la passeggiata casuale e una serie **prevedibile**, che sale di 0,8 ogni giorno.
""",
    "md_s4b": """
Nella serie prevedibile le sorprese sono solo 3, all'inizio, e poi l'apprendista ci ha preso la mano. Nella passeggiata casuale sono 154 su 250 giorni: 74 belle e 80 brutte. Le giornate verdi sono 132 su 250, e la correlazione tra una variazione e la successiva è piccola (+0,10): ieri non dice quasi niente su oggi.

Cambiamo il seed per vedere se è un caso fortunato.
""",
    "md_s4c": """
Con ogni seed le sorprese positive sono tra 73 e 80 e quelle negative tra 71 e 83: il risultato non dipende dal seed.

Nei grafici l'errore della serie prevedibile si spegne in pochi giorni. Quello della passeggiata casuale non si spegne mai: ogni giorno è una piccola scommessa su un numero che nessuna aspettativa può indovinare, e circa metà delle volte la sorpresa è bella.

Questo è il punto, e va letto nel verso giusto. **Spiega perché un grafico che si muove a caso tiene il segnale acceso e fa «sentire» qualcosa a ogni candela. Non dice niente su come guadagnare**: nella passeggiata casuale nessuno ha un'abilità da mostrare, eppure le sorprese belle arrivano lo stesso. Il piacere di una candela verde, da solo, non è una prova di aver capito il mercato.
""",
    "md_end": f"""
## Per andare avanti

- La storia completa (Trieste, la scimmia di Schultz, il day trading visto dai dati, i due enigmi) è nell'**[articolo]({ART})**.
- Tutte le puntate di Edu: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Tutti i dati di questo notebook sono simulati, con seed fissi: nessun prezzo vero, nessuna consulenza finanziaria o medica. Letture: R. A. Rescorla e A. R. Wagner (1972), «A theory of Pavlovian conditioning», in Black e Prokasy (a cura di), Classical Conditioning II; R. S. Sutton (1988), «Learning to predict by the methods of temporal differences», Machine Learning 3, 9-44; W. Schultz, P. Dayan e P. R. Montague (1997), «A neural substrate of prediction and reward», Science 275, 1593-1599; C. D. Fiorillo, P. N. Tobler e W. Schultz (2003), «Discrete coding of reward probability and uncertainty by dopamine neurons», Science 299, 1898-1902.*
""",

    # --- code comments, docstrings, labels ---
    "c_seed": "seed: stessi numeri «a caso» a ogni esecuzione",
    "d_pe": "Ricompensa ottenuta e aspettativa -> errore di predizione (δ).",
    "c_pe": "positivo se arriva più del previsto, negativo se meno, zero se è esattamente come previsto",
    "d_learn": "Lista di ricompense, tasso α e aspettativa iniziale -> lista di (aspettativa prima della prova, errore).",
    "c_start": "l'aspettativa di partenza: all'inizio non si sa niente",
    "c_history": "qui salviamo, per ogni prova, la coppia (aspettativa, errore)",
    "c_err": "la sorpresa di questa prova",
    "c_update": "regola di Rescorla e Wagner: ci si sposta di una frazione α dell'errore verso il risultato",
    "c_drop": "una goccia di succo vale 1 «unità»",
    "c_alpha": "tasso di apprendimento: ogni volta si impara il 30% dell'errore",
    "c_ntrials": "quante volte la scimmia riceve la goccia",
    "c_list_mult": "[DROP] * 10 è una lista con dieci volte lo stesso valore",
    "l_hdr_learn": "prova  aspettativa  errore",
    "c_enumerate": "enumerate numera le prove: 1, 2, 3... (start=1 per partire da 1)",
    "c_after": "l'aspettativa dopo l'ultima prova (aggiornata una volta ancora)",
    "c_final": "stessa regola di prima, applicata al risultato dell'ultima prova",
    "l_final": "Aspettativa finale:",
    "l_same": "Esattamente una goccia:", "l_none": "Niente succo:", "l_double": "Due gocce:",
    "c_alphas": "tre tassi di apprendimento da confrontare",
    "c_quiet": "sotto questa soglia consideriamo l'errore «spento»",
    "c_nshown": "quante prove disegniamo nel grafico",
    "d_quiet": "Tasso α -> numero di prove dopo cui l'errore scende sotto la soglia QUIET.",
    "c_while": "si ripete finché l'errore è ancora abbastanza grande",
    "c_errors_only": "dalle coppie (aspettativa, errore) teniamo solo l'errore; il trattino basso _ ignora il primo valore",
    "l_quiet_after": "errore sotto 0,05 dopo", "l_trials": "prove",
    "l_x_trial": "prova", "l_y_error": "errore di predizione", "l_t_alpha": "Quanto in fretta si spegne l'errore",
    "c_nsteps": "passi di tempo in ogni prova (da 0 a 11)",
    "c_cue": "la luce si accende a questo passo",
    "c_reward_step": "il succo arriva a questo passo",
    "c_gamma": "peso del futuro: 1 = un succo che arriva dopo conta quanto uno che arriva subito",
    "c_alpha_td": "tasso di apprendimento del modello a passi",
    "c_ntd": "quante prove simuliamo",
    "c_trials_shown": "le prove di cui stampiamo l'errore",
    "d_trial": "Valori (da aggiornare), dimensione della ricompensa e α -> errore a ogni passo della prova.",
    "c_zeros": "un errore per passo, all'inizio tutti a 0",
    "c_reward_at": "il succo arriva solo al passo REWARD_STEP",
    "c_td_error": "errore = ricompensa appena arrivata + valore di questo passo - valore del passo prima",
    "c_only_after_cue": "prima della luce la scimmia non sa che sta per cominciare qualcosa: quei valori restano 0",
    "c_values": "valore di ogni passo (succo atteso da lì in poi), all'inizio 0",
    "l_hdr_td": "prova  errore alla luce  errore al succo",
    "c_copy": "copy() salva una copia: errors verrà sovrascritto alla prova dopo",
    "c_omission": "prova di controllo senza succo, su una copia dei valori: così non cambia quanto abbiamo imparato",
    "l_omission": "Errore al passo del succo quando il succo manca:",
    "l_p_first": "Prima prova", "l_p_learned": "Dopo l'apprendimento", "l_p_omission": "Luce, ma niente succo",
    "c_zip": "zip accoppia ogni grafico con i suoi dati e il suo titolo",
    "l_x_step": "passo", "l_cue": "luce", "l_juice": "succo",
    "d_var": "Probabilità p di ricevere la goccia -> varianza dell'esito (0 oppure 1).",
    "c_var": "p × (1 - p): massima quando p = 0,5 e nulla quando p = 0 o p = 1",
    "c_linspace": "np.linspace(0, 1, 11) dà 11 numeri equidistanti da 0 a 1: 0, 0,1, 0,2... 1",
    "l_hdr_var": "probabilità  varianza",
    "c_ncoins": "prove simulate per ogni probabilità",
    "c_alpha_coin": "α piccolo: l'aspettativa fa una media su molte prove",
    "d_mae": "Probabilità p e generatore di numeri casuali -> dimensione media dell'errore a regime.",
    "c_bernoulli": "rng.random(n) < p è «vero» con probabilità p: lo trasformiamo in 1.0 (succo) o 0.0 (niente)",
    "c_half": "scartiamo la prima metà, in cui l'aspettativa si sta ancora assestando",
    "c_rng": "generatore di numeri casuali con seed fisso",
    "c_listcomp": "una misura per ogni probabilità (la «list comprehension» è un ciclo scritto in una riga)",
    "l_hdr_sim": "probabilità  errore medio (senza segno)",
    "c_vector": "variance funziona anche su tutta la serie in un colpo solo, perché numpy fa i calcoli elemento per elemento",
    "l_t_var": "Formula p × (1 - p)", "l_t_sim": "Errore medio di un apprendista",
    "l_x_p": "probabilità del succo",
    "c_ndays": "giorni simulati",
    "c_start_price": "prezzo inventato di partenza",
    "c_alpha_price": "tasso di apprendimento dell'apprendista",
    "c_threshold": "una variazione di più di mezzo punto rispetto al previsto è una «sorpresa»",
    "d_random": "Seed -> 250 variazioni giornaliere a caso (media 0, scarto tipico 1).",
    "c_normal": "normal(0, 1, n): n numeri a caso a campana, centrati su 0; i giorni non dipendono l'uno dall'altro",
    "d_count": "Variazioni giornaliere -> (sorprese positive, sorprese negative, lista degli errori).",
    "c_sum_if": "somma 1 per ogni errore che supera la soglia",
    "c_full": "np.full: 250 volte lo stesso numero, una salita regolare e prevedibile",
    "l_random": "Passeggiata casuale", "l_steady": "Salita regolare",
    "l_pos": "sorprese positive", "l_neg": "negative",
    "c_green": "(random_walk > 0) è una serie di vero/falso; sum() conta i «vero»",
    "l_green": "Giorni di variazione positiva:", "l_of": "su",
    "c_corr": "correlazione tra la variazione di un giorno e quella del giorno dopo (vicina a 0 = nessun legame)",
    "l_corr": "Correlazione tra giorni consecutivi:",
    "c_seeds": "cinque seed diversi: il risultato cambia di poco?",
    "c_cumsum": "cumsum somma le variazioni una dopo l'altra: è il prezzo giorno per giorno",
    "l_invented": "prezzi inventati", "l_x_day": "giorno", "l_y_price": "prezzo",
    "c_ylim": "stesso intervallo verticale per tutti gli errori",
}

if __name__ == "__main__":
    dopamine_core.build(L, OUT)
