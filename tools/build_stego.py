"""Build and execute the Italian notebook for 'Crittografia, parte 2' (steganografia).

Usage: python tools/build_stego.py [repo-root]
Code cells and the executor live in tools/stego_engine.py; this file holds the Italian texts.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/it/blog/edu/crittografia-parte-2/?{UTM}"
ART3 = f"https://coinback.page/it/blog/edu/crittografia-parte-3/?{UTM}"
SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/"
NB1 = NB + "01-cifrario-di-cesare-python.ipynb"
NB5 = NB + "05-cifrario-di-vernam-python.ipynb"

LINES = [
    "Passeggiando ieri sera lungo il fiume ho pensato a te.",
    "Oggi il cielo è limpido e l'aria profuma di pane caldo.",
    "Ricordi la panchina vicino alla fontana? Ci sono tornato.",
    "Tra i platani il vento d'autunno faceva un rumore buffo.",
    "Ora che ci penso, mi manca la nostra abitudine del caffè.",
]

IDS = {
    "BITS_PER_BYTE": "BIT_PER_BYTE",
    "WIDTH": "LARGHEZZA",
    "HEIGHT": "ALTEZZA",
    "SUN_X": "SOLE_X",
    "SUN_Y": "SOLE_Y",
    "SUN_R": "SOLE_RAGGIO",
    "LENGTH_BYTES": "BYTE_LUNGHEZZA",
    "JPEG_QUALITY": "QUALITA_JPEG",
    "ZOOM_ROWS": "RIGHE_INGRANDITE",
    "SEED": "SEME",
    "BYTE_VALUES": "VALORI_DEL_BYTE",
    "LINES": "RIGHE", "hide_acr": "nascondi_acrostico", "secret": "segreto", "lines": "righe", "used": "usate",
    "letter": "lettera", "cands": "candidate", "read_acr": "leggi_acrostico", "text": "testo",
    "ACR_SECRET": "PAROLA_SEGRETA", "note": "biglietto", "acr_words": "parole_biglietto",
    "ZERO": "ZERO", "ONE": "UNO", "text_to_bits": "testo_in_bit", "bits_to_text": "bit_in_testo",
    "bits": "sequenza", "bit": "cifra", "data": "dati", "hide_inv": "nascondi_invisibile", "invisible": "invisibili",
    "first": "prima", "space": "spazio", "rest": "resto", "cover": "copertina", "reveal_inv": "leggi_invisibile",
    "COVER": "COPERTINA", "ZW_SECRET": "SEGRETO_INVISIBILE", "stego_text": "con_segreto",
    "extra_chars": "caratteri_in_piu", "shown": "visibile", "suspects": "sospetti",
    "red": "rosso", "green": "verde", "blue": "blu", "original": "originale", "sun": "sole",
    "CLEAR_LSB": "AZZERA_ULTIMO_BIT", "HEADER_BITS": "BIT_INTESTAZIONE", "hide_img": "nascondi_in_immagine",
    "pixels": "pixel", "payload": "carico", "flat": "in_fila", "reveal_img": "leggi_da_immagine",
    "length": "lunghezza", "end": "fine", "IMG_SECRET": "MESSAGGIO", "stego": "con_messaggio",
    "difference": "differenza", "max_diff": "differenza_massima", "changed": "valori_cambiati",
    "total": "valori_totali", "payload_bits": "bit_messaggio", "through": "passa_per", "fmt": "formato",
    "options": "opzioni", "buffer": "memoria", "png_back": "da_png", "jpg_back": "da_jpeg", "wrong": "bit_sbagliati",
    "lsb_plane": "piano_ultimo_bit", "roughness": "irregolarita", "row": "riga", "values": "valori",
    "rough_orig": "irreg_originale", "rough_stego": "irreg_con_messaggio",
    "normalize": "normalizza", "decomposed": "scomposto", "ORD_A": "ORD_A",
    "letter_to_number": "lettera_in_numero", "number_to_letter": "numero_in_lettera", "caesar": "cesare",
    "shift": "spostamento", "SHIFT": "SPOSTAMENTO", "CAE_MESSAGE": "MESSAGGIO_CESARE", "clean": "pulito",
    "encrypted": "cifrato", "stego2": "con_cifrato", "found": "trovato", "LONG_TEXT": "TESTO_LUNGO",
    "ones_per_bit": "uni_per_bit", "plain": "in_chiaro", "caesar_bytes": "byte_cesare", "rng": "generatore",
    "key": "chiave", "xor_bytes": "byte_xor", "fractions": "quote", "name": "nome",
}

TEXTS = {
    "c_bits_per_byte": "un byte = 8 bit (8 cifre binarie, ognuna 0 o 1)",
    "c_sun_const": "posizione del centro del sole (x, y, da 0 a 1) e suo raggio",
    "c_length_bytes": "quanti byte usiamo per scrivere la lunghezza del messaggio",
    "c_jpeg_quality": "qualità JPEG da 1 a 100: 95 è molto alta, quasi senza perdite visibili",
    "c_zoom_rows": "quante righe in alto guardiamo",
    "c_byte_values": "un byte può valere da 0 a 255: sono 256 valori",
    "c_acr_bank": "righe di una lettera inventata a un amico: ognuna comincia con una lettera diversa",
    "acr_lines": "\n".join(f'    "{l}",' for l in LINES),
    "d_hide_acr": "Parola segreta + righe di testo → lettera in cui le iniziali delle righe formano la parola.",
    "c_used": "le righe scelte, nell'ordine",
    "c_candidates": "righe che cominciano con la lettera cercata e non sono già state usate (riga[0] è la prima lettera)",
    "e_no_line": "Manca una riga che cominci con la lettera",
    "c_first": "prendiamo la prima riga disponibile",
    "c_join": "\"\\n\" è l'a capo: le righe vanno una sotto l'altra",
    "d_read_acr": "Lettera → la prima lettera di ogni riga, di seguito.",
    "c_read_acr": "splitlines() separa il testo riga per riga; strip() toglie gli spazi, così saltiamo le righe vuote",
    "acr_secret": "PORTO",
    "o_read": "Iniziali delle righe:",
    "o_stats1": "La lettera ha", "o_stats2": "parole e nasconde", "o_stats3": "lettere.",

    "c_zero": "spazio a larghezza zero (U+200B): c'è, ma sullo schermo non occupa posto. Sarà il bit 0",
    "c_one": "non-joiner a larghezza zero (U+200C): anche questo non si vede. Sarà il bit 1",
    "d_text_to_bits": "Testo → stringa di 0 e 1 (8 cifre per ogni byte).",
    "c_text_to_bits": "encode(\"utf-8\") trasforma il testo in byte (numeri da 0 a 255); format(byte, \"08b\") scrive ogni byte in binario con 8 cifre",
    "d_bits_to_text": "Stringa di 0 e 1 → testo (il contrario di testo_in_bit).",
    "c_bits_to_text": "le cifre si leggono a gruppi di 8 (range con passo 8); int(gruppo, 2) trasforma un gruppo binario in un numero; bytes(...) rimette insieme i byte",
    "d_hide_inv": "Frase di copertina + segreto → la frase con il segreto nascosto dopo la prima parola.",
    "c_invisible": "ogni cifra del segreto diventa un carattere invisibile: 1 → UNO, 0 → ZERO",
    "c_partition": "partition(\" \") divide al primo spazio: prima parola, lo spazio, il resto della frase",
    "d_reveal_inv": "Frase con caratteri invisibili → segreto.",
    "c_reveal_inv": "si tengono solo i due caratteri invisibili (gli altri non contano) e ognuno torna a essere una cifra",
    "bits_demo": "Ok",
    "c_bits_demo": "ogni lettera è un byte, cioè 8 cifre: \"O\" = 01001111",
    "zw_cover": "Ci vediamo domani alle cinque davanti alla biblioteca.",
    "zw_secret": "ore sei",
    "o_cover": "Copertina:   ", "o_stego": "Con segreto: ",
    "o_equal": "Le due frasi sono uguali per Python?",
    "c_equal": "== confronta carattere per carattere, e gli invisibili contano",
    "o_len_cover": "Lunghezza della copertina:   ", "o_len_stego": "Lunghezza con il segreto:    ",
    "o_extra": "Caratteri in più:", "o_extra2": "= 8 per ognuno dei", "o_extra3": "byte del segreto",
    "o_revealed": "Segreto letto:",
    "c_show": "per vedere gli invisibili li sostituiamo con segni visibili",
    "c_category": "la categoria Unicode \"Cf\" (formato) raccoglie i caratteri che non si vedono: una riga di codice basta a scovarli",
    "o_suspects": "Caratteri invisibili trovati:",
    "c_name": "%04X scrive il codice Unicode in esadecimale; unicodedata.name ne dà il nome",

    "c_size": "larghezza e altezza in pixel (i puntini dell'immagine): una miniatura, così i conti restano piccoli",
    "c_meshgrid": "meshgrid crea due tabelle con la posizione di ogni pixel: x (orizzontale) e y (verticale), entrambe da 0 a 1",
    "c_channels": "ogni colore è un numero da 0 a 255; qui cambia piano piano da un pixel all'altro, come in un cielo al tramonto",
    "c_stack": "stack mette i tre colori uno sull'altro: tabella altezza × larghezza × 3 (rosso, verde, blu); astype(np.uint8) li fa diventare interi da 0 a 255",
    "c_sun": "un disco giallo: la maschera è vera dove il pixel sta dentro il cerchio",
    "o_shape": "Forma:", "o_shape2": "(altezza, larghezza, colori)",
    "o_dtype": "Tipo di numeri:", "o_range": "valori da",
    "o_first": "Primo pixel (rosso, verde, blu):",
    "c_first_pixel": "tre numeri da 0 a 255",
    "o_binary": "Rosso del primo pixel in binario:",
    "c_binary": "l'ultima cifra a destra è l'ultimo bit: pesa 1 su 255, cambiarlo è come spostare il colore di un'unità",

    "c_clear": "in binario: sette 1 e uno 0 in fondo; con & si azzera l'ultimo bit e si lasciano intatti gli altri sette",
    "c_header": "i primi 16 bit dicono quanti byte è lungo il messaggio",
    "d_hide_img": "Immagine (tabella di pixel) + messaggio → nuova immagine con il messaggio nell'ultimo bit dei valori.",
    "c_payload": "2 byte con la lunghezza (to_bytes), poi i byte del messaggio",
    "c_unpack": "frombuffer guarda i byte come una tabella di numeri; unpackbits spacchetta ogni byte in 8 valori 0/1",
    "c_flatten": "flatten() mette tutti i valori in fila (rosso, verde, blu del primo pixel, poi del secondo...) e ne fa una copia: l'originale non cambia",
    "e_too_long": "Messaggio troppo lungo per questa immagine",
    "c_write": "& azzera l'ultimo bit, | ci mette il bit del messaggio: cambiano solo i primi valori, uno per ogni bit",
    "d_reveal_img": "Immagine con messaggio → messaggio nascosto.",
    "c_read_header": "& 1 tiene solo l'ultimo bit; packbits rimette in fila 8 bit alla volta in un byte: così ritroviamo la lunghezza",
    "c_read_message": "gli ultimi bit dei valori successivi: sono quelli del messaggio",
    "img_secret": "Appuntamento al vecchio mulino, ore sei.",
    "c_astype_int": "astype(int): coi numeri da 0 a 255 \"0 - 1\" farebbe 255 (si ricomincia da capo); come interi la differenza è giusta",
    "o_secret": "Messaggio:", "o_bits": "Bit da nascondere:",
    "o_max": "Differenza massima tra un valore e il suo originale:",
    "o_changed": "Valori cambiati:", "o_of": "su",
    "o_capacity": "Capacità dell'immagine, circa:", "o_bytes": "byte",
    "o_recovered": "Messaggio ritrovato:",
    "c_plot": "tre riquadri: l'originale, l'immagine con il messaggio e la differenza tra le due",
    "t_original": "Originale", "t_stego": "Con il messaggio", "t_diff": "Differenza (bianco = cambiato)",
    "c_no_ticks": "niente numeri sugli assi: lasciamo solo la cornice",
    "c_red_only": "[:6, :, 0] = le prime 6 righe, tutte le colonne, solo il canale rosso (il numero 0)",
    "c_diff_plot": "max(axis=2) prende il cambiamento maggiore tra i tre colori; × 255 lo rende bianco",

    "d_through": "Immagine → salvata in memoria nel formato scelto e poi riletta (come se la mandassi a qualcuno).",
    "c_buffer": "un finto file in memoria",
    "c_seek": "riporta il finto file all'inizio, per poterlo rileggere",
    "o_png": "Dopo il salvataggio in PNG il messaggio si legge ancora?",
    "c_jpg_compare": "confrontiamo gli ultimi bit dei primi valori, quelli del messaggio: != dà vero dove sono diversi, sum li conta",
    "o_jpg1": "Dopo il JPEG, bit del messaggio cambiati:", "o_jpg2": "su", "o_jpg3": "",

    "d_lsb_plane": "Immagine → immagine in cui ogni valore è 0 (ultimo bit 0) o 255 (ultimo bit 1): si vede solo l'ultimo bit.",
    "c_lsb_plane": "& 1 tiene solo l'ultimo bit; × 255 lo rende nero o bianco",
    "d_roughness": "Riga di pixel → quota di pixel il cui ultimo bit è diverso da quello del pixel prima (0 = ordinato, 0,5 = come il caso).",
    "c_row_lsb": "l'ultimo bit di ogni valore della riga: una tabella pixel × 3 colori",
    "c_neighbours": "confronta ogni pixel con il precedente, colore per colore (!= dà vero o falso); mean è la quota di \"vero\"",
    "o_head": "  riga   originale   con il messaggio",
    "c_zoom": "ingrandiamo le prime 6 righe, dove sta il messaggio",
    "t_plane_orig": "Ultimo bit del rosso, originale (prime 6 righe)", "t_plane_stego": "Ultimo bit del rosso, con il messaggio (prime 6 righe)",

    "d_normalize": "Testo → solo lettere A-Z maiuscole, senza accenti, spazi o punteggiatura.",
    "c_nfd": "NFD separa la lettera dal suo accento (\"è\" diventa \"e\" + accento)",
    "c_keep": "teniamo solo le lettere tra A e Z: l'accento sparisce insieme a spazi e punteggiatura",
    "c_ord_a": "in Unicode ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. Il % 26 fa ricominciare da A dopo la Z.",
    "d_caesar": "Testo (solo A-Z) e spostamento → ogni lettera spostata di quel numero di posti.",
    "c_caesar": "per ogni lettera: numero + spostamento, poi di nuovo lettera",
    "o_shift": "spostata di",

    "c_shift": "la chiave di Cesare: di quanti posti si spostano le lettere",
    "cae_message": "Ci vediamo al vecchio ponte",
    "o_clean": "Messaggio pulito:    ", "o_encrypted": "Cifrato con Cesare:  ",
    "c_hide_encrypted": "nascondiamo il testo cifrato nella stessa immagine, con la stessa funzione",
    "o_found": "Estratto dall'immagine:",
    "c_brute": "chi lo estrae ha solo 26 spostamenti possibili: li prova tutti",
    "o_brute": "Spostamento e testo che ne esce:",

    "long_text": "Domani mattina il mercato del paese si riempirà di bancarelle: frutta, formaggi, stoffe e vecchi libri. "
                 "Passeggeremo fra i banchi senza fretta, poi ci fermeremo al bar della piazza per un caffè. "
                 "Se il tempo regge, nel pomeriggio saliremo al vecchio mulino lungo il torrente per guardare il tramonto.",
    "d_ones": "Byte → per ognuna delle 8 posizioni di bit (la prima è la più alta) la quota di byte che hanno un 1.",
    "c_unpack_rows": "unpackbits dà 8 valori 0/1 per ogni byte; reshape(-1, 8) li mette in righe da 8: una riga = un byte",
    "c_mean": "la media di ogni colonna è la quota di 1 in quella posizione",
    "c_seed": "seme fisso: a ogni esecuzione esce lo stesso risultato. Per un segreto vero si userebbe secrets, come nella parte 5",
    "c_key": "una chiave casuale lunga quanto il messaggio, come nel cifrario di Vernam",
    "c_xor": "^ è lo XOR: cifra byte per byte con la chiave",
    "o_stat_head": "Quota di 1 in ogni posizione del byte (la prima colonna è il bit più alto, l'ultima il più basso)",
    "n_plain": "testo in chiaro", "n_caesar": "cifrato con Cesare", "n_xor": "cifrato con chiave casuale",
}

MD = {}
MD["intro"] = """
# Steganografia in Python: nascondere un messaggio nel testo e in un'immagine

Questo è il laboratorio della **[parte 2 della serie sulla crittografia]({ART2})** di CoinBack Edu.
Nell'articolo ci sono la storia di Istieo e dello schiavo con il messaggio sulla testa rasata e due enigmi da risolvere guardando le immagini:
**risolvili prima lì**, qui non ci sono le loro soluzioni. In questo notebook trovi invece tre modi nuovi di nascondere un messaggio, e il lavoro lo fa il computer.

Due parole da tenere a mente (le ritroverai spiegate man mano):

- **steganografia**: nascondere *che esiste* un messaggio; la crittografia ne nasconde invece il *contenuto*;
- **copertura**: il testo o l'immagine «innocenti» in cui si nasconde il messaggio.

Faremo cinque cose:

1. nascondere una parola nelle **iniziali delle righe** di una lettera normale (un *acrostico*);
2. nascondere un messaggio in una frase usando **caratteri invisibili**, e vedere che la frase sembra identica ma non lo è;
3. nascondere un messaggio in un'**immagine**, cambiando il colore di alcuni puntini di *una sola unità* su 255;
4. vedere come **smascherare** il trucco, anche se l'occhio non vede niente;
5. **cifrare e poi nascondere** (con il cifrario di Cesare della parte 1) e capire perché la steganografia da sola non basta.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""
MD["s1"] = """
## 1. Un messaggio nelle iniziali delle righe

Il trucco più semplice non ha bisogno di computer: una lettera che sembra una lettera qualsiasi, in cui **la prima lettera di ogni riga** forma una parola. Si chiama **acrostico**.
Chi legge la lettera di fretta pensa a un saluto fra amici; chi sa dove guardare legge la parola.

Qui sotto abbiamo una piccola banca di righe e due funzioni: una che sceglie le righe giuste per la parola segreta, una che legge le iniziali.
"""
MD["s1b"] = """
La lettera si legge come una lettera: nessuno sospetterebbe. Ma c'è un prezzo: per nascondere cinque lettere servono cinque righe, cioè **una riga per ogni lettera segreta** ({acr_words} parole per cinque lettere).
Un messaggio lungo vuol dire una lettera lunghissima, e una lettera lunghissima e un po' strana insospettisce. Chi nasconde un messaggio deve sempre scegliere fra **quanto** nascondere e **quanto** farsi notare.

*Prova tu:* cambia `PAROLA_SEGRETA` con un'altra parola di cinque lettere che si possa formare con le righe della banca (per esempio con le lettere P, O, R, T), oppure aggiungi altre righe alla banca.
"""
MD["s2"] = """
## 2. Caratteri invisibili

Un testo al computer è una sequenza di **caratteri**, e non tutti i caratteri si vedono. Lo standard Unicode, che dà un codice a ogni carattere di ogni lingua, ne contiene alcuni **a larghezza zero**: ci sono, ma sullo schermo non occupano posto.

Ne usiamo due e ne facciamo un alfabeto a due simboli, come le cifre 0 e 1 del sistema binario:

- carattere invisibile n. 1 → cifra **0**;
- carattere invisibile n. 2 → cifra **1**.

Un messaggio diventa una fila di 0 e 1 (ogni lettera occupa un **byte**, cioè 8 cifre), la fila diventa una fila di caratteri invisibili, e la fila si infila in una frase qualsiasi.
"""
MD["s2b"] = """
Le due frasi, stampate, **sembrano identiche**. Per Python non lo sono: la seconda è più lunga di {extra_chars} caratteri, esattamente 8 per ogni byte del segreto.
Il segreto è dentro, dopo la prima parola, e chi legge a occhio non vede niente. Anche copiando e incollando la frase, di solito i caratteri invisibili vengono con lei.

Il rovescio della medaglia è che **non resistono a chi li cerca**: un controllo di una riga li trova tutti. Vediamo come.
"""
MD["s3"] = """
## 3. Un messaggio in un'immagine

Un'immagine al computer è una **tabella di pixel** (i puntini). Ogni pixel ha tre numeri da 0 a 255: quanto rosso, quanto verde, quanto blu. Il numero 255 si scrive in binario `11111111`, il 254 `11111110`.
Fra 254 e 255 cambia solo l'**ultimo bit**, quello più a destra: la differenza è di una sola unità su 255, un cambiamento che nessun occhio nota. E allora l'ultimo bit di ogni numero è un posto dove **nascondere una cifra**.

Il metodo si chiama **LSB** (dall'inglese *least significant bit*, «bit meno significativo»): si sostituisce l'ultimo bit di ogni valore con un bit del messaggio.

Per non dover scaricare nulla, l'immagine ce la disegniamo noi: un cielo al tramonto con un sole, 64 × 48 pixel.
"""
MD["s3b"] = """
Il messaggio è dentro e si legge, e l'immagine con il messaggio è **indistinguibile dall'originale a occhio**: nessun valore si è spostato di più di {max_diff}.
Su {total} valori ne sono cambiati solo {changed}: i bit del messaggio sono {payload_bits} e circa la metà coincideva per caso con l'ultimo bit che c'era già, quindi quella metà non ha avuto bisogno di cambiare niente.
Nel riquadro a destra, i pixel cambiati sono i pochi puntini bianchi nelle prime righe, in alto.

**Attenzione al formato.** Il PNG conserva ogni valore identico (è «senza perdita»), quindi il messaggio sopravvive. Il JPEG invece risparmia spazio **approssimando** i colori: cambia proprio quei dettagli minimi in cui il messaggio si nasconde. Dopo il JPEG, circa la metà dei bit del messaggio è sbagliata: è come tirare a sorte, e il messaggio è perso.
"""
MD["s4"] = """
## 4. Smascherare il trucco

L'occhio non vede niente, ma il computer sì: basta guardare **solo l'ultimo bit** di ogni valore. In un'immagine disegnata al computer, come la nostra, l'ultimo bit cambia piano piano, a zone, come i colori. Un messaggio, invece, lo scompiglia: le sue cifre non seguono il disegno. (In una fotografia vera il rumore del sensore rende già irregolare l'ultimo bit: lì servono test statistici, ma l'idea è la stessa.)

Due modi per vederlo: **disegnare** il «piano dell'ultimo bit» (nero dove il bit è 0, bianco dove è 1; qui guardiamo solo il canale rosso) e **misurare** quanto è irregolare, riga per riga. Questa disciplina si chiama **steganalisi**: cercare messaggi nascosti.
"""
MD["s5"] = """
## 5. Cifrare e poi nascondere

Chi trova un messaggio nascosto in chiaro, lo legge. Per questo steganografia e crittografia si usano insieme: prima si **cifra** il messaggio, poi lo si nasconde. Se qualcuno lo scopre, trova solo lettere senza senso.

Usiamo il cifrario di Cesare della parte 1: ogni lettera si sposta di un numero fisso di posti nell'alfabeto. Prima servono gli attrezzi: le lettere diventano numeri (A = 0, B = 1, … Z = 25) e, dopo la Z, si ricomincia da A (il «modulo 26»).
Proviamo i casi estremi, quelli in cui si «gira» dall'altra parte dell'alfabeto, anche all'indietro.
"""
MD["s5b"] = """
Con il `% 26` in Python il numero torna sempre fra 0 e 25, anche partendo da un numero negativo: A spostata all'indietro di 3 posti diventa X.

Ora il messaggio: lo ripuliamo (solo lettere maiuscole), lo cifriamo, lo nascondiamo nella stessa immagine e lo ritiriamo fuori, come farebbe chi lo scopre.
Chi lo trova non sa di quanti posti sono spostate le lettere, ma gli spostamenti possibili sono solo 26: li prova tutti.
"""
MD["s5c"] = """
Si legge a colpo d'occhio: la riga 7 è l'unica che ha senso (il messaggio era stato spostato in avanti di 7 posti, e qui si torna indietro di 7). Con Cesare il segreto resta nascosto fino a quando nessuno sospetta, ma **non appena qualcuno lo trova, cade in un attimo**: lo stesso limite che l'articolo racconta per Istieo.

Un'ultima cosa. L'articolo dice che un testo cifrato bene «sembra casuale», e che quindi si confonde con il rumore di un file. Misuriamolo: in ogni byte contiamo, posizione per posizione, la quota di bit uguali a 1.
Il testo normale e il testo cifrato con Cesare lasciano **impronte**: per esempio le prime tre colonne del cifrato con Cesare sono sempre 0.00, 1.00, 0.00, perché le lettere maiuscole hanno tutte lo stesso inizio in binario. Un testo cifrato con una chiave casuale (il principio del cifrario di Vernam, parte 5) ha invece tutte le posizioni attorno a 0.50, come il caso: nessuna impronta.
Attenzione: cifrare toglie al messaggio le *sue* impronte, ma non cancella la traccia dell'inserimento: nella nostra immagine liscia il piano dell'ultimo bit resterebbe irregolare, come nel punto 4.
"""
MD["summary"] = """
### Che cosa portarsi a casa

| Tecnica | Dove si nasconde | Come si smaschera |
|---|---|---|
| acrostico | nelle iniziali delle righe | leggere le iniziali (ma bisogna sapere che ci sono) |
| caratteri invisibili | in una frase, dopo la prima parola | la lunghezza non torna; la categoria Unicode «Cf» li scova |
| LSB in un'immagine | nell'ultimo bit di ogni valore | il piano dell'ultimo bit è irregolare; un JPEG lo distrugge |
| cifrare e poi nascondere | come sopra, ma con un testo senza senso | un cifrario debole come Cesare cade in 26 prove |

La steganografia nasconde **che** un messaggio esiste, la crittografia nasconde **che cosa** dice: ognuna da sola ha un punto debole, insieme si coprono a vicenda.
Cifrare con una chiave davvero casuale, come nella parte 5, è ciò che rende i bit del messaggio indistinguibili dal rumore.
"""
MD["links"] = """
## Per andare avanti

- La storia di Istieo, l'origine del nome «steganografia» con Trithemius e i due enigmi visivi sono nell'**[articolo della parte 2]({ART2})**.
- Nella **[parte 3]({ART3})**: il cifrario di Vigenère, dove la chiave diventa una parola.
- Per ripassare Cesare: [il notebook della parte 1]({NB1}). Per la chiave casuale: [il notebook della parte 5]({NB5}).
- Tutte le puntate della serie: **[CoinBack Edu]({SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. I messaggi, le frasi e l'immagine di questo notebook sono inventati: l'immagine è generata dal codice, niente è scaricato.*
"""

stego_engine.build({
    "lang": "it",
    "out": ROOT / "it/crittografia/02-steganografia-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
