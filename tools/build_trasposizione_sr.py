"""Build the Serbian (Latin) notebook for 'Kriptografija, šesti deo' (columnar transposition) for the edu-lab repo.

Usage: python tools/build_trasposizione_sr.py [repo-root]
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/06-kolonska-transpozicija-python.ipynb"
DATA = json.loads((ROOT / "tools/serbian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/rs/blog/edu/kriptografija-sesti-deo/?{UTM}"
ART1 = f"https://coinback.page/rs/blog/edu/kriptografija-prvi-deo/?{UTM}"
ART5 = f"https://coinback.page/rs/blog/edu/kriptografija-peti-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/01-cezarova-sifra-python.ipynb"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": "sr",
        },
        "cells": cells,
    }


BIGRAM_LITERAL = json.dumps(DATA["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = DATA["bigrams_total"]
LETTERS = DATA["letters"]
PCT = {c: DATA["letter_percent"].get(c, 0.01) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
PCT_LITERAL = json.dumps(PCT, separators=(", ", ": "))
VOWELS = round(sum(PCT[c] for c in "AEIOU"))

cells = [
    md(f"""
# Kolonska transpozicija u Pythonu: šifrovanje, prepoznavanje i razbijanje

Ovo je laboratorija uz **[šesti deo serijala o kriptografiji]({ART})** na CoinBack Edu.
U članku je priča o Cimermanovom telegramu (januar 1917), razlika između *koda* i *šifre* i zagonetka koju treba rešiti rukom:
**prvo je reši tamo**, ovde nema rešenja. U ovoj svesci su novi zadaci, sa drugim porukama i drugim ključevima.

Cimermanov telegram putovao je u **kodu**: cele reči zamenjene grupama cifara. U serijalu nas zanima i druga porodica postupaka, ona koja **ne menja slova nego ih meša**: transpozicija.

Uradićemo četiri stvari:

1. napisati kolonsku transpoziciju u nekoliko funkcija;
2. po učestalosti slova prepoznati da je šifrovani tekst transpozicija;
3. razbiti je isprobavanjem svih redosleda kolona, pa videti zašto gruba sila prestaje da bude dovoljna;
4. napraviti mali kod i videti kako se može pogoditi značenje grupa.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
    md("""
## 1. Kolonska transpozicija

Izabere se **ključna reč** (na primer `SAVA`). Poruka se ispisuje u redovima ispod slova ključa, sa onoliko kolona koliko ključ ima slova.
Zatim se kolone čitaju **po abecednom redu slova ključa**: prvo kolona ispod slova koje je najbliže slovu A, pa sledeća, i tako redom.
Ako se slovo pojavljuje dvaput (dva A u `SAVA`), čitaju se sleva udesno.

Ako je poslednji red nepotpun, najduže su kolone sa leve strane.

Slova ostaju ista, menja se samo **redosled**. Počnimo od funkcija: `normalizuj` uklanja kvačice, razmake i interpunkciju i sve pretvara u velika slova (đ postaje D).
"""),
    code('''
import unicodedata

def normalizuj(tekst):
    """Samo velika slova A-Z: bez kvačica, razmaka i interpunkcije (đ kao D)."""
    # đ nema kvačicu koju bi NFD mogao da odvoji, pa ga menjamo ručno
    tekst = tekst.replace("đ", "d").replace("Đ", "D")
    # NFD odvaja slovo od njegove kvačice ("č" postaje "c" + kvačica)...
    razlozeno = unicodedata.normalize("NFD", tekst)
    # ...pa, zadržavajući samo slova od A do Z, kvačica nestaje zajedno sa razmacima i interpunkcijom
    return "".join(c for c in razlozeno.upper() if "A" <= c <= "Z")

def redosled_kljuca(kljuc):
    """Brojevi kolona u redosledu u kom se čitaju.
    Jednaka slova: prvo ono koje je više levo."""
    kljuc = normalizuj(kljuc)
    # sortiramo brojeve kolona 0, 1, 2... po kriterijumu (slovo ključa, pozicija):
    # slovo odlučuje redosled, a pozicija rešava izjednačenje kod jednakih slova
    return sorted(range(len(kljuc)), key=lambda i: (kljuc[i], i))

def sifruj(tekst, kljuc):
    """Ispisuje tekst u redovima ispod ključa i čita kolone redosledom ključa."""
    tekst = normalizuj(tekst)
    n = len(normalizuj(kljuc))    # n = broj kolona
    # tekst[kolona::n] uzima svako n-to slovo počev od `kolona`: to je upravo ta kolona tabele
    return "".join(tekst[kolona::n] for kolona in redosled_kljuca(kljuc))

def desifruj_sa_redosledom(sifrat, redosled):
    """Vraća kolone na mesto, ako znamo redosled u kom su pročitane."""
    n = len(redosled)
    # divmod daje količnik i ostatak odjednom: koliko je punih redova i koliko kolona ima po jedno slovo više
    pune_vrste, vise = divmod(len(sifrat), n)
    kolone, pocetak = {}, 0
    for kolona in redosled:
        duzina = pune_vrste + (1 if kolona < vise else 0)  # prve kolone su duže
        kolone[kolona] = sifrat[pocetak:pocetak + duzina]
        pocetak += duzina
    # tabela se ponovo čita po redovima: red po red, kolonu po kolonu (preskačući prazna mesta poslednjeg reda)
    return "".join(kolone[c][r] for r in range(pune_vrste + 1) for c in range(n) if r < len(kolone[c]))

def desifruj(sifrat, kljuc):
    """Dešifruje ključem: iz ključa izvodi redosled kolona i vraća ih na mesto."""
    return desifruj_sa_redosledom(sifrat, redosled_kljuca(kljuc))

sifrat = sifruj("Telegram odlazi sutra u zoru", "SAVA")
print(sifrat)
print(desifruj(sifrat, "SAVA"))
'''),
    md("""
Rezultat `ERDIROEMAUUUTGOZTZLALSAR` je onaj iz primera u članku. Da vidimo šta se događa, ispišimo tabelu: tekst po redovima, a kolone numerisane redosledom čitanja.
"""),
    code('''
def prikazi_tabelu(tekst, kljuc):
    """Ispisuje tabelu: ključ, redni broj čitanja svake kolone i tekst po redovima."""
    tekst, kljuc = normalizuj(tekst), normalizuj(kljuc)
    n = len(kljuc)
    # enumerate daje (pozicija, kolona) redosledom čitanja: iz toga dobijamo "kolona X se čita X-ta po redu"
    brojevi = {kol: poz + 1 for poz, kol in enumerate(redosled_kljuca(kljuc))}
    print("  ".join(kljuc))
    print("  ".join(str(brojevi[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(tekst), n):    # skačemo po n slova: svaki skok je jedan red
        print("  ".join(tekst[r:r + n]))

prikazi_tabelu("Telegram odlazi sutra u zoru", "SAVA")
'''),
    md("""
Probaj sam: promeni poruku i ključ. Šta se dešava ako je ključ dug koliko poruka? A ako je samo jedno slovo?
"""),
    code('''
poruka = "Komandant stiže sutra sa pojačanjem"
kljuc = "KABEL"

tajno = sifruj(poruka, kljuc)
print("Šifrovano:  ", tajno)
print("Dešifrovano:", desifruj(tajno, kljuc))
'''),
    md(f"""
## 2. Da li je transpozicija? Odaju je učestalosti slova

U prvom delu smo razbili Cezara brojanjem slova: svako slovo se zamenjivalo drugim, pa se oblik učestalosti pomerao.
Transpozicija radi suprotno: **slova su ista kao na početku**, pa učestalosti ostaju tačno one koje ima srpski jezik.
To je dragocen trag: ako kriptogram ima učestalosti srpskog teksta, a ne može da se pročita, slova su verovatno samo pomešana.

Uporedićemo tri teksta: original, isti tekst transponovan i isti tekst šifrovan Cezarom. Kao meru koristimo hi-kvadrat: što je manji, to tekst više liči na srpski po učestalosti slova.
Tipične učestalosti srpskog izračunali smo sami, na {format(LETTERS, ",").replace(",", " ")} slova romana *Nečista krv* (vidi napomenu na kraju), bez kvačica; slovima Q, W, X i Y damo malu vrednost umesto nule.
"""),
    code(f'''
from collections import Counter

ABECEDA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SRPSKI = {PCT_LITERAL}
SRPSKI.update({{c: 0.01 for c in "QWXY"}})

def ucestalosti(tekst):
    """Procenat svakog slova A-Z u tekstu -> lista od 26 brojeva."""
    slova = normalizuj(tekst)
    broj = Counter(slova)    # Counter broji koliko se puta svako slovo javlja
    return [100 * broj[l] / len(slova) for l in ABECEDA]

def hi_kvadrat(tekst):
    """Rastojanje između učestalosti teksta i srpskog: što je manje, to više liči na srpski."""
    # za svako slovo: (uočeno - očekivano)^2 / očekivano; zip uparuje uočenu učestalost i njeno slovo
    return sum((o - SRPSKI[l]) ** 2 / SRPSKI[l] for o, l in zip(ucestalosti(tekst), ABECEDA))

def udeo_samoglasnika(tekst):
    """Procenat samoglasnika u tekstu."""
    slova = normalizuj(tekst)
    # c in "AEIOU" daje True ili False; sabiranjem (True je 1) prebrojavamo samoglasnike
    return 100 * sum(c in "AEIOU" for c in slova) / len(slova)

ORD_A = ord("A")   # u Unicode-u ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def slovo_u_broj(slovo):
    """A = 0, B = 1, ... Z = 25."""
    return ord(slovo) - ORD_A

def broj_u_slovo(broj):
    """0 = A, 1 = B, ... 25 = Z; % 26: posle Z ponovo počinje A."""
    return chr(broj % 26 + ORD_A)

def cezar(tekst, kljuc):
    """Svako slovo pomera za kljuc mesta u abecedi: Z pomereno za 1 postaje A."""
    # slovo -> broj, dodaje se pomak, broj -> slovo (a % 26 unutar broj_u_slovo vraća na A posle Z)
    return "".join(broj_u_slovo(slovo_u_broj(c) + kljuc) for c in normalizuj(tekst))

print("Z pomereno za 1:", cezar("Z", 1), "(Z = 25, 25 + 1 = 26, 26 % 26 = 0 = A)")

original = ("Komandante, sinoć smo presreli dugu poruku neprijateljske radio stanice. "
            "U tekstu se govori o brodovima koji u zoru napuštaju luku i o četama koje marširaju prema granici. "
            "Tražimo uputstva pre nego što neprijatelj promeni frekvenciju.")

uzorci = {{
    "otvoreni tekst": normalizuj(original),
    "transponovan (ključ TELEGRAF)": sifruj(original, "TELEGRAF"),
    "Cezar (ključ 3)": cezar(original, 3),
}}

print(f"{{'tekst':34}} {{'hi-kvadrat':>10}} {{'samoglasnici %':>15}}")
for ime, tekst in uzorci.items():
    print(f"{{ime:34}} {{hi_kvadrat(tekst):10.1f}} {{udeo_samoglasnika(tekst):15.1f}}")
'''),
    md(f"""
Transponovan tekst ima **tačno** učestalosti originala (ista slova, isti broj), a Cezarov ne: njegov hi-kvadrat je mnogo veći.
Potvrđuje to i **udeo samoglasnika**: u srpskom je oko {VOWELS}%, transpozicija ga ne dira, a Cezar ga pomera (samoglasnici postaju druga slova).
To je klasičan test kriptoanalitičara: izbrojati koliko je slova samoglasnika da bi se razumelo kakvu šifru imaju pred sobom.

Pažnja, ipak: to je trag, a ne dokaz. Sa vrlo malo teksta učestalosti jako osciluju, a šifra koja kombinuje transpoziciju i zamenu krije oba traga.
"""),
    code('''
import matplotlib.pyplot as plt

fig, ose = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
# jedan grafikon iznad drugog za svaki tekst; zip uparuje svaki grafikon sa njegovim tekstom i bojom
for osa, (ime, tekst), boja in zip(ose, uzorci.items(), ["#c9a227", "#444", "#888"]):
    osa.bar(list(ABECEDA), ucestalosti(tekst), color=boja)
    osa.set_title(ime + " (%)")
plt.tight_layout()
plt.show()
'''),
    md(f"""
## 3. Gruba sila: isprobati sve redosledove kolona

Ako znamo (ili naslutimo) koliko ima kolona, ostaje da isprobamo **sve moguće redosledove**. Sa *n* kolona ima ih *n!* (faktorijel: 1·2·3·…·*n*).
Da bismo prepoznali pravi redosled, treba nam automatski sudija. Koristićemo **bigrame**, to jest parove susednih slova: u srpskom su `JE`, `DA`, `NA`, `SE` vrlo česti, a `QX` ili `ZK` ne postoje.
Prebrojali smo bigrame romana *Nečista krv* Borisava Stankovića (1910, javno vlasništvo, Vikizvornik): oko {LETTERS // 1000} hiljada slova. Svakom kandidatu dajemo ocenu: zbir logaritama verovatnoće svakog para (sa +1 na svaki par, da nikad viđeni parovi ne unište sve). Što je ocena veća, tekst više «zvuči» srpski.
"""),
    code(f'''
import math

# Brojanje parova slova u romanu Nečista krv (B. Stanković, 1910), sr.wikisource.org; oko {BIGRAM_TOTAL // 1000} hiljada parova.
BIGRAMI = {BIGRAM_LITERAL}
UKUPNO = {BIGRAM_TOTAL}

def ocena(tekst):
    """Zbir log-verovatnoća bigrama (sa +1 na svih 676 mogućih parova)."""
    # +1 na svaki par: nikad viđen par ne daje log(0); logaritme sabiramo umesto da množimo sitne verovatnoće
    return sum(math.log((BIGRAMI.get(tekst[i:i + 2], 0) + 1) / (UKUPNO + 676))
               for i in range(len(tekst) - 1))

for proba in ["RADIOSTANICAPONAVLJA", "IASDRTNOAIAAPJNLVAOC", "QXZKWJVBNMPLTRSQ"]:
    print(f"{{proba:22}} {{ocena(proba):8.1f}}")
'''),
    md("""
Sada presretnuta poruka koja **nije** ona iz članka: naša je, ključ ima šest slova, pa je mogućih redosleda 6! = 720. Isprobajmo sve i zadržimo pet najboljih.
"""),
    code('''
from itertools import permutations

presretnuto = sifruj("Radio stanica ponavlja poruku svake noći pre zore", "KOMPAS")
print(presretnuto, len(presretnuto), "slova")

kandidati = []
# permutations(range(6)) pravi svih 720 načina da se urede kolone 0..5
for redosled in permutations(range(6)):
    tekst = desifruj_sa_redosledom(presretnuto, list(redosled))
    kandidati.append((ocena(tekst), redosled, tekst))
kandidati.sort(reverse=True)    # od najviše ocene: prvi je redosled koji najviše «zvuči» srpski

print(len(kandidati), "isprobanih redosleda")
for o, redosled, tekst in kandidati[:5]:
    print(f"{o:8.1f}  {redosled}  {tekst}")
'''),
    md("""
Prvi na listi je prava poruka i čita se odmah. Ostali kandidati su skoro srpski: slova su sva tu, ali su slogovi isečeni.

Radi sa 6 kolona. A sa 8, 10, 15?
"""),
    code('''
from math import factorial

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} kolona: {factorial(n):>27,} redosleda")

# Koliko bi trebalo ovom računaru? Izmerimo brzinu na onih 720 redosleda.
import time
pocetak = time.perf_counter()    # sat visoke preciznosti za merenje trajanja
for redosled in permutations(range(6)):
    ocena(desifruj_sa_redosledom(presretnuto, list(redosled)))
u_sekundi = 720 / (time.perf_counter() - pocetak)
print(f"\\nOko {u_sekundi:,.0f} kandidata u sekundi.")
print(f"15 kolona: oko {factorial(15) / u_sekundi / 3600 / 24 / 365:,.0f} godina računanja.")
'''),
    md("""
Sa deset kolona to je već 3,6 miliona redosleda, sa petnaest preko hiljadu milijardi. Gruba sila staje.

Ima, međutim, drugi put, onaj koji su rukom koristili kriptoanalitičari sa papirom i makazama: **namestiti kolone deo po deo**, zadržavajući svaki potez koji popravlja tekst.
Program radi isto: kreće od nasumičnog redosleda, zamenjuje dve kolone, **zadržava zamenu samo ako ocena poraste**, i ponavlja dok nijedna zamena ne popravlja (zove se *hill climbing*, penjanje uz brdo).
Može da zaglavi na redosledu koji je «skoro tačan», pa se pokreće iznova iz nasumičnih početnih tačaka (*restartovi*). Fiksno seme generatora nasumičnih brojeva čini rezultat ponovljivim.

Poruka ispod ima 196 slova i ključ od 8 kolona: 8! = 40 320 redosleda, a mi ćemo isprobati samo nekoliko hiljada.
"""),
    code('''
import random

dugo = sifruj(original, "TELEGRAF")
n = 8

def penji_se(sifrat, n, rnd):
    """Jedno penjanje: zameni dve kolone, zadrži zamenu ako ocena raste."""
    redosled = list(range(n))
    rnd.shuffle(redosled)    # počinjemo od nasumičnog redosleda: svaki restart kreće iz druge tačke
    najbolja = ocena(desifruj_sa_redosledom(sifrat, redosled))
    poboljsano = True
    # ponavljamo krugove zamena dok bar jedna zamena popravlja ocenu (stigli smo na vrh)
    while poboljsano:
        poboljsano = False
        for i in range(n):
            for j in range(i + 1, n):
                redosled[i], redosled[j] = redosled[j], redosled[i]    # zameni kolone i i j
                o = ocena(desifruj_sa_redosledom(sifrat, redosled))
                if o > najbolja:
                    najbolja, poboljsano = o, True
                else:
                    redosled[i], redosled[j] = redosled[j], redosled[i]  # poništi zamenu
    return najbolja, redosled

rnd = random.Random(42)  # fiksno seme: isti rezultat pri svakom pokretanju
# Penjanje može da stane na niskom «brdu» (lokalni maksimum): zato ga ponavljamo 60 puta
# iz nasumičnih početnih tačaka (nasumični restartovi) i čuvamo najbolji rezultat
najbolje_ikad = (float("-inf"), None)
for restart in range(1, 61):
    o, redosled = penji_se(dugo, n, rnd)
    if o > najbolje_ikad[0]:
        najbolje_ikad = (o, redosled)
        print(f"restart {restart:2}: ocena {o:8.1f}  {desifruj_sa_redosledom(dugo, redosled)[:60]}...")

o, redosled = najbolje_ikad
print()
print(desifruj_sa_redosledom(dugo, redosled))
print("Pravi redosled?", redosled == redosled_kljuca("TELEGRAF"))
'''),
    md("""
Neka penjanja završe na redosledu koji ima smisla samo napola (tekst je tačan, ali «rotiran», sa kolonama na pogrešnom mestu); druga stignu do vrha. Zato su potrebni restartovi: među mnogo jeftinih pokušaja, jedan stigne.

Metod ne zna srpski: zna samo parove slova. To je dovoljno ako je poruka dovoljno duga. Sa kratkim porukama sudija se zbunjuje, a sa **dvostrukom transpozicijom** (transponuje se dvaput, sa dva ključa) problem postaje mnogo teži.
"""),
    md("""
## 4. Kod ili šifra?

Dosad smo radili sa **slovima**. Cimermanov telegram nije bio takav: bio je napisan **kodom**, knjigom u kojoj svakoj reči (ili frazi) odgovara grupa cifara.
Ko piše traži reč u knjizi i prepisuje broj; ko prima radi obrnuto. Ako je knjiga tajna, brojevi izgledaju bez ikakvog smisla.

Napravimo mini-knjigu, **izmišljenu** (bez veze sa stvarnim knjigama iz tog vremena): jedna kolona za šifrovanje, jedna za dešifrovanje. Reči pišemo velikim slovima, bez kvačica.
"""),
    code('''
import random

RECI = ["STOP", "STIZU", "ODLAZE", "VOJNICI", "BRODOVI", "ZALIHE", "PRUGA", "MOST",
        "SEVER", "JUG", "SUTRA", "NOCAS", "LUKA", "GRAD", "NAPAD", "CEKAJTE",
        "POTVRDITE", "NAREDBA", "HITNO", "TAJNA", "ODRED", "PORUKA"]

rnd = random.Random(1917)
# sample izvlači međusobno različite brojeve (bez ponavljanja), pa dve reči nikad nemaju istu grupu
grupe = rnd.sample(range(1000, 10000), len(RECI))        # jedna grupa od 4 cifre za svaku reč
KOD = dict(zip(RECI, grupe))                             # reč -> grupa (za šifrovanje)
OBRNUTA_KNJIGA = {g: r for r, g in KOD.items()}          # obrnut rečnik: grupa -> reč (za dešifrovanje)

def kodiraj(recenica):
    """Rečenica -> grupe od 4 cifre, po jedna za reč."""
    return " ".join(str(KOD[rec]) for rec in recenica.split())

def dekodiraj(tekst):
    """Grupe cifara -> rečenica, preko obrnute knjige."""
    return " ".join(OBRNUTA_KNJIGA[int(g)] for g in tekst.split())

signal = kodiraj("BRODOVI STIZU LUKA SUTRA STOP")
print(signal)
print(dekodiraj(signal))
'''),
    md("""
Kod ima veliku prednost: kratak je i brz za upotrebu. Ima i dve slabe tačke:

- **nikad se ne menja**: ista reč je uvek ista grupa, pa što se više poruka presretne, više se nauči;
- **ne sadrži sve reči**: ime koje nedostaje mora da se napiše u delovima, slovo po slovo (ili slog po slog), posebnim grupama.

Drugo je upravo ono što se desilo u telegramu: u kodnoj knjizi korišćenoj za deonicu do Meksika nije bilo reči *Arizona*, pa je napisana sa četiri grupe, po jednom za svaki deo imena (za *Texas* su bile dve).
Uradimo i mi isto, sa izmišljenom tablicom parova slova.
"""),
    code('''
SLOGOVI = {}
rnd = random.Random(7)
for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    SLOGOVI[a] = rnd.randrange(100, 1000)                   # slovo samo
    for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        SLOGOVI[a + b] = rnd.randrange(10000, 100000)       # par slova
OBRNUTO = {g: s for s, g in SLOGOVI.items()}    # obrnut rečnik: broj -> deo imena

def iseci(ime):
    """Seče ime na parove slova; eventualno preostalo slovo ostaje samo."""
    ime = normalizuj(ime)
    # range(0, len, 2) skače po dva: ime[i:i+2] je par koji počinje na i
    return [ime[i:i + 2] for i in range(0, len(ime), 2)]

def napisi_u_delovima(ime):
    """Ime -> lista brojeva iz knjige, po jedan za svaki deo od 1-2 slova."""
    return [SLOGOVI[p] for p in iseci(ime)]

delovi = napisi_u_delovima("Beograd")
print(iseci("Beograd"), "->", delovi)
print("Rekonstruisano:", "".join(OBRNUTO[g] for g in delovi))
'''),
    md("""
Ime sada košta četiri grupe, a te grupe su retke: ko presreće poruke odmah ih primeti, jer se pojavljuju na mestu gde obično stoji «obična» reč.

### Kako se pogađa značenje grupe

Kod se razbija kao slagalica: **učestalostima** i **kontekstom**. Simulirajmo 30 kratkih presretnutih poruka, napisanih sa stalnom strukturom (subjekat, radnja, mesto, vreme, a na kraju STOP). Knjigu ne znamo: vidimo samo brojeve.
"""),
    code('''
rnd = random.Random(30)
subjekti = ["VOJNICI", "BRODOVI", "ZALIHE", "ODRED"]
radnje = ["STIZU", "ODLAZE", "CEKAJTE"]
mesta = ["LUKA", "GRAD", "MOST", "PRUGA"]
vremena = ["SUTRA", "NOCAS"]

poruke = []
for _ in range(30):
    recenica = [rnd.choice(subjekti), rnd.choice(radnje), rnd.choice(mesta), rnd.choice(vremena), "STOP"]
    poruke.append(kodiraj(" ".join(recenica)).split())     # lista grupa

for p in poruke[:5]:
    print(" ".join(map(str, p)))
print("...")
'''),
    code('''
# jedan Counter preko svih grupa svih poruka (dva ugnežđena "for": prvo poruke, pa grupe)
sve = Counter(g for p in poruke for g in p)
print("Najčešće grupe:")
for grupa, puta in sve.most_common(5):
    print(f"  {grupa}: {puta} puta")

na_kraju = Counter(p[-1] for p in poruke)    # p[-1] je poslednji element liste
print("\\nPoslednja grupa svake poruke:", dict(na_kraju))
print("Prva grupa:", Counter(p[0] for p in poruke).most_common(4))
'''),
    md("""
Jedna jedina grupa pojavljuje se 30 puta, tačno jednom u svakoj poruci, i uvek **na kraju**: to je znak interpunkcije, gotovo sigurno STOP.
Isto tako, četiri grupe koje otvaraju poruke su subjekti, a one koje ih slede su glagoli. Što više poruka stiže, knjiga se bolje rekonstruiše.
Proverimo da li je naša pretpostavka tačna (mi, u ovom slučaju, knjigu imamo).
"""),
    code('''
pretpostavka = na_kraju.most_common(1)[0][0]    # most_common(1) daje listu sa jednim parom (grupa, broj); uzimamo grupu
print("Pretpostavka: grupa", pretpostavka, "je", OBRNUTA_KNJIGA[int(pretpostavka)])
'''),
    md("""
Ovo je osnovna razlika:

| | Kod | Šifra |
|---|---|---|
| Šta zamenjuje | cele reči, grupama cifara | slova ili mešanje slova |
| Šta je potrebno | knjiga (tajni «rečnik») | pravilo i ključ |
| Kako se razbija | učestalosti grupa i kontekst, da bi se rekonstruisala knjiga | učestalosti slova, bigrami, probe ključa |
| Slabost | mnogo saobraćaja = otkrivena knjiga; reči koje fale pišu se u delovima | kratki ključevi ili dugačke poruke |

U pravoj istoriji se oba sistema sreću: kod se može ojačati tako što se brojevima naknadno doda tajni ključ, a transponovani tekst može da prođe kroz drugi krug šifrovanja.
"""),
    md(f"""
## Za dalje

- Cela priča o telegramu, kolonska transpozicija i zagonetka su u **[članku šestog dela]({ART})**.
- Za ponavljanje: **[prvi deo]({ART1})** (Cezar i analiza učestalosti, sa [njegovom sveskom]({NB1})) i **[peti deo]({ART5})**.
- U sedmom delu stiže Enigma.
- Sve nastavke serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Učestalosti slova i bigrami izbrojani su na romanu* Nečista krv *Borisava Stankovića (1910, javno vlasništvo, sr.wikisource.org), pa su približne vrednosti. Kodne knjige u ovoj svesci su izmišljene.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
