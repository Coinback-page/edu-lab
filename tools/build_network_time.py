"""Build and execute the Italian notebook for the Edu article 'Che ore sono in una rete cripto?' (orologi, mediana, ordine).

Usage: python tools/build_network_time.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the Italian text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "it/reti/01-tempo-nelle-reti-python.ipynb"
ART = f"https://coinback.page/it/blog/edu/tempo-nelle-reti-cripto/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

L = {
    "lang": "it",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 su 55"],

    # ---------------------------------------------------------------- markdown
    "md_intro": f"""
# Che ore sono in una rete? Orologi, mediana e ordine: il laboratorio

Questo è il laboratorio dell'articolo **[«Che ore sono in una rete cripto?»]({ART})** di CoinBack Edu.
L'articolo spiega perché una rete non ha bisogno di sapere *che ora è*, ma di mettersi d'accordo su *che cosa viene prima*, e racconta la mediana dei tempi di Hedera e l'idea di Lamport del 1978.
Qui non ripetiamo le spiegazioni: **le mettiamo alla prova con piccole simulazioni**, con numeri nuovi, e il lavoro lo fa il computer.

Una piccola mappa dei termini (li ritroverai definiti man mano):

- **deriva** (in inglese *drift*): un orologio che va un po' troppo veloce o troppo piano. Si misura in **ppm** (*parti per milione*): 1 ppm significa 1 secondo di errore ogni milione di secondi;
- **scarto** (*offset*): di quanto un orologio è avanti o indietro rispetto all'ora vera, in un dato momento;
- **mediana**: il valore che sta in mezzo quando metti i numeri in fila dal più piccolo al più grande;
- **orologio logico**: un semplice contatore che non misura il tempo, ma conta *eventi* e rispetta l'ordine prima/dopo.

Faremo quattro esperimenti:

1. cinque orologi che nessuno corregge, e di quanto si allontanano in un giorno;
2. come due computer, scambiandosi messaggi che viaggiano a velocità imprevedibile, stimano di quanto i loro orologi differiscono;
3. perché la **mediana** regge a qualche orologio sbagliato o bugiardo e la media no;
4. come si mette in ordine una conversazione **senza usare orologi**, con gli orologi logici di Lamport.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi numero, non rompi niente.
""",
    "md_s0": """
## 0. Preparazione

Importiamo due librerie: **numpy** (calcoli su elenchi di numeri) e **matplotlib** (grafici). Il **seme** (*seed*) fa sì che i numeri «a caso» siano sempre gli stessi: chi rilancia il notebook vede gli stessi risultati.
""",
    "md_s1": """
## 1. Gli orologi di una rete non vanno d'accordo

Ogni computer ha un orologio a cristallo, e nessun cristallo è perfetto. Per ogni orologio ci interessano due numeri:

- lo **scarto** iniziale: di quanti secondi è avanti o indietro all'inizio;
- la **deriva**: ogni milione di secondi veri, un orologio con +20 ppm ne segna 1 000 020. In un giorno guadagna circa 1,7 secondi.

Simuliamo cinque orologi con scarti e derive scelti a caso (ma sempre gli stessi, grazie al seme) e guardiamo come si allontanano in 24 ore. L'**errore** di un orologio è quanto segna meno l'ora vera; lo **scarto massimo tra orologi** (in inglese *spread*) è la differenza tra il più avanti e il più indietro.
""",
    "md_s1b": """
Nessuno ha toccato gli orologi, eppure in un giorno lo scarto tra il più avanti e il più indietro è passato da meno di mezzo secondo a quasi cinque. Il grafico a destra è quasi una retta: la deriva è un errore che **si accumula**.

Quanto pesa 1 ppm? Facciamo il conto, e vediamo dopo quante ore la rete ha due orologi che differiscono di più di 3 secondi.
""",
    "md_s1c": """
Con 50 ppm un orologio sbaglia di 4,32 secondi al giorno: non è molto, ma abbastanza da far litigare due computer su chi ha pagato per primo, se si fidassero ciascuno del proprio orologio. Per questo le reti hanno bisogno di un metodo per **misurare e confrontare** gli orologi (esperimento 2) e di un modo di **non fidarsi troppo di nessuno** (esperimento 3).
""",
    "md_s2": """
## 2. Quanto è avanti il tuo orologio? Quattro timestamp e un messaggio

Come fa un computer (il *client*) a stimare di quanto il proprio orologio differisce da quello di un altro (il *server*)? Scambia con lui un messaggio e annota **quattro istanti**:

- **T1**: l'ora sul client quando parte la richiesta;
- **T2**: l'ora sul server quando la richiesta arriva;
- **T3**: l'ora sul server quando parte la risposta;
- **T4**: l'ora sul client quando la risposta arriva.

Ora, T2 − T1 mischia due cose: di quanto il server è avanti *e* il tempo di viaggio. Anche T3 − T4 le mischia, ma con il viaggio di segno opposto. Facendo la media delle due quantità, il viaggio si cancella (se andata e ritorno durano uguale) e resta lo scarto. La formula è quella del protocollo **NTP** (*Network Time Protocol*, RFC 5905, sezione 8):

- scarto stimato = ((T2 − T1) + (T3 − T4)) / 2;
- ritardo di andata e ritorno = (T4 − T1) − (T3 − T2): il tempo totale meno il tempo che il server ha impiegato a rispondere.

Simuliamo 200 scambi in cui il server è davanti al client di 0,250 secondi esatti, e i viaggi di andata e ritorno durano tempi casuali diversi tra loro (da 10 a 150 millisecondi).
""",
    "md_s2b": """
La stima è spesso vicina a 0,250 ma mai perfetta: sbaglia di quanto l'andata e il ritorno sono diversi (metà della differenza). Per questo l'errore non supera mai **metà del ritardo di andata e ritorno**, e i punti del grafico stanno dentro il «cuneo» rosso. Ne segue che gli scambi con un ritardo piccolo sono i più affidabili: lo scambio più veloce ha sbagliato di 2,6 ms, il primo di 14,4 ms.

Fare la media di tanti scambi funziona (qui l'errore medio è di soli 0,3 ms), perché i ritardi casuali sono «giusti» in media. E se la strada di ritorno fosse sempre più lenta di quella di andata, per esempio di 80 millisecondi in più? Proviamo.
""",
    "md_s2c": """
Ora l'errore **non si cancella più**: tutte le stime sono spostate di circa −40 ms (metà degli 80 ms in più), e né la media né lo scambio più veloce lo correggono. La formula supponeva che andata e ritorno durassero in media uguale: se non è vero, nessun calcolo su questi quattro numeri lo può scoprire. È un limite vero di chi misura il tempo da dentro una rete, e una ragione in più per non fidarsi di un solo orologio.
""",
    "md_s3": """
## 3. La mediana: qualche orologio bugiardo non la sposta

Nell'articolo, Hedera decide il tempo ufficiale di un evento prendendo la **mediana** dei momenti in cui i computer della rete dicono di averlo ricevuto; la documentazione di Hedera dice che anche se alcuni orologi sono sbagliati, o alcuni nodi dichiarano tempi molto lontani, il tempo di consenso non ne risente in modo significativo. Qui lo vediamo con i numeri, in una versione molto semplificata (la rete vera ha un algoritmo di consenso che qui non simuliamo). Anche la soglia è diversa: la documentazione di Hedera chiede che più di due terzi dei nodi siano onesti e con orologi affidabili, mentre qui, guardando solo la mediana, il limite che troveremo è «meno della metà».

Sette computer registrano l'istante in cui hanno ricevuto lo stesso evento. Quelli onesti sbagliano di pochi centesimi di secondo. Poi facciamo mentire (o guastare) 0, 1, 2, … 6 computer, tutti dalla stessa parte, di **un'ora** (3600 secondi), ed è il caso peggiore per la mediana. Confrontiamo l'errore della **media** (somma divisa per quanti sono) con quello della **mediana**.
""",
    "md_s3b": """
Fino a 3 orologi bugiardi su 7 la mediana sbaglia di pochi centesimi di secondo (l'errore degli onesti), mentre la media è già sbagliata di oltre 1500 secondi. Al quarto bugiardo, cioè quando i bugiardi sono la **maggioranza**, anche la mediana va a finire dalla loro parte: sbaglia di 3599,963 secondi. La regola è semplice: **la mediana resta tra due valori onesti finché i bugiardi sono meno della metà**.

Bitcoin usa la mediana in un altro modo, per i timestamp dei blocchi. Secondo il Bitcoin Wiki (la pagina *Block timestamp*, citata nell'articolo), il timestamp di un blocco è valido se è maggiore della **mediana dei timestamp degli 11 blocchi precedenti**. Per non confondere le cose: qui il timestamp è scritto dal minatore che crea il blocco, e la mediana dà un limite sotto il quale i timestamp dei nuovi blocchi non possono scendere. Simuliamo una catena di 30 blocchi, uno ogni 10 minuti circa, con un po' di «rumore» (i timestamp reali non sono precisi). Poi alteriamo, nella finestra degli ultimi 11, i timestamp di 0, 1, … 6 blocchi, portandoli avanti di due ore.
""",
    "md_s3c": """
Con un massimo di 5 timestamp truccati su 11 la mediana si sposta (i truccati prendono i posti alti della graduatoria e la mediana scivola un po' verso l'alto), ma resta **dentro l'intervallo dei timestamp onesti**. Con 6, la maggioranza, esce da quell'intervallo. È lo stesso schema di prima, con un'altra misura.

Nelle ultime tre righe si vede la regola vera e propria: un nuovo blocco con timestamp uguale o inferiore alla mediana è rifiutato, solo uno **strettamente maggiore** passa. Il Bitcoin Wiki precisa che i timestamp dei blocchi non sono esatti e non devono esserlo: bastano a dare l'ordine, con una precisione di un'ora o due.
""",
    "md_s4": """
## 4. Mettere in ordine senza orologi: Lamport

L'articolo ricorda che nel 1978 Leslie Lamport ha mostrato che in un sistema distribuito non c'è un solo tempo per tutti, ma una relazione «**è successo prima di**». Qui la costruiamo su una conversazione inventata tra tre computer. Le regole di Lamport per l'**orologio logico** sono due, e ogni computer ha un contatore che parte da 0:

- per ogni evento (anche uno solo «interno», come fare un conto) il computer aumenta il suo contatore di 1;
- quando un computer spedisce un messaggio, ci allega il suo contatore; chi lo riceve porta il proprio contatore a **uno più del maggiore** tra il suo e quello del messaggio.

Un evento *a* è «**prima di**» *b* se sono sullo stesso computer e *a* viene prima, oppure se *a* è l'invio di un messaggio e *b* la sua ricezione, oppure per una catena di queste due cose. Due eventi senza nessuna catena che li colleghi sono **concorrenti**: nessuno dei due può aver influenzato l'altro.

Qui sotto ci sono 11 eventi, scritti nell'ordine in cui sono realmente accaduti; li numeriamo con le regole di Lamport e controlliamo che rispettino la catena.
""",
    "md_s4b": """
Il controllo dà `True`: se *x* è prima di *y*, il numero di *x* è sempre minore di quello di *y*. Il contrario però **non** vale: ci sono eventi concorrenti (19 coppie su 55) e per alcuni di essi i numeri sono comunque diversi, perché i contatori contano e basta. Quindi i numeri di Lamport da soli non bastano a riconoscere i concorrenti: servono a dare un ordine, non a dire chi è collegato a chi.

Ora mettiamo gli orologi veri nel racconto. Supponiamo che ogni evento accada a un secondo dall'altro, ma che gli orologi dei tre computer siano fuori sincronia: il secondo di 5 secondi indietro, il terzo di 2 avanti.
""",
    "md_s4c": """
Per l'orologio da parete, il messaggio **m1 è arrivato 3 secondi prima di partire**, e anche m3 arriva «prima» di partire. I numeri di Lamport invece mettono sempre la ricezione dopo l'invio, come nel racconto dell'articolo («se io ti scrivo e tu rispondi, la risposta viene dopo il messaggio, qualunque cosa dicano i nostri orologi»).

Ordinando per numero di Lamport, e a parità per computer, si ottiene un **ordine totale** su cui tutti i computer possono accordarsi senza orologio: gli eventi concorrenti vengono messi in fila in modo arbitrario ma uguale per tutti, e quelli collegati restano nell'ordine giusto. Disegniamo la conversazione: una linea per computer, le frecce rosse sono i messaggi, e accanto a ogni evento il suo numero di Lamport.
""",
    "md_s4d": """
### Che cosa portarsi a casa

| Domanda | Strumento | Che cosa abbiamo visto |
|---|---|---|
| Gli orologi di una rete restano d'accordo da soli? | deriva e scarto | no: l'errore si accumula (esperimento 1) |
| Come si stima la differenza tra due orologi? | quattro timestamp (NTP) | il ritardo di rete limita la precisione, la strada asimmetrica la rovina (esperimento 2) |
| Come ci si protegge da orologi sbagliati? | la mediana | regge finché i bugiardi sono meno della metà (esperimento 3) |
| Come si ordina senza orologi? | orologio logico di Lamport | l'ordine «prima/dopo» si può avere senza ora (esperimento 4) |

### Prova tu

- Nell'esperimento 1 metti `N_CLOCKS = 20`: lo scarto tra orologi cresce o resta simile?
- Nell'esperimento 2 cambia `EXTRA_BACK_DELAY` in `0.0`: l'errore sparisce?
- Nell'esperimento 3 cambia `LIE` in `10.0` (dieci secondi): con 4 bugiardi di quanto sbaglia la mediana?
- Nell'esperimento 4 cambia `WALL_OFFSETS`: quali messaggi sembrano arrivare prima di partire? E i numeri di Lamport cambiano?
""",
    "md_end": f"""
## Per andare avanti

- La spiegazione completa (la coda alla posta, la blockchain come orologio, il DAG di Hedera e il tempo di consenso) è nell'**[articolo]({ART})**.
- Tutte le puntate di Edu: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Tutti i dati di questo notebook sono simulati, con semi fissi. Fonti: formule dei quattro timestamp, RFC 5905, «Network Time Protocol Version 4» (IETF, 2010), sezione 8; Leslie Lamport, «Time, Clocks, and the Ordering of Events in a Distributed System», Communications of the ACM 21(7), 1978; Bitcoin Wiki, pagina «Block timestamp» (mediana degli 11 blocchi precedenti); documentazione di Hedera, «Hashgraph consensus algorithms» (tempo di consenso come mediana dei tempi di ricezione).*
""",

    # ---------------------------------------------------------------- code strings
    "c_seed": "il seme: stessi numeri «a caso» a ogni esecuzione",
    "c_sph": "secondi in un'ora",
    "c_ppm": "1 ppm = 1 parte per milione = 0,000001",
    "c_nclocks": "quanti orologi simuliamo",
    "d_clock_reading": "Ora vera (secondi) -> ora segnata da un orologio con scarto e deriva dati.",
    "c_clock_reading": "un orologio con deriva +20 ppm segna 1,000020 secondi ogni secondo vero; lo scarto è l'errore che aveva già a tempo zero",
    "c_rng": "generatore di numeri casuali: il seme + 1 lo rende indipendente dagli altri esperimenti",
    "c_offsets": "scarto iniziale di ogni orologio: un numero a caso tra -0,5 e +0,5 secondi",
    "c_drifts": "deriva di ogni orologio: un numero a caso tra -50 e +50 ppm",
    "c_time_axis": "un campione ogni 15 minuti (4 per ora), da 0 a 24 ore, in secondi",
    "c_errors": "una riga per orologio: quanto segna meno l'ora vera (zip affianca scarto e deriva dello stesso orologio)",
    "c_spread": "per ogni istante: l'orologio più avanti meno quello più indietro (axis=0 = confronto tra le righe)",
    "l_clock": "Orologio", "l_offset": "scarto", "l_drift": "deriva", "l_after": "dopo", "l_hours": "ore",
    "l_spread": "scarto tra orologi",
    "l_x_hours": "ore trascorse", "l_y_error": "errore dell'orologio (s)", "l_t_errors": "Errore di ogni orologio",
    "l_y_spread": "più avanti - più indietro (s)", "l_t_spread": "Scarto massimo tra orologi",
    "c_perday": "1 ppm = 1 secondo ogni milione di secondi, quindi in un giorno (86 400 secondi)",
    "l_s_per_day": "secondi al giorno",
    "c_threshold": "la soglia: due orologi che differiscono di più di 3 secondi",
    "c_over": "elenco di vero/falso: per ogni istante, lo scarto supera la soglia?",
    "c_argmax": "argmax su vero/falso dà la posizione del primo «vero»",
    "l_over_1": "Lo scarto tra il primo e l'ultimo orologio supera", "l_over_2": "dopo", "l_never": "Lo scarto non supera mai",

    "c_true_offset": "il server è avanti di 0,250 secondi: è la cosa che il client vuole scoprire",
    "c_delays": "il viaggio di un messaggio dura tra 10 e 150 millisecondi (in secondi)",
    "c_processing": "il server ci mette 2 millisecondi a rispondere",
    "c_start": "un'ora qualsiasi segnata dall'orologio del client alla partenza",
    "d_exchange": "Una richiesta e una risposta -> i quattro istanti (T1, T2, T3, T4).",
    "c_out": "durata del viaggio di andata (client -> server), a caso",
    "c_back": "durata del viaggio di ritorno, a caso (più l'eventuale ritardo extra)",
    "c_t1": "orologio del client alla partenza",
    "c_t2": "orologio del server all'arrivo: il viaggio, più quanto il server è avanti",
    "c_t3": "orologio del server alla partenza della risposta",
    "c_t4": "orologio del client all'arrivo: solo il client, quindi nessuno scarto qui",
    "d_estimate": "I quattro istanti -> (scarto stimato, ritardo di andata e ritorno), in secondi.",
    "c_offset_formula": "la media dei due scarti «sporchi di viaggio»: il viaggio si cancella se andata = ritorno",
    "c_delay_formula": "tempo totale meno il tempo passato dentro il server",
    "c_nex": "numero di scambi simulati",
    "c_results": "una coppia (scarto stimato, ritardo) per ogni scambio",
    "c_estimates": "da elenco di coppie a due vettori numpy: le stime e i ritardi",
    "c_error": "errore = stima meno valore vero; in numpy la sottrazione è fatta su tutti i valori insieme",
    "l_header_ntp": "n.  scarto stimato (s)  ritardo (s)  errore (ms)",
    "c_bound": "controllo: l'errore sta sempre entro ± metà del ritardo?",
    "l_bound": "Errore sempre entro metà del ritardo?",
    "c_tol": "la piccola tolleranza evita falsi «no» per gli arrotondamenti dei decimali",
    "c_argmin": "posizione dello scambio con il ritardo più piccolo",
    "l_mean": "Errore medio di tutti gli scambi:",
    "l_single": "Errore del primo scambio:",
    "l_best": "Errore dello scambio più veloce (ritardo",
    "l_worst": "Errore peggiore:",
    "c_grid": "una griglia di valori per disegnare le due linee del cuneo",
    "c_envelope": "il limite teorico: errore = ± ritardo / 2 (×1000 per i millisecondi, /2 = ×500)",
    "l_x_delay": "ritardo di andata e ritorno (ms)", "l_y_error_ms": "errore della stima (ms)",
    "l_t_ntp": "Più il viaggio è lento, più la stima è incerta",
    "c_extra": "la strada di ritorno è sempre 80 millisecondi più lenta",
    "c_biased": "stessi scambi di prima, ma con il ritorno sempre più lento",
    "c_expected": "l'errore atteso: metà della differenza tra andata e ritorno, con segno meno",
    "l_b_expected": "Errore previsto:", "l_b_mean": "Errore medio:", "l_b_best": "Errore dello scambio più veloce:",

    "c_rows": "quante righe della tabella mostriamo",
    "c_maxbad": "al massimo 6 blocchi truccati (si provano da 0 a 6)",
    "c_noise_block": "rumore massimo di un timestamp onesto: ±120 secondi",
    "c_faultrange": "da 0 a 6 bugiardi: range(7) dà 0, 1, … 6",
    "c_nnodes": "sette computer nella rete",
    "c_event_time": "l'istante vero in cui arriva l'evento (secondi)",
    "c_noise": "gli onesti sbagliano di 50 millisecondi circa (deviazione standard)",
    "c_lie": "di quanto mentono i bugiardi: un'ora",
    "c_honest_noise": "l'errore di ogni computer, uguale in tutte le prove (rng.normal: valori a campana)",
    "l_header_median": "bugiardi  errore della MEDIA (s)  errore della MEDIANA (s)",
    "c_reported": "il tempo dichiarato da ciascun computer: vero + piccolo errore",
    "c_faulty": "i primi «faulty» computer mentono tutti dalla stessa parte (il caso peggiore)",
    "c_median": "np.median: il valore in mezzo dopo aver messo i numeri in fila",
    "c_semilogy": "scala logaritmica sull'asse verticale: così si vedono sia gli errori minuscoli sia quelli enormi",
    "l_mean_name": "media", "l_median_name": "mediana",
    "c_half": "oltre questa linea i bugiardi sono la maggioranza (4 su 7)",
    "l_x_faulty": "computer bugiardi su 7", "l_y_abs_error": "errore assoluto (s, scala logaritmica)",
    "l_t_median": "Media e mediana con orologi bugiardi",

    "c_interval": "un blocco ogni 600 secondi (10 minuti), in media",
    "c_window": "la finestra della regola di Bitcoin: gli ultimi 11 blocchi",
    "c_nblocks": "blocchi della catena simulata",
    "c_two_hours": "di quanto i blocchi truccati sono portati avanti: due ore (7200 secondi)",
    "d_mtp": "Elenco di timestamp -> mediana degli ultimi 11 (la «mediana del passato»).",
    "c_mtp": "timestamps[-11:] = gli ultimi 11; np.median ne prende il valore in mezzo",
    "c_chain": "un blocco ogni 10 minuti, con un po' di rumore (da -120 a +120 secondi): i timestamp reali non sono precisi",
    "l_clean_mtp": "Mediana della catena onesta (s):",
    "l_header_mtp": "truccati  mediana (s)  spostamento (s)  dentro l'intervallo onesto?",
    "c_wstart": "dove comincia la finestra degli ultimi 11 blocchi",
    "c_copy": "copia della catena onesta: così ogni prova parte da zero",
    "c_bad": "il blocco truccato segna due ore in più",
    "c_inside": "la mediana è tra il valore più piccolo e il più grande dei timestamp onesti?",
    "l_candidate": "Nuovo blocco con timestamp",
    "c_strict": "la regola: valido solo se STRETTAMENTE maggiore della mediana",

    "l_procs": '"Anna", "Bruno", "Carla"',
    "c_procs": "i tre computer (o persone) della conversazione",
    "c_events": "ogni evento: (nome, chi lo fa, tipo, messaggio). Sono nell'ordine in cui accadono davvero",
    "d_lamport": "Elenco di eventi -> numero di Lamport di ogni evento.",
    "c_counters": "un contatore per computer, tutti a 0",
    "c_sent": "per ogni messaggio, il contatore con cui è partito",
    "c_rule_receive": "ricezione: uno più del maggiore tra il mio contatore e quello allegato al messaggio",
    "c_rule_local": "ogni altro evento: il contatore sale di 1",
    "c_attach": "alla spedizione il messaggio porta con sé il contatore",
    "d_past": "Elenco di eventi -> per ognuno, l'insieme degli eventi che lo precedono davvero («prima di»).",
    "c_past": "evento -> insieme degli eventi che lo precedono",
    "c_last_on": "l'ultimo evento visto su ciascun computer",
    "c_send_of": "l'evento di invio di ciascun messaggio",
    "c_prev": "primo collegamento: l'evento precedente sullo stesso computer (con tutto il suo passato)",
    "c_recv_link": "secondo collegamento: l'invio del messaggio che si sta ricevendo (con tutto il suo passato)",
    "c_causal_pairs": "tutte le coppie (x, y) con x prima di y",
    "c_concurrent": "coppie senza nessun collegamento in nessuna direzione: eventi concorrenti",
    "l_header_lamport": "evento  computer  tipo      Lamport",
    "l_causal_ok": "Se x è prima di y, il numero di x è minore?",
    "c_all": "all() è vero solo se il controllo vale per ogni coppia",
    "l_n_concurrent": "Coppie di eventi concorrenti:", "l_of": "su",
    "c_example_conc": "un esempio di coppia concorrente con numeri diversi (next prende il primo che soddisfa la condizione)",
    "l_example_1": "Esempio:", "l_example_2": "e", "l_example_3": "sono concorrenti, ma i numeri sono diversi",

    "c_wall_offsets": "scarto di ogni orologio da parete: Anna esatta, Bruno 5 secondi indietro, Carla 2 secondi avanti",
    "c_true_time": "ogni evento accade un secondo dopo il precedente (1, 2, 3, ...)",
    "c_pairs": "i tre messaggi: (nome, evento di invio, evento di ricezione)",
    "l_header_wall": "messaggio  ora di invio  ora di ricezione  ricezione prima dell'invio?  Lamport",
    "c_flag": "per l'orologio da parete la ricezione è prima dell'invio?",
    "c_total_order": "ordine totale: per numero di Lamport e, a parità, per computer (l'indice nell'evento)",
    "l_order": "Ordine concordato:",

    "c_position": "posizione di ogni evento nel disegno: (istante vero, riga del computer)",
    "c_lines": "una linea orizzontale per computer",
    "c_arrows": "una freccia dall'invio alla ricezione",
    "c_label": "nome dell'evento e numero di Lamport, sopra il punto",
    "l_x_true": "tempo vero (un evento al secondo)", "l_t_lamport": "Conversazione tra tre computer e numeri di Lamport",
}

if __name__ == "__main__":
    nt_core.build(L, OUT)
