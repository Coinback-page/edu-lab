"""Gradi i izvršava srpsku svesku za 'Kriptografija, drugi deo' (steganografija).

Upotreba: python tools/build_stego_sr.py [repo-root]
Ćelije sa kodom i izvršilac su u tools/stego_engine.py; ova datoteka sadrži srpske tekstove.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/rs/blog/edu/kriptografija-drugi-deo/?{UTM}"
ART3 = f"https://coinback.page/rs/blog/edu/kriptografija-treci-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/"
NB1 = NB + "01-cezarova-sifra-python.ipynb"
NB5 = NB + "05-jednokratna-sifra-python.ipynb"

REDOVI = [
    "Leto je prošlo, a kiša još pada po ceo dan.",
    "U selu se ništa nije promenilo otkako si otišao.",
    "Kod pekara se svako jutro peva lažno i glasno.",
    "A baka svaki dan pita kada ćeš da se vratiš.",
]

IDS = {
    "BITS_PER_BYTE": "BITOVA_U_BAJTU",
    "WIDTH": "SIRINA",
    "HEIGHT": "VISINA",
    "SUN_X": "SUNCE_X",
    "SUN_Y": "SUNCE_Y",
    "SUN_R": "SUNCE_POLUPRECNIK",
    "LENGTH_BYTES": "BAJTOVA_DUZINE",
    "JPEG_QUALITY": "JPEG_KVALITET",
    "ZOOM_ROWS": "UVECANI_REDOVI",
    "SEED": "SEME",
    "BYTE_VALUES": "VREDNOSTI_BAJTA",
    "LINES": "REDOVI", "hide_acr": "sakrij_akrostih", "secret": "tajna", "lines": "redovi", "used": "izabrani",
    "letter": "slovo", "cands": "kandidati", "read_acr": "procitaj_akrostih", "text": "tekst",
    "ACR_SECRET": "TAJNA_REC", "note": "pismo", "acr_words": "reci_pisma",
    "ZERO": "NULA", "ONE": "JEDAN", "text_to_bits": "tekst_u_bitove", "bits_to_text": "bitovi_u_tekst",
    "bits": "niz", "bit": "cifra", "data": "podaci", "hide_inv": "sakrij_nevidljivo", "invisible": "nevidljivi",
    "first": "prva", "space": "razmak", "rest": "ostatak", "cover": "pokrivka", "reveal_inv": "procitaj_nevidljivo",
    "COVER": "POKRIVKA", "ZW_SECRET": "NEVIDLJIVA_TAJNA", "stego_text": "sa_tajnom",
    "extra_chars": "znakova_vise", "shown": "vidljivo", "suspects": "sumnjivi",
    "red": "crvena", "green": "zelena", "blue": "plava", "original": "original", "sun": "sunce",
    "CLEAR_LSB": "BRISI_POSLEDNJI_BIT", "HEADER_BITS": "BITOVI_ZAGLAVLJA", "hide_img": "sakrij_u_sliku",
    "pixels": "pikseli", "payload": "tovar", "flat": "u_nizu", "reveal_img": "procitaj_iz_slike",
    "length": "duzina", "end": "kraj", "IMG_SECRET": "PORUKA", "stego": "sa_porukom",
    "difference": "razlika", "max_diff": "najveca_razlika", "changed": "promenjene_vrednosti",
    "total": "sve_vrednosti", "payload_bits": "bitovi_poruke", "through": "provuci_kroz", "fmt": "format_slike",
    "options": "opcije", "buffer": "memorija", "png_back": "iz_pnga", "jpg_back": "iz_jpega", "wrong": "pogresni_bitovi",
    "lsb_plane": "ravan_poslednjeg_bita", "roughness": "nepravilnost", "row": "red", "values": "vrednosti",
    "rough_orig": "nepr_original", "rough_stego": "nepr_sa_porukom",
    "normalize": "normalizuj", "decomposed": "razlozeno", "ORD_A": "ORD_A",
    "letter_to_number": "slovo_u_broj", "number_to_letter": "broj_u_slovo", "caesar": "cezar",
    "shift": "pomak", "SHIFT": "POMAK", "CAE_MESSAGE": "CEZAROVA_PORUKA", "clean": "ociscena",
    "encrypted": "sifrovana", "stego2": "sa_sifrovanom", "found": "pronadjena", "LONG_TEXT": "DUG_TEKST",
    "ones_per_bit": "jedinice_po_bitu", "plain": "otvoreni", "caesar_bytes": "bajtovi_cezar", "rng": "generator",
    "key": "kljuc", "xor_bytes": "bajtovi_xor", "fractions": "udeli", "name": "naziv",
}

TEXTS = {
    "c_bits_per_byte": "jedan bajt = 8 bitova (8 binarnih cifara, svaka 0 ili 1)",
    "c_sun_const": "položaj centra sunca (x, y, od 0 do 1) i njegov poluprečnik",
    "c_length_bytes": "koliko bajtova koristimo da zapišemo dužinu poruke",
    "c_jpeg_quality": "JPEG kvalitet od 1 do 100: 95 je veoma visok, skoro bez vidljivog gubitka",
    "c_zoom_rows": "koliko redova odozgo posmatramo",
    "c_byte_values": "bajt može imati vrednost od 0 do 255: to je 256 vrednosti",
    "c_acr_bank": "redovi izmišljenog pisma prijatelju: svaki počinje drugim slovom",
    "acr_lines": "\n".join(f'    "{l}",' for l in REDOVI),
    "d_hide_acr": "Tajna reč + redovi teksta → pismo u kome početna slova redova čine reč.",
    "c_used": "izabrani redovi, redom",
    "c_candidates": "redovi koji počinju traženim slovom, a još nisu upotrebljeni (l[0] je prvo slovo reda)",
    "e_no_line": "Nijedan red ne počinje slovom",
    "c_first": "uzimamo prvi slobodan red",
    "c_join": "\"\\n\" je prelazak u novi red: redovi idu jedan ispod drugog",
    "d_read_acr": "Pismo → prvo slovo svakog reda, jedno za drugim.",
    "c_read_acr": "splitlines() deli tekst na redove; strip() skida razmake, pa se prazni redovi preskaču",
    "acr_secret": "LUKA",
    "o_read": "Početna slova redova:",
    "o_stats1": "Pismo ima", "o_stats2": "reči i krije", "o_stats3": "slova.",

    "c_zero": "razmak nulte širine (U+200B): tu je, ali na ekranu ne zauzima mesto. Biće bit 0",
    "c_one": "nevezujući znak nulte širine (U+200C, „zero-width non-joiner“): ni on se ne vidi. Biće bit 1",
    "d_text_to_bits": "Tekst → niz nula i jedinica (8 cifara za svaki bajt).",
    "c_text_to_bits": "encode(\"utf-8\") pretvara tekst u bajtove (brojeve od 0 do 255); format(bajt, \"08b\") piše svaki bajt binarno sa 8 cifara",
    "d_bits_to_text": "Niz nula i jedinica → tekst (suprotno od tekst_u_bitove).",
    "c_bits_to_text": "cifre se čitaju u grupama od 8 (range sa korakom 8); int(grupa, 2) pretvara binarnu grupu u broj; bytes(...) ponovo sastavlja bajtove",
    "d_hide_inv": "Rečenica-pokrivka + tajna → rečenica sa tajnom sakrivenom posle prve reči.",
    "c_invisible": "svaka cifra tajne postaje nevidljiv znak: 1 → JEDAN, 0 → NULA",
    "c_partition": "partition(\" \") deli kod prvog razmaka: prva reč, razmak, ostatak rečenice",
    "d_reveal_inv": "Rečenica sa nevidljivim znacima → tajna.",
    "c_reveal_inv": "zadržavaju se samo dva nevidljiva znaka (ostali se ne računaju) i svaki se opet pretvara u cifru",
    "bits_demo": "Ok",
    "c_bits_demo": "svako slovo je jedan bajt, dakle 8 cifara: \"O\" = 01001111",
    "zw_cover": "Vidimo se sutra u pet sati ispred biblioteke.",
    "zw_secret": "u šest",
    "o_cover": "Pokrivka:    ", "o_stego": "Sa tajnom:   ",
    "o_equal": "Da li su dve rečenice jednake za Python?",
    "c_equal": "== poredi znak po znak, a nevidljivi se računaju",
    "o_len_cover": "Dužina pokrivke:         ", "o_len_stego": "Dužina sa tajnom:        ",
    "o_extra": "Znakova više:", "o_extra2": "= 8 za svaki od", "o_extra3": "bajtova tajne",
    "o_revealed": "Pročitana tajna:",
    "c_show": "da bismo videli nevidljive znakove, menjamo ih vidljivim oznakama",
    "c_category": "Unicode kategorija \"Cf\" (format) obuhvata znakove koji se ne vide: jedan red koda dovoljan je da ih pronađe",
    "o_suspects": "Pronađeni nevidljivi znakovi:",
    "c_name": "%04X ispisuje Unicode kod heksadecimalno; unicodedata.name daje njegovo ime",

    "c_size": "širina i visina u pikselima (tačkicama slike): sličica, da brojevi ostanu mali",
    "c_meshgrid": "meshgrid pravi dve tabele sa položajem svakog piksela: x (vodoravno) i y (uspravno), obe od 0 do 1",
    "c_channels": "svaka boja je broj od 0 do 255; ovde se polako menja od piksela do piksela, kao nebo pri zalasku sunca",
    "c_stack": "stack slaže tri boje jednu na drugu: tabela visina × širina × 3 (crvena, zelena, plava); astype(np.uint8) ih pretvara u cele brojeve od 0 do 255",
    "c_sun": "žut disk: maska je tačna tamo gde je piksel unutar kruga",
    "o_shape": "Oblik:", "o_shape2": "(visina, širina, boje)",
    "o_dtype": "Vrsta brojeva:", "o_range": "vrednosti od",
    "o_first": "Prvi piksel (crvena, zelena, plava):",
    "c_first_pixel": "tri broja od 0 do 255",
    "o_binary": "Crvena prvog piksela binarno:",
    "c_binary": "cifra sasvim desno je poslednji bit: teži 1 od 255, njegova promena pomera boju za jednu jedinicu",

    "c_clear": "binarno: sedam jedinica i nula na kraju; sa & se poslednji bit briše, a ostalih sedam ostaje netaknuto",
    "c_header": "prvih 16 bitova kaže koliko je bajtova dugačka poruka",
    "d_hide_img": "Slika (tabela piksela) + poruka → nova slika sa porukom u poslednjem bitu vrednosti.",
    "c_payload": "2 bajta sa dužinom (to_bytes), zatim bajtovi poruke",
    "c_unpack": "frombuffer posmatra bajtove kao tabelu brojeva; unpackbits razlaže svaki bajt na 8 vrednosti 0/1",
    "c_flatten": "flatten() stavlja sve vrednosti u niz (crvena, zelena, plava prvog piksela, pa drugog...) i pravi kopiju: original se ne menja",
    "e_too_long": "Poruka je predugačka za ovu sliku",
    "c_write": "& briše poslednji bit, | tu upisuje bit poruke: menjaju se samo prve vrednosti, po jedna za svaki bit",
    "d_reveal_img": "Slika sa porukom → sakrivena poruka.",
    "c_read_header": "& 1 zadržava samo poslednji bit; packbits po 8 bitova sastavlja u bajt: tako nalazimo dužinu",
    "c_read_message": "poslednji bitovi sledećih vrednosti: to su bitovi poruke",
    "img_secret": "Nađimo se kod stare vodenice u šest sati.",
    "c_astype_int": "astype(int): sa brojevima od 0 do 255 \"0 - 1\" bi dalo 255 (kreće se ispočetka); kao celi brojevi razlika je tačna",
    "o_secret": "Poruka:", "o_bits": "Bitova za skrivanje:",
    "o_max": "Najveća razlika između vrednosti i njenog originala:",
    "o_changed": "Promenjenih vrednosti:", "o_of": "od",
    "o_capacity": "Kapacitet slike, otprilike:", "o_bytes": "bajtova",
    "o_recovered": "Pronađena poruka:",
    "c_plot": "tri polja: original, slika sa porukom i razlika između njih",
    "t_original": "Original", "t_stego": "Sa porukom", "t_diff": "Razlika (belo = promenjeno)",
    "c_no_ticks": "bez brojeva na osama: ostavljamo samo okvir",
    "c_red_only": "[:6, :, 0] = prvih 6 redova, sve kolone, samo crveni kanal (broj 0)",
    "c_diff_plot": "max(axis=2) uzima najveću promenu među tri boje; × 255 je pretvara u belo",

    "d_through": "Slika → sačuvana u memoriji u izabranom formatu i ponovo pročitana (kao da si je nekome poslao).",
    "c_buffer": "lažna datoteka u memoriji",
    "c_seek": "vraća lažnu datoteku na početak, da bi mogla ponovo da se čita",
    "o_png": "Da li se poruka posle čuvanja u PNG-u još čita?",
    "c_jpg_compare": "poredimo poslednje bitove prvih vrednosti, to jest bitove poruke: != daje tačno gde se razlikuju, sum ih broji",
    "o_jpg1": "Posle JPEG-a promenjenih bitova poruke:", "o_jpg2": "od", "o_jpg3": "",

    "d_lsb_plane": "Slika → slika u kojoj je svaka vrednost 0 (poslednji bit 0) ili 255 (poslednji bit 1): vidi se samo poslednji bit.",
    "c_lsb_plane": "& 1 zadržava samo poslednji bit; × 255 ga pretvara u crno ili belo",
    "d_roughness": "Red piksela → udeo piksela čiji se poslednji bit razlikuje od bita prethodnog piksela (0 = uredno, 0,5 = kao slučaj).",
    "c_row_lsb": "poslednji bit svake vrednosti u redu: tabela pikseli × 3 boje",
    "c_neighbours": "poredi svaki piksel sa prethodnim, boju po boju (!= daje tačno ili netačno); mean je udeo \"tačno\"",
    "o_head": "   red    original   sa porukom",
    "c_zoom": "uvećavamo prvih 6 redova, gde se nalazi poruka",
    "t_plane_orig": "Poslednji bit crvene, original (prvih 6 redova)", "t_plane_stego": "Poslednji bit crvene, sa porukom (prvih 6 redova)",

    "d_normalize": "Tekst → samo velika slova A-Z, bez kvačica, razmaka i interpunkcije.",
    "c_nfd": "NFD odvaja slovo od njegove kvačice (\"š\" postaje \"s\" + kvačica)",
    "c_keep": "zadržavamo samo slova između A i Z: kvačica nestaje zajedno sa razmacima i interpunkcijom",
    "c_ord_a": "u Unicode-u je ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. % 26 posle Z kreće ponovo od A.",
    "d_caesar": "Tekst (samo A-Z) i pomak → svako slovo pomereno za toliko mesta.",
    "c_caesar": "za svako slovo: broj + pomak, pa opet slovo",
    "o_shift": "pomereno za",

    "c_shift": "Cezarov ključ: za koliko mesta se slova pomeraju",
    "cae_message": "Vidimo se kod starog mosta",
    "o_clean": "Očišćena poruka:     ", "o_encrypted": "Šifrovano Cezarom:    ",
    "c_hide_encrypted": "šifrovani tekst krijemo u istoj slici, istom funkcijom",
    "o_found": "Izvučeno iz slike:",
    "c_brute": "ko ga izvuče ima samo 26 mogućih pomaka: isproba ih sve",
    "o_brute": "Pomak i tekst koji se dobije:",

    "long_text": "Sutra ujutru seoska pijaca će se napuniti tezgama: voće, sir, platno i stare knjige. "
                 "Šetaćemo bez žurbe između tezgi, a onda ćemo svratiti u kafić na trgu na kafu. "
                 "Ako vreme izdrži, popodne ćemo se popeti do stare vodenice pored potoka da gledamo zalazak sunca.",
    "d_ones": "Bajtovi → za svaku od 8 pozicija bita (prva je najviša) udeo bajtova koji imaju jedinicu.",
    "c_unpack_rows": "unpackbits daje 8 vrednosti 0/1 za svaki bajt; reshape(-1, 8) ih slaže u redove od 8: jedan red = jedan bajt",
    "c_mean": "prosek svake kolone je udeo jedinica na toj poziciji",
    "c_seed": "fiksno seme: svako izvršavanje daje isti rezultat. Za pravu tajnu koristio bi se secrets, kao u petom delu",
    "c_key": "nasumičan ključ dug koliko poruka, kao u Vernamovoj šifri",
    "c_xor": "^ je XOR: šifruje bajt po bajt ključem",
    "o_stat_head": "Udeo jedinica na svakoj poziciji bajta (prva kolona = najviši bit, poslednja = najniži)",
    "n_plain": "otvoreni tekst", "n_caesar": "šifrovano Cezarom", "n_xor": "šifrovano nasumičnim ključem",
}

MD = {}
MD["intro"] = """
# Steganografija u Pythonu: sakriti poruku u tekstu i u slici

Ovo je laboratorija uz **[drugi deo serijala o kriptografiji]({ART2})** na CoinBack Edu.
U članku su priča o Histiheju i robu sa porukom na obrijanoj glavi i dve zagonetke koje se rešavaju posmatranjem slika:
**prvo ih reši tamo**, njihova rešenja ovde nisu. U ovoj svesci su zato tri nova načina da se poruka sakrije, a posao radi računar.

Dve reči koje treba zapamtiti (objašnjavaju se usput):

- **steganografija**: sakriti *da* poruka postoji; kriptografija sakriva njen *sadržaj*;
- **pokrivka**: „nevin“ tekst ili slika u koju se poruka krije.

Radićemo pet stvari:

1. sakriti reč u **početnim slovima redova** običnog pisma (to je *akrostih*);
2. sakriti poruku u rečenici pomoću **nevidljivih znakova** i videti da rečenica izgleda isto, a nije ista;
3. sakriti poruku u **slici**, menjajući boju nekoliko tačkica za *samo jednu jedinicu* od 255;
4. videti kako se trik **razotkriva**, iako oko ništa ne primećuje;
5. **prvo šifrovati, pa sakriti** (Cezarovom šifrom iz prvog dela) i razumeti zašto steganografija sama nije dovoljna.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""
MD["s1"] = """
## 1. Poruka u početnim slovima redova

Najjednostavniji trik ne traži računar: pismo koje liči na bilo koje pismo, u kome **prvo slovo svakog reda** čini jednu reč. To se zove **akrostih**.
Ko pismo čita ovlaš, misli na pozdrav među prijateljima; ko zna gde da gleda, čita reč.

Ispod je mala zaliha redova i dve funkcije: jedna bira prave redove za tajnu reč, a druga čita početna slova.
"""
MD["s1b"] = """
Pismo se čita kao pismo: niko ništa ne bi posumnjao. Ali ima cenu: za četiri tajna slova potrebna su četiri reda, dakle **jedan red za svako tajno slovo** ({acr_words} reči za četiri slova).
Duga poruka znači veoma dugo pismo, a veoma dugo i pomalo čudno pismo izaziva sumnju. Ko krije poruku, uvek mora da bira između toga **koliko** da sakrije i **koliko** da bude primetan.

*Probaj sam:* promeni `TAJNA_REC` u neku drugu reč od četiri slova koja može da se složi iz redova u zalihi (na primer od slova L, U, K, A), ili dodaj još redova u zalihu.
"""
MD["s2"] = """
## 2. Nevidljivi znakovi

Tekst u računaru je niz **znakova**, a svi znakovi se ne vide. Unicode standard, koji svakom znaku svakog jezika daje kod, sadrži nekoliko znakova **nulte širine**: tu su, ali na ekranu ne zauzimaju mesto.

Uzimamo dva od njih i od njih pravimo azbuku od dva simbola, kao cifre 0 i 1 binarnog sistema:

- nevidljiv znak br. 1 → cifra **0**;
- nevidljiv znak br. 2 → cifra **1**.

Poruka postaje niz nula i jedinica (svako slovo zauzima jedan **bajt**, to jest 8 cifara), taj niz postaje niz nevidljivih znakova, a on se uvlači u bilo koju rečenicu.
"""
MD["s2b"] = """
Dve rečenice, kad se ispišu, **izgledaju isto**. Za Python nisu: druga je duža za {extra_chars} znakova, tačno 8 za svaki bajt tajne.
Tajna je unutra, posle prve reči, a čitalac ne vidi ništa. I kad se rečenica kopira i nalepi, nevidljivi znakovi obično idu sa njom.

Druga strana medalje: **ne odolevaju onome ko ih traži**. Provera od jednog reda pronalazi sve. Da vidimo kako.
"""
MD["s3"] = """
## 3. Poruka u slici

Slika u računaru je **tabela piksela** (tačkica). Svaki piksel ima tri broja od 0 do 255: koliko crvene, koliko zelene, koliko plave. Broj 255 se binarno piše `11111111`, a 254 `11111110`.
Između 254 i 255 menja se samo **poslednji bit**, onaj sasvim desno: razlika je samo jedna jedinica od 255, promena koju nijedno oko ne primećuje. Poslednji bit svakog broja je dakle mesto gde može da se **sakrije jedna cifra**.

Metod se zove **LSB** (engleski *least significant bit*, „najmanje značajan bit“): poslednji bit svake vrednosti zamenjuje se bitom poruke.

Da ne bismo ništa preuzimali, sliku crtamo sami: nebo pri zalasku sunca sa suncem, 64 × 48 piksela.
"""
MD["s3b"] = """
Poruka je unutra i čita se, a slika sa porukom se **golim okom ne razlikuje od originala**: nijedna vrednost se nije pomerila za više od {max_diff}.
Od {total} vrednosti promenilo se samo {changed}: poruka ima {payload_bits} bitova, a otprilike polovina njih se slučajno poklapala sa poslednjim bitom koji je već bio tu, pa ta polovina nije tražila nikakvu promenu.
U desnom polju promenjeni pikseli su nekoliko belih tačaka u prvim redovima, na vrhu.

**Pazi na format.** PNG čuva svaku vrednost nepromenjenu (on je „bez gubitaka“), pa poruka preživljava. JPEG, naprotiv, štedi prostor **približavajući** boje: menja upravo one sitne detalje u kojima se poruka krije. Posle JPEG-a pogrešno je otprilike pola bitova poruke: to je kao bacanje novčića, i poruka je izgubljena.
"""
MD["s4"] = """
## 4. Razotkrivanje trika

Oko ništa ne vidi, ali računar vidi: dovoljno je gledati **samo poslednji bit** svake vrednosti. U slici nacrtanoj na računaru, kao što je naša, poslednji bit se menja polako, po zonama, kao i boje. Poruka ga, naprotiv, pomeša: njene cifre ne prate crtež. (U pravoj fotografiji šum senzora već čini poslednji bit nepravilnim: tamo su potrebni statistički testovi, ali ideja je ista.)

Dva načina da se to vidi: **nacrtati** „ravan poslednjeg bita“ (crno gde je bit 0, belo gde je 1; ovde gledamo samo crveni kanal) i **izmeriti** koliko je nepravilna, red po red. Ta disciplina se zove **steganaliza**: lov na skrivene poruke.
"""
MD["s5"] = """
## 5. Prvo šifrovati, pa sakriti

Ko pronađe sakrivenu poruku u otvorenom tekstu, pročitaće je. Zato se steganografija i kriptografija koriste zajedno: prvo se poruka **šifruje**, pa se sakrije. Ako je neko otkrije, naći će samo besmislena slova.

Koristimo Cezarovu šifru iz prvog dela: svako slovo se pomera za stalan broj mesta u azbuci. Prvo alati: slova postaju brojevi (A = 0, B = 1, … Z = 25), a posle Z kreće se ponovo od A („modulo 26“).
Isprobajmo krajnje slučajeve, one u kojima se „zaokruži“ na drugu stranu azbuke, i unazad.
"""
MD["s5b"] = """
Uz `% 26` u Pythonu broj se uvek vrati između 0 i 25, čak i kad se krene od negativnog broja: A pomereno unazad za 3 mesta postaje X.

Sada poruka: očistimo je (samo velika slova), šifrujemo, sakrijemo u istu sliku i izvučemo, kao što bi uradio onaj ko je otkrije.
On ne zna za koliko su mesta slova pomerena, ali mogućih pomaka ima samo 26: isproba ih sve.
"""
MD["s5c"] = """
Vidi se na prvi pogled: red 7 je jedini koji ima smisla (poruka je bila pomerena unapred za 7 mesta, a ovde se vraćamo za 7 unazad). Sa Cezarom tajna ostaje skrivena dok niko ne sumnja, ali **čim je neko pronađe, pada za tren**: ista granica koju članak opisuje za Histiheja.

Još jedna stvar. Članak kaže da dobro šifrovan tekst „deluje nasumično“ i zato se stapa sa šumom datoteke. Izmerimo to: u svakom bajtu brojimo, poziciju po poziciju, udeo bitova koji su jednaki 1.
Običan tekst i tekst šifrovan Cezarom ostavljaju **otiske**: na primer, prve tri kolone Cezarovog teksta uvek su 0.00, 1.00, 0.00, jer sva velika slova počinju istim binarnim ciframa. Tekst šifrovan nasumičnim ključem (princip Vernamove šifre, peti deo) ima sve pozicije oko 0.50, kao slučaj: nema otiska.
Ali pazi: šifrovanje poruci oduzima njene *sopstvene* otiske, a ne trag umetanja: u našoj glatkoj slici ravan poslednjeg bita ostala bi nepravilna, kao u četvrtom odeljku.
"""
MD["summary"] = """
### Šta poneti kući

| Tehnika | Gde se krije | Kako se razotkriva |
|---|---|---|
| akrostih | u početnim slovima redova | pročitati početna slova (ali treba znati da su tu) |
| nevidljivi znakovi | u rečenici, posle prve reči | dužina ne odgovara; Unicode kategorija „Cf“ ih pronalazi |
| LSB u slici | u poslednjem bitu svake vrednosti | ravan poslednjeg bita je nepravilna; JPEG je uništava |
| prvo šifrovati, pa sakriti | kao gore, ali sa besmislenim tekstom | slaba šifra kao Cezarova pada za 26 pokušaja |

Steganografija sakriva **da** poruka postoji, kriptografija sakriva **šta** ona kaže: svaka sama ima slabu tačku, zajedno se pokrivaju.
Šifrovanje zaista nasumičnim ključem, kao u petom delu, čini bitove poruke nerazlučivim od šuma.
"""
MD["links"] = """
## Za dalje

- Priča o Histiheju, poreklo reči „steganografija“ kod Tritemijusa i dve vizuelne zagonetke nalaze se u **[članku drugog dela]({ART2})**.
- U **[trećem delu]({ART3})**: Vižnerova šifra, u kojoj ključ postaje reč.
- Da obnoviš Cezara: [sveska prvog dela]({NB1}). Za nasumičan ključ: [sveska petog dela]({NB5}).
- Sve epizode serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Poruke, rečenice i slika u ovoj svesci su izmišljene: sliku generiše kod, ništa se ne preuzima.*
"""

stego_engine.build({
    "lang": "sr",
    "out": ROOT / "sr/kriptografija/02-steganografija-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
