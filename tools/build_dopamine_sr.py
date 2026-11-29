"""Build and execute the Serbian (Latin script, ekavian) notebook for the Edu article 'Dopamin i dnevno trgovanje' (greška predviđanja, neizvesnost, nasumično kretanje).

Usage: python tools/build_dopamine_sr.py [repo-root]
The code cells are shared with the other languages (tools/dopamine_core.py); this file holds the Serbian text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dopamine_core
from dopamine_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/neuronauka/01-dopamin-greska-predvidjanja-python.ipynb"
ART = f"https://coinback.page/rs/blog/edu/dopamin-dnevno-trgovanje/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

L = {
    "lang": "sr",
    "check": ["0.960", "0.040", "0.972", "+0.028", "-0.972", "+1.028", "29 pokušaja", "9 pokušaja", "4 pokušaja", "0.099", "0.718",
              "-1.000", "0.250", "0.497", "0.175", "iznenađenja   3", "74", "80", "132 od 250", "+0.10",
              "seed 5: pozitivna iznenađenja  73   negativna  82"],

    "md_intro": f"""
# Dopamin: greška predviđanja, neizvesnost i izmišljena cena (laboratorija u Pythonu)

Ovo je laboratorija uz članak **[„Dopamin i dnevno trgovanje: zašto zelena sveća toliko prija”]({ART})** iz CoinBack Edu.
Članak priča o majmunu i soku, o signalu koji je najjači na 50/50 i o dve zagonetke koje se rešavaju na papiru.
Objašnjenja ovde ne ponavljamo: **stavljamo ih na probu malim simulacijama**, sa novim brojevima, a posao radi računar.

Mala mapa pojmova (svaki ćete naći objašnjen usput):

- **očekivanje**: koliko nagrade očekujemo, izraženo brojem;
- **greška predviđanja** (δ, grčko slovo „delta”): dobijena nagrada minus očekivanje. To je „iznenađenje” iz članka, zapisano kao račun;
- **stopa učenja** (α, „alfa”): broj između 0 i 1 koji kaže koliki deo greške svaki put prihvatimo;
- **neizvesnost**: koliko ishod može da se promeni od jednog puta do drugog.

Napravićemo tri eksperimenta:

1. naučiti očekivanje korak po korak i gledati kako se greška gasi;
2. ponoviti majmuna: iznenađenje se seli sa soka na svetlo, a kad sok izostane, greška postaje negativna;
3. pogledati neizvesnost (zašto je 50/50 najneizvesniji slučaj) i **izmišljen** grafikon cena, da vidimo zašto slučajnost drži iznenađenje živim.

Ova laboratorija govori o tome kako signal radi, a ne kako se zarađuje: ne sadrži savete za trgovanje ni medicinske savete. Svi podaci su simulirani.

Da pokrenete ćeliju: kliknite na nju i pritisnite **Shift + Enter**. Možete da menjate bilo koji broj, ništa ne možete pokvariti.
""",
    "md_s0": """
## 0. Priprema

Uvozimo dve biblioteke: **numpy** (računanje sa nizovima brojeva) i **matplotlib** (grafikoni). **Seed** (početna vrednost) čini da su „slučajni” brojevi uvek isti: ko ponovo pokrene notebook, vidi iste rezultate.
""",
    "md_s1": """
## 1. Greška predviđanja i kako se uči očekivanje

Ideja iz članka u jednom redu: **δ = nagrada − očekivanje**. Ako stigne više nego što smo očekivali, δ je pozitivno; ako stigne manje, negativno; ako stigne tačno ono što smo očekivali, nula je.

Ali odakle očekivanje? Ono se uči. Najjednostavnije pravilo (zove se Reskorla–Vagnerovo pravilo, 1972) glasi: **novo očekivanje = staro očekivanje + α × δ**. Sa α = 0,3, na primer, pri svakom pokušaju očekivanje se približi ishodu za 30% razmaka između njih.

Simuliramo majmuna koji deset puta dobije istu kap soka. Kap merimo u „jedinicama”: jedna kap vredi 1. Očekivanje počinje od 0, jer majmun na početku ne zna ništa.
""",
    "md_s1b": """
Prvi put greška je 1: cela kap je iznenađenje. Pri svakom pokušaju greška se smanji za 30%: 1, pa 0,7, pa 0,49... Posle deset pokušaja očekivanje je skoro 1, a greška 0,040: sok više nije vest.

Sada proveravamo naučeno očekivanje sa tri različita ishoda.
""",
    "md_s1c": """
Očekivani sok daje skoro nultu grešku (+0,028). Sok koji izostane daje grešku gotovo jednaku celoj kapi, ali **negativnu** (−0,972); dupla kap daje grešku tek nešto veću od 1.

Jedno upozorenje: ovaj račun je simetričan, pravi neuron nije. U članku smo spomenuli da dopaminski neuroni okidaju sporo čak i u mirovanju, pa imaju malo prostora za pad: za njih je „minus” tišina, a ne veliki negativan broj.

A stopa α? Isprobajmo tri vrednosti i izbrojmo koliko pokušaja treba da greška padne ispod 0,05.
""",
    "md_s1d": """
Sa α = 0,1 treba 29 pokušaja, sa α = 0,3 dovoljno je 9, a sa α = 0,6 samo 4. Visoko α uči brzo, ali ima cenu: prati svaki pojedinačni ishod, čak i one koji su samo slučaj. Sa malim α očekivanje pravi neku vrstu proseka preko mnogo pokušaja. U odeljku 3 koristićemo malo α (0,05) upravo zbog toga.
""",
    "md_s2": """
## 2. Majmun i sok, korak po korak

U članku se dopamin „seli”: prvo okida na sok, pa na svetlo. Jednostavan model može da reprodukuje to pomeranje. Zove se učenje putem **vremenskih razlika** (engleski *temporal difference*, TD), a Šulc, Dajan i Montegju su ga 1997. povezali sa neuronima.

Svaki pokušaj delimo na 12 vremenskih **koraka** (od 0 do 11). Svetlo se pali na koraku 3, a sok stiže na koraku 8. Na svakom koraku čuvamo jednu **vrednost**: koliko soka očekujemo od tog trenutka nadalje. Greška na jednom koraku je:

**δ = upravo stigla nagrada + vrednost ovog koraka − vrednost prethodnog koraka**

(„težina” GAMMA = 1 kaže da sok koji stiže kasnije vredi koliko i onaj koji stiže odmah). Vrednosti pre svetla ostaju na 0: majmun ne može da zna kada će se svetlo upaliti. Posle svakog koraka ažurira se vrednost prethodnog koraka, uvek pravilom iz odeljka 1.

Tabela prikazuje grešku na koraku svetla i na koraku soka, u nekoliko pokušaja.
""",
    "md_s2b": """
Prvi put cela greška je na soku (1,000), a svetlo ne radi ništa. Zatim se iznenađenje **seli unazad**: u pokušaju 10 sok jedva da još iznenađuje (0,040), dok greška na svetlu još raste (0,099); u pokušaju 20 svetlo je na 0,718, a u pokušaju 60 na 1,000, dok je sok na 0,000.

Ako se posle učenja svetlo upali, a sok **ne stigne**, greška na koraku soka je −1,000: crveni stubić na trećem grafikonu je „neispunjeno obećanje” iz članka.

Bez preterivanja: ovo je udžbenički model koji reprodukuje obrazac, a ne tabela koju neuroni čuvaju. Služi da se razume ideja, a ne da se opiše svaki detalj mozga.
""",
    "md_s3": """
## 3. Neizvesnost: zašto je 50/50 najteži slučaj

U članku je drugi, sporiji signal najjači kada je verovatnoća soka jedan prema dva. Vidimo odakle dolazi oblik te krive.

Nagrada koja stiže sa **verovatnoćom p** vredi 1 (kap) ili 0 (ništa). Koliko se menja od jednog puta do drugog? Klasična mera je **varijansa**, koja za ishod da/ne ima veoma kratku formulu: **p × (1 − p)**. Isprobajmo jedanaest verovatnoća, od 0 do 1.
""",
    "md_s3b": """
Varijansa je 0 kada je ishod siguran (p = 0 ili p = 1), raste prema sredini i dostiže maksimum, 0,250, kod p = 0,5. Simetrična je: 0,1 i 0,9 daju istu vrednost (0,090).

Ali to je samo formula. Pogledajmo šta se dešava sa onim koji uči: za svako p simuliramo 4000 pokušaja, pustimo da se očekivanje smiri (α = 0,05) i u drugoj polovini merimo **prosečnu veličinu greške** (bez znaka).
""",
    "md_s3c": """
I ovde je vrh kod p = 0,5 (0,497), a na krajevima, gde je ishod siguran, greška nestaje. Kod p = 0,1 iznosi 0,175. Čak ni najbolji učenik, pred poštenim novčićem, ne može da svede iznenađenje na nulu: može samo da pogodi prosek, a svako bacanje ostaje iznenađenje od otprilike pola kapi.

Iskreno upozorenje: ne simuliramo neurone. Crtamo formulu p × (1 − p) i prosečnu grešku jednog učenika, a oblik podseća na ilustrativnu krivu iz članka. Spori signal koji su Fiorilo, Tobler i Šulc izmerili kod majmuna je nešto drugo.
""",
    "md_s4": """
## 4. Izmišljen grafikon cena: slučajnost drži iznenađenje živim

Poslednji eksperiment. **Cena koja se kreće nasumično** (engleski *random walk*, „nasumična šetnja”) svakog dana se promeni za iznos izvučen nasumice, bez ikakve veze sa prethodnim danima. Ovde nema nikakvog pravog tržišta: cene su **izmišljene** i kreću od 100.

Naš učenik za sledeći dan očekuje promenu koju je naučio iz prošlih dana (isto pravilo kao u odeljku 1, sa α = 0,2). **Iznenađenje** je dan kada njegova greška po apsolutnoj vrednosti prelazi 0,5: pozitivno ako je cena porasla više od očekivanog, negativno ako je porasla manje (ili pala). Poredimo dve serije od 250 dana: nasumičnu šetnju i **predvidivu** seriju koja svakog dana raste za 0,8.
""",
    "md_s4b": """
U predvidivoj seriji ima samo 3 iznenađenja, na početku, a zatim je učenik uhvatio štos. U nasumičnoj šetnji ih je 154 od 250 dana: 74 prijatna i 80 neprijatnih. Zelenih dana je 132 od 250, a korelacija između jedne promene i sledeće je mala (+0,10): juče skoro ništa ne govori o danas.

Promenimo seed da vidimo da li smo samo imali sreće.
""",
    "md_s4c": """
Sa svakim seedom pozitivnih iznenađenja ima između 73 i 80, a negativnih između 71 i 83: rezultat ne zavisi od seeda.

Na grafikonima se greška predvidive serije gasi za nekoliko dana. Greška nasumične šetnje se nikad ne gasi: svaki dan je mala opklada na broj koji nijedno očekivanje ne može da pogodi, a otprilike svaki drugi put iznenađenje je prijatno.

To je poenta i treba je čitati na pravi način. **Ona objašnjava zašto grafikon koji se kreće nasumično drži signal upaljenim i čini da pri svakoj sveći nešto „osetite”. Ništa ne govori o tome kako se zarađuje**: u nasumičnoj šetnji niko nema veštinu da pokaže, a prijatna iznenađenja ipak stižu. Zadovoljstvo zbog zelene sveće samo po sebi nije dokaz da ste razumeli tržište.
""",
    "md_end": f"""
## Za dalje

- Cela priča (Trst, Šulcov majmun, dnevno trgovanje kroz podatke, dve zagonetke) je u **[članku]({ART})**.
- Svi nastavci Edu: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Svi podaci u ovom notebooku su simulirani, sa fiksnim seedovima: nikakve prave cene, nikakav finansijski ni medicinski savet. Literatura: R. A. Rescorla i A. R. Wagner (1972), „A theory of Pavlovian conditioning”, u: Black i Prokasy (ur.), Classical Conditioning II; R. S. Sutton (1988), „Learning to predict by the methods of temporal differences”, Machine Learning 3, 9-44; W. Schultz, P. Dayan i P. R. Montague (1997), „A neural substrate of prediction and reward”, Science 275, 1593-1599; C. D. Fiorillo, P. N. Tobler i W. Schultz (2003), „Discrete coding of reward probability and uncertainty by dopamine neurons”, Science 299, 1898-1902.*
""",

    "c_seed": "seed: isti „slučajni” brojevi pri svakom pokretanju",
    "d_pe": "Dobijena nagrada i očekivanje -> greška predviđanja (δ).",
    "c_pe": "pozitivna ako stigne više od očekivanog, negativna ako stigne manje, nula ako je tačno kako je očekivano",
    "d_learn": "Lista nagrada, stopa α i početno očekivanje -> lista (očekivanje pre pokušaja, greška).",
    "c_start": "početno očekivanje: na početku ne znamo ništa",
    "c_history": "ovde čuvamo, za svaki pokušaj, par (očekivanje, greška)",
    "c_err": "iznenađenje ovog pokušaja",
    "c_update": "Reskorla–Vagnerovo pravilo: pomeramo se za deo α greške prema ishodu",
    "c_drop": "jedna kap soka vredi 1 „jedinicu”",
    "c_alpha": "stopa učenja: svaki put naučimo 30% greške",
    "c_ntrials": "koliko puta majmun dobije kap",
    "c_list_mult": "[DROP] * 10 je lista sa deset puta istom vrednošću",
    "l_hdr_learn": "pokušaj  očekivanje  greška",
    "c_enumerate": "enumerate numeriše pokušaje: 1, 2, 3... (start=1 da bi počelo od 1)",
    "c_after": "očekivanje posle poslednjeg pokušaja (ažurirano još jednom)",
    "c_final": "isto pravilo kao maločas, primenjeno na ishod poslednjeg pokušaja",
    "l_final": "Konačno očekivanje:",
    "l_same": "Tačno jedna kap:", "l_none": "Bez soka:", "l_double": "Dve kapi:",
    "c_alphas": "tri stope učenja za poređenje",
    "c_quiet": "ispod ovog praga smatramo da je greška „ugašena”",
    "c_nshown": "koliko pokušaja crtamo na grafikonu",
    "d_quiet": "Stopa α -> broj pokušaja posle kojih greška pada ispod praga QUIET.",
    "c_while": "ponavljamo dok je greška još dovoljno velika",
    "c_errors_only": "iz parova (očekivanje, greška) čuvamo samo grešku; donja crta _ zanemaruje prvu vrednost",
    "l_quiet_after": "greška ispod 0,05 posle", "l_trials": "pokušaja",
    "l_x_trial": "pokušaj", "l_y_error": "greška predviđanja", "l_t_alpha": "Koliko brzo se greška gasi",
    "c_nsteps": "vremenskih koraka u svakom pokušaju (od 0 do 11)",
    "c_cue": "svetlo se pali na ovom koraku",
    "c_reward_step": "sok stiže na ovom koraku",
    "c_gamma": "težina budućnosti: 1 = sok koji stiže kasnije vredi koliko i onaj koji stiže odmah",
    "c_alpha_td": "stopa učenja modela po koracima",
    "c_ntd": "koliko pokušaja simuliramo",
    "c_trials_shown": "pokušaji čiju grešku ispisujemo",
    "d_trial": "Vrednosti (koje se ažuriraju), veličina nagrade i α -> greška na svakom koraku pokušaja.",
    "c_zeros": "jedna greška po koraku, na početku sve 0",
    "c_reward_at": "sok stiže samo na koraku REWARD_STEP",
    "c_td_error": "greška = upravo stigla nagrada + vrednost ovog koraka - vrednost prethodnog koraka",
    "c_only_after_cue": "pre svetla majmun ne zna da nešto počinje: te vrednosti ostaju 0",
    "c_values": "vrednost svakog koraka (sok koji se očekuje od tada nadalje), na početku 0",
    "l_hdr_td": "pokušaj  greška na svetlu  greška na soku",
    "c_copy": "copy() čuva kopiju: errors će se prepisati u sledećem pokušaju",
    "c_omission": "kontrolni pokušaj bez soka, na kopiji vrednosti: tako se ono što smo naučili ne menja",
    "l_omission": "Greška na koraku soka kada sok izostane:",
    "l_p_first": "Prvi pokušaj", "l_p_learned": "Posle učenja", "l_p_omission": "Svetlo, ali bez soka",
    "c_zip": "zip povezuje svaki grafikon sa njegovim podacima i naslovom",
    "l_x_step": "korak", "l_cue": "svetlo", "l_juice": "sok",
    "d_var": "Verovatnoća p da dobijemo kap -> varijansa ishoda (0 ili 1).",
    "c_var": "p × (1 - p): najveća kada je p = 0,5, a nula kada je p = 0 ili p = 1",
    "c_linspace": "np.linspace(0, 1, 11) daje 11 ravnomerno raspoređenih brojeva od 0 do 1: 0, 0,1, 0,2... 1",
    "l_hdr_var": "verovatnoća  varijansa",
    "c_ncoins": "simuliranih pokušaja za svaku verovatnoću",
    "c_alpha_coin": "malo α: očekivanje pravi prosek preko mnogo pokušaja",
    "d_mae": "Verovatnoća p i generator slučajnih brojeva -> prosečna veličina greške kada se smiri.",
    "c_bernoulli": "rng.random(n) < p je „tačno” sa verovatnoćom p: pretvaramo ga u 1.0 (sok) ili 0.0 (ništa)",
    "c_half": "odbacujemo prvu polovinu, dok se očekivanje još smiruje",
    "c_rng": "generator slučajnih brojeva sa fiksnim seedom",
    "c_listcomp": "jedno merenje po verovatnoći („list comprehension” je petlja napisana u jednom redu)",
    "l_hdr_sim": "verovatnoća  prosečna greška (bez znaka)",
    "c_vector": "variance radi i na celom nizu odjednom, jer numpy računa element po element",
    "l_t_var": "Formula p × (1 - p)", "l_t_sim": "Prosečna greška onoga ko uči",
    "l_x_p": "verovatnoća soka",
    "c_ndays": "simuliranih dana",
    "c_start_price": "izmišljena početna cena",
    "c_alpha_price": "stopa učenja onoga ko uči",
    "c_threshold": "promena veća od pola poena u odnosu na očekivanu je „iznenađenje”",
    "d_random": "Seed -> 250 nasumičnih dnevnih promena (prosek 0, tipično odstupanje 1).",
    "c_normal": "normal(0, 1, n): n nasumičnih brojeva u obliku zvona, centriranih na 0; dani ne zavise jedan od drugog",
    "d_count": "Dnevne promene -> (pozitivna iznenađenja, negativna iznenađenja, lista grešaka).",
    "c_sum_if": "dodaje 1 za svaku grešku koja prelazi prag",
    "c_full": "np.full: 250 puta isti broj, ravnomeran i predvidiv rast",
    "l_random": "Nasumična šetnja", "l_steady": "Ravnomeran rast",
    "l_pos": "pozitivna iznenađenja", "l_neg": "negativna",
    "c_green": "(random_walk > 0) je niz tačno/netačno; sum() broji „tačno”",
    "l_green": "Dana sa pozitivnom promenom:", "l_of": "od",
    "c_corr": "korelacija između promene jednog dana i promene sledećeg (blizu 0 = nema veze)",
    "l_corr": "Korelacija između uzastopnih dana:",
    "c_seeds": "pet različitih seedova: da li se rezultat mnogo menja?",
    "c_cumsum": "cumsum sabira promene jednu za drugom: to je cena dan za danom",
    "l_invented": "izmišljene cene", "l_x_day": "dan", "l_y_price": "cena",
    "c_ylim": "isti vertikalni raspon za sve greške",
}

if __name__ == "__main__":
    dopamine_core.build(L, OUT)
