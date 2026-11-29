"""Gradi i izvršava srpsku (latinicu) svesku za 'Kriptografija, četvrti deo' (kako je pala Vižnerova šifra: Kasiski, indeks koincidencije, kolone).

Pokretanje: python tools/build_kasiski_sr.py [koren-repoa]
Skripta sama izvršava svaku ćeliju sa kodom (Jupyter nije potreban) i upisuje izlaze u .ipynb.
Kod koji je zajednički za svih pet jezika je u tools/kasiski_core.py; ovaj fajl sadrži sve što je napisano na srpskom.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/04-kasiskijev-metod-python.ipynb"
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["sr"]["freq"]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/rs/blog/edu/kriptografija-cetvrti-deo/?{UTM}"
ART5 = f"https://coinback.page/rs/blog/edu/kriptografija-peti-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/01-cezarova-sifra-python.ipynb"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/03-vizinerova-sifra-python.ipynb"

# Laza K. Lazarević, Prvi put s ocem na jutrenje (1879): početak. Javno vlasništvo; tekst sa sr.wikisource.org (preslovljen sa ćirilice na latinicu).
TEKST = ("Bilo mi je - veli - onda devet godina. Ni sam se ne sećam svega baš natanko. Pričaću vam koliko sam zapamtio. "
         "I moja od mene starija sestra zna za to, a moj mlađi brat baš ništa. Nisam pao na teme da mu kazujem! "
         "Meni je mati pričala mnogo štošta kad sam odrastao pa je zapitkivao. Otac, naravno, nikad ni slovca! "
         "On, tj. moj otac, nosio se, razume se, turski. Čisto ga gledam kako se oblači: džemadan od crvene kadife "
         "s nekoliko katova zlatna gajtana; povrh njega ćurče od zelene čohe. Silaj išaran zlatom, za njega zadenuta "
         "jedna harbija s drškom od slonove kosti, i jedan nožić sa srebrnim cagrijama i s drškom od slonove kosti. "
         "Povrh silaja tranbolos, pa rese od njega biju po levom boku. Čakšire sa svilenim gajtanom i bućmetom, pa široki "
         "pačaluci prekrilili do pola nogu u beloj čarapi i plitkim cipelama. Na glavu turi tunos, pa ga malo nakrivi na "
         "levu stranu, u rukama mu abonos-čibuk s takumom od ćilibara, a s desne strane pod pojas podvučena, zlatom i "
         "đinđuvama izvezena duvankesa. Pravi kicoš!")

V = {
    # --- alati
    "c_ord_a": 'u Unikodu je ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "slova abecede koja koristimo, od A do Z",
    "c_group": "šifrat se piše u grupama od po 5 slova, kao u starim telegramima",
    "f_normalize": "normalizuj", "a_text": "tekst", "a_letter": "slovo", "a_number": "broj",
    "d_normalize": "Bilo koji tekst -> samo velika slova A-Z, bez kvačica, razmaka i interpunkcije (đ kao D).",
    "normalize_body": (
        "    # đ nema rastavljanje na slovo i kvačicu, pa ga menjamo ručno\n"
        "    tekst = tekst.replace(\"đ\", \"d\").replace(\"Đ\", \"D\")\n"
        "    # NFD odvaja slovo od njegove kvačice (\"č\" postaje \"c\" + kvačica)...\n"
        "    razlozeno = unicodedata.normalize(\"NFD\", tekst.upper())\n"
        "    # ...pa zadržavanje samo znakova između A i Z briše kvačice zajedno sa razmacima i interpunkcijom\n"
        "    return \"\".join(c for c in razlozeno if \"A\" <= c <= \"Z\")"),
    "f_to_num": "slovo_u_broj", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "broj_u_slovo",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. Znak % 26 posle Z kreće ponovo od A.",
    "c_mod": "ostatak pri deljenju sa 26 uvek padne između 0 i 25, čak i za negativan broj",
    "f_encrypt": "sifruj", "a_key": "kljuc", "a_shift": "pomak",
    "d_encrypt": "Otvoreni tekst + ključ -> šifrat (Vižner): svako slovo se pomera onoliko mesta koliko vredi odgovarajuće slovo ključa.",
    "c_enumerate": "enumerate daje redni broj i slovo zajedno",
    "c_key_cycle": "znak % vraća ključ na prvo slovo posle poslednjeg",
    "f_decrypt": "desifruj",
    "d_decrypt": "Šifrat + ključ -> otvoreni tekst: isti račun, ali sa minusom.",
    "c_minus": "oduzimanje pomaka poništava pomak napravljen pri šifrovanju",
    "f_groups": "u_grupama",
    "d_groups": "Tekst -> isti tekst podeljen u grupe od po 5 slova, da se lakše čita.",
    "c_groups": "range(0, len, 5) daje pozicije 0, 5, 10, ...: od svake se odseca komad od 5 slova",
    "c_smoke": "brza provera: ABC sa ključem BCD daje BDF, a unazad se vraćamo na ABC",
    # --- poruka
    "c_source": "# Laza K. Lazarević, Prvi put s ocem na jutrenje (1879), početak. Javno vlasništvo (sr.wikisource.org, preslovljeno na latinicu).",
    "v_text": "tekst", "v_plain": "otvoren", "v_cipher": "sifrat",
    "text": TEKST, "key": "SLIKAR",
    "c_key": "6 slova, reč koju čitalac ne zna",
    "w_letters": "slova", "preview": "96",
    "c_roundtrip": "ako je šifrovanje ispravno, dešifrovanje vraća početni tekst (inače se Python zaustavlja)",
    # --- Kasiski
    "c_min_seq": "tražimo nizove od najmanje 3 slova",
    "c_max_key": "probamo dužine ključa od 2 do 12",
    "long_seq": "5", "c_long_seq": "ponavljanje od 5 slova gotovo nikad ne nastaje slučajno",
    "c_shown": "prikazujemo najviše 5",
    "w_long_found": "ponavljanja od 5 slova (prikazujemo najviše 5)",
    "c_list_slice": "list(...)[:5] uzima samo prvih 5 elemenata",
    "w_right_letters": "Tačnih slova ključa:",
    "c_right_short": "koliko se slova pronađenog ključa poklapa sa pravim",
    "f_repeated": "ponovljeni_nizovi",
    "d_repeated": "Tekst -> rečnik {niz: pozicije} za nizove koji se javljaju bar dvaput (pozicije se broje od 1).",
    "c_defaultdict": "rečnik koji sam pravi praznu listu za svaki novi niz",
    "c_window": "prozor koji klizi duž teksta po jedno slovo",
    "c_pos1": "brojimo od 1, kao u članku",
    "c_keep2": "zadržavamo samo nizove viđene bar dvaput",
    "f_distances": "rastojanja", "a_repeated": "ponovljeni",
    "d_distances": "Rečnik ponavljanja -> lista svih rastojanja između dva pojavljivanja istog niza.",
    "c_pairs": "svi parovi pojavljivanja: ako se niz javlja 3 puta, parova ima 3",
    "f_multiples": "umnosci", "a_dists": "rast",
    "d_multiples": "Lista rastojanja -> {L: koliko je rastojanja umnožaka od L}, za L od 2 do 12.",
    "c_multiples": "d % L == 0 znači da se d deli sa L bez ostatka; sum(1 for ...) broji slučajeve u kojima je tako",
    "f_estimate": "kasiski_duzina",
    "d_estimate": "Lista rastojanja -> dužina koja deli više rastojanja nego što bi podelila slučajnost.",
    "c_excess": "proizvoljno rastojanje je umnožak od L sa verovatnoćom 1/L: slučajnost deli len/L rastojanja. Računa se višak iznad slučajnosti.",
    "c_max_key_fn": "max sa key= bira L sa najvećim viškom",
    "v_repeated": "ponovljeni", "v_dists": "rast",
    "w_seq3": "ponovljenih nizova od 3 slova", "w_dists": "rastojanja",
    "c_long_repeats": "Duga ponavljanja gotovo nikad ne nastaju slučajno: njih gledamo prvo.",
    "v_long": "duga", "w_positions": "pozicije", "w_distances": "rastojanja",
    "c_one_seq": "rastojanja između svih parova ovog jednog niza",
    "v_counts": "brojanje",
    "c_chance": "koliko bi rastojanja očekivali deljivih sa L kad bi to bili proizvoljni brojevi",
    "w_header": "dužina | deljivih | slučajno | višak",
    "c_bar": "stubić od # dug koliko i višak",
    "w_estimate": "Dužina koju procenjuje Kasiski:",
    "v_estimate": "duzina",
    # --- IC
    "f_ic": "indeks_koincidencije",
    "d_ic": "Tekst -> verovatnoća da su dva slova izvučena nasumice (bez vraćanja) ista.",
    "c_counter": "Counter broji koliko se puta javlja svako slovo",
    "c_ic_formula": "za svako slovo: c uređenih parova (c * (c - 1)); deli se svim mogućim parovima, n * (n - 1)",
    "f_mean_ic": "prosecan_indeks",
    "d_mean_ic": "Tekst i dužina L -> prosek indeksa koincidencije L kolona.",
    "c_columns": "tekst[i::L] uzima svako L-to slovo, počevši od i-tog: to je kolona i",
    "v_freq": "SRPSKI",
    "c_total_freq": "procenti u tabeli daju oko 100: delimo ih zbirom da bismo dobili verovatnoće",
    "c_lang_ic": "zbir kvadrata verovatnoća: dva ista slova u srpskom tekstu",
    "c_random_ic": "kad bi svih 26 slova bilo jednako verovatno",
    "w_lang_ic": "Indeks srpskog:", "w_random_ic": "nasumična slova:",
    "c_zip": "zip uparuje svaku dužinu sa njenom vrednošću",
    "c_bar_ic": "duži stubić za viši indeks",
    "c_line": "isprekidana linija: indeks pravog srpskog teksta",
    "w_lang_line": "srpski", "w_random_line": "nasumična slova",
    "w_x_label": "isprobana dužina ključa", "w_y_label": "prosečan indeks koincidencije",
    "c_close": "\"blizu maksimuma\" znači bar 90% najveće vrednosti",
    "c_highest": "najviši indeks među svim isprobanim dužinama",
    "c_next": "next uzima prvu (najkraću) dužinu čiji je indeks blizu maksimuma",
    "w_first_high": "Prva dužina sa indeksom blizu maksimuma:",
    # --- hi-kvadrat
    "f_chi": "hi_rastojanje", "a_column": "kolona",
    "d_chi": "Kolona i pomak -> udaljenost od srpskog (hi-kvadrat): što je manja, to kolona vraćena unazad više liči na srpski.",
    "c_observed": "koliko puta kolona sadrži slovo koje bi, vraćeno unazad, postalo plain_letter",
    "c_expected": "koliko bismo puta očekivali plain_letter u ovako dugoj srpskoj koloni",
    "c_chi_term": "svako slovo dodaje (viđeno - očekivano)^2 / očekivano: mnogo velikih razlika = malo srpskog",
    "f_best_shift": "najbolji_pomak",
    "d_best_shift": "Kolona -> (najbolji pomak, dve najmanje udaljenosti).",
    "c_all_shifts": "probamo svih 26 mogućih pomaka",
    "c_index_min": "index nalazi poziciju najmanje vrednosti; sorted(...)[:2] zadržava dve najbolje",
    "f_find_key": "nadji_kljuc",
    "d_find_key": "Šifrat i dužina L -> ključ od L slova (po jedno slovo za svaku kolonu).",
    "c_column_i": "kolona i sadrži slova šifrovana i-tim slovom ključa",
    "w_column": "kolona", "w_letter_key": "slovo ključa", "w_distance_best": "najbolja udaljenost",
    "w_distance_second": "druga",
    "v_found": "nadjeni_kljuc", "w_found_key": "Pronađeni ključ:", "w_real_key": "pravi ključ:",
    "read_len": "120", "w_all_good": "Da li je dešifrovani tekst identičan originalu?",
    # --- neuspesi
    "c_short_len": "36 slova = tek 6 slova po koloni",
    "w_rep_short": "Pronađenih ponovljenih nizova:",
    "c_rep_short": "sa tako malo teksta nema nijednog: Kasiski nema šta da meri",
    "c_tell_length": "Pomažemo metodu: sami mu kažemo tačnu dužinu. Kolone su ipak prekratke.",
    "c_long_key": "# Sada menjamo ključ: cela izreka, dakle dug ključ (poslovica „Ko rano rani, dve sreće grabi“, bez razmaka).",
    "long_key": "KORANORANIDVESRECEGRABI", "w_letters_key": "slova ključa",
    "f_best_ic_length": "duzina_po_indeksu",
    "d_best_ic": "Tekst -> dužina (od 2 do 40) sa najvišim prosečnim indeksom koincidencije.",
    "c_best_ic": "max sa key= bira L za koje je prosecan_indeks najveći",
    "c_sizes": "isti tekst, skraćen na različite dužine: sve manje slova po koloni",
    "c_kasiski_best": "dužina koja deli najviše rastojanja (\"--\" ako nema ponavljanja)",
    "c_right": "koliko se slova pronađenog ključa poklapa sa pravim",
    "w_kasiski_says": "Kasiski kaže", "w_ic_says": "indeks kaže", "w_key_letters_ok": "tačnih slova ključa",
    "c_given_length": "metodu dajemo tačnu dužinu, 23",
    "c_bar_scale": "svaki # vredi 0.0025 indeksa (indeks × 400), da stubići stanu u jedan red",
    "c_max_tried": "probamo dužine do 40: kod dugog ključa prava dužina nije mala",
    "freq_table": K.freq_literal(FREQ, "SRPSKI"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# Kasiskijev metod u Pythonu: kako pada Vižnerova šifra

Ovo je laboratorija uz **[četvrti deo serijala o kriptografiji]({ART4})** na CoinBack Edu.
U članku su Bebidž, Kasiski i dve zagonetke koje se rešavaju interaktivnim alatima: **prvo ih reši tamo**, jer njihovih poruka i ključeva ovde nema.
U ovoj svesci je nova poruka, šifrovana novim ključem, a posao radi računar: ti samo posmatraš kako to ide.

Mala mapa pojmova (svaki ćemo usput ponovo objasniti):

- **otvoreni tekst** i **šifrat**: poruka pre i posle šifrovanja;
- **ključ**: reč koja određuje za koliko se pomera svako slovo; ponavlja se u krug, pa ima **dužinu**;
- **kolona**: slova šifrata šifrovana *istim* slovom ključa (zajedno su jedna Cezarova šifra);
- **ponavljanje** i **rastojanje**: komad šifrata koji se ponovo pojavi, i koliko slova ima između dva pojavljivanja.

Uradićemo četiri stvari:

1. **Kasiski automatski**: računar traži ponovljene nizove, meri rastojanja i predlaže dužinu ključa;
2. **indeks koincidencije**: druga, nezavisna mera koja potvrđuje dužinu;
3. **kolone i hi-kvadrat**: podela na kolone, po jednu za svako slovo ključa, i svaka kolona se razbija kao Cezarova šifra: ključ i tekst izlaze sami;
4. **kad metod izgubi oslonac**: prekratka poruka, predugačak ključ.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
        K.md("""
## 0. Alati: slova kao brojevi

Kao u trećem delu, svako slovo je broj: A = 0, B = 1, … Z = 25. Šifrovanje ključem znači **sabiranje** slovo po slovo poruke i ključa (ključ se ponavlja u krug);
kad se pređe 25, kreće se opet od 0 (kaže se „modulo 26“). Dešifrovanje je **oduzimanje**.
Funkcije ispod rade upravo to i zovu se `sifruj` i `desifruj`. Sve ostale funkcije sveske pravićemo usput.
"""),
        K.code(tools),
        K.md("""
### Račun, korak po korak

Python poznaje slova kao brojčane šifre (Unikod): `ord("A")` je 65, `ord("B")` je 66 i tako do `ord("Z")` = 90. Mi hoćemo A = 0, pa oduzimamo `ORD_A`.
Znak `% 26` („ostatak pri deljenju sa 26“) posle Z kreće ponovo od A. Probajmo krajnje slučajeve: dva A, dva Z (zbir prelazi 25 i mora da „zaokruži“) i A minus Z, koje ide ispod nule:
u Pythonu `%` uvek daje rezultat od 0 do 25, čak i za negativan broj.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Dva Z daju 50, a 50 % 26 = 24, to jest Y. A minus Z je −25, a −25 % 26 = 1, to jest B: šifrovanje je sabiranje koje ide u krug.
"""),
        K.md("""
## 1. Nova poruka

Tekst koji šifrujemo je početak pripovetke *Prvi put s ocem na jutrenje* Laze K. Lazarevića (1879, javno vlasništvo, tekst sa sr.wikisource.org, preslovljen na latinicu): 791 slova kad se očisti.
Ključ ima šest slova i nov je (nije nijedan iz članka). Stavljamo ga u konstantu `KEY` samo da bismo šifrovali: **od ovog mesta računar mora da se ponaša kao neprijatelj** koji u rukama ima samo `sifrat`, a ne zna ni tekst ni ključ.
Pravi tekst nam treba tek na kraju, da proverimo jesmo li pogodili.
"""),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, automatski

Ideja iz članka u jednom redu: ako isti niz slova otvorenog teksta dvaput padne u istu fazu ključa, šifruje se na isti način i u šifratu se ponovo pojavljuje isti.
**Rastojanje** između dva pojavljivanja je onda **umnožak dužine ključa**. Ovde računar traži *sve* nizove od 3 slova koji se ponavljaju, računa sva rastojanja i za svaku dužinu od 2 do 12 broji koliko rastojanja ona deli.

Dve opomene. Prvo, niz od 3 slova može da se ponovi i sasvim slučajno: takvo rastojanje nema veze sa ključem, pa ga deli bilo koja dužina, kako se desi. Drugo, male dužine (2, 3) dele mnogo rastojanja samo zato što su male.
Ponavljanja od 5 slova su, naprotiv, gotovo uvek prava: ispisujemo ih posebno.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
Računar je našao 60 ponovljenih nizova od 3 slova, ukupno 64 rastojanja. Ponavljanja od 5 slova ima osam, i sva imaju rastojanja koja su umnošci broja 6: `IXIJS` i `XIJSX` (pomereno za jedno slovo, isti komad) na rastojanju 108 = 6 × 18, `XBITS` 114 = 6 × 19, `KZCSE` 414 = 6 × 69 i `GRBEI` 216 = 6 × 36.

Kako se čita tabela: „deljivih“ je koliko od 64 rastojanja je umnožak te dužine; „slučajno“ koliko bismo ih očekivali kad bi rastojanja bila proizvoljni brojevi (64 podeljeno dužinom); „višak“ je razlika, to jest koliko dužina objašnjava *iznad slučajnosti*.
Dvojka deli `59` rastojanja, ali za proizvoljne brojeve bilo bi ih `32.0`: višak `27.0`. Trojka deli `54` rastojanja (višak `32.7`), šestica `53` prema `10.7` slučajnih: višak `42.3`, najviši. I 3 (delilac broja 6) i 12 (njegov umnožak) imaju visok višak, `32.7` i `21.7`: to je ista pojava zbog koje u članku četvorka pobeđuje dvojku. Procenjena dužina je 6.
"""),
        K.md("""
## 3. Indeks koincidencije: drugo mišljenje

Kasiski gleda *ponavljanja*. Druga mera gleda *učestalost*: **indeks koincidencije** (Vilijam Fridman, 1922). To je verovatnoća: ako iz istog teksta nasumice izvučem dva slova, kolika je verovatnoća da su ista?

- U **srpskom** tekstu neka slova su mnogo češća od drugih (A, I, E, O), pa često izvučemo dva ista: indeks je visok.
- U tekstu **šifrovanom sa više azbuka** slova su izmešana i sva otprilike jednako verovatna: indeks se približava 1/26, vrednosti za nasumična slova.

Ako šifrat podelimo na kolone **prave dužine**, svaka kolona je jedna Cezarova šifra: ponovo ima oblik srpskog, i indeks kolone se vraća gore. Sa pogrešnom dužinom svaka kolona meša različite pomake i indeks ostaje nizak.
Zato računamo prosek indeksa po kolonama za svaku isprobanu dužinu i gledamo ga na grafikonu. Kao „srpsku“ referencu koristimo istu tabelu učestalosti kao u svesci prvog dela.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
Kako se čita: srpski ima indeks `0.065`, nasumična slova `0.038`. Za dužinu 6 prosečan indeks kolona skače na `0.068`, blizu srpskog; isto važi za 12 (`0.070`), umnožak broja 6: ako se kolone još jednom prepolove, one se ne mešaju sa različitim pomacima.
Dužine 2 i 3, koje su kod Kasiskog imale visok višak, ovde ostaju niže, `0.048` i `0.055`: svaka njihova kolona i dalje meša više pomaka. Pravilo „prva dužina čiji je indeks bar 90% najvišeg“ daje 6.
Kasiski i indeks koincidencije su dve nezavisne mere, jedna gleda ponavljanja a druga učestalost, i slažu se: ključ ima 6 slova.
"""),
        K.md("""
## 4. Kolone i hi-kvadrat: ključ izlazi sam

Kad imamo dužinu, svaka kolona je Cezarova šifra, a analiza učestalosti se bavi njome, kao u prvom delu, samo što je ovde radi računar.
Za svaki mogući pomak (26) poredimo kolonu vraćenu unazad sa učestalošću srpskog. Poređenje se zove **hi-kvadrat** (χ²): za svako slovo uzme se razlika između toga koliko se puta javlja i koliko bismo puta *očekivali* da ga vidimo u srpskom tekstu te dužine,
kvadrira se (tako se razlika u plus i razlika u minus računaju isto, a velike razlike se računaju mnogo jače) i podeli očekivanim brojem (tako ista razlika više znači kod retkog slova nego kod čestog). Sabere se svih 26 slova. **Što je zbir manji, to kolona više liči na srpski.** Pomak sa najmanjim zbirom daje slovo ključa. U programu taj zbir zovemo „udaljenost“ od srpskog: to nije rastojanje između dva ponavljanja od malopre.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
Za svaku kolonu najbolji pomak ima malu udaljenost (od `16.4` do `38.4`), a drugi po redu je daleko (najmanje `888.3`): nema sumnje. Pronađeni ključ je `SLIKAR`, isti kao pravi, a dešifrovani tekst počinje sa `BILOMIJEVELIONDADEVETGODINA`: „bilo mi je veli onda devet godina“, bez razmaka jer smo ih uklonili.
Računar je razbio Vižnerovu šifru u četiri koraka (ponavljanja, indeks, kolone, hi-kvadrat), a da nije znao ni ključ ni jezik osim tabele učestalosti.
"""),
        K.md("""
## 5. Kad metod izgubi oslonac

Do sada sve ide glatko jer je poruka dovoljno duga, a ključ dovoljno kratak. Oduzmimo te dve olakšice, jednu po jednu.

**Prekratka poruka.** Zadržavamo samo prvih 36 slova šifrata.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
Sa 36 slova računar ne nalazi nijedan ponovljeni niz: Kasiski nema šta da meri. Čak i kad mu poklonimo tačnu dužinu, kolone imaju po 6 slova i hi-kvadrat pogađa više-manje nasumice: pronađeni ključ je `SLIGUR`, a tačna su četiri slova od šest. Tekst koji izađe ne može da se pročita.
"""),
        K.md("""
**Predugačak ključ.** Sada ključ nije reč nego cela izreka od 23 slova, a tekst (791 slova) je isti kao pre.
Da vidimo kako se gubi oslonac, poruku sečemo na različite dužine i svaki put pitamo Kasiskog, indeks koincidencije (koji ovog puta probamo do 40) i hi-kvadrat šta misle.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Pročitajmo redove. **Kasiski** sa 150 slova nema šta da kaže (`--`, nema ponavljanja), a posle toga tri puta kaže 2: nikad ne pogodi 23. Sa ključem od 23 slova krug se vraća tek na svakih 23 slova, u 791 slovu ima ga manje od 35 puta, i skoro sva ponavljanja koja nađe su slučajna.
**Indeks koincidencije**, probano do 40, tri puta kaže 23, ali sa 150 slova kaže 35: kolone su premale da bi njegove vrednosti bile pouzdane. A i kad je dužina prava, **hi-kvadratu** trebaju kolone sa dovoljno slova: sa 150 slova ključa je tačno samo `1/23` (dužina je bila pogrešna), sa 300 `22/23`, sa 450 i sa celim tekstom `23/23`.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
Prvi red je ono što računar čita sa 300 slova i pravom dužinom, drugi je pravi tekst. Srpski se prepoznaje (`BILOMIJEVELIONDADEVETCODINA…` umesto `BILOMIJEVELIONDADEVETGODINA…`), ali svako pogrešno slovo u ključu kvari po jedno slovo na svakih 23: ostaje dosta grešaka.
Da bi se razbio dug ključ, treba više slova poruke ili verovatna reč koja se pogađa rukom (verovatna reč iz petog dela).
"""),
        K.md("""
### Šta poneti kući

| Korak | Šta meri | Kad drži | Kad popušta |
|---|---|---|---|
| Kasiski | rastojanja između ponovljenih nizova | dug tekst, kratak ključ | kratak tekst, dug ključ: malo pravih ponavljanja |
| Indeks koincidencije | koliko kolona liči na jezik | i sa kratkim kolonama, ako se proba širok raspon dužina | kolone od jednog ili dva slova: vrednosti postaju previše nestalne |
| Hi-kvadrat | pomak zbog kog kolona postaje „srpska“ | oko 15 do 20 slova po koloni ili više | manje slova po koloni: slovo ključa je pogađanje |

U jednom redu: Vižnerova šifra drži dok je tekst kratak *u odnosu na ključ*. Da ponavljanja potpuno nestanu, dovoljan je ključ dug koliko i poruka: to je peti deo.
"""),
        K.md(f"""
## Kako dalje

- Priča o Bebidžu i Kasiskom, alati i dve zagonetke su u **[članku četvrtog dela]({ART4})**.
- U **[petom delu]({ART5})**: šta se događa kad je ključ dug koliko i poruka i nikad se ne ponavlja (ključ iz knjige, jednokratna šifra).
- Da obnoviš Cezara i analizu učestalosti: [sveska prvog dela]({NB1}); za Vižnerovu šifru korak po korak: [sveska trećeg dela]({NB3}).
- Sve epizode serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Poruka iz primera je početak pripovetke* Prvi put s ocem na jutrenje *Laze K. Lazarevića (1879, javno vlasništvo, sr.wikisource.org); dugi ključ je narodna poslovica. Učestalosti slova srpskog su približne vrednosti, izbrojane na pet članaka srpske Vikipedije (vidi tools/letter_frequencies.json), iste kao u prvom delu.*
"""),
    ]
    return cells


if __name__ == "__main__":
    nb = K.notebook(build(), "sr")
    CHECKS = ["60 ponovljenih", "64 rastojanja", "IXIJS: pozicije [27, 135], rastojanja [108]", "XBITS: pozicije [57, 171], rastojanja [114]",
              "KZCSE: pozicije [334, 748], rastojanja [414]", "GRBEI: pozicije [341, 557], rastojanja [216]",
              "59", "32.0", "27.0", "54", "32.7", "53", "10.7", "42.3", "21.7", "Dužina koju procenjuje Kasiski: 6",
              "0.065", "0.038", "0.068", "0.070", "0.048", "0.055", "Prva dužina sa indeksom blizu maksimuma: 6",
              "16.4", "38.4", "888.3", "Pronađeni ključ: SLIKAR", "BILOMIJEVELIONDADEVETGODINA", "True",
              "Pronađenih ponovljenih nizova: 0", "Pronađeni ključ: SLIGUR", "Tačnih slova ključa: 4 / 6",
              "Kasiski kaže -- | indeks kaže 35 | tačnih slova ključa 1/23", "Kasiski kaže  2 | indeks kaže 23 | tačnih slova ključa 22/23",
              "Kasiski kaže  2 | indeks kaže 23 | tačnih slova ključa 23/23", "BILOMIJEVELIONDADEVETCODINA"]
    K.finish(nb, OUT, CHECKS)
