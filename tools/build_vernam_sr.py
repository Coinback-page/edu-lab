"""Build and execute the Serbian (Latin) notebook for 'Kriptografija, peti deo' (one-time pad / Vernam) for the edu-lab repo.

Usage: python tools/build_vernam_sr.py [repo-root]

The builder knows the secret messages of the puzzles (they live only here); the notebook gets the ciphertexts as literals.
After writing, the notebook is executed (tools/run_notebook_de.py is a generic runner) so it opens with outputs.
"""
import json
import math
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/05-jednokratna-sifra-python.ipynb"
DATA = json.loads((ROOT / "tools/serbian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART5 = f"https://coinback.page/rs/blog/edu/kriptografija-peti-deo/?{UTM}"
ART6 = f"https://coinback.page/rs/blog/edu/kriptografija-sesti-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/01-cezarova-sifra-python.ipynb"

# ---------------------------------------------------------------- secrets of the builder (new examples, not the article's)
KNJIGA = (
    "Više se znalo i pričalo o njenim čukundedima i pramdedama nego o njima samim: o ocu joj, materi, pa čak i o njoj — Sofki. "
    "Njihova je kuća bila stara. Izgleda, da od kada je varoš počela postajati, da je i ta njihova kuća već tada bila tu. "
    "Cela rodbina iz nje je proizišla. Od uvek same bi vladike, prilikom velikih praznika, posle službe, prvo kod njih dolazili "
    "na čestitanje, pa tek onda išli u druge kuće, takođe stare i čuvene. U crkvi imali su svoj sto, a na groblju svoje grobove. "
    "Grobovi sve od mramora a jednako, i danju i noću sa zapaljenim kandilima. "
    "Ne zna se koji je od predaka baš samu kuću podigao, ali se znalo da su od vajkada bili tako bogati."
)


def norm(t):
    t = t.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", t).upper() if "A" <= c <= "Z")


def add(a, b):
    return "".join(chr((ord(x) + ord(y) - 130) % 26 + 65) for x, y in zip(a, b))


KB = norm(KNJIGA)
POC = KB.index("NJIHOVAJEKUCA")
PORUKA_A = ("Kapetan javlja da je brod stigao u luku i da je teret na obali. "
            "Pazi na stražare, ne pričaj glasno i ne pali fenjer na pristaništu. "
            "Ne pali fenjer na pristaništu. "
            "Ne otvarajte sanduke dok ne stignem. "
            "Pošalji zaprege u zoru, neka ponesu ponjave i užad. "
            "Ostalo ćemo dogovoriti kad se vidimo u gradu.")
PORUKA_B = ("Karavani sa solju stižu u luku u zoru. "
            "Pošalji ljude da ih dočekaju kod kapije i javi nam čim istovar počne.")
SIFRAT_B = add(norm(PORUKA_B), KB[POC:POC + len(norm(PORUKA_B))])
# two messages of 42 letters; the key was drawn with secrets.randbelow once and is written here
KLJUC_DUBINA = "DDGDAZBIUZSVOJEXVVXBSUKTUUQDWINDSFRTYIECPGIOOZMQQWDLQFESIJBR"[:42]
D1 = norm("Donesi sanduke sa solju u magacin do zalaska sunca")
D2 = norm("Stižem u petak sa novcem, javi se kumu u luci do podne")
assert len(D1) == len(D2) == 42
C1, C2 = add(D1, KLJUC_DUBINA), add(D2, KLJUC_DUBINA)
assert len(norm(PORUKA_A)) == 236 and len(SIFRAT_B) == 86

BIGRAM_LITERAL = json.dumps(DATA["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = DATA["bigrams_total"]
LETTERS = DATA["letters"]


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    for key, val in {"@@KNJIGA@@": KNJIGA, "@@PORUKA_A@@": PORUKA_A, "@@SIFRAT_B@@": SIFRAT_B,
                     "@@C1@@": C1, "@@C2@@": C2, "@@BIGRAMI@@": BIGRAM_LITERAL,
                     "@@UKUPNO@@": str(BIGRAM_TOTAL),
                     "@@T2A@@": D2[:6], "@@T1A@@": D1[:13], "@@T2B@@": D2[:20], "@@T1B@@": D1[:28],
                     "@@T2C@@": D2[:35], "@@T1C@@": D1}.items():
        src = src.replace(key, val)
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


cells = [
    md(f"""
# Vernamova šifra u Pythonu: ključ iz knjige, pravi nasumičan ključ i greška koja ga ruši

Ovo je laboratorija uz **[peti deo serijala o kriptografiji]({ART5})** na CoinBack Edu.
U članku su priča o Vernamu, Šenonova savršena tajnost, projekat Venona i dve zagonetke koje se rešavaju rukom: **prvo ih reši tamo**, ovde nema njihovih rešenja.
U ovoj svesci su novi primeri, sa drugim porukama i drugim ključevima.

Vernamova šifra (*one-time pad*, šifra sa jednokratnim ključem) nesalomiva je pod tri uslova: ključ je **zaista nasumičan**, **dug koliko poruka** i **upotrebljen samo jednom**.
Ovde ćemo ih skidati jedan po jedan i videti, uz kod, šta se dogodi:

1. **ključ iz knjige** je dug koliko poruka, ali nije nasumičan: računar ga napada tako što klizi verovatnom rečju duž šifrata (odeljci 1 i 2);
2. **pravi ključ**, izvučen iz `secrets`, sa slovima i sa bajtovima (XOR) (odeljak 3);
3. **savršena tajnost**: za jedan šifrat postoji ključ za *svaku* poruku iste dužine (odeljak 4);
4. **ponovna upotreba ključa**: dve poruke, isti ključ, i računar čita obe (odeljak 5).

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
    md("""
## 0. Alati

Isto kao u članku: slova bez kvačica (đ kao D), svako slovo je broj, **A = 0, B = 1, …, Z = 25**.
**Šifrovanje** je sabiranje slovo po slovo poruke i ključa; kad se pređe Z, kreće se opet od A (to jest sabira se *modulo* 26).
**Dešifrovanje** je oduzimanje: šifrat minus ključ.

Python zna svako slovo kao Unicode broj: `ord("A")` je 65, `ord("B")` je 66, … `ord("Z")` je 90. Taj broj čuvamo u konstanti `ORD_A`, pa od njega oduzimamo da dobijemo 0 … 25. Dve male funkcije prevode slovo u broj i broj u slovo:
"""),
    code('''
import unicodedata

ORD_A = ord("A")   # u Unicode-u ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def slovo_u_broj(slovo):
    """A = 0, B = 1, ... Z = 25."""
    return ord(slovo) - ORD_A

def broj_u_slovo(broj):
    """0 = A, 1 = B, ... 25 = Z; % 26: posle Z ponovo počinje A."""
    return chr(broj % 26 + ORD_A)

def normalizuj(tekst):
    """Samo velika slova A-Z: bez kvačica, razmaka i interpunkcije (đ kao D)."""
    # đ nema kvačicu koju bi NFD mogao da odvoji, pa ga menjamo ručno
    tekst = tekst.replace("đ", "d").replace("Đ", "D")
    # NFD odvaja slovo od njegove kvačice ("č" postaje "c" + kvačica)...
    razlozeno = unicodedata.normalize("NFD", tekst)
    # ...pa, zadržavajući samo slova od A do Z, kvačica nestaje zajedno sa razmacima i interpunkcijom
    return "".join(c for c in razlozeno.upper() if "A" <= c <= "Z")

def saberi(a, b):
    """Slovo po slovo: a plus b (A=0 ... Z=25), posle Z ponovo A."""
    # zip(a, b) uparuje slova na istom mestu u oba teksta: (a[0], b[0]), (a[1], b[1]), ...
    return "".join(broj_u_slovo(slovo_u_broj(x) + slovo_u_broj(y)) for x, y in zip(a, b))

def oduzmi(a, b):
    """Slovo po slovo: a minus b (ako je negativno, % 26 dodaje 26)."""
    # ista šema kao sabiranje, ali sa minusom: dešifrovanje je obrnuta operacija od šifrovanja
    return "".join(broj_u_slovo(slovo_u_broj(x) - slovo_u_broj(y)) for x, y in zip(a, b))

print(saberi("DAN", "BCD"), oduzmi("EBQ", "BCD"))   # D+B=E, A+C=C, N+D=Q ... pa nazad
'''),
    md("""
Kako to radi na krajnjim slučajevima, A i Z? Posle Z se vraćamo na A, a Pythonov `%` uvek daje rezultat od 0 do 25, čak i kad je račun negativan:
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    zbir = slovo_u_broj(x) + slovo_u_broj(y)
    print(f"{x} + {y} -> {slovo_u_broj(x)} + {slovo_u_broj(y)} = {zbir}, {zbir} % 26 = {zbir % 26} -> {broj_u_slovo(zbir)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    razlika = slovo_u_broj(x) - slovo_u_broj(y)
    print(f"{x} - {y} -> {slovo_u_broj(x)} - {slovo_u_broj(y)} = {razlika}, {razlika} % 26 = {razlika % 26} -> {broj_u_slovo(razlika)}")
'''),
    md(f"""
Za ocenjivanje onoga što izgleda kao srpski tekst trebaće nam **bigrami**, to jest parovi susednih slova: u srpskom su `JE`, `DA`, `NA`, `SE` vrlo česti, a `QX` ili `ZK` ne postoje.
Prebrojali smo ih na romanu *Nečista krv* Borisava Stankovića (1910, javno vlasništvo, sr.wikisource.org): oko {LETTERS // 1000} hiljada slova, {BIGRAM_TOTAL // 1000} hiljada parova unutar reči.
Ocena niza slova je zbir logaritama verovatnoće svakog para (sa +1 na svaki par, da nikad viđeni parovi ne unište sve): što je veća, to tekst više «zvuči» srpski.
Mi koristimo **prosek po paru**, da bi kratki i dugi nizovi mogli da se porede.
"""),
    code('''
import math

# Brojanje parova slova u romanu Nečista krv (B. Stanković, 1910), sr.wikisource.org.
BIGRAMI = @@BIGRAMI@@
UKUPNO = @@UKUPNO@@

def ocena(tekst):
    """Prosek log-verovatnoće po paru slova; veće (bliže nuli) = više liči na srpski."""
    # +1 na svaki par: nikad viđen par ne daje log(0); zato se ukupan broj uvećava za 676 (26 * 26 mogućih parova)
    # sabiramo logaritme umesto da množimo verovatnoće: proizvod mnogo sitnih brojeva bi se zaokružio na nulu
    # deljenje sa (len - 1), brojem parova, daje prosek, pa se kratki i dugi nizovi mogu porediti
    return sum(math.log((BIGRAMI.get(tekst[i:i + 2], 0) + 1) / (UKUPNO + 676))
               for i in range(len(tekst) - 1)) / (len(tekst) - 1)

for proba in ["NAPOLJUJEHLADNO", "ZVEZDESESJAJU", "QXZKWJVBNMPLTRS"]:
    print(f"{proba:18} {ocena(proba):6.2f}")
'''),
    md("""
## 1. Ključ iz knjige: dug koliko poruka, ali nije nasumičan

Dva dopisnika imaju isti primerak iste knjige i za ključ uzimaju njena slova, jedno za drugim, od dogovorenog mesta. Ključ je dugačak koliko god treba i nikad se ne ponavlja, ali **nije nasumičan**: to je srpski jezik.
Ovo je početak romana *Nečista krv* (isti iz članka, ali mi ćemo ključ početi tek od druge rečenice, «Njihova je kuća bila stara»).
"""),
    code('''
KNJIGA = """@@KNJIGA@@"""

KLJUC_KNJIGE = normalizuj(KNJIGA)
print(len(KLJUC_KNJIGE), "slova ključa")
print(KLJUC_KNJIGE[:60], "...")
'''),
    md("""
Šifrujemo novu poruku (236 slova) dvaput: ključem iz knjige i kratkim ključem `REKA`, koji se ponavlja na svaka četiri slova.
Zatim primenjujemo **Kasiskijev test** iz četvrtog dela: ako se isti niz slova u otvorenom tekstu nađe na razmaku koji je umnožak dužine ključa, isti niz se pojavljuje i u šifratu. Zato **ponovljeni nizovi** odaju dužinu ključa: njihovi razmaci su umnošci te dužine.
"""),
    code('''
PORUKA = """@@PORUKA_A@@"""
otvoreno = normalizuj(PORUKA)
print(len(otvoreno), "slova")

POCETAK = KLJUC_KNJIGE.index("NJIHOVAJEKUCA")
sifrat_knjiga = saberi(otvoreno, KLJUC_KNJIGE[POCETAK:POCETAK + len(otvoreno)])
sifrat_kratki = saberi(otvoreno, ("REKA" * 100)[:len(otvoreno)])

print("ključ iz knjige:", sifrat_knjiga[:50], "...")
print("ključ REKA:     ", sifrat_kratki[:50], "...")
'''),
    code('''
def ponovljeni_nizovi(sifrat, duzina=3):
    """Svi nizovi od `duzina` slova koji se pojavljuju bar dvaput, sa pozicijama."""
    pozicije = {}
    for i in range(len(sifrat) - duzina + 1):    # prozor koji klizi za jedno slovo
        # setdefault pravi praznu listu kad je niz prvi put viđen; zatim beležimo poziciju
        pozicije.setdefault(sifrat[i:i + duzina], []).append(i)
    # zadržavamo samo nizove viđene bar dvaput
    return {niz: p for niz, p in pozicije.items() if len(p) > 1}

def kasiski(sifrat):
    """Ispisuje razmake između ponovljenih nizova i koliko ih je deljivo sa 2 ... 10."""
    nizovi = ponovljeni_nizovi(sifrat)
    # svi parovi pozicija istog niza: razmak = kasnija pozicija minus ranija
    razmaci = sorted(b - a for p in nizovi.values() for k, a in enumerate(p) for b in p[k + 1:])
    print(f"  {len(nizovi)} ponovljenih nizova od tri slova")
    print("  razmaci:", razmaci)
    print("  koliko razmaka je deljivo sa:", "  ".join(f"{d}: {sum(r % d == 0 for r in razmaci)}" for d in range(2, 11)))

print("Ključ iz knjige:")
kasiski(sifrat_knjiga)
print("Ključ REKA (4 slova):")
kasiski(sifrat_kratki)
'''),
    md("""
Sa kratkim ključem ponovljenih nizova ima više i **svih 8 razmaka je deljivo sa 4**: test otkriva dužinu ključa.
Sa ključem iz knjige se ponavlja samo jedan niz, na jednom jedinom razmaku (to je slučajnost: tri slova mogu da se poklope i bez veze), a jedan razmak ne pokazuje nikakvu dužinu ključa.
Kasiskijev test je moćan protiv ključa koji se vrti u krug; protiv ključa koji se ne ponavlja je bespomoćan.
Ali ključ iz knjige ima drugu slabost, i to je tema sledećeg odeljka.
"""),
    md("""
## 2. Računar kliže verovatnom rečju duž šifrata

Ključ je srpski tekst, a poruka je srpski tekst. Ako pogodimo **jednu reč poruke** (*crib*, verovatna reč), oduzimanjem te reči od šifrata dobijamo **deo ključa**. Ako je reč na pravom mestu, deo ključa je srpski tekst. Na pogrešnom mestu to je šum.
Računar to radi sam: pomera reč za jedno mesto, na svakom mestu oduzima i ocenjuje dobijeni deo ključa tabelom bigrama.
Ovo je **novi šifrat** (86 slova), a ključ je takođe iz romana, ali ne znamo od kog mesta.
"""),
    code('''
SIFRAT = "@@SIFRAT_B@@"

def klizi(sifrat, rec):
    """Za svaku poziciju: oduzmi pogođenu reč i oceni deo ključa. Vraća listu od najbolje ka najgoroj."""
    rec = normalizuj(rec)
    rezultati = []
    for poz in range(len(sifrat) - len(rec) + 1):
        # da je reč ovde, šifrat minus reč bio bi deo ključa upotrebljen na tom mestu
        deo_kljuca = oduzmi(sifrat[poz:poz + len(rec)], rec)
        rezultati.append((ocena(deo_kljuca), poz, deo_kljuca))
    # n-torke se sortiraju po prvom elementu (oceni); reverse=True stavlja najvišu ocenu na vrh
    return sorted(rezultati, reverse=True)

# Pretpostavljamo da se u poruci pominje DOČEKAJU (u obliku «dočekaju»).
rezultati = klizi(SIFRAT, "DOCEKAJU")
print("Najboljih pet pozicija za DOCEKAJU:")
for o, poz, deo in rezultati[:5]:
    print(f"  pozicija {poz:2}: deo ključa {deo}  ocena {o:5.2f}")
print(f"\\nRazlika između prvog i drugog mesta: {rezultati[0][0] - rezultati[1][0]:.2f}")
'''),
    code('''
import matplotlib.pyplot as plt

po_poziciji = sorted((poz, o) for o, poz, deo in rezultati)    # vraćamo redosled po poziciji, za grafikon
najbolja = rezultati[0][1]
plt.figure(figsize=(10, 3.5))
plt.bar([p for p, o in po_poziciji], [o for p, o in po_poziciji],
        color=["#c9a227" if p == najbolja else "#999" for p, o in po_poziciji])    # jedan zlatan stub za najbolju poziciju, ostali sivi
plt.title("Ocena dela ključa za DOCEKAJU na svakoj poziciji (viši stub = više liči na srpski)")
plt.xlabel("pozicija u šifratu")
plt.ylabel("prosek po paru")
plt.tight_layout()
plt.show()
'''),
    md("""
Jedan stub se ističe. Ali pažnja: **kratka reč ne mora da pobedi**, jer mnogo pogrešnih mesta daje deo ključa koji slučajno liči na srpski. Probajmo sa četiri slova (LUKU):
"""),
    code('''
for rec in ["LUKU", "DOCEKAJU"]:
    r = klizi(SIFRAT, rec)
    print(f"{rec:8} prvo mesto {r[0][1]:2} ({r[0][2]}), drugo mesto {r[1][1]:2} ({r[1][2]}), razlika {r[0][0] - r[1][0]:.2f}")
'''),
    md("""
Kratka reč je pogrešila: LUKU je u poruci na poziciji 21, a računar je za najbolje mesto proglasio 71. Duža reč pogađa pravo mesto, i to sa većom razlikom. Što je reč duža, to je pobednik jasniji.

Sada **produžimo**. Deo ključa koji je izašao, `GLEDADA`, liči na delić rečenice «Izgleda, da od kada…». Znamo koja je knjiga, pa potražimo taj niz u njoj; odatle se ključ nastavlja na obe strane, a svako novo slovo ključa otkriva slovo poruke.
"""),
    code('''
import re

pozicija, deo = rezultati[0][1], rezultati[0][2]
u_knjizi = [m.start() for m in re.finditer(deo, KLJUC_KNJIGE)]    # finditer nalazi sva mesta gde se niz javlja u knjizi
print(f"«{deo}» u knjizi počinje na mestima: {u_knjizi}")

pocetak_kljuca = u_knjizi[0] - pozicija        # gde u knjizi počinje ključ cele poruke
kljuc = KLJUC_KNJIGE[pocetak_kljuca:pocetak_kljuca + len(SIFRAT)]

for sirina in (0, 6, 15, 30, 100):
    # max i min drže isečak unutar šifrata (ne ispod 0, ne iznad dužine)
    od, do = max(0, pozicija - sirina), min(len(SIFRAT), pozicija + len("DOCEKAJU") + sirina)
    print(f"{sirina:3} slova sa svake strane:", oduzmi(SIFRAT[od:do], kljuc[od:do]))
'''),
    md("""
Cela poruka se čita. Cena napada: jedna pretpostavljena reč i poznata knjiga.
Treba još jedna fer napomena: tabelu bigrama brojali smo na **istom romanu** iz kojeg je ključ, što napadaču pomaže. Prava presretanja nemaju tu prednost, ali princip je isti: poruka i ključ su jezik, a jezik ima pravilnosti.
Ako knjiga nije poznata, probaju se sve koje bi dopisnici mogli imati.
"""),
    md("""
## 3. Vernamova šifra kako treba: nasumičan ključ iz `secrets`

Lek je ključ koji **nije jezik**: svako slovo izvučeno nezavisno i sa istom verovatnoćom. Python za to ima modul `secrets`, napravljen za ključeve i lozinke (običan `random` ne bi bio dobar, jer se njegovi brojevi mogu predvideti).
"""),
    code('''
import secrets

def nasumican_kljuc(n):
    """n slova A-Z, svako izvučeno nezavisno i sa istom verovatnoćom."""
    # secrets (a ne random) traži nasumičnost od operativnog sistema: ne može se predvideti.
    # Donja crta `_` kaže da nam broj kruga ne treba, važno je samo ponoviti n puta
    return "".join(broj_u_slovo(secrets.randbelow(26)) for _ in range(n))

poruka = normalizuj("Sastanak je odložen do petka")
kljuc = nasumican_kljuc(len(poruka))
sifrat = saberi(poruka, kljuc)

print("poruka: ", poruka)
print("ključ:  ", kljuc)
print("šifrat: ", sifrat)
print("dešifr.:", oduzmi(sifrat, kljuc))
'''),
    md("""
Pokreni ćeliju više puta: ključ je svaki put drugi, pa je i šifrat drugi, a ista poruka nikad ne daje isti šifrat. Ko presreće ne može da se osloni ni na jednu pravilnost.

### Isto, ali sa bajtovima

Računari ne rade sa slovima nego sa **bajtovima** (brojevima od 0 do 255), a bajt se sastoji od 8 **bitova** (nula i jedinica). Slovo `S` je broj 83, to jest `01010011`.
Umesto sabiranja modulo 26 računari koriste **XOR** (*isključivo ili*): rezultat je 1 ako su dva bita različita, a 0 ako su jednaka.
"""),
    code('''
for a in (0, 1):
    for b in (0, 1):
        print(f"{a} XOR {b} = {a ^ b}")    # ^ je XOR u Pythonu

print()
print("S =", ord("S"), "=", format(ord("S"), "08b"))    # "08b": broj u binarnom zapisu, 8 cifara
'''),
    code('''
poruka = "Sastanak je odložen do petka, čuvaj ključeve"
# encode pretvara tekst u bajtove, a bajtovi su ono što računar zaista šifruje
bajtovi = poruka.encode("utf-8")           # č, š, ž zauzimaju po dva bajta
kljuc = secrets.token_bytes(len(bajtovi))  # nasumični bajtovi, jedan za svaki bajt poruke

def xor(a, b):
    """XOR bajt po bajt između a i b (iste dužine) -> novi bajtovi."""
    # x ^ y je XOR: svaki bit rezultata je 1 samo ako se dva bita razlikuju
    return bytes(x ^ y for x, y in zip(a, b))

sifrat = xor(bajtovi, kljuc)
print("šifrat (hex):", sifrat.hex(" "))    # .hex() piše svaki bajt sa dve heksadecimalne cifre (0-9, a-f), da može da se čita

vracen = xor(sifrat, kljuc)
print("isti ključ još jednom:", vracen.decode("utf-8"))    # decode: od bajtova nazad u tekst
print("šifrovanje dvaput vraća poruku?", vracen == bajtovi)
'''),
    md("""
Sa XOR-om su **šifrovanje i dešifrovanje ista operacija**: isti ključ primenjen dvaput poništava sam sebe (`a XOR k XOR k = a`).
To je razlog što XOR služi svuda gde se šifruje, a Vernamova mašina je upravo to radila bitovima bušene trake.
"""),
    md("""
## 4. Savršena tajnost: za svaku poruku postoji ključ

Zašto je šifrat bez ključa potpuno nem? Zato što **za svaku poruku iste dužine postoji jedan jedini ključ koji je pretvara u taj šifrat**: dovoljno je da oduzmemo.
Uzmimo šifrat od osam slova i probajmo četiri sasvim različite poruke, pa i besmislicu.
"""),
    code('''
poruka = normalizuj("Kupujemo")
kljuc = nasumican_kljuc(len(poruka))
sifrat = saberi(poruka, kljuc)
print("Presretnuti šifrat:", sifrat, "\\n")

def kljuc_za(sifrat, zeljena_poruka):
    """Ključ koji pretvara šifrat u željenu poruku: šifrat minus poruka."""
    return oduzmi(sifrat, normalizuj(zeljena_poruka))

for zelja in ["Putujemo", "Ostajemo", "Veceramo", "Radujemo", "QXZKWJVB"]:
    k = kljuc_za(sifrat, zelja)
    assert saberi(normalizuj(zelja), k) == sifrat            # assert staje sa greškom ako provera ne važi; proveri: poruka + ključ = šifrat
    print(f"{zelja.upper():10} ključ {k}")

print(f"\\nMogućih ključeva od {len(sifrat)} slova: 26^{len(sifrat)} = {26 ** len(sifrat):,}")
'''),
    md("""
Svaka od tih poruka je **jednako moguća**: za svaku postoji ključ, a svi ključevi su jednako verovatni jer su izvučeni nasumice.
Ko presreće zna samo dužinu poruke (8 slova). I to možemo da proverimo na malom primeru, gde isprobamo **sve** ključeve:
"""),
    code('''
from itertools import product

mali_sifrat = "XQZ"
# product(..., repeat=3) pravi sve kombinacije od 3 slova (AAA, AAB, ... ZZZ); vitičaste zagrade sa jednim izrazom prave skup, pa duplikata nema
sve_poruke = {oduzmi(mali_sifrat, "".join(k)) for k in product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3)}
print(f"{26 ** 3} ključeva daje {len(sve_poruke)} različitih poruka od tri slova (svih mogućih: {26 ** 3})")
print("Među njima su i DAN, NOC, SAT:", {"DAN", "NOC", "SAT"} <= sve_poruke)    # <= među skupovima: da li su svi sadržani
'''),
    md("""
Svaki niz od tri slova se pojavljuje tačno jednom, pa nema načina da se izabere «prava» poruka: **šifrat ne sadrži nikakvu informaciju o poruci** osim dužine. To je Šenonova savršena tajnost.
Naspram toga, Cezarova šifra ima samo 26 ključeva, pa 25 od 26 pokušaja daje nesmisao i prava poruka se odmah prepozna.
"""),
    md("""
## 5. Ključ upotrebljen dvaput: računar čita obe poruke

Treći uslov je da se ključ upotrebi **samo jednom**. Šta se dešava ako se upotrebi dvaput? To se dogodilo u projektu Venona, ne greškom šifranata nego zato što su listovi ključa bili umnoženi u fabrici. Prvo mala provera na dve nove poruke: dva šifrata, **isti ključ**.
"""),
    code('''
m1, m2 = normalizuj("Brodovi"), normalizuj("Planina")
kljuc = nasumican_kljuc(len(m1))
c1, c2 = saberi(m1, kljuc), saberi(m2, kljuc)

razlika_sifrata = oduzmi(c1, c2)
razlika_poruka = oduzmi(m1, m2)
print("C1 =", c1, "  C2 =", c2)
print("C1 - C2 =", razlika_sifrata)
print("M1 - M2 =", razlika_poruka)
print("Isto?", razlika_sifrata == razlika_poruka)
'''),
    md("""
**Ključ je nestao iz računa:** razlika dva šifrata jednaka je razlici dve poruke, a ključ nije bilo potrebno znati. Ne vidimo ni jednu poruku, ali vidimo kako se razlikuju, a obe su srpski. To ćemo iskoristiti.

Evo dva nova šifrata od po 48 slova, šifrovana **istim** ključem (nasumično izvučenim; ne pokazujemo ga):
"""),
    code('''
C1 = "@@C1@@"
C2 = "@@C2@@"

D = oduzmi(C1, C2)           # = poruka 1 minus poruka 2: ključ je nestao
print("C1 =", C1)
print("C2 =", C2)
print("C1 - C2 =", D)
'''),
    md("""
Ako pretpostavimo da je reč `W` u poruci 2 na poziciji `p`, onda je u poruci 1 na istom mestu `W + D` (razlika plus reč). Ako je `W` u poruci 1, u poruci 2 stoji `W - D`. Računar isprobava **oba slučaja na svakoj poziciji**, za listu verovatnih reči (u ovim porukama, o isporuci robe: dani, mesta, stvari), i ocenjuje dobijeni komad bigramima.
"""),
    code('''
def klizi_dve(razlika, rec):
    """Reč u poruci 2 -> komad poruke 1 (razlika + reč). Reč u poruci 1 -> komad poruke 2 (reč - razlika)."""
    rec = normalizuj(rec)
    rezultati = []
    for poz in range(len(razlika) - len(rec) + 1):
        deo = razlika[poz:poz + len(rec)]
        # oba slučaja odjednom: reč je u poruci 2 (komad poruke 1 = razlika + reč) ili u poruci 1 (komad poruke 2 = reč - razlika)
        for u_poruci, komad in ((2, saberi(deo, rec)), (1, oduzmi(rec, deo))):
            rezultati.append((ocena(komad), poz, u_poruci, komad))
    return sorted(rezultati, reverse=True)

VEROVATNE = ["petak", "subotu", "ponedeljak", "novcem", "sanduke", "robu", "konje", "magacin", "naredbu",
             "potvrdu", "odmah", "podne", "donesi", "stižem", "pošalji", "kumu", "luci", "zalaska", "sunca", "veče",
             "ulicu", "hotel", "brodom"]

najbolji = []
for rec in VEROVATNE:
    rec = normalizuj(rec)
    if len(rec) >= 6:                       # kraće reči daju previše slučajnih pogodaka
        o, poz, u_poruci, komad = klizi_dve(D, rec)[0]    # [0] je prvi, to jest najbolji, rezultat
        najbolji.append((o, rec, poz, u_poruci, komad))

print("Najbolje mesto za svaku reč od bar šest slova, poređano po oceni:")
for o, rec, poz, u_poruci, komad in sorted(najbolji, reverse=True):
    print(f"  {o:5.2f}  {rec:10} u poruci {u_poruci} na poziciji {poz:2}  ->  druga poruka tu glasi: {komad}")
'''),
    md("""
Šest reči na vrhu daju komade koji liče na srpski, a ostale daju nesmisao. Računar ne **zna** srpski: ocenjuje parove slova. Čitanje i odluka su na nama.
Uzmimo `STIZEM`, i krenimo korak po korak, pogađajući sve duže reči čas u jednoj poruci, čas u drugoj. Svaka naša pretpostavka daje komad druge poruke; ako se u njemu prepozna reč, pretpostavka je dobra. Funkcija `probaj` prikazuje šta je dosad poznato (`.` je još nepoznato slovo) i javlja ako se neka pretpostavka protivi onome što već znamo.
"""),
    code('''
# dve liste tačaka, dugačke koliko poruke: kad pogodimo komad, upisujemo ga umesto tačaka
poznato = {1: ["."] * len(D), 2: ["."] * len(D)}

def probaj(u_poruci, poz, tekst):
    """Pretpostavka: `tekst` je u poruci `u_poruci` na poziciji `poz`. Upisuje tekst i komad druge poruke."""
    tekst = normalizuj(tekst)
    razlika = D[poz:poz + len(tekst)]
    # poruka 1 = poruka 2 + D, pa je poruka 2 = poruka 1 - D
    drugi = oduzmi(tekst, razlika) if u_poruci == 1 else saberi(razlika, tekst)
    for i, (a, b) in enumerate(zip(tekst, drugi)):    # enumerate daje (redni broj, par slova)
        # 3 - u_poruci je druga poruka (1 <-> 2)
        for poruka, slovo in ((u_poruci, a), (3 - u_poruci, b)):
            if poznato[poruka][poz + i] not in (".", slovo):
                raise ValueError(f"Protivi se: poruka {poruka}, slovo {poz + i}")
            poznato[poruka][poz + i] = slovo
    print("poruka 1:", "".join(poznato[1]))
    print("poruka 2:", "".join(poznato[2]))
    print()

probaj(2, 0, "@@T2A@@")                      # «Stižem»: poruka 1 počinje sa DONESI
'''),
    md("""
Poruka 1 počinje sa `DONESI`, to jest «Donesi». Nastavljamo, svaki put sa malo dužim tekstom.
"""),
    code('''
probaj(1, 0, "@@T1A@@")                      # «Donesi sanduke»
probaj(2, 0, "@@T2B@@")                      # «Stižem u petak sa novcem»
'''),
    code('''
probaj(1, 0, "@@T1B@@")                      # «Donesi sanduke sa solju u magacin»
probaj(2, 0, "@@T2C@@")                      # «... javi se kumu u luci»
'''),
    md("""
Obe poruke su pročitane do 35. slova, a poslednjih sedam slova fali. Dopunimo ih i proverimo sve, računom koji ne zavisi od našeg čitanja: ključ koji se dobija iz poruke 1 mora biti isti kao ključ iz poruke 2.
"""),
    code('''
probaj(1, 0, "@@T1C@@")

otvoreno1, otvoreno2 = "".join(poznato[1]), "".join(poznato[2])    # od liste slova nazad u tekst
# kad je poruka poznata, ključ se dobija odmah: ključ = šifrat - poruka
kljuc1, kljuc2 = oduzmi(C1, otvoreno1), oduzmi(C2, otvoreno2)
print("ključ iz poruke 1:", kljuc1)
print("ključ iz poruke 2:", kljuc2)
print("Isti ključ?", kljuc1 == kljuc2)
print("Ključ se ne čita: nasumičan je. Dobili smo ga tek usput, pošto smo pročitali poruke.")
'''),
    md("""
Obe poruke su pročitane, a ključ smo dobili usput. I to bez ijedne tajne: samo dva presretnuta šifrata, nekoliko pretpostavljenih reči i tabela parova slova.
To je **dubina** koju je u jesen 1943. primetio Ričard Halok u Venoni: isti list ključa u više poruka. Šifranti nisu pogrešili: listovi su bili umnoženi u fabrici, pa su dve kopije istog ključa završile na različitim mestima. Račun šifre je bio ispravan, a pravilo je povređeno pri štampanju.

Još jedna stvar: sa XOR-om razlika dva šifrata je `M1 XOR M2`, isto bez ključa, pa sve isto važi i za bajtove.
"""),
    code('''
b1 = "Sastanak".encode("utf-8")
b2 = "Poruka!!".encode("utf-8")
k = secrets.token_bytes(len(b1))    # isti nasumični ključ za obe poruke: upravo greška koju proučavamo
c1, c2 = xor(b1, k), xor(b2, k)

print("C1 XOR C2:", xor(c1, c2).hex(" "))
print("M1 XOR M2:", xor(b1, b2).hex(" "))
print("Isto?", xor(c1, c2) == xor(b1, b2))
'''),
    md(f"""
## Za dalje

- Cela priča (Vernam, Šenon, Venona), kao i dve zagonetke za rešavanje rukom: **[članak petog dela]({ART5})**.
- Za ponavljanje: **[prvi deo]({ART5.replace("kriptografija-peti-deo", "kriptografija-prvi-deo")})** (Cezar i analiza učestalosti, sa [njegovom sveskom]({NB1})).
- Šta se desilo kad su vojske morale da šifruju svakog dana, telegrafom i radiom: **[šesti deo]({ART6})**.
- Sve nastavke serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Ključ iz knjige i tabela parova slova su iz romana* Nečista krv *Borisava Stankovića (1910, javno vlasništvo, sr.wikisource.org). Sve poruke u svesci su izmišljene.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
subprocess.run([sys.executable, str(ROOT / "tools/run_notebook_de.py"), str(OUT)], check=True)
