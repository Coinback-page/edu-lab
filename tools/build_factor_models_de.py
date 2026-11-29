"""Baut das deutsche Notebook zu 'Dynamische Faktormodelle' (Reihe Märkte) in the edu-lab repo.

Aufruf: python tools/build_factor_models_de.py [repo-root]
Danach ausführen: uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py de/maerkte/01-dynamische-faktormodelle-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "de/maerkte/01-dynamische-faktormodelle-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/de/blog/edu/dynamische-faktormodelle-krypto/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="derselbe Startwert für die drei Märkte: Sie unterscheiden sich nur in den Parametern",
    k_scen_mean="mittlere Korrelation über alle Paare, ohne Diagonale (wie in Abschnitt 2)",
    k_scen_mem="letzter Wert: das Ein-Tages-Gedächtnis jedes Coins, dann der Durchschnitt",
    colon=":",
    c_seed="fester Startwert: jeder Lauf liefert dieselben Zahlen",
    c_days="Anzahl simulierter Tage",
    c_coins="Anzahl simulierter Coins",
    c_burn="die ersten Tage werden verworfen: der Faktor startet bei null und muss erst in sein normales Verhalten finden",
    c_spec="Stärke der eigenen Nachrichten jedes Coins (spezifischer Anteil)",
    c_phi="Gedächtnis des Faktors: wie stark der heutige Faktor vom gestrigen abhängt (zwischen 0 und 1)",
    d_factor="Erzeugt den Marktfaktor Tag für Tag: heutiges m = phi x gestriges m + ein Zufallsstoß.",
    k_shock="der Stoß hat die Stärke sqrt(1 - phi^2): so hat der Faktor immer die Varianz 1, egal welches phi",
    k_ar="der „dynamische“ Teil: der heutige Wert erinnert sich an den gestrigen",
    k_burn="die Anlaufphase wird weggeworfen",
    d_coins="Rendite jedes Coins = Ladung x Faktor + spezifischer Anteil. Liefert eine Tabelle Tage x Coins.",
    k_specific="ein unabhängiger Stoß für jeden Coin und jeden Tag: die „eigene Geschichte“",
    k_outer="np.outer multipliziert jeden Faktorwert mit jeder Ladung: heraus kommt eine Tabelle Tage x Coins",
    k_rng="der Zufallszahlengenerator, mit dem Startwert gestartet: gleicher Startwert, gleiche Zahlen",
    k_loads="eine Ladung pro Coin, zwischen 0,4 (kaum empfindlich) und 1,6 (sehr empfindlich)",
    k_names="erfundene Namen: sim01, sim02... (das sind simulierte Coins, es gibt sie nicht)",
    k_display="zeigt alle Spalten der Tabelle, ohne Auslassungspunkte in der Mitte",
    p_simulated="SIMULIERTE DATEN: kein echter Coin, keine Marktdaten.",
    p_shape="(Tage, Coins)",
    t_factor="Der verborgene Marktfaktor (simuliert)",
    l_load="Ladung",
    t_two_coins="Zwei simulierte Coins: der empfindlichste und der am wenigsten empfindliche",
    x_day="Tag",
    k_pick="argmax/argmin: die Position der höchsten und der niedrigsten Ladung",
    d_lag1="Korrelation zwischen der Reihe von heute und der von gestern (Ein-Tages-Gedächtnis).",
    k_lag1="x[:-1] sind die Tage 0 bis n-2, x[1:] die Tage 1 bis n-1: jeder Wert neben seinem Nachfolger",
    k_sameseed="jedes Mal derselbe Startwert: nur phi ändert sich, der Vergleich ist also fair",
    p_memory="Korrelation zwischen heute und gestern",
    k_zip="zip ordnet jedem Diagramm (ax) seinen phi-Wert zu",
    k_corr="die Tabelle der Korrelationen zwischen allen Coin-Paaren (von -1 bis +1)",
    k_offdiag="die Diagonale ist die Korrelation eines Coins mit sich selbst (immer 1): ~np.eye entfernt sie",
    k_nofactor="dasselbe Experiment mit abgeschaltetem Faktor (alles null): es bleiben nur die eigenen Geschichten",
    p_mean_corr="Mittlere Korrelation zweier Coins, mit Faktor",
    p_mean_corr_nofactor="Mittlere Korrelation zweier Coins, ohne Faktor",
    t_with="Mit gemeinsamem Faktor",
    t_without="Ohne Faktor (nur eigene Geschichten)",
    k_vminmax="die Farbskala reicht immer von -1 bis +1, damit sich beide Bilder vergleichen lassen",
    l_corr="Korrelation",
    d_pca="Findet allein aus den Renditen die Richtungen gemeinsamer Bewegung (Hauptkomponenten).",
    k_standardise="jeder Coin wird auf Mittelwert 0 und Streuung 1 gebracht, damit keiner mehr zählt, nur weil er stärker schwankt",
    k_cov="Kovarianzmatrix: wie die Coins gemeinsam schwanken (nach dem Standardisieren entspricht sie den Korrelationen)",
    k_eigh="Eigenwerte und Eigenvektoren: die Eigenvektoren sind die Richtungen, die Eigenwerte sagen, wie viel Schwankung jede erklärt",
    k_order="np.argsort sortiert vom Kleinsten zum Größten; [::-1] dreht um: die wichtigste Komponente zuerst",
    k_scores="die Daten auf eine Richtung zu projizieren ergibt eine Zeitreihe: den geschätzten Faktor",
    p_shares="Anteil der erklärten Schwankung der ersten Komponenten",
    p_component="Komponente",
    k_sign="das Vorzeichen einer Komponente ist willkürlich (+ oder - ist dieselbe Richtung): wir richten es nur für den Vergleich am wahren Faktor aus",
    p_recovered="Korrelation zwischen geschätztem und wahrem Faktor",
    t_scree="Wie viel Schwankung jede Komponente erklärt",
    x_component="Komponente",
    y_share="% der Schwankung",
    k_lambda="eine Mini-Funktion: bringt eine Reihe auf Mittelwert 0 und Streuung 1",
    l_true="wahr",
    l_estimated="geschätzt",
    t_compare="Wahrer und geschätzter Faktor (erste 120 Tage)",
    d_loads="Schätzt die Ladung jedes Coins: wie stark er sich im Mittel bewegt, wenn sich der Faktor um 1 bewegt.",
    k_unit="der geschätzte Faktor hat eine willkürliche Skala: wir bringen ihn auf Streuung 1",
    k_slope="Steigung der Regressionsgeraden = Kovarianz(Coin, Faktor) / Varianz(Faktor)",
    k_scale="die geschätzten Ladungen liegen in der Skala des geschätzten Faktors (Streuung 1): zum Vergleich multiplizieren wir die wahren mit der Streuung des wahren Faktors",
    h_true="wahre Ladung",
    h_estimated="geschätzte Ladung",
    p_corr_loads="Korrelation zwischen wahren und geschätzten Ladungen",
    k_share="Anteil der Schwankung jedes Coins, der auf den Faktor zurückgeht: Ladung^2 / (Ladung^2 + spezifisch^2)",
    p_most="Coin, der am stärksten dem Markt folgt",
    p_least="Coin, der am meisten seine eigenen Wege geht",
    k_diagonal="die Diagonale: bei perfekter Schätzung läge jeder Punkt auf dieser Linie",
    t_loads="Geschätzte und wahre Ladungen",
    d_scenario="Simuliert einen Markt mit Gedächtnis phi und mit load_scale multiplizierten Ladungen; liefert vier Messwerte.",
    k_scen="drei simulierte Märkte: ruhig, unter Stress (mehr Gedächtnis und höhere Ladungen) und nur mehr Gedächtnis",
    s_calm="ruhig",
    s_stress="Stress",
    s_stress_phi="nur mehr Gedächtnis",
    p_scale="Ladungsskala",
    p_corr="mittlere Korrelation",
    p_pc1="Komp. 1",
    p_ac="mittleres Gedächtnis",
    c_phi_lag="geringes Gedächtnis des Faktors: so ist der Gipfel bei der richtigen Verzögerung gut zu sehen",
    c_load_min="kleinstmögliche Ladung (kaum empfindlich)",
    c_load_max="größtmögliche Ladung (sehr empfindlich)",
    c_lag_load="Ladung, mit der der verzögerte Coin dem Faktor folgt",
    c_max_lag="ausprobierte Verzögerungen: von -MAX_LAG bis +MAX_LAG Tage",
    c_delay="Tage Verzögerung, mit der der Coin auf den Faktor reagiert",
    k_newseed="ein anderer Startwert, damit wir die Zahlen von vorhin nicht wiederverwenden",
    k_delayed="der heutige Coin reagiert auf den Faktor von vor DELAY Tagen (wir lassen die letzten DELAY Tage des Faktors weg)",
    k_today="der Faktor, auf die Tage des Coins ausgerichtet",
    d_cross="Korrelation zwischen x und y, wenn y um „lag“ Tage verschoben ist (positiver lag: y kommt nach x).",
    k_shift="beide Reihen werden gekürzt, damit die verglichenen Tage die richtigen sind",
    p_lag="Verzögerung",
    k_best="max mit key: die Verzögerung mit der höchsten Korrelation",
    p_best="Verzögerung mit der höchsten Korrelation",
    x_lag="Verzögerung (Tage)",
    t_cross="Korrelation zwischen Faktor und Coin bei jeder Verzögerung",
)

cells = [
    md(f"""
# Dynamische Faktormodelle in Python: den verborgenen Faktor sichtbar machen

Das ist das Labor zum **[Artikel über dynamische Faktormodelle]({ART})** von CoinBack Edu. Im Artikel stehen die Idee (wenige verborgene Faktoren bewegen viele Reihen), ihre Geschichte, ein durchgerechnetes Beispiel und zwei Rätsel für Stift und Papier: **lies ihn zuerst, seine Zahlen und Lösungen wiederholen wir hier nicht**. In diesem Notebook machen wir neue Experimente.

**Alle Daten in diesem Notebook sind simuliert**, vom Computer mit festem Startwert erzeugt: Es gibt keinen echten Coin und keine Marktdaten, und nichts, was du siehst, sagt etwas darüber, was ein Kurs tun wird. Es dient nur dazu, einen Mechanismus von innen zu beobachten: In einem simulierten Experiment **kennen wir die Wahrheit** (den Faktor und die Ladungen) und können prüfen, ob die Methoden sie wiederfinden.

Wir machen fünf Dinge:

1. einen Marktfaktor mit Gedächtnis und zwölf Coins simulieren, die ihm folgen;
2. die Korrelationstabelle ansehen und verstehen, warum „alles gemeinsam“ steigt und fällt;
3. den verborgenen Faktor **nur** aus den Renditen der Coins wiederfinden;
4. schätzen, wie empfindlich jeder Coin auf den Faktor reagiert, und mit den wahren Ladungen vergleichen;
5. die Bedingungen ändern (ruhiger Markt, Markt unter Stress, verzögerte Reaktionen) und sehen, was sich ändert.

Eine Zelle ausführen: anklicken und **Umschalt + Eingabe** drücken. Du kannst jede Zahl ändern, du machst nichts kaputt.

*Dieses Labor ist lehrreich gedacht: Es beschreibt ein statistisches Verfahren und gibt weder Anlageberatung noch Kursprognosen.*
"""),
    md("""
## 1. Ein Faktor mit Gedächtnis und zwölf simulierte Coins

Gehen wir zur Idee zurück: Die Rendite eines Coins an einem Tag ist

**Rendite = Ladung × Faktor + spezifischer Anteil**

Der **Faktor** *m* ist der Zustand des Marktes, den wir nicht beobachten. Die **Ladung** sagt, wie stark der Coin ihn spürt. Der **spezifische Anteil** ist seine eigene Geschichte, unabhängig von den anderen.

Hier kommt das „Dynamische“ ins Spiel: Der Faktor ist nicht jeden Tag ein unabhängiger Würfelwurf, er hat **Gedächtnis**. Wir nehmen die einfachste Regel:

**heutiges m = φ × gestriges m + ein Zufallsstoß**

mit φ (dem griechischen Buchstaben *phi*) zwischen 0 und 1. Bei φ nahe 0 vergisst der Faktor das Gestern; bei φ nahe 1 zieht er lange nach. Im Code heißen die Coins `sim01`, `sim02`... und sind erfunden.
"""),
    code(SETUP, T),
    md("""
Jede Zeile der Tabelle ist ein Tag, jede Spalte ein simulierter Coin: Zahlen wie die „Tagesrenditen in %“ im Artikel, aber vom Programm erzeugt. Wir zeichnen den Faktor (den wir in Wirklichkeit nicht sähen) und zwei Coins: den mit der höchsten und den mit der niedrigsten Ladung.
"""),
    code(PLOT1, T),
    md("""
Der Coin mit hoher Ladung folgt der Form des Faktors, mit viel „Rauschen“ obendrauf: Das ist sein spezifischer Anteil. Der mit niedriger Ladung folgt ihm viel weniger. Keiner von beiden ist mit dem Faktor identisch.

### Das Gedächtnis, gemessen

Den Wert von φ erkennt man an einem einfachen Maß: der **Korrelation zwischen heute und gestern** der Reihe (der *Autokorrelation* mit einem Tag Abstand). Liegt sie nahe 0, sagt das Gestern nichts über heute; liegt sie nahe 1, ist heute fast wie gestern. Wir probieren drei Werte für φ, alles andere gleich.
"""),
    code(MEMORY, T),
    md("""
Bei dieser Regel liegt die Korrelation zwischen heute und gestern nahe bei φ (nicht genau: wir haben nur 500 Tage, und eine endliche Stichprobe schwankt). Bei φ = 0 ist das Bild eine Wolke unverbundener Punkte, bei φ = 0,9 hat es lange, langsame Wellen. **Der Faktor ist dieselbe Art von Objekt; nur wie viel er sich merkt, ändert sich.**

## 2. Warum alles gemeinsam geht: die Korrelationstabelle

Die **Korrelation** zweier Reihen reicht von -1 (sie bewegen sich gegenläufig) bis +1 (immer gleichläufig). Bei 12 Coins gibt es 66 Paare: Wir tragen sie in eine Tabelle ein und färben sie (rot = positive, blau = negative Korrelation). Daneben dasselbe Experiment mit abgeschaltetem Faktor.
"""),
    code(CORR, T),
    md("""
Die Coins sind mit **unabhängigen** spezifischen Anteilen gebaut: Zwischen ihnen gibt es keine direkte Verbindung. Trotzdem ist mit eingeschaltetem Faktor fast jedes Paar positiv korreliert: Das Einzige, was sie teilen, ist der Faktor. Ohne Faktor ist die Tabelle fast leer: Die kleinen Werte, die bleiben, sind reiner Zufall einer endlichen Stichprobe.

Das ist die Antwort auf die Eingangsfrage des Artikels: **Um „alles gleichzeitig rot“ zu sehen, braucht es keine 12 Ursachen, eine verborgene genügt.**

## 3. Den Faktor allein aus den Renditen wiederfinden

Im echten Leben haben wir den Faktor nicht: Wir haben nur die Renditetabelle. Lässt sich der Faktor daraus zurückgewinnen? Der Artikel erwähnt das Verfahren der **Hauptkomponenten** (Stock und Watson). Die Idee: die Kombination der Reihen suchen, die am stärksten schwankt; gibt es einen gemeinsamen Faktor, ähnelt diese Kombination ihm.

Die Rechnung in Kürze: jede Reihe standardisieren, die Kovarianzmatrix berechnen und mit `np.linalg.eigh` ihre Hauptrichtungen suchen. Die Algebra musst du nicht verstehen: Du sollst sehen, dass es funktioniert.
"""),
    code(PCA, T),
    md("""
Zwei Dinge fallen auf. Erstens: Die erste Komponente erklärt allein einen viel größeren Anteil als die anderen, die alle nah beieinander liegen (das ist das „Rauschen“ der eigenen Geschichten). Zweitens: Der geschätzte Faktor liegt sehr nah am wahren, **obwohl das Verfahren ihn nie gesehen hat**. Das Vorzeichen war das Einzige, was wir von Hand ausrichten mussten, weil +Faktor und −Faktor dieselbe Richtung beschreiben.

Mit echten Daten gibt es die Wahrheit nicht: Deshalb schaut man, bevor man einem Faktor traut, auf Balkendiagramme wie dieses („wie viele Faktoren gibt es?“) und vergleicht verschiedene Verfahren, wie der Artikel bei den Grenzen sagt.

## 4. Die Ladungen schätzen: wie „marktgetrieben“ ist jeder Coin

Jetzt, da wir einen geschätzten Faktor haben, können wir für jeden Coin eine **Regression** rechnen: die Gerade suchen, die seine Rendite mit dem Faktor verbindet. Die Steigung der Geraden ist die Schätzung seiner Ladung. Hier vergleichen wir mit den wahren Ladungen, die wir in der simulierten Welt kennen.
"""),
    code(LOADS, T),
    md("""
Die geschätzten Ladungen liegen nah an den wahren (die Punkte sitzen nahe an der Diagonale). Beachte das Wort „Skala“: Ein verborgener Faktor lässt sich mit 2 multiplizieren und die Ladungen durch 2 teilen, ohne dass sich etwas Beobachtbares ändert, also **ist seine Skala eine Konvention**: Wir haben sie auf Streuung 1 festgelegt.

Die letzte Tabelle ist die Trennung aus dem Artikel in statistischer Form: Für jeden Coin, welcher Teil der Schwankung vom Markt kommt und welcher ihm selbst gehört. Ein Coin mit hoher Ladung ist „marktgetriebener“; einer mit niedriger geht eher seine eigenen Wege. **Das beschreibt die Vergangenheit dieser Stichprobe, nicht, was geschehen wird.**

## 5. Was sich ändert, wenn sich die Bedingungen ändern

Zwei Regler, zwei verschiedene Wirkungen:

- die **Ladungen** (wie stark die Coins den Faktor spüren) bestimmen, wie stark sie untereinander korreliert sind;
- das **Gedächtnis** φ bestimmt, wie sehr jede Reihe ihrem Vortag ähnelt.

Wir simulieren drei fiktive Märkte: einen „ruhigen“ (wenig Gedächtnis, niedrige Ladungen), einen „unter Stress“ (viel Gedächtnis und hohe Ladungen: alle Coins reagieren stark auf den Faktor) und einen mit mehr Gedächtnis, aber denselben niedrigen Ladungen wie der erste. Der Artikel sagt bei den Grenzen, dass unter Stress die Korrelationen oft steigen: Hier bauen wir es von Hand nach.
"""),
    code(REGIMES, T),
    md("""
Vergleiche die drei Zeilen. Zwischen „ruhig“ und „nur mehr Gedächtnis“ **ändert sich die mittlere Korrelation zwischen den Coins kaum** (nur das mittlere Gedächtnis jeder Reihe ändert sich). Was die Korrelation und den Anteil der ersten Komponente steigen lässt, sind die **Ladungen**: Wenn alle Coins den Faktor stärker spüren, wird die Tabelle fast ganz rot. Das ist die simulierte Fassung von „unter Stress bewegen sich alle gemeinsam“.

## 6. Die wirklich „dynamische“ Seite: verzögerte Reaktionen

Bisher reagierte jeder Coin am selben Tag auf den Faktor. Das dynamische Modell des Artikels erlaubt auch verzögerte Reaktionen. Damit der Effekt hervortritt, nehmen wir einen Faktor mit wenig Gedächtnis. Wir bauen einen Coin, der **mit zwei Tagen Verzögerung** auf den Faktor reagiert, und messen die Korrelation zwischen Faktor und Coin, indem wir eine Reihe gegen die andere verschieben (die **Kreuzkorrelation**).
"""),
    code(LAG, T),
    md("""
Betrachtet man nur „denselben Tag“ (Verzögerung 0), ist die Korrelation niedrig: Ein naiver Beobachter würde sagen, der Coin habe mit dem Faktor nichts zu tun. Bei der richtigen Verzögerung erscheint sie dagegen ganz deutlich. **Wer die Verzögerung nicht sucht, sieht den Zusammenhang nicht**: So ist „dynamisch“ im Artikel gemeint.

Eine Warnung: Hier haben wir die Verzögerung selbst gebaut und kennen sie genau. In echten Daten sind Verzögerungen nicht fest und ändern sich mit der Zeit, und nichts davon sagt, was ein Kurs tun wird: Das Verfahren beschreibt einen Zusammenhang, der schon eingetreten ist, es liefert kein Signal, nach dem man handeln könnte.

## Probier es selbst

- Setze in der ersten Zelle `PHI` auf 0.1 und dann auf 0.95 und führe alles neu aus: Was ändert sich im Bild des Faktors? Und bei den Korrelationen zwischen den Coins?
- Setze `N_COINS` auf 3 und dann auf 100: Wird der geschätzte Faktor genauer oder ungenauer? (Mit mehr Reihen mittelt sich das Rauschen der eigenen Geschichten heraus.)
- Ändere in Abschnitt 6 `DELAY` auf 0 und auf 4: Wo liegt der Gipfel?
- Setze `SIGMA_SPEC` auf 3: Die eigenen Geschichten werden viel stärker. Was passiert mit dem Anteil der ersten Komponente?
"""),
    md(f"""
## Weiterlesen

- Die Idee, die Geschichte (von der Psychologie bis zum *Nowcasting*), das durchgerechnete Beispiel und die zwei Rätsel stehen im **[Artikel]({ART})**.
- Weitere Artikel und Labore: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Alle Daten sind mit einem Zufallszahlengenerator mit festem Startwert simuliert; nichts in diesem Notebook sind Marktdaten oder Anlageempfehlungen.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "de"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
