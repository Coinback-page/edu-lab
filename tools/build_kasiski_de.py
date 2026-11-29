"""Baut und führt das deutsche Notebook zu 'Kryptografie, Teil 4' aus (wie die Vigenère-Chiffre fiel: Kasiski, Koinzidenzindex, Spalten).

Aufruf: python tools/build_kasiski_de.py [repo-root]
Das Skript führt jede Code-Zelle selbst aus (kein Jupyter nötig) und legt die Ausgaben im .ipynb ab.
Der Code, der für alle fünf Sprachen gleich ist, steht in tools/kasiski_core.py; diese Datei enthält alles, was auf Deutsch geschrieben ist.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/kryptografie/04-kasiski-test-python.ipynb"
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["de"]["freq"]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/de/blog/edu/kryptografie-teil-4/?{UTM}"
ART5 = f"https://coinback.page/de/blog/edu/kryptografie-teil-5/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/01-caesar-chiffre-python.ipynb"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/03-vigenere-chiffre-python.ipynb"

# Brüder Grimm, Der Froschkönig oder der eiserne Heinrich, aus: Kinder- und Haus-Märchen, Band 1 (1812): der Anfang.
# Gemeinfrei; Text von de.wikisource.org (Schreibweise von 1812).
TEXT = ("Es war einmal eine Königstochter, die ging hinaus in den Wald und setzte sich an einen kühlen Brunnen. "
        "Sie hatte eine goldene Kugel, die war ihr liebstes Spielwerk, die warf sie in die Höhe und fing sie wieder in der "
        "Luft und hatte ihre Lust daran. Einmal war die Kugel gar hoch geflogen, sie hatte die Hand schon ausgestreckt und "
        "die Finger gekrümmt, um sie wieder zufangen, da schlug sie neben vorbei auf die Erde, rollte und rollte und geradezu "
        "in das Wasser hinein. Die Königstochter blickte ihr erschrocken nach, der Brunnen war aber so tief, daß kein Grund "
        "zu sehen war. Da fing sie an jämmerlich zu weinen und zu klagen: „ach! wenn ich meine Kugel wieder hätte, da wollt’ "
        "ich alles darum geben, meine Kleider, meine Edelgesteine, meine Perlen und was es auf der Welt nur wär’.“")

V = {
    # --- Werkzeuge
    "c_ord_a": 'in Unicode ist ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "die Buchstaben des Alphabets, die wir benutzen, A bis Z",
    "c_group": "der Geheimtext wird in Fünfergruppen geschrieben, wie in alten Telegrammen",
    "f_normalize": "normalisiere", "a_text": "text", "a_letter": "buchstabe", "a_number": "zahl",
    "d_normalize": "Beliebiger Text -> nur Großbuchstaben A-Z, ohne Akzente, Leerzeichen und Satzzeichen (Umlaute als AE, OE, UE, ß als SS).",
    "normalize_body": (
        "    # Umlaute und ß werden ausgeschrieben, damit sie nicht einfach verschwinden\n"
        "    text = text.upper().replace(\"Ä\", \"AE\").replace(\"Ö\", \"OE\").replace(\"Ü\", \"UE\").replace(\"ß\", \"SS\")\n"
        "    # nur Zeichen zwischen A und Z behalten: Leerzeichen, Anführungszeichen und Satzzeichen fallen weg\n"
        "    return \"\".join(c for c in text if \"A\" <= c <= \"Z\")"),
    "f_to_num": "buchstabe_zu_zahl", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "zahl_zu_buchstabe",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. Das % 26 beginnt nach dem Z wieder bei A.",
    "c_mod": "der Rest der Division durch 26 landet immer zwischen 0 und 25, auch bei einer negativen Zahl",
    "f_encrypt": "verschluessele", "a_key": "schluessel", "a_shift": "verschiebung",
    "d_encrypt": "Klartext + Schlüssel -> Geheimtext (Vigenère): Jeder Buchstabe rückt so viele Stellen vor, wie der passende Schlüsselbuchstabe wert ist.",
    "c_enumerate": "enumerate liefert die Position i zusammen mit dem Buchstaben",
    "c_key_cycle": "das % lässt den Schlüssel nach dem letzten Buchstaben wieder vorn beginnen",
    "f_decrypt": "entschluessele",
    "d_decrypt": "Geheimtext + Schlüssel -> Klartext: dieselbe Rechnung, nur mit Minus.",
    "c_minus": "die Verschiebung abziehen macht die beim Verschlüsseln gemachte rückgängig",
    "f_groups": "in_gruppen",
    "d_groups": "Text -> derselbe Text in Fünfergruppen, damit er sich besser lesen lässt.",
    "c_groups": "range(0, len, 5) liefert die Positionen 0, 5, 10, ...: ab jeder wird ein Stück von 5 Buchstaben abgeschnitten",
    "c_smoke": "kurzer Test: ABC mit dem Schlüssel BCD ergibt BDF, und rückwärts kommt man wieder bei ABC an",
    # --- Nachricht
    "c_source": "# Brüder Grimm, Der Froschkönig oder der eiserne Heinrich (Kinder- und Haus-Märchen, 1812), der Anfang. Gemeinfrei (de.wikisource.org).",
    "v_text": "text", "v_plain": "klartext", "v_cipher": "geheimtext",
    "text": TEXT, "key": "KIRSCHE",
    "c_key": "7 Buchstaben, ein Wort, das der Leser nicht kennt",
    "w_letters": "Buchstaben", "preview": "96",
    "c_roundtrip": "stimmt die Verschlüsselung, ergibt das Entschlüsseln den Ausgangstext zurück (sonst bricht Python ab)",
    # --- Kasiski
    "c_min_seq": "wir suchen Folgen von mindestens 3 Buchstaben",
    "c_max_key": "wir probieren Schlüssellängen von 2 bis 12",
    "long_seq": "8", "c_long_seq": "eine Wiederholung von 8 Buchstaben entsteht fast nie zufällig",
    "c_shown": "wir zeigen höchstens 5",
    "w_long_found": "Wiederholungen von 8 Buchstaben (wir zeigen höchstens 5; Stücke einer langen Wiederholung tauchen mehrfach auf, um einen Buchstaben verschoben)",
    "c_list_slice": "list(...)[:5] nimmt nur die ersten 5 Elemente",
    "w_right_letters": "Richtige Schlüsselbuchstaben:",
    "c_right_short": "wie viele Buchstaben des gefundenen Schlüssels mit den echten übereinstimmen",
    "f_repeated": "wiederholte_folgen",
    "d_repeated": "Text -> Wörterbuch {Folge: Positionen} für die Folgen, die mindestens zweimal vorkommen (Positionen ab 1 gezählt).",
    "c_defaultdict": "ein Wörterbuch, das für jede neue Folge von selbst eine leere Liste anlegt",
    "c_window": "ein Fenster, das Buchstabe für Buchstabe am Text entlanggleitet",
    "c_pos1": "wir zählen ab 1, wie im Artikel",
    "c_keep2": "wir behalten nur die Folgen, die mindestens zweimal gesehen wurden",
    "f_distances": "abstaende", "a_repeated": "wiederholte",
    "d_distances": "Wörterbuch der Wiederholungen -> Liste aller Abstände zwischen zwei Vorkommen derselben Folge.",
    "c_pairs": "alle Paare von Vorkommen: Kommt eine Folge dreimal vor, sind es 3 Paare",
    "f_multiples": "vielfache", "a_dists": "abst",
    "d_multiples": "Liste von Abständen -> {L: wie viele Abstände Vielfache von L sind}, für L von 2 bis 12.",
    "c_multiples": "d % L == 0 heißt: d lässt sich ohne Rest durch L teilen; sum(1 for ...) zählt die Fälle, in denen das stimmt",
    "f_estimate": "kasiski_laenge",
    "d_estimate": "Liste von Abständen -> die Länge, die mehr Abstände teilt, als der Zufall es täte.",
    "c_excess": "ein beliebiger Abstand ist mit der Wahrscheinlichkeit 1/L ein Vielfaches von L: Der Zufall teilt also len/L Abstände. Zählt der Überschuss über den Zufall.",
    "c_max_key_fn": "max mit key= wählt das L mit dem größten Überschuss",
    "v_repeated": "wiederholte", "v_dists": "abst",
    "w_seq3": "wiederholte Folgen aus 3 Buchstaben", "w_dists": "Abstände",
    "c_long_repeats": "Lange Wiederholungen entstehen fast nie zufällig: Die schauen wir uns zuerst an.",
    "v_long": "lange", "w_positions": "Positionen", "w_distances": "Abstände",
    "c_one_seq": "Abstände zwischen allen Paaren dieser einen Folge",
    "v_counts": "zaehlung",
    "c_chance": "wie viele Abstände wir durch L teilbar erwarten würden, wenn es beliebige Zahlen wären",
    "w_header": "Länge | teilbar | zufällig | Überschuss",
    "c_bar": "ein Balken aus # so lang wie der Überschuss",
    "w_estimate": "Von Kasiski geschätzte Länge:",
    "v_estimate": "laenge",
    # --- IC
    "f_ic": "koinzidenzindex",
    "d_ic": "Text -> Wahrscheinlichkeit, dass zwei zufällig (ohne Zurücklegen) gezogene Buchstaben gleich sind.",
    "c_counter": "Counter zählt, wie oft jeder Buchstabe vorkommt",
    "c_ic_formula": "für jeden Buchstaben: c geordnete Paare (c * (c - 1)); geteilt durch alle möglichen Paare, n * (n - 1)",
    "f_mean_ic": "mittlerer_index",
    "d_mean_ic": "Text und Länge L -> Mittelwert des Koinzidenzindex der L Spalten.",
    "c_columns": "text[i::L] nimmt jeden L-ten Buchstaben, beginnend beim i-ten: Das ist Spalte i",
    "v_freq": "DEUTSCH",
    "c_total_freq": "die Prozentwerte der Tabelle ergeben etwa 100: Wir teilen durch die Summe, um Wahrscheinlichkeiten zu erhalten",
    "c_lang_ic": "Summe der quadrierten Wahrscheinlichkeiten: zwei gleiche Buchstaben in einem deutschen Text",
    "c_random_ic": "wenn alle 26 Buchstaben gleich wahrscheinlich wären",
    "w_lang_ic": "Index des Deutschen:", "w_random_ic": "zufällige Buchstaben:",
    "c_zip": "zip stellt jeder Länge ihren Wert zur Seite",
    "c_bar_ic": "ein längerer Balken für einen höheren Index",
    "c_line": "gestrichelte Linie: der Index eines echten deutschen Textes",
    "w_lang_line": "Deutsch", "w_random_line": "zufällige Buchstaben",
    "w_x_label": "ausprobierte Schlüssellänge", "w_y_label": "mittlerer Koinzidenzindex",
    "c_close": "\"nahe am Höchstwert\" heißt: mindestens 90 % des größten Wertes",
    "c_highest": "der höchste Index unter allen probierten Längen",
    "c_next": "next nimmt die erste (kürzeste) Länge, deren Index nahe am Höchstwert liegt",
    "w_first_high": "Erste Länge mit Index nahe am Höchstwert:",
    # --- Chi-Quadrat
    "f_chi": "chi_abstand", "a_column": "spalte",
    "d_chi": "Spalte und Verschiebung -> Abstand zum Deutschen (Chi-Quadrat): je kleiner, desto mehr ähnelt die zurückgeschobene Spalte dem Deutschen.",
    "c_observed": "wie oft die Spalte den Buchstaben enthält, der zurückgeschoben zu plain_letter würde",
    "c_expected": "wie oft wir plain_letter in einer so langen deutschen Spalte erwarten würden",
    "c_chi_term": "jeder Buchstabe steuert (beobachtet - erwartet)^2 / erwartet bei: viele große Abweichungen = wenig Deutsch",
    "f_best_shift": "beste_verschiebung",
    "d_best_shift": "Spalte -> (beste Verschiebung, die zwei kleinsten Abstände).",
    "c_all_shifts": "wir probieren alle 26 möglichen Verschiebungen",
    "c_index_min": "index findet die Position des kleinsten Wertes; sorted(...)[:2] behält die zwei besten",
    "f_find_key": "finde_schluessel",
    "d_find_key": "Geheimtext und Länge L -> der Schlüssel aus L Buchstaben (ein Buchstabe pro Spalte).",
    "c_column_i": "Spalte i enthält die Buchstaben, die mit dem i-ten Schlüsselbuchstaben verschlüsselt wurden",
    "w_column": "Spalte", "w_letter_key": "Schlüsselbuchstabe", "w_distance_best": "bester Abstand",
    "w_distance_second": "zweitbester",
    "v_found": "gefundener_schluessel", "w_found_key": "Gefundener Schlüssel:", "w_real_key": "echter Schlüssel:",
    "read_len": "120", "w_all_good": "Ist der entschlüsselte Text mit dem Original identisch?",
    # --- Scheitern
    "c_short_len": "36 Buchstaben = nur etwa 5 Buchstaben pro Spalte",
    "w_rep_short": "Gefundene wiederholte Folgen:",
    "c_rep_short": "bei so wenig Text gibt es keine: Kasiski hat nichts zu messen",
    "c_tell_length": "Wir helfen der Methode: Wir verraten ihr selbst die richtige Länge. Die Spalten sind trotzdem zu kurz.",
    "c_long_key": "# Jetzt ändern wir den Schlüssel: ein ganzer Satz (die erste Zeile von Heines \"Loreley\"), also ein langer Schlüssel.",
    "long_key": "ICHWEISSNICHTWASSOLLESBEDEUTEN", "w_letters_key": "Schlüsselbuchstaben",
    "f_best_ic_length": "laenge_nach_index",
    "d_best_ic": "Text -> die Länge (von 2 bis 40) mit dem höchsten mittleren Koinzidenzindex.",
    "c_best_ic": "max mit key= wählt das L, für das mittlerer_index am größten ist",
    "c_sizes": "derselbe Text, auf verschiedene Längen gekürzt: immer weniger Buchstaben pro Spalte",
    "c_kasiski_best": "die Länge, die die meisten Abstände teilt (\"--\", wenn es keine Wiederholungen gibt)",
    "c_right": "wie viele Buchstaben des gefundenen Schlüssels mit den echten übereinstimmen",
    "w_kasiski_says": "Kasiski sagt", "w_ic_says": "Index sagt", "w_key_letters_ok": "richtige Schlüsselbuchstaben",
    "c_given_length": "wir geben der Methode die richtige Länge, 30",
    "c_bar_scale": "jedes # steht für 0.0025 Index (Index × 400), damit die Balken in eine Zeile passen",
    "c_max_tried": "wir probieren Längen bis 40: Bei einem langen Schlüssel ist die richtige Länge nicht klein",
    "freq_table": K.freq_literal(FREQ, "DEUTSCH"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# Der Kasiski-Test in Python: wie die Vigenère-Chiffre fällt

Das ist das Labor zu **[Teil 4 der Kryptografie-Reihe]({ART4})** auf CoinBack Edu.
Im Artikel stehen Babbage, Kasiski und zwei Rätsel, die du mit den interaktiven Werkzeugen löst: **Löse sie zuerst dort**, denn ihre Nachrichten und Schlüssel kommen hier nicht vor.
In diesem Notebook gibt es eine neue Nachricht, mit einem neuen Schlüssel verschlüsselt, und die Arbeit macht der Computer: Du schaust zu, wie er vorgeht.

Eine kleine Begriffskarte (jeder Begriff wird unterwegs noch einmal erklärt):

- **Klartext** und **Geheimtext**: die Nachricht vor und nach dem Verschlüsseln;
- **Schlüssel**: das Wort, das bestimmt, um wie viele Stellen jeder Buchstabe rückt; es wiederholt sich im Kreis und hat darum eine **Länge**;
- **Spalte**: die Geheimtext-Buchstaben, die mit demselben Schlüsselbuchstaben verschlüsselt wurden (zusammen eine Caesar-Chiffre);
- **Wiederholung** und **Abstand**: ein Stück Geheimtext, das noch einmal auftaucht, und wie viele Buchstaben zwischen den beiden Auftritten liegen.

Wir machen vier Dinge:

1. **Kasiski automatisch**: Der Computer sucht die wiederholten Folgen, misst die Abstände und schlägt die Schlüssellänge vor;
2. **Koinzidenzindex**: ein zweites, unabhängiges Maß, das die Länge bestätigt;
3. **Spalten und Chi-Quadrat**: in Spalten zerlegen, eine pro Schlüsselbuchstabe, und jede Spalte wie eine Caesar-Chiffre knacken: Schlüssel und Text kommen von allein heraus;
4. **wenn die Methode den Halt verliert**: eine zu kurze Nachricht, ein zu langer Schlüssel.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.
"""),
        K.md("""
## 0. Die Werkzeuge: Buchstaben als Zahlen

Wie in Teil 3 ist jeder Buchstabe eine Zahl: A = 0, B = 1, … Z = 25. Mit dem Schlüssel verschlüsseln heißt, Nachricht und Schlüssel Buchstabe für Buchstabe zu **addieren** (der Schlüssel wiederholt sich im Kreis);
kommt man über 25, beginnt man wieder bei 0 (man sagt „modulo 26“). Entschlüsseln heißt **subtrahieren**.
Die Funktionen unten tun genau das und heißen `verschluessele` und `entschluessele`. Alle anderen Funktionen des Notebooks bauen wir unterwegs.
"""),
        K.code(tools),
        K.md("""
### Die Rechnung, Schritt für Schritt

Python kennt Buchstaben als Zahlencodes (Unicode): `ord("A")` ist 65, `ord("B")` 66 und so weiter bis `ord("Z")` = 90. Wir wollen A = 0, also ziehen wir `ORD_A` ab.
Das `% 26` („Rest der Division durch 26“) beginnt nach dem Z wieder bei A. Probieren wir die Extremfälle: zwei A, zwei Z (die Summe geht über 25 hinaus und muss „herumlaufen“) und A minus Z, das unter null fällt:
In Python liefert `%` immer ein Ergebnis von 0 bis 25, auch bei einer negativen Zahl.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Zwei Z ergeben 50, und 50 % 26 = 24, also Y. A minus Z ist −25, und −25 % 26 = 1, also B: Verschlüsseln ist eine Addition, die im Kreis läuft.
"""),
        K.md("""
## 1. Eine neue Nachricht

Der zu verschlüsselnde Text ist der Anfang von *Der Froschkönig* aus den *Kinder- und Haus-Märchen* der Brüder Grimm (1812, gemeinfrei, Text von de.wikisource.org): 631 Buchstaben, nachdem er bereinigt ist.
Der Schlüssel hat sieben Buchstaben und ist neu (er steht nicht im Artikel). Wir legen ihn nur zum Verschlüsseln in eine Konstante `KEY`: **Von hier an muss sich der Computer wie ein Feind verhalten**, der nur `geheimtext` in der Hand hat und weder den Text noch den Schlüssel kennt.
Den echten Text brauchen wir erst am Ende, um zu prüfen, ob wir richtig geraten haben.
"""),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, automatisch

Die Idee aus dem Artikel in einer Zeile: Fällt dieselbe Buchstabenfolge des Klartexts zweimal in dieselbe Phase des Schlüssels, wird sie gleich verschlüsselt und taucht im Geheimtext identisch wieder auf.
Der **Abstand** zwischen den beiden Auftritten ist dann ein **Vielfaches der Schlüssellänge**. Hier sucht der Computer *alle* Folgen aus 3 Buchstaben, die sich wiederholen, berechnet alle Abstände und zählt für jede Länge von 2 bis 12, wie viele Abstände sie teilt.

Zwei Warnungen. Eine Folge aus 3 Buchstaben kann sich auch rein zufällig wiederholen: Das sind „Rauschabstände“, die zufällig teilen. Und kleine Längen (2, 3) teilen viele Abstände, nur weil sie klein sind.
Wiederholungen aus 8 Buchstaben dagegen sind fast immer echt: Die geben wir gesondert aus.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
Der Computer hat 56 wiederholte Folgen aus 3 Buchstaben gefunden, zusammen 85 Abstände. Die Wiederholungen aus 8 Buchstaben sind alle Stücke einer einzigen langen, die nach 126 Buchstaben wiederkehrt (126 = 7 × 18).

So liest man die Tabelle: „teilbar“ ist die Zahl der 85 Abstände, die Vielfache dieser Länge sind; „zufällig“ die Zahl, die wir erwarten würden, wären die Abstände beliebige Zahlen (85 geteilt durch die Länge); „Überschuss“ die Differenz, also wie viel die Länge *über den Zufall hinaus* erklärt.
Die 2 teilt `46` Abstände, aber beliebige Zahlen hätten `42.5` ergeben: Überschuss `3.5`, fast nichts. Die 7 teilt `77` Abstände gegen die `12.1` des Zufalls: Überschuss `64.9`, weit vor allen anderen. Die geschätzte Länge ist 7.
"""),
        K.md("""
## 3. Der Koinzidenzindex: eine zweite Meinung

Kasiski schaut auf *Wiederholungen*. Ein anderes Maß schaut auf *Häufigkeiten*: der **Koinzidenzindex** (William Friedman, 1922). Er ist eine Wahrscheinlichkeit: Wenn ich aus demselben Text zufällig zwei Buchstaben ziehe, wie wahrscheinlich sind sie gleich?

- In einem **deutschen** Text sind manche Buchstaben viel häufiger als andere (E, N, I, R), man zieht also oft zwei gleiche: Der Index ist hoch.
- In einem **mit mehreren Alphabeten verschlüsselten** Text sind die Buchstaben durchmischt und alle ungefähr gleich wahrscheinlich: Der Index nähert sich 1/26, dem Wert für zufällige Buchstaben.

Zerlegen wir den Geheimtext in Spalten der **richtigen Länge**, ist jede Spalte eine einzige Caesar-Chiffre: Sie hat wieder die Form des Deutschen, und der Index der Spalte steigt wieder. Bei einer falschen Länge mischt jede Spalte verschiedene Verschiebungen, und der Index bleibt niedrig.
Wir berechnen also den mittleren Index über die Spalten für jede ausprobierte Länge und sehen ihn uns in einem Diagramm an. Als „deutsche“ Vergleichstabelle nehmen wir dieselbe Häufigkeitstabelle wie im Notebook zu Teil 1.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
So liest man es: Das Deutsche hat einen Index von `0.073`, zufällige Buchstaben `0.038`. Jede probierte Länge liefert einen Wert um `0.044`, nahe am Zufall, bis auf eine: Die Länge 7 ergibt `0.083`, deutlich deutsch. Mit der richtigen Länge trägt jede Spalte nur eine Verschiebung, und das Deutsche scheint wieder durch. Die Regel „die erste Länge, deren Index mindestens 90 % des Höchstwerts erreicht“ ergibt 7.
Kasiski und Koinzidenzindex sind zwei unabhängige Maße, das eine schaut auf Wiederholungen, das andere auf Häufigkeiten, und sie stimmen überein: Der Schlüssel hat 7 Buchstaben.
"""),
        K.md("""
## 4. Spalten und Chi-Quadrat: Der Schlüssel kommt von allein

Mit der Länge in der Hand ist jede Spalte eine Caesar-Chiffre, und die Häufigkeitsanalyse übernimmt sie, wie in Teil 1, nur macht sie hier der Computer.
Für jede mögliche Verschiebung (26) vergleichen wir die zurückgeschobene Spalte mit den Häufigkeiten des Deutschen. Der Vergleich heißt **Chi-Quadrat** (χ²): Für jeden Buchstaben nimmt man die Differenz zwischen der Zahl seiner Auftritte und der Zahl, die wir in einem deutschen Text dieser Länge *erwarten* würden,
quadriert sie (so zählen Abweichungen nach oben und unten gleich, und große wiegen schwer) und teilt durch die erwartete Zahl (so wiegt dieselbe Abweichung bei einem seltenen Buchstaben schwerer als bei einem häufigen). Die 26 Buchstaben werden addiert. **Je kleiner die Summe, desto mehr ähnelt die Spalte dem Deutschen.** Die Verschiebung mit der kleinsten Summe liefert den Schlüsselbuchstaben. Im Programm nennen wir diese Summe den „Abstand“ zum Deutschen: Er hat nichts mit dem Abstand zwischen zwei Wiederholungen von vorhin zu tun.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
Für jede Spalte hat die beste Verschiebung einen kleinen Abstand (von `20.8` bis `54.3`), während die zweitbeste weit weg liegt (mindestens `255.3`): kein Zweifel. Der gefundene Schlüssel ist `KIRSCHE`, genau der echte, und der entschlüsselte Text beginnt mit `ESWAREINMALEINEKOENIGSTOCHTER`: „Es war einmal eine Königstochter“, ohne Leerzeichen, weil wir sie entfernt hatten.
Der Computer hat die Vigenère-Chiffre in vier Schritten geknackt (Wiederholungen, Index, Spalten, Chi-Quadrat), ohne den Schlüssel oder mehr von der Sprache zu kennen als die Häufigkeitstabelle.
"""),
        K.md("""
## 5. Wenn die Methode den Halt verliert

Bisher läuft alles glatt, weil die Nachricht lang genug und der Schlüssel kurz genug ist. Nehmen wir uns diese beiden Bequemlichkeiten nacheinander weg.

**Eine zu kurze Nachricht.** Wir behalten nur die ersten 36 Buchstaben des Geheimtexts.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
Bei 36 Buchstaben findet der Computer keine einzige wiederholte Folge: Kasiski hat nichts zu messen. Auch wenn wir ihm die richtige Länge schenken, haben die Spalten nur 5 oder 6 Buchstaben, und das Chi-Quadrat rät mehr oder weniger: Der gefundene Schlüssel ist `KHNSPHE`, und vier von sieben Buchstaben stimmen. Der Text, der dabei herauskommt, ist nicht lesbar.
"""),
        K.md("""
**Ein zu langer Schlüssel.** Jetzt ist der Schlüssel kein Wort, sondern eine ganze Verszeile mit 30 Buchstaben, und der Text (631 Buchstaben) ist derselbe wie zuvor.
Um zu sehen, wie der Halt verloren geht, kürzen wir die Nachricht auf verschiedene Längen und fragen jedes Mal Kasiski, den Koinzidenzindex (den wir diesmal bis 40 ausprobieren) und das Chi-Quadrat, was sie meinen.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Lesen wir die Zeilen. **Kasiski** hat bei 150 Buchstaben nichts zu sagen (`--`, keine Wiederholung) und danach dreimal die 3: ein Teiler von 30, aber nicht die 30. Bei einem Schlüssel von 30 Buchstaben kehrt der Kreis nur alle 30 Buchstaben wieder, in 631 Buchstaben steckt er gut 21 Mal, und fast alle Wiederholungen, die Kasiski findet, sind Zufall.
Der **Koinzidenzindex**, bis 40 probiert, sagt dreimal 30, bei 150 Buchstaben aber 37: Die Spalten sind zu klein, als dass seine Werte verlässlich wären. Und auch bei richtiger Länge braucht das **Chi-Quadrat** Spalten mit genug Buchstaben: Mit 150 Buchstaben sind nur `1/30` Schlüsselbuchstaben richtig (die Länge war ja falsch), mit 300 sind es `27/30`, mit 450 und mit dem ganzen Text `30/30`.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
Die erste Zeile ist, was der Computer mit 300 Buchstaben und der richtigen Länge liest, die zweite der echte Text. Das Deutsche ist gut zu erkennen (`ERWAREINMALEINOKOENIGSTOCHTSRDIDGING…` statt `ESWAREINMALEINEKOENIGSTOCHTERDIEGING…`), aber jeder falsche Schlüsselbuchstabe verdirbt einen Buchstaben von 30: Es bleiben viele Fehler.
Um einen langen Schlüssel zu knacken, braucht man mehr Nachrichtenbuchstaben oder ein wahrscheinliches Wort, das man von Hand rät (das wahrscheinliche Wort aus Teil 5).
"""),
        K.md("""
### Was du mitnehmen kannst

| Schritt | Was er misst | Wann er trägt | Wann er nachgibt |
|---|---|---|---|
| Kasiski | Abstände zwischen wiederholten Folgen | langer Text, kurzer Schlüssel | kurzer Text, langer Schlüssel: wenige echte Wiederholungen |
| Koinzidenzindex | wie sehr eine Spalte der Sprache ähnelt | auch bei kurzen Spalten, solange man einen weiten Bereich von Längen probiert | Spalten aus einem oder zwei Buchstaben: Die Werte werden zu unstet |
| Chi-Quadrat | die Verschiebung, die die Spalte „deutsch“ macht | etwa 15 bis 20 Buchstaben pro Spalte oder mehr | weniger Buchstaben pro Spalte: Der Schlüsselbuchstabe ist geraten |

In einer Zeile: Die Vigenère-Chiffre hält, solange der Text *im Verhältnis zum Schlüssel* kurz ist. Damit es gar keine Wiederholungen mehr gibt, genügt ein Schlüssel, der so lang ist wie die Nachricht: Das ist Teil 5.
"""),
        K.md(f"""
## Wie es weitergeht

- Die Geschichte von Babbage und Kasiski, die Werkzeuge und die zwei Rätsel stehen im **[Artikel zu Teil 4]({ART4})**.
- In **[Teil 5]({ART5})**: Was passiert, wenn der Schlüssel so lang ist wie die Nachricht und sich nie wiederholt (laufender Schlüssel, One-Time-Pad).
- Zum Auffrischen von Caesar und Häufigkeitsanalyse: [das Notebook zu Teil 1]({NB1}); für die Vigenère-Chiffre Schritt für Schritt: [das Notebook zu Teil 3]({NB3}).
- Alle Folgen der Reihe: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Beispielnachricht ist der Anfang von* Der Froschkönig *aus den* Kinder- und Haus-Märchen *der Brüder Grimm (1812, gemeinfrei, de.wikisource.org); der lange Schlüssel ist die erste Zeile von Heinrich Heines* Die Loreley *(1824, gemeinfrei). Die Buchstabenhäufigkeiten des Deutschen sind Näherungswerte, gezählt an fünf deutschen Wikipedia-Artikeln (siehe tools/letter_frequencies.json), dieselben wie in Teil 1.*
"""),
    ]
    return cells


if __name__ == "__main__":
    nb = K.notebook(build(), "de")
    CHECKS = ["56 wiederholte", "85 Abstände", "AZWYPINM: Positionen [163, 289], Abstände [126]",
              "46", "42.5", "3.5", "77", "12.1", "64.9", "Von Kasiski geschätzte Länge: 7",
              "0.073", "0.038", "0.044", "0.083", "Erste Länge mit Index nahe am Höchstwert: 7",
              "20.8", "54.3", "255.3", "Gefundener Schlüssel: KIRSCHE", "ESWAREINMALEINEKOENIGSTOCHTER", "True",
              "Gefundene wiederholte Folgen: 0", "Gefundener Schlüssel: KHNSPHE", "Richtige Schlüsselbuchstaben: 4 / 7",
              "Kasiski sagt -- | Index sagt 37 | richtige Schlüsselbuchstaben 1/30", "Kasiski sagt  3 | Index sagt 30 | richtige Schlüsselbuchstaben 27/30",
              "Kasiski sagt  3 | Index sagt 30 | richtige Schlüsselbuchstaben 30/30",
              "ERWAREINMALEINOKOENIGSTOCHTSRDIDGING"]
    K.finish(nb, OUT, CHECKS)
