"""Build and execute the Serbian (Latin script, ekavian) notebook for the Edu article 'Koliko je sati u kripto mreži?' (satovi, medijana, redosled).

Usage: python tools/build_network_time_sr.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the Serbian text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/mreze/01-vreme-u-mrezama-python.ipynb"
ART = f"https://coinback.page/rs/blog/edu/vreme-u-kripto-mrezama/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

L = {
    "lang": "sr",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 od 55"],

    "md_intro": f"""
# Koliko je sati u mreži? Satovi, medijana i redosled: laboratorija

Ovo je laboratorija uz članak **[„Koliko je sati u kripto mreži?“]({ART})** iz CoinBack Edu.
Članak objašnjava zašto mreža ne mora da zna *koliko je sati*, već samo da se dogovori *šta je bilo prvo*, i priča o medijani vremena kod Hedere i o Lamportovoj ideji iz 1978.
Objašnjenja ovde ne ponavljamo: **stavljamo ih na probu malim simulacijama**, sa novim brojevima, a posao radi računar.

Mala mapa pojmova (svaki ćeš pronaći objašnjen usput):

- **drift** (odstupanje hoda): sat koji malo prebrzo ili presporo ide. Meri se u **ppm** (*parts per million*, „delova na milion“): 1 ppm znači 1 sekund greške na milion sekundi;
- **pomak** (*offset*): koliko sat u datom trenutku prednjači ili kasni u odnosu na pravo vreme;
- **medijana**: vrednost koja se nalazi u sredini kada brojeve poređaš od najmanjeg do najvećeg;
- **logički sat**: obično brojilo koje ne meri vreme, već broji *događaje* i poštuje redosled pre/posle.

Napravićemo četiri eksperimenta:

1. pet satova koje niko ne ispravlja i koliko se razilaze za jedan dan;
2. kako dva računara, razmenjujući poruke koje putuju nepredvidivom brzinom, procenjuju koliko se njihovi satovi razlikuju;
3. zašto **medijana** izdrži nekoliko pogrešnih ili lažljivih satova, a prosek ne;
4. kako se razgovor stavlja u redosled **bez ikakvih satova**, pomoću Lamportovih logičkih satova.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji broj, ništa ne možeš pokvariti.
""",
    "md_s0": """
## 0. Priprema

Uvozimo dve biblioteke: **numpy** (računanje sa nizovima brojeva) i **matplotlib** (grafikoni). **Seed** (početna vrednost) čini da su „slučajni“ brojevi uvek isti: ko ponovo pokrene notebook, vidi iste rezultate.
""",
    "md_s1": """
## 1. Satovi u mreži se ne drže dogovora

Svaki računar ima kvarcni sat, a nijedan kvarc nije savršen. Za svaki sat važna su dva broja:

- početni **pomak**: za koliko sekundi sat na početku prednjači ili kasni;
- **drift**: na milion pravih sekundi, sat sa +20 ppm pokaže 1 000 020. Za jedan dan dobije oko 1,7 sekundi.

Simuliramo pet satova sa nasumično izabranim pomacima i driftovima (ali uvek istim, zahvaljujući seedu) i gledamo kako se razilaze za 24 sata. **Greška** sata je ono što pokazuje minus pravo vreme; **raspon** (engleski *spread*) između satova je razlika između onog koji najviše prednjači i onog koji najviše kasni.
""",
    "md_s1b": """
Niko nije dirao satove, a ipak je za jedan dan raspon između onog koji najviše prednjači i onog koji najviše kasni porastao sa manje od pola sekunde na skoro pet. Grafikon desno je skoro prava linija: drift je greška koja se **nagomilava**.

Koliko vredi 1 ppm? Izračunajmo, pa vidimo posle koliko sati mreža ima dva sata koja se razlikuju za više od 3 sekunde.
""",
    "md_s1c": """
Sa 50 ppm sat pogreši 4,32 sekunde dnevno: nije mnogo, ali je dovoljno da se dva računara posvađaju ko je prvi platio, ako bi svaki verovao svom satu. Zato mrežama treba način da satove **izmere i uporede** (eksperiment 2) i način da **ne veruju previše nijednom** (eksperiment 3).
""",
    "md_s2": """
## 2. Koliko prednjači tvoj sat? Četiri vremenske oznake i jedna poruka

Kako računar (*klijent*) procenjuje koliko se njegov sat razlikuje od tuđeg (od *servera*)? Razmeni s njim poruku i zapiše **četiri trenutka**:

- **T1**: vreme na klijentu kada zahtev krene;
- **T2**: vreme na serveru kada zahtev stigne;
- **T3**: vreme na serveru kada odgovor krene;
- **T4**: vreme na klijentu kada odgovor stigne.

Sada, T2 − T1 meša dve stvari: koliko server prednjači *i* trajanje puta. T3 − T4 ih takođe meša, ali sa trajanjem puta suprotnog znaka. Kad se uzme prosek ove dve veličine, put se poništi (ako odlazak i povratak traju isto) i ostane pomak. Formula je ona iz protokola **NTP** (*Network Time Protocol*, RFC 5905, odeljak 8):

- procenjeni pomak = ((T2 − T1) + (T3 − T4)) / 2;
- kašnjenje tamo-vamo = (T4 − T1) − (T3 − T2): ukupno vreme minus vreme koje je server utrošio na odgovor.

Simuliramo 200 razmena u kojima server tačno 0,250 sekundi prednjači klijentu, a odlazak i povratak traju različito, nasumično vreme (od 10 do 150 milisekundi).
""",
    "md_s2b": """
Procena je često blizu 0,250, ali nikad savršena: greši za polovinu razlike između odlaska i povratka. Zato greška nikad ne prelazi **polovinu kašnjenja tamo-vamo**, a tačke na grafikonu ostaju unutar crvenog „levka“. Iz toga sledi da su razmene sa malim kašnjenjem najpouzdanije: najbrža razmena pogrešila je za 2,6 ms, prva za 14,4 ms.

Uzimanje proseka mnogih razmena radi (ovde je prosečna greška samo 0,3 ms), jer su nasumična kašnjenja u proseku „poštena“. A šta ako je put nazad uvek sporiji od puta tamo, na primer za 80 milisekundi? Probajmo.
""",
    "md_s2c": """
Sada se greška **više ne poništava**: sve procene su pomerene za oko −40 ms (polovina od dodatnih 80 ms), a ni prosek ni najbrža razmena to ne ispravljaju. Formula je pretpostavljala da odlazak i povratak u proseku traju isto: ako to nije tačno, nikakav račun sa ova četiri broja to ne može da otkrije. To je prava granica za svakoga ko meri vreme iznutra, iz mreže, i još jedan razlog da se ne veruje jednom jedinom satu.
""",
    "md_s3": """
## 3. Medijana: nekoliko lažljivih satova je ne pomera

U članku Hedera određuje zvanično vreme događaja uzimajući **medijanu** trenutaka u kojima računari u mreži kažu da su ga primili; dokumentacija Hedere navodi da se consensus timestamp bitno ne menja čak i ako je nekoliko satova pogrešno ili nekoliko čvorova javlja vremena daleko od stvarnih. Ovde to vidimo na brojevima, u veoma pojednostavljenoj verziji (prava mreža ima algoritam konsenzusa koji mi ne simuliramo). I granica je drugačija: dokumentacija Hedere traži da više od dve trećine čvorova bude pošteno i sa pouzdanim satovima, a ovde, gledajući samo medijanu, granica koju ćemo naći je „manje od polovine“.

Sedam računara beleži trenutak kada su primili isti događaj. Pošteni greše za nekoliko stotih delova sekunde. Zatim teramo 0, 1, 2, … 6 računara da lažu (ili da otkažu), svi na istu stranu, za **jedan sat** (3600 sekundi), što je najgori slučaj za medijanu. Poredimo grešku **proseka** (zbir podeljen brojem računara) sa greškom **medijane**.
""",
    "md_s3b": """
Do 3 lažljiva sata od 7 medijana greši za nekoliko stotih delova sekunde (greška poštenih), dok je prosek već pogrešan za više od 1500 sekundi. Kod četvrtog lažova, to jest kad su lažovi **većina**, i medijana završi na njihovoj strani: greši za 3599,963 sekunde. Pravilo je jednostavno: **medijana ostaje između dve poštene vrednosti dok je lažova manje od polovine**.

Bitcoin koristi medijanu na drugi način, za timestampove blokova. Prema Bitcoin Wiki-ju (stranica *Block timestamp*, navedena u članku), timestamp bloka je važeći ako je veći od **medijane timestampova prethodnih 11 blokova**. Da ne bude zabune: ovde timestamp upisuje majner koji pravi blok, a medijana daje donju granicu ispod koje timestampovi novih blokova ne smeju da padnu. Simuliramo lanac od 30 blokova, otprilike jedan na svakih 10 minuta, sa malo „šuma“ (pravi timestampovi nisu precizni). Zatim, u prozoru poslednjih 11, menjamo timestampove 0, 1, … 6 blokova i pomeramo ih unapred za dva sata.
""",
    "md_s3c": """
Sa najviše 5 prepravljenih timestampova od 11 medijana se pomera (prepravljeni zauzmu gornja mesta na rang listi, pa medijana klizne malo naviše), ali ostaje **unutar raspona poštenih timestampova**. Sa 6, većinom, izlazi iz tog raspona. To je ista šema kao maloprije, sa drugom merom.

Poslednja tri reda pokazuju samo pravilo: novi blok čiji je timestamp jednak medijani ili manji od nje biva odbijen, prolazi samo onaj koji je **strogo veći**. Bitcoin Wiki naglašava da timestampovi blokova nisu tačni i ne moraju da budu: dovoljni su da daju redosled, sa preciznošću od sat-dva.
""",
    "md_s4": """
## 4. Redosled bez satova: Lamport

Članak podseća da je 1978. Leslie Lamport pokazao da u distribuiranom sistemu ne postoji jedno vreme za sve, već odnos „**desilo se pre**“. Ovde ga gradimo na izmišljenom razgovoru tri računara. Lamportova pravila za **logički sat** su dva, a svaki računar ima brojilo koje počinje od 0:

- za svaki događaj (čak i čisto „unutrašnji“, poput računanja) računar povećava svoje brojilo za 1;
- kad računar pošalje poruku, priloži svoje brojilo; ko je primi, postavlja svoje brojilo na **jedan više od većeg** od ta dva, svog i brojila iz poruke.

Događaj *a* je „**pre**“ događaja *b* ako su na istom računaru i *a* je prvi, ili ako je *a* slanje poruke a *b* njeno primanje, ili preko lanca ova dva slučaja. Dva događaja koje nikakav lanac ne povezuje su **istovremena (konkurentna)**: nijedan nije mogao da utiče na drugi.

Ispod je 11 događaja, zapisanih redom kojim su se zaista desili; numerišemo ih Lamportovim pravilima i proveravamo da li poštuju lanac.
""",
    "md_s4b": """
Provera daje `True`: ako je *x* pre *y*, broj od *x* je uvek manji od broja od *y*. Obrnuto, međutim, **ne** važi: ima konkurentnih događaja (19 parova od 55) i kod nekih od njih su brojevi svejedno različiti, jer brojila samo broje. Dakle, sami Lamportovi brojevi ne mogu da otkriju koji su događaji konkurentni: služe da daju redosled, a ne da kažu ko je s kim povezan.

Sada u priču stavimo prave satove. Pretpostavimo da se svaki događaj desi sekund posle prethodnog, ali da satovi tri računara nisu usklađeni: drugi kasni 5 sekundi, treći prednjači 2 sekunde.
""",
    "md_s4c": """
Prema zidnom satu, poruka **m1 stigla je 3 sekunde pre nego što je poslata**, a i m3 stiže „pre“ slanja. Lamportovi brojevi, naprotiv, uvek stavljaju primanje posle slanja, kao u priči iz članka („ako ja tebi pišem a ti odgovoriš, odgovor dolazi posle poruke, šta god pokazivali naši satovi“).

Ako poređamo po Lamportovom broju, a pri istom broju po računaru, dobijamo **potpuni redosled** oko koga svi računari mogu da se slože bez sata: konkurentni događaji se poređaju proizvoljno ali isto za sve, a povezani ostaju u pravom redu. Nacrtajmo razgovor: jedna linija po računaru, crvene strelice su poruke, a pored svakog događaja je njegov Lamportov broj.
""",
    "md_s4d": """
### Šta poneti kući

| Pitanje | Alat | Šta smo videli |
|---|---|---|
| Da li se satovi u mreži sami drže dogovora? | drift i pomak | ne: greška se nagomilava (eksperiment 1) |
| Kako se procenjuje razlika između dva sata? | četiri vremenske oznake (NTP) | kašnjenje mreže ograničava preciznost, nesimetričan put je kvari (eksperiment 2) |
| Kako se zaštititi od pogrešnih satova? | medijana | drži dok je lažova manje od polovine (eksperiment 3) |
| Kako se uređuje bez satova? | Lamportov logički sat | redosled „pre/posle“ može da postoji bez doba dana (eksperiment 4) |

### Probaj sam

- U eksperimentu 1 stavi `N_CLOCKS = 20`: da li raspon između satova raste ili ostaje sličan?
- U eksperimentu 2 promeni `EXTRA_BACK_DELAY` u `0.0`: da li greška nestaje?
- U eksperimentu 3 promeni `LIE` u `10.0` (deset sekundi): za koliko medijana greši sa 4 lažova?
- U eksperimentu 4 promeni `WALL_OFFSETS`: koje poruke kao da stižu pre nego što su poslate? Da li se Lamportovi brojevi menjaju?
""",
    "md_end": f"""
## Za dalje

- Celo objašnjenje (red na pošti, blockchain kao sat, Hederin DAG i consensus timestamp) je u **[članku]({ART})**.
- Svi delovi Edu: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Svi podaci u ovom notebooku su simulirani, sa fiksnim seedovima. Izvori: formule sa četiri vremenske oznake, RFC 5905, „Network Time Protocol Version 4“ (IETF, 2010), odeljak 8; Leslie Lamport, „Time, Clocks, and the Ordering of Events in a Distributed System“, Communications of the ACM 21(7), 1978; Bitcoin Wiki, stranica „Block timestamp“ (medijana prethodnih 11 blokova); dokumentacija Hedere, „Hashgraph consensus algorithms“ (consensus timestamp kao medijana vremena prijema).*
""",

    "c_seed": "seed: isti „slučajni“ brojevi pri svakom pokretanju",
    "c_sph": "sekundi u jednom satu",
    "c_ppm": "1 ppm = 1 deo na milion = 0,000001",
    "c_nclocks": "koliko satova simuliramo",
    "d_clock_reading": "Pravo vreme (sekunde) -> vreme koje pokazuje sat sa datim pomakom i driftom.",
    "c_clock_reading": "sat sa driftom +20 ppm pokazuje 1,000020 sekundi na svaku pravu sekundu; pomak je greška koju je već imao u trenutku nula",
    "c_rng": "generator slučajnih brojeva: seed + 1 ga čini nezavisnim od drugih eksperimenata",
    "c_offsets": "početni pomak svakog sata: slučajan broj između -0,5 i +0,5 sekundi",
    "c_drifts": "drift svakog sata: slučajan broj između -50 i +50 ppm",
    "c_time_axis": "jedno merenje na svakih 15 minuta (4 na sat), od 0 do 24 sata, u sekundama",
    "c_errors": "jedan red po satu: ono što pokazuje minus pravo vreme (zip spaja pomak i drift istog sata)",
    "c_spread": "za svaki trenutak: sat koji najviše prednjači minus onaj koji najviše kasni (axis=0 = poređenje između redova)",
    "l_clock": "Sat", "l_offset": "pomak", "l_drift": "drift", "l_after": "posle", "l_hours": "sati",
    "l_spread": "raspon između satova",
    "l_x_hours": "protekli sati", "l_y_error": "greška sata (s)", "l_t_errors": "Greška svakog sata",
    "l_y_spread": "najviše prednjači - najviše kasni (s)", "l_t_spread": "Raspon između satova",
    "c_perday": "1 ppm = 1 sekund na milion sekundi, dakle za jedan dan (86 400 sekundi)",
    "l_s_per_day": "sekundi dnevno",
    "c_threshold": "prag: dva sata koja se razlikuju za više od 3 sekunde",
    "c_over": "lista tačno/netačno: da li raspon u svakom trenutku prelazi prag?",
    "c_argmax": "argmax nad tačno/netačno daje položaj prvog „tačno“",
    "l_over_1": "Raspon između prvog i poslednjeg sata prelazi", "l_over_2": "posle", "l_never": "Raspon nikad ne prelazi",

    "c_true_offset": "server prednjači 0,250 sekundi: to klijent želi da otkrije",
    "c_delays": "put jedne poruke traje između 10 i 150 milisekundi (u sekundama)",
    "c_processing": "serveru treba 2 milisekunde da odgovori",
    "c_start": "proizvoljno vreme koje klijentov sat pokazuje pri polasku",
    "d_exchange": "Jedan zahtev i jedan odgovor -> četiri trenutka (T1, T2, T3, T4).",
    "c_out": "trajanje puta tamo (klijent -> server), nasumično",
    "c_back": "trajanje puta nazad, nasumično (plus eventualno dodatno kašnjenje)",
    "c_t1": "klijentov sat pri polasku",
    "c_t2": "serverov sat pri dolasku: put plus koliko server prednjači",
    "c_t3": "serverov sat kad odgovor krene",
    "c_t4": "klijentov sat pri dolasku: samo klijent, dakle ovde nema pomaka",
    "d_estimate": "Četiri trenutka -> (procenjeni pomak, kašnjenje tamo-vamo), u sekundama.",
    "c_offset_formula": "prosek dva pomaka „zaprljana putem“: put se poništi ako je tamo = nazad",
    "c_delay_formula": "ukupno vreme minus vreme provedeno u serveru",
    "c_nex": "broj simuliranih razmena",
    "c_results": "po jedan par (procenjeni pomak, kašnjenje) za svaku razmenu",
    "c_estimates": "iz liste parova u dva numpy vektora: procene i kašnjenja",
    "c_error": "greška = procena minus prava vrednost; u numpy-ju se oduzimanje radi nad svim vrednostima odjednom",
    "l_header_ntp": "br.  procenjeni pomak (s)  kašnjenje (s)  greška (ms)",
    "c_bound": "provera: da li je greška uvek unutar ± pola kašnjenja?",
    "l_bound": "Greška uvek unutar pola kašnjenja?",
    "c_tol": "mala tolerancija izbegava lažno „ne“ zbog zaokruživanja decimala",
    "c_argmin": "položaj razmene sa najmanjim kašnjenjem",
    "l_mean": "Prosečna greška svih razmena:",
    "l_single": "Greška prve razmene:",
    "l_best": "Greška najbrže razmene (kašnjenje",
    "l_worst": "Najveća greška:",
    "c_grid": "mreža vrednosti za crtanje dve linije levka",
    "c_envelope": "teorijska granica: greška = ± kašnjenje / 2 (×1000 za milisekunde, /2 = ×500)",
    "l_x_delay": "kašnjenje tamo-vamo (ms)", "l_y_error_ms": "greška procene (ms)",
    "l_t_ntp": "Što je put sporiji, procena je nesigurnija",
    "c_extra": "put nazad je uvek sporiji za 80 milisekundi",
    "c_biased": "iste razmene kao maločas, ali sa putem nazad uvek sporijim",
    "c_expected": "očekivana greška: polovina razlike između puta tamo i nazad, sa predznakom minus",
    "l_b_expected": "Očekivana greška:", "l_b_mean": "Prosečna greška:", "l_b_best": "Greška najbrže razmene:",

    "c_rows": "koliko redova tabele prikazujemo",
    "c_maxbad": "najviše 6 prepravljenih blokova (probamo od 0 do 6)",
    "c_noise_block": "najveći šum poštenog timestampa: ±120 sekundi",
    "c_faultrange": "od 0 do 6 lažova: range(7) daje 0, 1, … 6",
    "c_nnodes": "sedam računara u mreži",
    "c_event_time": "pravi trenutak kada događaj stiže (sekunde)",
    "c_noise": "pošteni greše za oko 50 milisekundi (standardna devijacija)",
    "c_lie": "za koliko lažovi lažu: jedan sat",
    "c_honest_noise": "greška svakog računara, ista u svim pokušajima (rng.normal: vrednosti zvonastog oblika)",
    "l_header_median": "lažovi  greška PROSEKA (s)  greška MEDIJANE (s)",
    "c_reported": "vreme koje prijavljuje svaki računar: pravo + mala greška",
    "c_faulty": "prvih „faulty“ računara laže na istu stranu (najgori slučaj)",
    "c_median": "np.median: vrednost u sredini kada se brojevi poređaju",
    "c_semilogy": "logaritamska skala na vertikalnoj osi: tako se vide i sitne i ogromne greške",
    "l_mean_name": "prosek", "l_median_name": "medijana",
    "c_half": "iza ove linije lažovi su većina (4 od 7)",
    "l_x_faulty": "računara koji lažu od 7", "l_y_abs_error": "apsolutna greška (s, logaritamska skala)",
    "l_t_median": "Prosek i medijana sa lažljivim satovima",

    "c_interval": "jedan blok na svakih 600 sekundi (10 minuta), u proseku",
    "c_window": "prozor Bitcoinovog pravila: poslednjih 11 blokova",
    "c_nblocks": "blokova u simuliranom lancu",
    "c_two_hours": "za koliko se prepravljeni blokovi pomeraju unapred: dva sata (7200 sekundi)",
    "d_mtp": "Lista timestampova -> medijana poslednjih 11 („median time past“).",
    "c_mtp": "timestamps[-11:] = poslednjih 11; np.median uzima vrednost u sredini",
    "c_chain": "jedan blok na 10 minuta, sa malo šuma (od -120 do +120 sekundi): pravi timestampovi nisu precizni",
    "l_clean_mtp": "Medijana poštenog lanca (s):",
    "l_header_mtp": "prepravljeni  medijana (s)  pomeranje (s)  unutar poštenog raspona?",
    "c_wstart": "gde počinje prozor poslednjih 11 blokova",
    "c_copy": "kopija poštenog lanca: svaki pokušaj tako kreće ispočetka",
    "c_bad": "prepravljeni blok pokazuje dva sata više",
    "c_inside": "da li je medijana između najmanjeg i najvećeg poštenog timestampa?",
    "l_candidate": "Novi blok sa timestampom",
    "c_strict": "pravilo: važi samo ako je STROGO veći od medijane",

    "l_procs": '"Ana", "Boris", "Vera"',
    "c_procs": "tri računara (ili osobe) u razgovoru",
    "c_events": "svaki događaj: (ime, ko ga izvodi, vrsta, poruka). Poređani su redom kojim se zaista dešavaju",
    "d_lamport": "Lista događaja -> Lamportov broj svakog događaja.",
    "c_counters": "jedno brojilo po računaru, sva na 0",
    "c_sent": "za svaku poruku, brojilo sa kojim je poslata",
    "c_rule_receive": "primanje: jedan više od većeg između mog brojila i onog priloženog uz poruku",
    "c_rule_local": "svaki drugi događaj: brojilo raste za 1",
    "c_attach": "pri slanju poruka nosi brojilo sa sobom",
    "d_past": "Lista događaja -> za svaki, skup događaja koji mu zaista prethode („pre“).",
    "c_past": "događaj -> skup događaja koji mu prethode",
    "c_last_on": "poslednji viđeni događaj na svakom računaru",
    "c_send_of": "događaj slanja svake poruke",
    "c_prev": "prva veza: prethodni događaj na istom računaru (sa celom njegovom prošlošću)",
    "c_recv_link": "druga veza: slanje poruke koja se prima (sa celom njegovom prošlošću)",
    "c_causal_pairs": "svi parovi (x, y) gde je x pre y",
    "c_concurrent": "parovi bez veze ni u jednom smeru: konkurentni događaji",
    "l_header_lamport": "događaj  računar  vrsta      Lamport",
    "l_causal_ok": "Ako je x pre y, da li je broj od x manji?",
    "c_all": "all() je tačno samo ako provera važi za svaki par",
    "l_n_concurrent": "Parova konkurentnih događaja:", "l_of": "od",
    "c_example_conc": "primer konkurentnog para sa različitim brojevima (next uzima prvi koji ispunjava uslov)",
    "l_example_1": "Primer:", "l_example_2": "i", "l_example_3": "su konkurentni, ali su im brojevi različiti",

    "c_wall_offsets": "pomak svakog zidnog sata: Ana tačna, Boris kasni 5 sekundi, Vera prednjači 2 sekunde",
    "c_true_time": "svaki događaj se dešava sekund posle prethodnog (1, 2, 3, ...)",
    "c_pairs": "tri poruke: (ime, događaj slanja, događaj primanja)",
    "l_header_wall": "poruka  vreme slanja  vreme primanja  primanje pre slanja?  Lamport",
    "c_flag": "da li je po zidnom satu primanje pre slanja?",
    "c_total_order": "potpuni redosled: po Lamportovom broju, a pri istom broju po računaru (indeks u događaju)",
    "l_order": "Dogovoreni redosled:",

    "c_position": "položaj svakog događaja na crtežu: (pravi trenutak, red računara)",
    "c_lines": "jedna vodoravna linija po računaru",
    "c_arrows": "strelica od slanja do primanja",
    "c_label": "ime događaja i Lamportov broj, iznad tačke",
    "l_x_true": "pravo vreme (jedan događaj u sekundi)", "l_t_lamport": "Razgovor tri računara i Lamportovi brojevi",
}

if __name__ == "__main__":
    nt_core.build(L, OUT)
