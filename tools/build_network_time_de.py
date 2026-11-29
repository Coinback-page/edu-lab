"""Build and execute the German notebook for the Edu article 'Wie spät ist es in einem Krypto-Netzwerk?' (Uhren, Median, Reihenfolge).

Usage: python tools/build_network_time_de.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the German text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/netzwerke/01-zeit-in-netzwerken-python.ipynb"
ART = f"https://coinback.page/de/blog/edu/zeit-in-krypto-netzwerken/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

L = {
    "lang": "de",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 von 55"],

    "md_intro": f"""
# Wie spät ist es in einem Netzwerk? Uhren, Median und Reihenfolge: das Labor

Das ist das Labor zum Artikel **[„Wie spät ist es in einem Krypto-Netzwerk?“]({ART})** von CoinBack Edu.
Der Artikel erklärt, warum ein Netzwerk nicht wissen muss, *wie spät es ist*, sondern nur, *was zuerst kam*, und erzählt vom Median der Zeiten bei Hedera und von Lamports Idee aus dem Jahr 1978.
Die Erklärungen wiederholen wir hier nicht: **Wir stellen sie mit kleinen Simulationen auf die Probe**, mit neuen Zahlen, und der Computer macht die Arbeit.

Eine kleine Übersicht der Begriffe (du triffst sie nach und nach erklärt wieder):

- **Drift** (deutsch auch *Gangabweichung*): eine Uhr, die etwas zu schnell oder zu langsam geht. Sie wird in **ppm** (*parts per million*, „Teile pro Million“) gemessen: 1 ppm bedeutet 1 Sekunde Fehler pro eine Million Sekunden;
- **Versatz** (*Offset*): um wie viel eine Uhr zu einem bestimmten Zeitpunkt der wahren Zeit vor- oder nachgeht;
- **Median**: der Wert in der Mitte, wenn man die Zahlen vom kleinsten zum größten ordnet;
- **logische Uhr**: ein einfacher Zähler, der keine Zeit misst, sondern *Ereignisse* zählt und die Reihenfolge davor/danach einhält.

Wir machen vier Experimente:

1. fünf Uhren, die niemand korrigiert, und wie weit sie sich an einem Tag voneinander entfernen;
2. wie zwei Computer, die Nachrichten mit unvorhersehbarer Laufzeit austauschen, schätzen, um wie viel ihre Uhren voneinander abweichen;
3. warum der **Median** ein paar falsche oder lügende Uhren übersteht und der Mittelwert nicht;
4. wie man ein Gespräch **ohne Uhren** in eine Reihenfolge bringt, mit Lamports logischen Uhren.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zahl ändern, kaputt machen kannst du nichts.
""",
    "md_s0": """
## 0. Vorbereitung

Wir importieren zwei Bibliotheken: **numpy** (Rechnen mit Zahlenlisten) und **matplotlib** (Diagramme). Der **Seed** (Startwert) sorgt dafür, dass die „zufälligen“ Zahlen immer dieselben sind: Wer das Notebook neu startet, sieht dieselben Ergebnisse.
""",
    "md_s1": """
## 1. Die Uhren eines Netzwerks bleiben nicht einig

Jeder Computer hat eine Quarzuhr, und kein Quarz ist perfekt. Für jede Uhr zählen zwei Zahlen:

- der anfängliche **Versatz**: um wie viele Sekunden sie am Anfang vor- oder nachgeht;
- die **Drift**: auf eine Million wahre Sekunden zeigt eine Uhr mit +20 ppm 1 000 020 an. An einem Tag gewinnt sie etwa 1,7 Sekunden.

Wir simulieren fünf Uhren mit zufällig gewählten Versätzen und Driften (aber dank des Seeds immer denselben) und sehen, wie sie sich in 24 Stunden voneinander entfernen. Der **Fehler** einer Uhr ist, was sie anzeigt, minus die wahre Zeit; die **Streuung** (englisch *spread*) zwischen den Uhren ist der Unterschied zwischen der am weitesten vorgehenden und der am weitesten nachgehenden.
""",
    "md_s1b": """
Niemand hat die Uhren angefasst, und doch ist die Streuung zwischen der am weitesten vor- und der am weitesten nachgehenden Uhr an einem Tag von unter einer halben Sekunde auf fast fünf gewachsen. Das rechte Diagramm ist fast eine Gerade: Die Drift ist ein Fehler, der sich **ansammelt**.

Wie viel ist 1 ppm? Rechnen wir es aus und sehen wir, nach wie vielen Stunden das Netzwerk zwei Uhren hat, die um mehr als 3 Sekunden abweichen.
""",
    "md_s1c": """
Bei 50 ppm geht eine Uhr pro Tag um 4,32 Sekunden falsch: nicht viel, aber genug, um zwei Computer streiten zu lassen, wer zuerst bezahlt hat, wenn jeder seiner eigenen Uhr vertraute. Deshalb brauchen Netzwerke ein Verfahren, um Uhren zu **messen und zu vergleichen** (Experiment 2), und eine Möglichkeit, **keiner einzelnen zu sehr zu trauen** (Experiment 3).
""",
    "md_s2": """
## 2. Wie weit geht deine Uhr vor? Vier Zeitstempel und eine Nachricht

Wie schätzt ein Computer (der *Client*), um wie viel seine Uhr von der eines anderen (des *Servers*) abweicht? Er tauscht mit ihm eine Nachricht aus und notiert **vier Zeitpunkte**:

- **T1**: die Zeit auf dem Client, wenn die Anfrage losgeht;
- **T2**: die Zeit auf dem Server, wenn die Anfrage ankommt;
- **T3**: die Zeit auf dem Server, wenn die Antwort losgeht;
- **T4**: die Zeit auf dem Client, wenn die Antwort ankommt.

Nun vermischt T2 − T1 zwei Dinge: wie weit der Server vorgeht *und* die Laufzeit. T3 − T4 vermischt sie auch, aber die Laufzeit geht mit umgekehrtem Vorzeichen ein. Bildet man den Mittelwert der beiden Größen, hebt sich die Laufzeit auf (wenn Hin- und Rückweg gleich lang dauern), und der Versatz bleibt übrig. Die Formel stammt aus dem Protokoll **NTP** (*Network Time Protocol*, RFC 5905, Abschnitt 8):

- geschätzter Versatz = ((T2 − T1) + (T3 − T4)) / 2;
- Umlaufzeit = (T4 − T1) − (T3 − T2): die Gesamtzeit minus die Zeit, die der Server zum Antworten brauchte.

Wir simulieren 200 Austausche, bei denen der Server dem Client genau 0,250 Sekunden voraus ist und Hin- und Rückweg unterschiedlich lange, zufällige Zeiten dauern (von 10 bis 150 Millisekunden).
""",
    "md_s2b": """
Die Schätzung liegt oft nahe bei 0,250, ist aber nie perfekt: Sie irrt um die Hälfte des Unterschieds zwischen Hin- und Rückweg. Deshalb übersteigt der Fehler nie **die halbe Umlaufzeit**, und die Punkte im Diagramm bleiben im roten „Trichter“. Daraus folgt: Austausche mit kleiner Umlaufzeit sind die zuverlässigsten; der schnellste Austausch lag um 2,6 ms daneben, der erste um 14,4 ms.

Über viele Austausche zu mitteln funktioniert (hier beträgt der mittlere Fehler nur 0,3 ms), weil die zufälligen Verzögerungen im Mittel „gerecht“ sind. Aber was, wenn der Rückweg immer langsamer wäre als der Hinweg, zum Beispiel um 80 Millisekunden? Probieren wir es.
""",
    "md_s2c": """
Jetzt **hebt sich der Fehler nicht mehr auf**: Alle Schätzungen sind um etwa −40 ms verschoben (die Hälfte der zusätzlichen 80 ms), und weder der Mittelwert noch der schnellste Austausch korrigiert das. Die Formel setzte voraus, dass Hin- und Rückweg im Mittel gleich lang dauern: Stimmt das nicht, kann keine Rechnung mit diesen vier Zahlen es herausfinden. Das ist eine echte Grenze für alle, die die Zeit von innerhalb eines Netzwerks messen, und ein Grund mehr, nicht einer einzigen Uhr zu trauen.
""",
    "md_s3": """
## 3. Der Median: Ein paar lügende Uhren verschieben ihn nicht

Im Artikel bestimmt Hedera die offizielle Zeit eines Ereignisses als **Median** der Zeitpunkte, zu denen die Computer des Netzwerks sagen, es empfangen zu haben; laut Hederas Dokumentation wird der Konsens-Zeitstempel kaum beeinflusst, selbst wenn einige Uhren falsch gehen oder einige Knoten Zeiten weit daneben melden. Hier sehen wir es mit Zahlen, in einer stark vereinfachten Version (das echte Netzwerk hat einen Konsensalgorithmus, den wir nicht simulieren). Auch die Schwelle ist eine andere: Hederas Dokumentation verlangt, dass mehr als zwei Drittel der Knoten ehrlich sind und zuverlässige Uhren haben; hier, wo wir nur den Median betrachten, lautet die Grenze, die wir finden werden, „weniger als die Hälfte“.

Sieben Computer notieren den Zeitpunkt, zu dem sie dasselbe Ereignis empfangen haben. Die ehrlichen irren sich um ein paar Hundertstelsekunden. Dann lassen wir 0, 1, 2, … 6 Computer lügen (oder ausfallen), alle in dieselbe Richtung, um **eine Stunde** (3600 Sekunden), der schlimmste Fall für den Median. Wir vergleichen den Fehler des **Mittelwerts** (die Summe geteilt durch die Anzahl) mit dem des **Medians**.
""",
    "md_s3b": """
Bei bis zu 3 lügenden Uhren von 7 liegt der Median nur um ein paar Hundertstelsekunden daneben (der Fehler der ehrlichen), während der Mittelwert schon um über 1500 Sekunden falsch liegt. Beim vierten Lügner, also wenn die Lügner die **Mehrheit** sind, landet auch der Median auf ihrer Seite: Er liegt um 3599,963 Sekunden daneben. Die Regel ist einfach: **Der Median bleibt zwischen zwei ehrlichen Werten, solange die Lügner weniger als die Hälfte sind**.

Bitcoin nutzt den Median auf andere Weise, für die Zeitstempel der Blöcke. Laut Bitcoin Wiki (Seite *Block timestamp*, im Artikel zitiert) ist der Zeitstempel eines Blocks gültig, wenn er größer ist als der **Median der Zeitstempel der 11 vorherigen Blöcke**. Um nichts zu verwechseln: Hier schreibt der Miner, der den Block erzeugt, den Zeitstempel, und der Median gibt eine Untergrenze, unter die die Zeitstempel neuer Blöcke nicht fallen dürfen. Wir simulieren eine Kette von 30 Blöcken, etwa einen alle 10 Minuten, mit etwas „Rauschen“ (echte Zeitstempel sind nicht genau). Dann verändern wir im Fenster der letzten 11 die Zeitstempel von 0, 1, … 6 Blöcken und rücken sie um zwei Stunden vor.
""",
    "md_s3c": """
Bei bis zu 5 manipulierten Zeitstempeln von 11 bewegt sich der Median (die manipulierten nehmen die oberen Plätze der Rangliste ein, und der Median rutscht ein Stück nach oben), bleibt aber **innerhalb des Bereichs der ehrlichen Zeitstempel**. Bei 6, der Mehrheit, verlässt er diesen Bereich. Es ist dasselbe Muster wie vorhin, mit einer anderen Messgröße.

Die letzten drei Zeilen zeigen die eigentliche Regel: Ein neuer Block mit einem Zeitstempel, der gleich dem Median oder kleiner ist, wird abgelehnt, nur ein **echt größerer** geht durch. Das Bitcoin Wiki weist darauf hin, dass Block-Zeitstempel nicht exakt sind und es auch nicht sein müssen: Sie genügen, um die Reihenfolge zu geben, mit einer Genauigkeit von ein bis zwei Stunden.
""",
    "md_s4": """
## 4. Ordnen ohne Uhren: Lamport

Der Artikel erinnert daran, dass Leslie Lamport 1978 gezeigt hat, dass es in einem verteilten System nicht eine einzige Zeit für alle gibt, sondern eine Beziehung „**ist vorher geschehen**“. Hier bauen wir sie an einem erfundenen Gespräch zwischen drei Computern auf. Lamports Regeln für die **logische Uhr** sind zwei, und jeder Computer hat einen Zähler, der bei 0 beginnt:

- bei jedem Ereignis (auch einem rein „internen“, etwa einer Rechnung) erhöht der Computer seinen Zähler um 1;
- wenn ein Computer eine Nachricht schickt, hängt er seinen Zähler an; wer sie empfängt, setzt seinen eigenen Zähler auf **eins mehr als den größeren** von beiden, seinem und dem der Nachricht.

Ein Ereignis *a* ist „**vor**“ *b*, wenn beide auf demselben Computer liegen und *a* zuerst kommt, oder wenn *a* das Senden einer Nachricht ist und *b* ihr Empfang, oder über eine Kette dieser beiden Dinge. Zwei Ereignisse, die keine Kette verbindet, sind **nebenläufig**: Keines kann das andere beeinflusst haben.

Unten stehen 11 Ereignisse, aufgeschrieben in der Reihenfolge, in der sie wirklich geschehen sind; wir nummerieren sie mit Lamports Regeln und prüfen, ob sie die Kette einhalten.
""",
    "md_s4b": """
Die Prüfung ergibt `True`: Ist *x* vor *y*, ist die Nummer von *x* immer kleiner als die von *y*. Die Umkehrung gilt dagegen **nicht**: Es gibt nebenläufige Ereignisse (19 Paare von 55), und bei einigen davon sind die Nummern trotzdem verschieden, weil die Zähler einfach zählen. Lamport-Nummern allein reichen also nicht aus, um Nebenläufigkeit zu erkennen: Sie dienen dazu, eine Reihenfolge zu geben, nicht dazu, zu sagen, wer mit wem verbunden ist.

Bringen wir jetzt echte Uhren in die Geschichte. Angenommen, jedes Ereignis geschieht eine Sekunde nach dem vorigen, aber die Uhren der drei Computer sind nicht synchron: Die zweite geht 5 Sekunden nach, die dritte 2 Sekunden vor.
""",
    "md_s4c": """
Nach der Wanduhr ist die Nachricht **m1 3 Sekunden vor dem Absenden angekommen**, und auch m3 kommt „vor“ dem Absenden an. Die Lamport-Nummern setzen den Empfang dagegen immer nach dem Senden, wie in der Geschichte des Artikels („Wenn ich dir schreibe und du antwortest, kommt die Antwort nach der Nachricht, was auch immer unsere Uhren sagen“).

Sortiert man nach Lamport-Nummer und bei Gleichstand nach Computer, erhält man eine **Gesamtordnung**, auf die sich alle Computer ohne Uhr einigen können: Nebenläufige Ereignisse werden willkürlich, aber für alle gleich eingereiht, und verbundene bleiben in der richtigen Reihenfolge. Zeichnen wir das Gespräch: eine Linie pro Computer, die roten Pfeile sind die Nachrichten, und neben jedem Ereignis steht seine Lamport-Nummer.
""",
    "md_s4d": """
### Was du mitnimmst

| Frage | Werkzeug | Was wir gesehen haben |
|---|---|---|
| Bleiben die Uhren eines Netzwerks von allein einig? | Drift und Versatz | nein: Der Fehler sammelt sich an (Experiment 1) |
| Wie schätzt man den Unterschied zwischen zwei Uhren? | vier Zeitstempel (NTP) | die Netzwerkverzögerung begrenzt die Genauigkeit, ein unsymmetrischer Weg ruiniert sie (Experiment 2) |
| Wie schützt man sich vor falschen Uhren? | der Median | er hält, solange die Lügner weniger als die Hälfte sind (Experiment 3) |
| Wie ordnet man ohne Uhren? | Lamports logische Uhr | die Reihenfolge „vorher/nachher“ kann es ohne Uhrzeit geben (Experiment 4) |

### Probier es selbst

- Setze in Experiment 1 `N_CLOCKS = 20`: Wächst die Streuung zwischen den Uhren oder bleibt sie ähnlich?
- Ändere in Experiment 2 `EXTRA_BACK_DELAY` auf `0.0`: Verschwindet der Fehler?
- Ändere in Experiment 3 `LIE` auf `10.0` (zehn Sekunden): Wie weit liegt der Median bei 4 Lügnern daneben?
- Ändere in Experiment 4 `WALL_OFFSETS`: Welche Nachrichten scheinen anzukommen, bevor sie abgeschickt werden? Ändern sich die Lamport-Nummern?
""",
    "md_end": f"""
## Zum Weiterlesen

- Die vollständige Erklärung (die Schlange im Postamt, die Blockchain als Uhr, Hederas DAG und der Konsens-Zeitstempel) steht im **[Artikel]({ART})**.
- Alle Teile von Edu: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Alle Daten dieses Notebooks sind simuliert, mit festen Seeds. Quellen: Formeln der vier Zeitstempel, RFC 5905, „Network Time Protocol Version 4“ (IETF, 2010), Abschnitt 8; Leslie Lamport, „Time, Clocks, and the Ordering of Events in a Distributed System“, Communications of the ACM 21(7), 1978; Bitcoin Wiki, Seite „Block timestamp“ (Median der 11 vorherigen Blöcke); Hedera-Dokumentation, „Hashgraph consensus algorithms“ (Konsens-Zeitstempel als Median der Empfangszeiten).*
""",

    "c_seed": "der Seed: bei jedem Lauf dieselben „zufälligen“ Zahlen",
    "c_sph": "Sekunden in einer Stunde",
    "c_ppm": "1 ppm = 1 Teil pro Million = 0,000001",
    "c_nclocks": "wie viele Uhren wir simulieren",
    "d_clock_reading": "Wahre Zeit (Sekunden) -> Zeit, die eine Uhr mit gegebenem Versatz und gegebener Drift anzeigt.",
    "c_clock_reading": "eine Uhr mit +20 ppm Drift zeigt 1,000020 Sekunden pro wahrer Sekunde an; der Versatz ist der Fehler, den sie schon zur Zeit null hatte",
    "c_rng": "Zufallszahlengenerator: Seed + 1 macht ihn unabhängig von den anderen Experimenten",
    "c_offsets": "Anfangsversatz jeder Uhr: eine Zufallszahl zwischen -0,5 und +0,5 Sekunden",
    "c_drifts": "Drift jeder Uhr: eine Zufallszahl zwischen -50 und +50 ppm",
    "c_time_axis": "alle 15 Minuten ein Messpunkt (4 pro Stunde), von 0 bis 24 Stunden, in Sekunden",
    "c_errors": "eine Zeile pro Uhr: was sie anzeigt minus die wahre Zeit (zip paart Versatz und Drift derselben Uhr)",
    "c_spread": "für jeden Zeitpunkt: die am weitesten vorgehende Uhr minus die am weitesten nachgehende (axis=0 = Vergleich über die Zeilen)",
    "l_clock": "Uhr", "l_offset": "Versatz", "l_drift": "Drift", "l_after": "nach", "l_hours": "Stunden",
    "l_spread": "Streuung zwischen den Uhren",
    "l_x_hours": "vergangene Stunden", "l_y_error": "Fehler der Uhr (s)", "l_t_errors": "Fehler jeder Uhr",
    "l_y_spread": "am weitesten vor - am weitesten nach (s)", "l_t_spread": "Streuung zwischen den Uhren",
    "c_perday": "1 ppm = 1 Sekunde pro Million Sekunden, also an einem Tag (86 400 Sekunden)",
    "l_s_per_day": "Sekunden pro Tag",
    "c_threshold": "die Schwelle: zwei Uhren, die um mehr als 3 Sekunden abweichen",
    "c_over": "eine Liste aus wahr/falsch: überschreitet die Streuung zu jedem Zeitpunkt die Schwelle?",
    "c_argmax": "argmax auf wahr/falsch liefert die Position des ersten „wahr“",
    "l_over_1": "Die Streuung zwischen erster und letzter Uhr überschreitet", "l_over_2": "nach", "l_never": "Die Streuung überschreitet nie",

    "c_true_offset": "der Server geht 0,250 Sekunden vor: das will der Client herausfinden",
    "c_delays": "die Laufzeit einer Nachricht liegt zwischen 10 und 150 Millisekunden (in Sekunden)",
    "c_processing": "der Server braucht 2 Millisekunden zum Antworten",
    "c_start": "eine beliebige Zeit, die die Uhr des Clients beim Start anzeigt",
    "d_exchange": "Eine Anfrage und eine Antwort -> die vier Zeitpunkte (T1, T2, T3, T4).",
    "c_out": "Dauer des Hinwegs (Client -> Server), zufällig",
    "c_back": "Dauer des Rückwegs, zufällig (plus eine eventuelle Zusatzverzögerung)",
    "c_t1": "Uhr des Clients beim Start",
    "c_t2": "Uhr des Servers bei der Ankunft: die Laufzeit plus der Vorsprung des Servers",
    "c_t3": "Uhr des Servers, wenn die Antwort losgeht",
    "c_t4": "Uhr des Clients bei der Ankunft: nur der Client, also hier kein Versatz",
    "d_estimate": "Die vier Zeitpunkte -> (geschätzter Versatz, Umlaufzeit), in Sekunden.",
    "c_offset_formula": "der Mittelwert der beiden „von der Laufzeit verunreinigten“ Versätze: die Laufzeit hebt sich auf, wenn Hinweg = Rückweg",
    "c_delay_formula": "Gesamtzeit minus die im Server verbrachte Zeit",
    "c_nex": "Anzahl der simulierten Austausche",
    "c_results": "ein Paar (geschätzter Versatz, Umlaufzeit) für jeden Austausch",
    "c_estimates": "von einer Liste von Paaren zu zwei numpy-Vektoren: die Schätzungen und die Umlaufzeiten",
    "c_error": "Fehler = Schätzung minus wahrer Wert; in numpy wird die Subtraktion auf alle Werte auf einmal angewendet",
    "l_header_ntp": "Nr.  geschätzter Versatz (s)  Umlaufzeit (s)  Fehler (ms)",
    "c_bound": "Kontrolle: liegt der Fehler immer innerhalb von ± halber Umlaufzeit?",
    "l_bound": "Fehler immer innerhalb der halben Umlaufzeit?",
    "c_tol": "die winzige Toleranz vermeidet falsche „Nein“ durch Rundung der Dezimalstellen",
    "c_argmin": "Position des Austauschs mit der kleinsten Umlaufzeit",
    "l_mean": "Mittlerer Fehler aller Austausche:",
    "l_single": "Fehler des ersten Austauschs:",
    "l_best": "Fehler des schnellsten Austauschs (Umlaufzeit",
    "l_worst": "Schlimmster Fehler:",
    "c_grid": "ein Raster von Werten, um die zwei Linien des Trichters zu zeichnen",
    "c_envelope": "die theoretische Grenze: Fehler = ± Umlaufzeit / 2 (×1000 für Millisekunden, /2 = ×500)",
    "l_x_delay": "Umlaufzeit (ms)", "l_y_error_ms": "Fehler der Schätzung (ms)",
    "l_t_ntp": "Je langsamer der Weg, desto unsicherer die Schätzung",
    "c_extra": "der Rückweg ist immer 80 Millisekunden langsamer",
    "c_biased": "dieselben Austausche wie vorhin, aber mit immer langsamerem Rückweg",
    "c_expected": "der erwartete Fehler: die Hälfte des Unterschieds zwischen Hin- und Rückweg, mit Minuszeichen",
    "l_b_expected": "Erwarteter Fehler:", "l_b_mean": "Mittlerer Fehler:", "l_b_best": "Fehler des schnellsten Austauschs:",

    "c_rows": "wie viele Zeilen der Tabelle wir zeigen",
    "c_maxbad": "höchstens 6 manipulierte Blöcke (wir probieren 0 bis 6)",
    "c_noise_block": "größtes Rauschen eines ehrlichen Zeitstempels: ±120 Sekunden",
    "c_faultrange": "von 0 bis 6 Lügnern: range(7) liefert 0, 1, … 6",
    "c_nnodes": "sieben Computer im Netzwerk",
    "c_event_time": "der wahre Zeitpunkt, zu dem das Ereignis eintrifft (Sekunden)",
    "c_noise": "die ehrlichen irren sich um etwa 50 Millisekunden (Standardabweichung)",
    "c_lie": "um wie viel die Lügner lügen: eine Stunde",
    "c_honest_noise": "der Fehler jedes Computers, in allen Durchgängen gleich (rng.normal: glockenförmig verteilte Werte)",
    "l_header_median": "Lügner  Fehler des MITTELWERTS (s)  Fehler des MEDIANS (s)",
    "c_reported": "die von jedem Computer gemeldete Zeit: wahr + kleiner Fehler",
    "c_faulty": "die ersten „faulty“ Computer lügen alle in dieselbe Richtung (der schlimmste Fall)",
    "c_median": "np.median: der Wert in der Mitte, nachdem die Zahlen geordnet wurden",
    "c_semilogy": "logarithmische Skala auf der senkrechten Achse: so sieht man winzige und riesige Fehler",
    "l_mean_name": "Mittelwert", "l_median_name": "Median",
    "c_half": "jenseits dieser Linie sind die Lügner in der Mehrheit (4 von 7)",
    "l_x_faulty": "lügende Computer von 7", "l_y_abs_error": "absoluter Fehler (s, logarithmische Skala)",
    "l_t_median": "Mittelwert und Median bei lügenden Uhren",

    "c_interval": "ein Block alle 600 Sekunden (10 Minuten), im Durchschnitt",
    "c_window": "das Fenster der Bitcoin-Regel: die letzten 11 Blöcke",
    "c_nblocks": "Blöcke der simulierten Kette",
    "c_two_hours": "um wie viel die manipulierten Blöcke vorgerückt werden: zwei Stunden (7200 Sekunden)",
    "d_mtp": "Liste von Zeitstempeln -> Median der letzten 11 (die „median time past“).",
    "c_mtp": "timestamps[-11:] = die letzten 11; np.median nimmt den Wert in der Mitte",
    "c_chain": "ein Block alle 10 Minuten, mit etwas Rauschen (von -120 bis +120 Sekunden): echte Zeitstempel sind nicht genau",
    "l_clean_mtp": "Median der ehrlichen Kette (s):",
    "l_header_mtp": "manipuliert  Median (s)  Verschiebung (s)  im ehrlichen Bereich?",
    "c_wstart": "wo das Fenster der letzten 11 Blöcke beginnt",
    "c_copy": "Kopie der ehrlichen Kette: so beginnt jeder Versuch von vorn",
    "c_bad": "der manipulierte Block zeigt zwei Stunden mehr an",
    "c_inside": "liegt der Median zwischen dem kleinsten und dem größten ehrlichen Zeitstempel?",
    "l_candidate": "Neuer Block mit Zeitstempel",
    "c_strict": "die Regel: gültig nur, wenn STRIKT größer als der Median",

    "l_procs": '"Anna", "Ben", "Clara"',
    "c_procs": "die drei Computer (oder Personen) des Gesprächs",
    "c_events": "jedes Ereignis: (Name, wer es ausführt, Art, Nachricht). Sie stehen in der Reihenfolge, in der sie wirklich geschehen",
    "d_lamport": "Liste von Ereignissen -> Lamport-Nummer jedes Ereignisses.",
    "c_counters": "ein Zähler pro Computer, alle bei 0",
    "c_sent": "für jede Nachricht der Zähler, mit dem sie abgeschickt wurde",
    "c_rule_receive": "Empfang: eins mehr als das Größere von meinem Zähler und dem an die Nachricht angehängten",
    "c_rule_local": "jedes andere Ereignis: der Zähler steigt um 1",
    "c_attach": "beim Senden trägt die Nachricht den Zähler mit sich",
    "d_past": "Liste von Ereignissen -> für jedes die Menge der Ereignisse, die ihm wirklich vorausgehen („vor“).",
    "c_past": "Ereignis -> Menge der Ereignisse, die ihm vorausgehen",
    "c_last_on": "das zuletzt gesehene Ereignis auf jedem Computer",
    "c_send_of": "das Sendeereignis jeder Nachricht",
    "c_prev": "erste Verbindung: das vorige Ereignis auf demselben Computer (mit seiner ganzen Vergangenheit)",
    "c_recv_link": "zweite Verbindung: das Senden der Nachricht, die gerade empfangen wird (mit seiner ganzen Vergangenheit)",
    "c_causal_pairs": "alle Paare (x, y) mit x vor y",
    "c_concurrent": "Paare ohne Verbindung in irgendeiner Richtung: nebenläufige Ereignisse",
    "l_header_lamport": "Ereignis  Computer  Art       Lamport",
    "l_causal_ok": "Ist x vor y, ist dann die Nummer von x kleiner?",
    "c_all": "all() ist nur wahr, wenn die Prüfung für jedes Paar gilt",
    "l_n_concurrent": "Paare nebenläufiger Ereignisse:", "l_of": "von",
    "c_example_conc": "ein Beispiel für ein nebenläufiges Paar mit verschiedenen Nummern (next nimmt das erste, das die Bedingung erfüllt)",
    "l_example_1": "Beispiel:", "l_example_2": "und", "l_example_3": "sind nebenläufig, aber ihre Nummern sind verschieden",

    "c_wall_offsets": "Versatz jeder Wanduhr: Anna genau, Ben 5 Sekunden nach, Clara 2 Sekunden vor",
    "c_true_time": "jedes Ereignis geschieht eine Sekunde nach dem vorigen (1, 2, 3, ...)",
    "c_pairs": "die drei Nachrichten: (Name, Sendeereignis, Empfangsereignis)",
    "l_header_wall": "Nachricht  Sendezeit  Empfangszeit  Empfang vor dem Senden?  Lamport",
    "c_flag": "liegt der Empfang nach der Wanduhr vor dem Senden?",
    "c_total_order": "Gesamtordnung: nach Lamport-Nummer und bei Gleichstand nach Computer (der Index im Ereignis)",
    "l_order": "Vereinbarte Reihenfolge:",

    "c_position": "Position jedes Ereignisses in der Zeichnung: (wahrer Zeitpunkt, Zeile des Computers)",
    "c_lines": "eine waagerechte Linie pro Computer",
    "c_arrows": "ein Pfeil vom Senden zum Empfang",
    "c_label": "Name des Ereignisses und Lamport-Nummer, über dem Punkt",
    "l_x_true": "wahre Zeit (ein Ereignis pro Sekunde)", "l_t_lamport": "Ein Gespräch zwischen drei Computern und Lamport-Nummern",
}

if __name__ == "__main__":
    nt_core.build(L, OUT)
