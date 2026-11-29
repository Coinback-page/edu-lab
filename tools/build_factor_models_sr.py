"""Pravi srpski notebook za 'Dinamički faktorski modeli' (serija Tržišta) in the edu-lab repo.

Upotreba: python tools/build_factor_models_sr.py [repo-root]
Zatim pokrenuti: uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py sr/trzista/01-dinamicki-faktorski-modeli-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/trzista/01-dinamicki-faktorski-modeli-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/rs/blog/edu/dinamicki-faktorski-modeli-kripto/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="isto seme za sva tri tržišta: razlikuju se samo po parametrima",
    k_scen_mean="prosečna korelacija po parovima, bez dijagonale (kao u odeljku 2)",
    k_scen_mem="poslednja vrednost: jednodnevno pamćenje svake kriptovalute, pa prosek",
    colon=":",
    c_seed="fiksno seme: svako izvršavanje daje iste brojeve",
    c_days="broj simuliranih dana",
    c_coins="broj simuliranih kriptovaluta",
    c_burn="prvi dani se odbacuju: faktor kreće od nule i prvo treba da uđe u svoje uobičajeno ponašanje",
    c_spec="jačina sopstvenih vesti svake kriptovalute (specifični deo)",
    c_phi="pamćenje faktora: koliko današnji faktor zavisi od jučerašnjeg (između 0 i 1)",
    d_factor="Pravi tržišni faktor dan po dan: današnje m = phi x jučerašnje m + slučajan udar.",
    k_shock="udar ima jačinu sqrt(1 - phi^2): tako faktor uvek ima varijansu 1, bez obzira na phi",
    k_ar="„dinamički“ deo: današnja vrednost pamti jučerašnju",
    k_burn="odbacujemo uvodne dane",
    d_coins="Prinos svake kriptovalute = opterećenje x faktor + specifični deo. Vraća tabelu dani x kriptovalute.",
    k_specific="nezavisan udar za svaku kriptovalutu i svaki dan: njena „sopstvena priča“",
    k_outer="np.outer množi svaku vrednost faktora sa svakim opterećenjem: dobija se tabela dani x kriptovalute",
    k_rng="generator slučajnih brojeva, pokrenut semenom: isto seme, isti brojevi",
    k_loads="jedno opterećenje po kriptovaluti, između 0,4 (jedva osetljiva) i 1,6 (veoma osetljiva)",
    k_names="izmišljena imena: sim01, sim02... (to su simulirane kriptovalute, ne postoje)",
    k_display="prikazuje sve kolone tabele, bez tri tačke na sredini",
    p_simulated="SIMULIRANI PODACI: nijedna prava kriptovaluta, nikakvi tržišni podaci.",
    p_shape="(dani, kriptovalute)",
    t_factor="Skriveni tržišni faktor (simuliran)",
    l_load="opterećenje",
    t_two_coins="Dve simulirane kriptovalute: najosetljivija i najmanje osetljiva na faktor",
    x_day="dan",
    k_pick="argmax/argmin: položaj najvišeg i najnižeg opterećenja",
    d_lag1="Korelacija između današnje i jučerašnje vrednosti serije (pamćenje od jednog dana).",
    k_lag1="x[:-1] su dani od 0 do n-2, x[1:] dani od 1 do n-1: svaka vrednost uz svoju sledeću",
    k_sameseed="svaki put isto seme: menja se samo phi, pa je poređenje pošteno",
    p_memory="korelacija između danas i juče",
    k_zip="zip uparuje svaki grafikon (ax) sa njegovom vrednošću phi",
    k_corr="tabela korelacija između svih parova kriptovaluta (od -1 do +1)",
    k_offdiag="dijagonala je korelacija kriptovalute same sa sobom (uvek 1): ~np.eye je izbacuje",
    k_nofactor="isti eksperiment sa isključenim faktorom (sve nule): ostaju samo sopstvene priče",
    p_mean_corr="Prosečna korelacija dve kriptovalute, sa faktorom",
    p_mean_corr_nofactor="Prosečna korelacija dve kriptovalute, bez faktora",
    t_with="Sa zajedničkim faktorom",
    t_without="Bez faktora (samo sopstvene priče)",
    k_vminmax="skala boja uvek ide od -1 do +1, da bi se oba grafikona mogla porediti",
    l_corr="korelacija",
    d_pca="Iz samih prinosa izvlači pravce zajedničkog kretanja (glavne komponente).",
    k_standardise="svaka kriptovaluta se svodi na prosek 0 i raspon 1, da nijedna ne važi više samo zato što jače oscilira",
    k_cov="matrica kovarijanse: kako se kriptovalute zajedno menjaju (posle standardizacije poklapa se sa korelacijama)",
    k_eigh="sopstvene vrednosti i sopstveni vektori: vektori su pravci, a vrednosti kažu koliko promenljivosti svaki objašnjava",
    k_order="np.argsort sortira od najmanjeg; [::-1] obrće: prvo najvažnija komponenta",
    k_scores="projektovanjem podataka na jedan pravac dobija se vremenska serija: procenjeni faktor",
    p_shares="Udeo promenljivosti koji objašnjavaju prve komponente",
    p_component="komponenta",
    k_sign="znak komponente je proizvoljan (+ ili - je isti pravac): poravnavamo ga sa pravim faktorom samo radi poređenja",
    p_recovered="Korelacija između procenjenog i pravog faktora",
    t_scree="Koliko promenljivosti objašnjava svaka komponenta",
    x_component="komponenta",
    y_share="% promenljivosti",
    k_lambda="mini-funkcija: svodi seriju na prosek 0 i raspon 1",
    l_true="pravi",
    l_estimated="procenjeni",
    t_compare="Pravi i procenjeni faktor (prvih 120 dana)",
    d_loads="Procenjuje opterećenje svake kriptovalute: koliko se u proseku pomeri kad se faktor pomeri za 1.",
    k_unit="procenjeni faktor ima proizvoljnu skalu: svodimo ga na raspon 1",
    k_slope="nagib regresione prave = kovarijansa(kriptovaluta, faktor) / varijansa(faktor)",
    k_scale="procenjena opterećenja su u skali procenjenog faktora (raspon 1): da bismo ih poredili, prava množimo rasponom pravog faktora",
    h_true="pravo opterećenje",
    h_estimated="procenjeno opterećenje",
    p_corr_loads="Korelacija između pravih i procenjenih opterećenja",
    k_share="udeo promenljivosti svake kriptovalute koji potiče od faktora: opterećenje^2 / (opterećenje^2 + specifični deo^2)",
    p_most="Kriptovaluta koja najviše prati tržište",
    p_least="Kriptovaluta koja najviše ide svojim putem",
    k_diagonal="dijagonala: kod savršene procene sve tačke bi ležale na ovoj liniji",
    t_loads="Procenjena i prava opterećenja",
    d_scenario="Simulira tržište sa pamćenjem phi i opterećenjima pomnoženim sa load_scale; vraća četiri mere.",
    k_scen="tri simulirana tržišta: mirno, pod stresom (više pamćenja i jača opterećenja) i samo više pamćenja",
    s_calm="mirno",
    s_stress="stres",
    s_stress_phi="samo više pamćenja",
    p_scale="skala opterećenja",
    p_corr="prosečna korelacija",
    p_pc1="komp. 1",
    p_ac="prosečno pamćenje",
    c_phi_lag="malo pamćenje faktora: tako se vrh na pravom kašnjenju lepo vidi",
    c_load_min="najmanje moguće opterećenje (jedva osetljiva)",
    c_load_max="najveće moguće opterećenje (veoma osetljiva)",
    c_lag_load="opterećenje kojim zakasnela kriptovaluta prati faktor",
    c_max_lag="isprobana kašnjenja: od -MAX_LAG do +MAX_LAG dana",
    c_delay="broj dana kašnjenja sa kojim kriptovaluta reaguje na faktor",
    k_newseed="drugo seme, da ne koristimo ponovo iste brojeve",
    k_delayed="današnja kriptovaluta reaguje na faktor od pre DELAY dana (odsecamo poslednjih DELAY dana faktora)",
    k_today="faktor, poravnat sa danima kriptovalute",
    d_cross="Korelacija između x i y kada je y pomerena za „lag“ dana (pozitivan lag: y dolazi posle x).",
    k_shift="skraćujemo obe serije da bi poređeni dani bili pravi",
    p_lag="kašnjenje",
    k_best="max sa key: kašnjenje koje daje najvišu korelaciju",
    p_best="Kašnjenje sa najvišom korelacijom",
    x_lag="kašnjenje (dani)",
    t_cross="Korelacija između faktora i kriptovalute za svako kašnjenje",
)

cells = [
    md(f"""
# Dinamički faktorski modeli u Pythonu: kako da se skriveni faktor pojavi

Ovo je laboratorija uz **[članak o dinamičkim faktorskim modelima]({ART})** CoinBack Edu. U članku su ideja (nekoliko skrivenih faktora pokreće mnogo serija), njena istorija, jedan rešen primer i dve zagonetke za olovku i papir: **pročitaj ga prvo, njegovi brojevi i rešenja ovde se ne ponavljaju**. U ovoj beležnici radimo nove eksperimente.

**Svi podaci u ovoj beležnici su simulirani**, računar ih pravi sa fiksnim semenom: nema nijedne prave kriptovalute ni tržišnih podataka, i ništa što vidiš ne govori šta će cena uraditi. Služi samo da mehanizam vidiš iznutra: u simuliranom eksperimentu **znamo istinu** (faktor i opterećenja) pa možemo da proverimo da li je metode ponovo pronalaze.

Radićemo pet stvari:

1. simulirati tržišni faktor sa pamćenjem i dvanaest kriptovaluta koje ga prate;
2. pogledati tabelu korelacija i razumeti zašto se „sve kreće zajedno“;
3. pronaći skriveni faktor koristeći **samo** prinose kriptovaluta;
4. proceniti koliko je svaka kriptovaluta osetljiva na faktor i uporediti sa pravim opterećenjima;
5. promeniti uslove (mirno tržište, tržište pod stresom, zakasnele reakcije) i videti šta se menja.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da promeniš bilo koji broj, ništa nećeš pokvariti.

*Ova laboratorija je edukativna: opisuje statistički metod i ne daje ni finansijske savete ni prognoze cena.*
"""),
    md("""
## 1. Faktor sa pamćenjem i dvanaest simuliranih kriptovaluta

Krenimo od ideje: prinos kriptovalute u jednom danu je

**prinos = opterećenje × faktor + specifični deo**

**Faktor** *m* je stanje tržišta, koje ne posmatramo. **Opterećenje** kaže koliko ga kriptovaluta oseća. **Specifični deo** je njena sopstvena priča, nezavisna od ostalih.

Tu ulazi „dinamički“: faktor nije svaki dan nezavisno bacanje kocke, on ima **pamćenje**. Koristimo najprostije pravilo:

**današnje m = φ × jučerašnje m + slučajan udar**

gde je φ (grčko slovo *fi*) između 0 i 1. Kad je φ blizu 0, faktor zaboravlja juče; kad je blizu 1, vuče se dugo. U kodu se kriptovalute zovu `sim01`, `sim02`... i izmišljene su.
"""),
    code(SETUP, T),
    md("""
Svaki red tabele je jedan dan, a svaka kolona jedna simulirana kriptovaluta: brojevi kao „dnevni prinosi u %“ iz članka, ali ih pravi program. Crtamo faktor (koji u stvarnosti ne bismo videli) i dve kriptovalute: onu sa najvišim i onu sa najnižim opterećenjem.
"""),
    code(PLOT1, T),
    md("""
Kriptovaluta sa visokim opterećenjem prati oblik faktora, uz mnogo „šuma“ povrh: to je njen specifični deo. Ona sa niskim opterećenjem prati ga mnogo manje. Nijedna nije identična faktoru.

### Pamćenje, izmereno

Vrednost φ vidi se iz jedne jednostavne mere: **korelacije između danas i juče** u seriji (*autokorelacije* sa razmakom od jednog dana). Ako je blizu 0, juče ništa ne govori o danas; ako je blizu 1, danas je skoro isto što i juče. Isprobavamo tri vrednosti φ, sve ostalo isto.
"""),
    code(MEMORY, T),
    md("""
Po ovom pravilu korelacija između danas i juče je blizu φ (ne tačno: imamo samo 500 dana, a konačan uzorak malo varira). Kad je φ = 0, grafikon je oblak nepovezanih tačaka, a kad je φ = 0,9, ima duge, spore talase. **Faktor je ista vrsta objekta; menja se samo koliko pamti.**

## 2. Zašto se kreću zajedno: tabela korelacija

**Korelacija** dve serije ide od -1 (kreću se u suprotnim smerovima) do +1 (uvek u istom smeru). Sa 12 kriptovaluta ima 66 parova: stavljamo ih u tabelu i bojimo (crveno = pozitivna korelacija, plavo = negativna). Pored je isti eksperiment sa isključenim faktorom.
"""),
    code(CORR, T),
    md("""
Kriptovalute su napravljene sa **nezavisnim** specifičnim delovima: među njima nema direktne veze. Pa ipak, sa uključenim faktorom skoro svaki par je pozitivno korelisan: jedino što dele je faktor. Sa isključenim faktorom tabela je skoro prazna: male vrednosti koje ostanu su čista slučajnost konačnog uzorka.

To je odgovor na uvodno pitanje članka: **da bi se videlo „sve crveno odjednom“, ne treba 12 uzroka, dovoljan je jedan skriveni.**

## 3. Pronalaženje faktora iz samih prinosa

U stvarnom životu faktor nemamo: imamo samo tabelu prinosa. Može li se doći do faktora? Članak pominje metod **glavnih komponenti** (Stock i Watson). Ideja: tražiti kombinaciju serija koja se najviše menja; ako postoji zajednički faktor, ta kombinacija liči na njega.

Račun ukratko: standardizuje se svaka serija, izračuna se matrica kovarijanse i njeni glavni pravci traže se pomoću `np.linalg.eigh`. Ne moraš da razumeš algebru: treba da vidiš da radi.
"""),
    code(PCA, T),
    md("""
Dve stvari su vredne pažnje. Prvo: prva komponenta sama objašnjava mnogo veći udeo od ostalih, koje su sve blizu jedna drugoj (to je „šum“ sopstvenih priča). Drugo: procenjeni faktor je veoma blizu pravog, **iako ga metod nikad nije video**. Znak je jedino što smo morali da poravnamo ručno, jer +faktor i −faktor opisuju isti pravac.

Sa stvarnim podacima istina nije dostupna: zato se, pre nego što se poveruje nekom faktoru, gledaju stubasti grafikoni kao ovaj („koliko ima faktora?“) i porede različiti metodi, kao što članak kaže u ograničenjima.

## 4. Procena opterećenja: koliko je svaka kriptovaluta „tržišna“

Sada kad imamo procenjeni faktor, za svaku kriptovalutu možemo da napravimo **regresiju**: da nađemo pravu koja povezuje njen prinos sa faktorom. Nagib prave je procena njenog opterećenja. Ovde poredimo sa pravim opterećenjima, koja u simuliranom svetu poznajemo.
"""),
    code(LOADS, T),
    md("""
Procenjena opterećenja su blizu pravih (tačke leže blizu dijagonale). Primeti reč „skala“: skriveni faktor može da se pomnoži sa 2, a opterećenja podele sa 2, bez ikakve vidljive razlike, pa je **njegova skala dogovor**: mi smo je fiksirali na standardnu devijaciju 1.

Poslednja tabela je razdvajanje iz članka u statističkom obliku: za svaku kriptovalutu, koji deo promenljivosti dolazi od tržišta, a koji je njen sopstveni. Kriptovaluta sa visokim opterećenjem je „tržišnija“; ona sa niskim više ide svojim putem. **Ovo opisuje prošlost ovog uzorka, ne kaže šta će se desiti.**

## 5. Šta se menja kad se promene uslovi

Dva dugmeta, dva različita efekta:

- **opterećenja** (koliko kriptovalute osećaju faktor) određuju koliko su međusobno korelisane;
- **pamćenje** φ određuje koliko svaka serija liči na samu sebe od prethodnog dana.

Simuliramo tri izmišljena tržišta: „mirno“ (malo pamćenje, niska opterećenja), „pod stresom“ (veliko pamćenje i visoka opterećenja: sve kriptovalute snažno reaguju na faktor) i jedno sa više pamćenja, ali istim niskim opterećenjima kao prvo. Članak u ograničenjima kaže da pod stresom korelacije često rastu: ovde to pravimo ručno.
"""),
    code(REGIMES, T),
    md("""
Uporedi tri reda. Između „mirno“ i „samo više pamćenja“ prosečna korelacija između kriptovaluta **jedva da se menja** (menja se samo prosečno pamćenje svake serije). Ono što podiže korelaciju i udeo prve komponente su **opterećenja**: kad sve kriptovalute jače osećaju faktor, tabela postaje skoro sasvim crvena. To je simulirana verzija rečenice „pod stresom se sve kreće zajedno“.

## 6. Prava „dinamička“ strana: zakasnela reakcija

Do sada je svaka kriptovaluta reagovala na faktor istog dana. Dinamički model iz članka dozvoljava i zakasnele reakcije. Da bi efekat bio uočljiv, koristimo faktor sa malo pamćenja. Pravimo kriptovalutu koja reaguje na faktor **sa dva dana kašnjenja** i merimo korelaciju između faktora i kriptovalute pomerajući jednu seriju u odnosu na drugu (**unakrsna korelacija**).
"""),
    code(LAG, T),
    md("""
Ako gledamo samo „isti dan“ (kašnjenje 0), korelacija je niska: naivan posmatrač bi rekao da kriptovaluta nema nikakve veze sa faktorom. Na pravom kašnjenju, međutim, pojavljuje se sasvim jasno. **Ako ne tražiš kašnjenje, ne vidiš vezu**: tako se u članku shvata „dinamički“.

Jedno upozorenje: ovde smo kašnjenje sami napravili i tačno ga znamo. U stvarnim podacima kašnjenja nisu stalna, menjaju se tokom vremena, a ništa od ovoga ne govori šta će cena uraditi: ovo služi da se opiše veza koja se već desila, a ne kao signal po kome treba delovati.

## Probaj sam

- U prvoj ćeliji promeni `PHI` na 0.1, pa na 0.95 i ponovo pokreni sve: šta se menja na grafikonu faktora? A u korelacijama između kriptovaluta?
- Stavi `N_COINS` na 3, pa na 100: da li procenjeni faktor postaje precizniji ili ne? (Sa više serija šum sopstvenih priča se usrednjava.)
- U odeljku 6 promeni `DELAY` na 0 i na 4: gde je vrh?
- Stavi `SIGMA_SPEC` na 3: sopstvene priče postaju mnogo jače. Šta se dešava sa udelom prve komponente?
"""),
    md(f"""
## Za dalje

- Ideja, istorija (od psihologije do *nowcastinga*), rešen primer i dve zagonetke su u **[članku]({ART})**.
- Ostali članci i laboratorije: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Svi podaci su simulirani generatorom slučajnih brojeva sa fiksnim semenom; ništa u ovoj beležnici nije tržišni podatak niti investicioni savet.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "sr"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
