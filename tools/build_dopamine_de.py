"""Build and execute the German notebook for the Edu article 'Dopamin und Daytrading' (Vorhersagefehler, Unsicherheit, Zufallsbewegung).

Usage: python tools/build_dopamine_de.py [repo-root]
The code cells are shared with the other languages (tools/dopamine_core.py); this file holds the German text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dopamine_core
from dopamine_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/neurowissenschaft/01-dopamin-vorhersagefehler-python.ipynb"
ART = f"https://coinback.page/de/blog/edu/dopamin-daytrading/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

L = {
    "lang": "de",
    "check": ["0.960", "0.040", "0.972", "+0.028", "-0.972", "+1.028", "29 Durchgänge", "9 Durchgänge", "4 Durchgänge", "0.099", "0.718",
              "-1.000", "0.250", "0.497", "0.175", "Überraschungen   3", "74", "80", "132 von 250", "+0.10",
              "seed 5: positive Überraschungen  73   negative  82"],

    "md_intro": f"""
# Dopamin: Vorhersagefehler, Unsicherheit und ein erfundener Kurs (ein Python-Labor)

Das ist das Labor zum Artikel **[„Dopamin und Daytrading: warum sich eine grüne Kerze so gut anfühlt“]({ART})** von CoinBack Edu.
Der Artikel erzählt vom Affen und dem Saft, vom Signal, das bei 50 zu 50 am stärksten ist, und von den zwei Rätseln zum Mitrechnen.
Die Erklärungen wiederholen wir hier nicht: **Wir probieren sie in kleinen Simulationen aus**, mit neuen Zahlen, und der Computer macht die Arbeit.

Eine kleine Begriffskarte (jeder Begriff wird unterwegs erklärt):

- **Erwartung**: wie viel Belohnung wir erwarten, als Zahl;
- **Vorhersagefehler** (δ, der griechische Buchstabe „Delta“): die erhaltene Belohnung minus die Erwartung. Das ist die „Überraschung“ aus dem Artikel, als Rechnung geschrieben;
- **Lernrate** (α, „Alpha“): eine Zahl zwischen 0 und 1, die sagt, wie viel vom Fehler wir jedes Mal mitnehmen;
- **Unsicherheit**: wie stark das Ergebnis von einem Mal zum anderen schwanken kann.

Wir machen drei Experimente:

1. eine Erwartung Schritt für Schritt lernen und zusehen, wie der Fehler verschwindet;
2. den Affen nachstellen: Die Überraschung wandert vom Saft zum Licht, und wenn der Saft ausbleibt, wird der Fehler negativ;
3. die Unsicherheit ansehen (warum 50 zu 50 der unsicherste Fall ist) und ein **erfundenes** Kursdiagramm, um zu verstehen, warum der Zufall die Überraschung am Leben hält.

Dieses Labor handelt davon, wie das Signal funktioniert, nicht davon, wie man Geld verdient: Es enthält weder Trading-Tipps noch medizinische Ratschläge. Alle Daten sind simuliert.

Eine Zelle ausführen: anklicken und **Umschalt + Eingabe** drücken. Du kannst jede Zahl ändern, du machst nichts kaputt.
""",
    "md_s0": """
## 0. Vorbereitung

Wir laden zwei Bibliotheken: **numpy** (Rechnen mit Zahlenreihen) und **matplotlib** (Diagramme). Der **Seed** (Startwert) sorgt dafür, dass die „Zufallszahlen“ immer dieselben sind: Wer das Notebook neu startet, sieht dieselben Ergebnisse.
""",
    "md_s1": """
## 1. Der Vorhersagefehler und wie man eine Erwartung lernt

Die Idee des Artikels in einer Zeile: **δ = Belohnung − Erwartung**. Kommt mehr an als erwartet, ist δ positiv; kommt weniger an, ist es negativ; kommt genau das an, was wir erwartet haben, ist es null.

Aber woher kommt die Erwartung? Sie wird gelernt. Die einfachste Regel (sie heißt Rescorla-Wagner-Regel, 1972) lautet: **neue Erwartung = alte Erwartung + α × δ**. Mit α = 0,3 zum Beispiel nähert sich die Erwartung bei jedem Durchgang dem Ergebnis um 30 % des Abstands an.

Wir simulieren einen Affen, der zehnmal denselben Tropfen Saft bekommt. Den Tropfen messen wir in „Einheiten“: Ein Tropfen ist 1 wert. Die Erwartung startet bei 0, denn am Anfang weiß der Affe nichts.
""",
    "md_s1b": """
Beim ersten Mal ist der Fehler 1: Der ganze Tropfen ist eine Überraschung. Bei jedem Durchgang schrumpft der Fehler um 30 %: 1, dann 0,7, dann 0,49 ... Nach zehn Durchgängen ist die Erwartung fast 1 und der Fehler 0,040: Der Saft ist keine Neuigkeit mehr.

Jetzt prüfen wir die gelernte Erwartung mit drei verschiedenen Ergebnissen.
""",
    "md_s1c": """
Der erwartete Saft ergibt einen fast verschwindenden Fehler (+0,028). Fehlender Saft ergibt einen Fehler, der fast so groß ist wie ein ganzer Tropfen, aber **negativ** (−0,972); ein doppelter Tropfen ergibt einen Fehler knapp über 1.

Eine Einschränkung: Diese Rechnung ist symmetrisch, eine echte Nervenzelle nicht. Im Artikel haben wir erwähnt, dass Dopaminzellen auch in Ruhe langsam feuern und deshalb wenig Spielraum nach unten haben: Für sie ist das „Minus“ eine Stille, keine große negative Zahl.

Und die Rate α? Probieren wir drei Werte aus und zählen, wie viele Durchgänge es dauert, bis der Fehler unter 0,05 fällt.
""",
    "md_s1d": """
Mit α = 0,1 braucht es 29 Durchgänge, mit α = 0,3 nur 9, mit α = 0,6 gerade einmal 4. Ein hohes α lernt schnell, aber das hat seinen Preis: Es folgt jedem einzelnen Ergebnis, auch denen, die nur Zufall sind. Mit einem kleinen α bildet die Erwartung eine Art Durchschnitt über viele Durchgänge. In Abschnitt 3 nehmen wir genau deshalb ein kleines α (0,05).
""",
    "md_s2": """
## 2. Der Affe und der Saft, Schritt für Schritt

Im Artikel „wandert“ das Dopaminsignal: erst feuert es beim Saft, dann beim Licht. Ein einfaches Modell kann diese Verschiebung nachbilden. Es heißt **Temporal-Difference-Lernen** (TD, auf Deutsch „zeitliche Differenzen“), und Schultz, Dayan und Montague haben es 1997 mit Nervenzellen in Verbindung gebracht.

Wir teilen jeden Durchgang in 12 **Zeitschritte** (0 bis 11). Das Licht geht bei Schritt 3 an, der Saft kommt bei Schritt 8. Bei jedem Schritt führen wir einen **Wert**: wie viel Saft wir von da an erwarten. Der Fehler bei einem Schritt ist:

**δ = gerade eingetroffene Belohnung + Wert dieses Schritts − Wert des vorigen Schritts**

(das „Gewicht“ GAMMA = 1 sagt, dass Saft, der später kommt, genauso viel zählt wie Saft, der sofort kommt). Die Werte vor dem Licht bleiben bei 0: Der Affe kann nicht wissen, wann das Licht angeht. Nach jedem Schritt wird der Wert des vorigen Schritts aktualisiert, immer mit der Regel aus Abschnitt 1.

Die Tabelle zeigt den Fehler beim Licht-Schritt und beim Saft-Schritt, für einige Durchgänge.
""",
    "md_s2b": """
Beim ersten Mal liegt der ganze Fehler beim Saft (1,000), und das Licht bewirkt nichts. Dann **wandert die Überraschung rückwärts**: Bei Durchgang 10 überrascht der Saft kaum noch (0,040), während der Fehler beim Licht noch wächst (0,099); bei Durchgang 20 steht das Licht bei 0,718 und bei Durchgang 60 bei 1,000, der Saft bei 0,000.

Geht nach dem Lernen das Licht an und der Saft **kommt nicht**, beträgt der Fehler beim Saft-Schritt −1,000: Der rote Balken im dritten Diagramm ist das „gebrochene Versprechen“ aus dem Artikel.

Nicht übertreiben: Das ist ein Lehrbuchmodell, das das Muster nachbildet, keine Tabelle, die Nervenzellen führen. Es hilft, die Idee zu verstehen, nicht, jedes Detail des Gehirns zu beschreiben.
""",
    "md_s3": """
## 3. Unsicherheit: warum 50 zu 50 der schwierigste Fall ist

Im Artikel ist ein zweites, langsameres Signal am stärksten, wenn die Wahrscheinlichkeit für den Saft eins zu zwei beträgt. Schauen wir, woher die Form dieser Kurve kommt.

Eine Belohnung, die mit der **Wahrscheinlichkeit p** eintrifft, ist 1 wert (der Tropfen) oder 0 (nichts). Wie stark schwankt sie von einem Mal zum anderen? Das klassische Maß ist die **Varianz**, die für ein Ja/Nein-Ergebnis eine sehr kurze Formel hat: **p × (1 − p)**. Probieren wir elf Wahrscheinlichkeiten von 0 bis 1.
""",
    "md_s3b": """
Die Varianz ist 0, wenn das Ergebnis sicher ist (p = 0 oder p = 1), wächst zur Mitte hin und erreicht bei p = 0,5 ihr Maximum von 0,250. Sie ist symmetrisch: 0,1 und 0,9 ergeben denselben Wert (0,090).

Das ist aber nur die Formel. Sehen wir, was mit einem Lernenden passiert: Für jedes p simulieren wir 4000 Durchgänge, lassen die Erwartung sich einpendeln (α = 0,05) und messen in der zweiten Hälfte die **durchschnittliche Größe des Fehlers** (ohne Vorzeichen).
""",
    "md_s3c": """
Auch hier liegt der Gipfel bei p = 0,5 (0,497), und an den Rändern, wo das Ergebnis sicher ist, verschwindet der Fehler. Bei p = 0,1 beträgt er 0,175. Selbst der beste Lernende kann vor einer fairen Münze die Überraschung nicht auf null bringen: Er kann nur den Durchschnitt erraten, und jeder Wurf bleibt eine Überraschung von etwa einem halben Tropfen.

Eine ehrliche Anmerkung: Wir simulieren keine Nervenzellen. Wir zeichnen die Formel p × (1 − p) und den mittleren Fehler eines Lernenden, und die Form erinnert an die Illustrationskurve im Artikel. Das langsame Signal, das Fiorillo, Tobler und Schultz bei Affen gemessen haben, ist etwas anderes.
""",
    "md_s4": """
## 4. Ein erfundenes Kursdiagramm: Der Zufall hält die Überraschung am Leben

Das letzte Experiment. Ein **Kurs, der sich zufällig bewegt** (ein *Random Walk*, auf Deutsch „Zufallsbewegung“), ändert sich jeden Tag um einen zufällig gezogenen Betrag, ohne Zusammenhang mit den Tagen davor. Einen echten Markt gibt es hier nicht: Die Kurse sind **erfunden** und starten bei 100.

Unser Lernender erwartet für den nächsten Tag die Veränderung, die er aus den vergangenen Tagen gelernt hat (dieselbe Regel wie in Abschnitt 1, mit α = 0,2). Eine **Überraschung** ist ein Tag, an dem sein Fehler im Betrag größer als 0,5 ist: positiv, wenn der Kurs stärker gestiegen ist als erwartet, negativ, wenn er weniger gestiegen (oder gefallen) ist. Wir vergleichen zwei Reihen von 250 Tagen: den Random Walk und eine **vorhersagbare** Reihe, die jeden Tag um 0,8 steigt.
""",
    "md_s4b": """
In der vorhersagbaren Reihe gibt es nur 3 Überraschungen, ganz am Anfang, dann hat der Lernende den Dreh raus. Im Random Walk sind es 154 von 250 Tagen: 74 angenehme und 80 unangenehme. Grüne Tage gibt es 132 von 250, und die Korrelation zwischen einer Veränderung und der nächsten ist klein (+0,10): Gestern sagt fast nichts über heute.

Ändern wir den Seed, um zu sehen, ob wir nur Glück hatten.
""",
    "md_s4c": """
Mit jedem Seed liegen die positiven Überraschungen zwischen 73 und 80 und die negativen zwischen 71 und 83: Das Ergebnis hängt nicht vom Seed ab.

In den Diagrammen verschwindet der Fehler der vorhersagbaren Reihe nach wenigen Tagen. Der des Random Walk verschwindet nie: Jeder Tag ist eine kleine Wette auf eine Zahl, die keine Erwartung erraten kann, und etwa jedes zweite Mal ist die Überraschung eine angenehme.

Das ist der Punkt, und er muss richtig gelesen werden. **Er erklärt, warum ein Diagramm, das sich zufällig bewegt, das Signal angeschaltet lässt und bei jeder Kerze etwas „spüren“ lässt. Er sagt nichts darüber, wie man Geld verdient**: Im Random Walk hat niemand ein Können vorzuweisen, und trotzdem kommen die angenehmen Überraschungen. Das Vergnügen an einer grünen Kerze ist für sich genommen kein Beweis, den Markt verstanden zu haben.
""",
    "md_end": f"""
## Zum Weiterlesen

- Die ganze Geschichte (Triest, Schultz' Affe, Daytrading im Spiegel der Daten, die zwei Rätsel) steht im **[Artikel]({ART})**.
- Alle Folgen von Edu: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Alle Daten in diesem Notebook sind simuliert, mit festen Seeds: keine echten Kurse, keine Finanz- oder medizinische Beratung. Zum Weiterlesen: R. A. Rescorla und A. R. Wagner (1972), „A theory of Pavlovian conditioning“, in: Black und Prokasy (Hrsg.), Classical Conditioning II; R. S. Sutton (1988), „Learning to predict by the methods of temporal differences“, Machine Learning 3, 9-44; W. Schultz, P. Dayan und P. R. Montague (1997), „A neural substrate of prediction and reward“, Science 275, 1593-1599; C. D. Fiorillo, P. N. Tobler und W. Schultz (2003), „Discrete coding of reward probability and uncertainty by dopamine neurons“, Science 299, 1898-1902.*
""",

    "c_seed": "Seed: bei jedem Lauf dieselben „Zufallszahlen“",
    "d_pe": "Erhaltene Belohnung und Erwartung -> Vorhersagefehler (δ).",
    "c_pe": "positiv, wenn mehr als erwartet kommt, negativ bei weniger, null, wenn es genau wie erwartet ist",
    "d_learn": "Liste von Belohnungen, Rate α und Start-Erwartung -> Liste von (Erwartung vor dem Durchgang, Fehler).",
    "c_start": "die Start-Erwartung: am Anfang wissen wir nichts",
    "c_history": "hier speichern wir für jeden Durchgang das Paar (Erwartung, Fehler)",
    "c_err": "die Überraschung dieses Durchgangs",
    "c_update": "Rescorla-Wagner-Regel: Wir bewegen uns um einen Bruchteil α des Fehlers auf das Ergebnis zu",
    "c_drop": "ein Tropfen Saft ist 1 „Einheit“ wert",
    "c_alpha": "Lernrate: Jedes Mal lernen wir 30 % des Fehlers",
    "c_ntrials": "wie oft der Affe den Tropfen bekommt",
    "c_list_mult": "[DROP] * 10 ist eine Liste mit zehnmal demselben Wert",
    "l_hdr_learn": "Durchgang  Erwartung  Fehler",
    "c_enumerate": "enumerate nummeriert die Durchgänge: 1, 2, 3 ... (start=1, damit es bei 1 beginnt)",
    "c_after": "die Erwartung nach dem letzten Durchgang (noch einmal aktualisiert)",
    "c_final": "dieselbe Regel wie vorher, angewendet auf das Ergebnis des letzten Durchgangs",
    "l_final": "Erwartung am Ende:",
    "l_same": "Genau ein Tropfen:", "l_none": "Kein Saft:", "l_double": "Zwei Tropfen:",
    "c_alphas": "drei Lernraten zum Vergleichen",
    "c_quiet": "unter dieser Schwelle gilt der Fehler als „abgeschaltet“",
    "c_nshown": "wie viele Durchgänge wir im Diagramm zeichnen",
    "d_quiet": "Rate α -> Anzahl der Durchgänge, nach denen der Fehler unter die Schwelle QUIET fällt.",
    "c_while": "wiederholen, solange der Fehler noch groß genug ist",
    "c_errors_only": "aus den Paaren (Erwartung, Fehler) behalten wir nur den Fehler; der Unterstrich _ ignoriert den ersten Wert",
    "l_quiet_after": "Fehler unter 0,05 nach", "l_trials": "Durchgängen",
    "l_x_trial": "Durchgang", "l_y_error": "Vorhersagefehler", "l_t_alpha": "Wie schnell der Fehler verschwindet",
    "c_nsteps": "Zeitschritte pro Durchgang (0 bis 11)",
    "c_cue": "bei diesem Schritt geht das Licht an",
    "c_reward_step": "bei diesem Schritt kommt der Saft",
    "c_gamma": "Gewicht der Zukunft: 1 = Saft, der später kommt, zählt so viel wie Saft, der sofort kommt",
    "c_alpha_td": "Lernrate des Schritt-für-Schritt-Modells",
    "c_ntd": "wie viele Durchgänge wir simulieren",
    "c_trials_shown": "die Durchgänge, deren Fehler wir ausgeben",
    "d_trial": "Werte (werden aktualisiert), Größe der Belohnung und α -> Fehler bei jedem Schritt des Durchgangs.",
    "c_zeros": "ein Fehler pro Schritt, am Anfang alle 0",
    "c_reward_at": "der Saft kommt nur bei Schritt REWARD_STEP",
    "c_td_error": "Fehler = gerade eingetroffene Belohnung + Wert dieses Schritts - Wert des vorigen Schritts",
    "c_only_after_cue": "vor dem Licht weiß der Affe nicht, dass gleich etwas beginnt: diese Werte bleiben 0",
    "c_values": "Wert jedes Schritts (von da an erwarteter Saft), am Anfang 0",
    "l_hdr_td": "Durchgang  Fehler beim Licht  Fehler beim Saft",
    "c_copy": "copy() speichert eine Kopie: errors wird im nächsten Durchgang überschrieben",
    "c_omission": "Kontrolldurchgang ohne Saft, auf einer Kopie der Werte: So ändert sich nicht, was wir gelernt haben",
    "l_omission": "Fehler beim Saft-Schritt, wenn der Saft ausbleibt:",
    "l_p_first": "Erster Durchgang", "l_p_learned": "Nach dem Lernen", "l_p_omission": "Licht, aber kein Saft",
    "c_zip": "zip ordnet jedes Diagramm seinen Daten und seinem Titel zu",
    "l_x_step": "Schritt", "l_cue": "Licht", "l_juice": "Saft",
    "d_var": "Wahrscheinlichkeit p, den Tropfen zu bekommen -> Varianz des Ergebnisses (0 oder 1).",
    "c_var": "p × (1 - p): am größten bei p = 0,5 und null bei p = 0 oder p = 1",
    "c_linspace": "np.linspace(0, 1, 11) liefert 11 gleichmäßig verteilte Zahlen von 0 bis 1: 0, 0,1, 0,2 ... 1",
    "l_hdr_var": "Wahrscheinlichkeit  Varianz",
    "c_ncoins": "simulierte Durchgänge für jede Wahrscheinlichkeit",
    "c_alpha_coin": "kleines α: Die Erwartung mittelt über viele Durchgänge",
    "d_mae": "Wahrscheinlichkeit p und Zufallsgenerator -> durchschnittliche Größe des Fehlers im eingependelten Zustand.",
    "c_bernoulli": "rng.random(n) < p ist mit Wahrscheinlichkeit p „wahr“: Wir machen daraus 1.0 (Saft) oder 0.0 (nichts)",
    "c_half": "wir werfen die erste Hälfte weg, in der sich die Erwartung noch einpendelt",
    "c_rng": "Zufallsgenerator mit festem Seed",
    "c_listcomp": "eine Messung pro Wahrscheinlichkeit (die „List Comprehension“ ist eine Schleife in einer Zeile)",
    "l_hdr_sim": "Wahrscheinlichkeit  mittlerer Fehler (ohne Vorzeichen)",
    "c_vector": "variance funktioniert auch auf der ganzen Reihe auf einmal, weil numpy Element für Element rechnet",
    "l_t_var": "Formel p × (1 - p)", "l_t_sim": "Mittlerer Fehler eines Lernenden",
    "l_x_p": "Wahrscheinlichkeit des Safts",
    "c_ndays": "simulierte Tage",
    "c_start_price": "erfundener Startkurs",
    "c_alpha_price": "Lernrate des Lernenden",
    "c_threshold": "eine Abweichung von mehr als einem halben Punkt vom Erwarteten ist eine „Überraschung“",
    "d_random": "Seed -> 250 zufällige Tagesveränderungen (Mittelwert 0, typische Streuung 1).",
    "c_normal": "normal(0, 1, n): n Zufallszahlen in Glockenform, um 0 zentriert; die Tage hängen nicht voneinander ab",
    "d_count": "Tagesveränderungen -> (positive Überraschungen, negative Überraschungen, Liste der Fehler).",
    "c_sum_if": "zählt 1 für jeden Fehler, der die Schwelle überschreitet",
    "c_full": "np.full: 250-mal dieselbe Zahl, ein gleichmäßiger, vorhersagbarer Anstieg",
    "l_random": "Random Walk", "l_steady": "Gleichmäßiger Anstieg",
    "l_pos": "positive Überraschungen", "l_neg": "negative",
    "c_green": "(random_walk > 0) ist eine Reihe aus wahr/falsch; sum() zählt die „wahr“",
    "l_green": "Tage mit positiver Veränderung:", "l_of": "von",
    "c_corr": "Korrelation zwischen der Veränderung eines Tages und der des Folgetags (nahe 0 = kein Zusammenhang)",
    "l_corr": "Korrelation zwischen aufeinanderfolgenden Tagen:",
    "c_seeds": "fünf verschiedene Seeds: Ändert sich das Ergebnis stark?",
    "c_cumsum": "cumsum addiert die Veränderungen nacheinander auf: Das ist der Kurs Tag für Tag",
    "l_invented": "erfundene Kurse", "l_x_day": "Tag", "l_y_price": "Kurs",
    "c_ylim": "derselbe senkrechte Bereich für alle Fehler",
}

if __name__ == "__main__":
    dopamine_core.build(L, OUT)
