"""Build and execute the Serbian notebook for 'Kriptografija, treći deo' (Vižnerova šifra).

Usage: python tools/build_vigenere.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/03-vizinerova-sifra-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/serbian_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/rs/blog/edu/kriptografija-treci-deo/?{UTM}"
ART4 = f"https://coinback.page/rs/blog/edu/kriptografija-cetvrti-deo/?{UTM}"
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


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

TEKST_DUGACAK = (
    "Svakog jutra, pre nego što bi sunce izašlo iznad krovova sela, deda Mile je obuvao stare čizme i odlazio "
    "do reke. Tamo je imao čamac, plav i malo ispucao, koji je sam napravio pre mnogo godina. Ribari su se "
    "okupljali na obali, pili vruću rakiju iz malih čaša i razgovarali o vremenu, o vodi i o tome ko je šta "
    "ulovio prošle nedelje. Mile je uvek donosio hleb i komad sira i sa svakim ih je rado delio, jer je znao "
    "da je dobro društvo vrednije od pune mreže. Kad bi se magla podigla, odvezao bi lanac, uzeo vesla i "
    "polako krenuo uzvodno, tamo gde je voda mirna i duboka. Mnogo je voleo tu tišinu: čuo se samo pljusak "
    "vesala i poneka ptica u trsci. Oko podne bi se vratio, očistio ulov i poneo ribu komšinici koja je živela "
    "sama u maloj kući kraj puta. Posle ručka je sedeo ispred kuće i krpio mreže, a deca iz komšiluka dolazila "
    "su da ga slušaju. Pričao im je kako je nekad, dok je još bio mlad, reka bila toliko široka da se druga "
    "obala jedva videla, i kako je jednom video jato labudova kako preleće preko sela. Deca nisu znala da li "
    "je sve to istina, ali su svejedno nestrpljivo čekala sledeću priču. Uveče je palio lampu, stavljao čaj "
    "na šporet i dugo gledao kako se nebo boji u crveno, pa u ljubičasto, pa u tamnoplavo. Nikada se nije "
    "žurio i nikuda nije kasnio, a reka je tekla pored njega kao stari prijatelj koji ništa ne traži."
)

cells = [
    md(f"""
# Kad Cezar više nije dovoljan: laboratorija o Vižnerovoj šifri

Ovo je laboratorija uz **[treći deo serijala o kriptografiji]({ART3})** na CoinBack Edu.
U članku su priča o Albertiju, Belasu i Vižneru, tabela i dve zagonetke koje se rešavaju olovkom i papirom: **prvo ih reši tamo**, ovde nema njihovih rešenja.
U ovoj svesci posao radi računar, na novim primerima: drugi ključevi, druge poruke.

Mala mapa pojmova (definisaćemo ih usput):

- **otvoreni tekst**: poruka pre šifrovanja; **šifrat**: posle;
- **ključ**: reč koja određuje *za koliko* se pomera svako slovo (kod Cezara to je bio jedan broj, ovde je to reč);
- **učestalost**: koliko se puta na sto slova pojavljuje neko slovo.

Radićemo pet stvari:

1. šifrovati i dešifrovati ključnom rečju, istim računom kao na tabeli;
2. ispisati **Vižnerovu tabelu** i proveriti da daje iste rezultate kao račun;
3. na grafikonu videti **zašto brojanje slova više ne pomaže**;
4. isprobati **sve** kratke ključeve, i izbrojati zašto to sa dugim ključem nije moguće;
5. nazreti trik koji koristi četvrti deo: ključ od 4 slova pravi **četiri pomešana Cezarova šifrovanja**.

Ćeliju pokrećeš ovako: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
    md("""
## 0. Alati: slova kao brojevi

Da bi računar mogao da računa, svako slovo postaje broj: A = 0, B = 1, … Z = 25. Šifrovati znači **sabrati** broj slova sa brojem slova-ključa; ako se pređe 25, kreće se ponovo od 0 (to se zove „modulo 26“). Dešifrovati znači **oduzeti**.

Poruka se uvek „čisti“ na isti način: sva velika slova, bez kvačica, razmaka i interpunkcije (đ postaje D). To radi `normalizuj`.
"""),
    code('''
import unicodedata

def normalizuj(tekst):
    """Bilo koji tekst -> samo velika slova A-Z, bez kvačica, razmaka i interpunkcije (đ kao D)."""
    # đ nema kvačicu koju bi NFD mogao da odvoji, pa ga menjamo ručno
    tekst = tekst.replace("đ", "d").replace("Đ", "D")
    # NFD odvaja slovo od njegove kvačice ("č" postaje "c" + kvačica)...
    razlozeno = unicodedata.normalize("NFD", tekst)
    # ...pa, zadržavajući samo slova od A do Z, kvačica nestaje zajedno sa razmacima i interpunkcijom
    return "".join(c for c in razlozeno.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # u Unicode-u ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
SLOVA = 26        # slova azbuke koju koristimo: od A do Z

def slovo_u_broj(slovo):
    """Slovo -> broj: A = 0, B = 1, ... Z = 25."""
    return ord(slovo) - ORD_A

def broj_u_slovo(broj):
    """Broj -> slovo: 0 = A, 1 = B, ... % 26 posle Z ponovo kreće od A."""
    return chr(broj % SLOVA + ORD_A)

print(normalizuj("Čaj je u šoljici, đače!"))
print(slovo_u_broj("D"), broj_u_slovo(3))
'''),
    md("""
### Račun, korak po korak

Python zna slova kao brojčane kodove (Unicode): `ord("A")` je 65, `ord("B")` je 66, i tako do `ord("Z")` = 90. Mi hoćemo A = 0, pa oduzimamo `ORD_A`. Da se vratimo, od broja do slova, ponovo dodamo `ORD_A`.
`% 26` („ostatak pri deljenju sa 26“) posle Z ponovo kreće od A.
Probajmo krajnje slučajeve: A + A (ništa se ne pomera), Z + Z (prelazi 25 i mora da „zaokruži“), i oduzimanja, uključujući jedno koje ide ispod nule. U Pythonu `%` uvek daje rezultat od 0 do 25, čak i za negativan broj.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = slovo_u_broj(x) + slovo_u_broj(y)
    print(f"{x} + {y}:  {slovo_u_broj(x)} + {slovo_u_broj(y)} = {n},  {n} % 26 = {n % SLOVA}  ->  {broj_u_slovo(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = slovo_u_broj(x) - slovo_u_broj(y)
    print(f"{x} - {y}:  {slovo_u_broj(x)} - {slovo_u_broj(y)} = {n},  {n} % 26 = {n % SLOVA}  ->  {broj_u_slovo(n)}")
'''),
    md("""
## 1. Šifrovanje i dešifrovanje ključnom rečju

Vižnerova šifra je Cezarova šifra u kojoj se pomeranje **menja sa svakim slovom**: ključna reč se piše ispod poruke, ponavljana koliko treba, i svako slovo poruke se pomera za onoliko koliko vredi slovo-ključ ispod njega (A = 0 mesta, B = 1 mesto, C = 2 mesta, …).

- `ponovi_kljuc` produžava ključ do dužine poruke;
- `sifruj` sabira slovo po slovo; `desifruj` oduzima.
"""),
    code('''
def ponovi_kljuc(kljuc, n):
    """Kratak ključ -> ključ od n slova, ponavljan u krug (LUK postaje LUKLUKLUK...)."""
    # ključ se prepiše dovoljno puta da pokrije n slova, a višak se odseče sa [:n]
    return (kljuc * (n // len(kljuc) + 1))[:n]

def sifruj(tekst, kljuc):
    """Šifruje Vižnerom: svako slovo se pomera za vrednost slova-ključa ispod njega."""
    dugacak = ponovi_kljuc(kljuc, len(tekst))
    # zip(tekst, dugacak) spaja slova na istom mestu: (tekst[0], dugacak[0]), (tekst[1], dugacak[1]), ...
    return "".join(broj_u_slovo(slovo_u_broj(t) + slovo_u_broj(k)) for t, k in zip(tekst, dugacak))

def desifruj(sifrat, kljuc):
    """Dešifruje Vižnerom: obrnuta operacija, to jest oduzima se umesto da se sabira."""
    dugacak = ponovi_kljuc(kljuc, len(sifrat))
    # % 26 unutar broj_u_slovo popravlja i negativne rezultate
    return "".join(broj_u_slovo(slovo_u_broj(c) - slovo_u_broj(k)) for c, k in zip(sifrat, dugacak))

poruka = normalizuj("Voz polazi u osam i petnaest sa drugog perona")
kljuc = "LUK"
sifrat = sifruj(poruka, kljuc)

# tri teksta ispisujemo jedan ispod drugog, u grupama od 20 slova, da se vidi koje slovo-ključ je ispod kog slova
dugacak = ponovi_kljuc(kljuc, len(poruka))
for i in range(0, len(poruka), 20):
    print("Otvoreni:", poruka[i:i + 20])
    print("Ključ:   ", dugacak[i:i + 20])
    print("Šifrat:  ", sifrat[i:i + 20])
    print()

print("Dešifrovano:", desifruj(sifrat, kljuc))
print("Vraća se poruka?", desifruj(sifrat, kljuc) == poruka)
'''),
    md("""
**Poseban slučaj.** Ako ključ ima **samo jedno slovo**, svako slovo se uvek pomera za istu vrednost: to je upravo Cezarova šifra. Vižnerova šifra je dakle Cezar „sa više brzina“.
Sa ključem `D` (D = 3) dobijamo Cezara sa pomerajem 3; sa ključem `A` (A = 0) ništa se ne menja.
"""),
    code('''
print(sifruj("DOBARDAN", "D"))   # Cezar sa pomerajem 3: svako slovo ide 3 mesta napred
print(sifruj("DOBARDAN", "A"))   # A = 0 mesta: tekst ostaje isti
print(sifruj("DOBARDAN", "DA"))  # dva slova: pomeraj 3, pa 0, pa 3, pa 0...
'''),
    md("""
## 2. Vižnerova tabela, ispisana na računaru

U članku je tabela alat koji se dodiruje. Ovde je **gradimo**: red slova-ključa `K` je azbuka koja počinje od `K`. Šifruje se tako što se slovo otvorenog teksta traži u koloni gore, slovo-ključ u redu levo, a na preseku se pročita šifrat.

Gradimo je istim računom kao malopre: u redu `K` i koloni `T` stoji slovo `T + K`. Zatim proveravamo, na **svih** 26 × 26 = 676 polja, da čitanje tabele i sabiranje daju isti rezultat.
"""),
    code('''
AZBUKA = "".join(broj_u_slovo(n) for n in range(SLOVA))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# jedan red za svako slovo-ključ: red K sadrži, redom, T + K za svako slovo T azbuke
tabela = {k: "".join(broj_u_slovo(slovo_u_broj(t) + slovo_u_broj(k)) for t in AZBUKA) for k in AZBUKA}

print("    " + " ".join(AZBUKA))          # zaglavlje: slova otvorenog teksta, po kolonama
for k in AZBUKA:
    print(f"{k}   " + " ".join(tabela[k]))   # levo slovo-ključ, zatim njegov red

# provera: polje (red k, kolona t) uvek je jednako rezultatu sifruj(t, k)
sve_isto = all(tabela[k][slovo_u_broj(t)] == sifruj(t, k) for k in AZBUKA for t in AZBUKA)
print("\\nTabela i račun uvek daju isti rezultat?", sve_isto)
'''),
    md("""
Treba primetiti: svaki red je Cezarova šifra (pomerena azbuka), a svako slovo se u svakom redu i svakoj koloni pojavljuje **tačno jednom**. Zato slovo otvorenog teksta ne „nestaje“: kad znamo slovo-ključ, nalazimo ga u njegovom redu.
"""),
    md("""
## 3. Zašto brojanje slova više ne pomaže

Kod Cezara je najčešće slovo šifrata ono u koje se pretvorilo najčešće slovo jezika: dovoljno je brojati, i to je al-Kindijev metod. Pogledajmo to na pravom tekstu, pa isti tekst šifrujmo Vižnerom i uporedimo.

Tekst je kratka priča **napisana za ovu laboratoriju** (oko 1000 slova). Računamo učestalost svakog slova, u procentima.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TEKST = normalizuj("""@@TEKST@@""")
print(len(TEKST), "slova")

def ucestalosti(tekst):
    """Za svako slovo A-Z, procenat pojavljivanja u tekstu."""
    # Counter broji koliko se puta pojavljuje svako slovo; .get(s, 0) daje 0 za slova koja se nikad ne pojave
    brojanje = Counter(tekst)
    return [100 * brojanje.get(s, 0) / len(tekst) for s in AZBUKA]

def najcesce_slovo(tekst):
    """Slovo koje se najčešće pojavljuje i njegov procenat."""
    u = ucestalosti(tekst)
    # max sa key=... traži indeks najvećeg procenta; zatim se od indeksa vraćamo na slovo
    i = max(range(SLOVA), key=lambda n: u[n])
    return AZBUKA[i], u[i]

cezar = sifruj(TEKST, "K")             # ključ od jednog slova: to je Cezar (K = 10 mesta)
vizner = sifruj(TEKST, "PLANINA")     # ključ od 7 slova: pravi Vižner

for naziv, tekst in [("otvoreni tekst", TEKST), ("Cezar (K)", cezar), ("Vižner (PLANINA)", vizner)]:
    slovo, procenat = najcesce_slovo(tekst)
    print(f"{naziv:20} najčešće slovo: {slovo}  {procenat:.1f}%")
print(f"Kad bi sva slova bila jednaka, svako bi imalo {100 / SLOVA:.1f}%.")
'''),
    code('''
fig, ose = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # tri grafikona jedan iznad drugog, sa istom vertikalnom skalom
for osa, (naslov, tekst) in zip(ose, [("Otvoreni tekst", TEKST),
                                      ("Šifrovano Cezarom (ključ K)", cezar),
                                      ("Šifrovano Vižnerom (ključ PLANINA)", vizner)]):
    u = ucestalosti(tekst)
    maksimum = max(u)
    # najviši stubić je zlatan, ostali sivi: tako se vidi gde su vrhovi
    osa.bar(list(AZBUKA), u, color=["#c9a227" if v == maksimum else "#999" for v in u])
    osa.set_title(naslov, fontsize=10)
    osa.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
Na prvom grafikonu su jasni vrhovi (samoglasnici, naročito **A**, **O**, **E**, **I**) i slova koja se skoro ne pojavljuju. Kod Cezara je crtež **isti, samo pomeren**: vrhovi su isti, na drugim mestima. Kod Vižnera se vrhovi **spljošte**, jer isto slovo otvorenog teksta, zavisno od položaja, završava kao različita slova.

Brojanje radi samo ako svako slovo šifrata zavisi od **jednog jedinog** pomeraja. To proveravamo u sledećem odeljku.
"""),
    md("""
## 4. Isprobavanje svih ključeva

Ako je ključ kratak, računar može da **isproba sve ključeve**. Da prepoznamo koji pokušaj daje srpski tekst, koristimo **bigrame**: parove susednih slova. U srpskom su `JE`, `DA`, `NA`, `SE` vrlo česti, a `QX` ne postoji.
Prebrojali smo bigrame u romanu *Nečista krv* Borisava Stankovića (1910, javno vlasništvo, sr.wikisource.org; oko 280 hiljada slova; broje se samo parovi unutar reči). Svakom tekstu dajemo ocenu: zbir logaritama verovatnoće svakog para (sa +1 na svaki par, da nikad viđeni parovi ne unište sve).
Što je ocena veća (manje negativna), to tekst više „zvuči“ srpski. Delimo brojem parova, pa se tekstovi različite dužine mogu porediti.
"""),
    code('''
import math

# Brojanje parova slova u romanu Nečista krv (B. Stanković, 1910), sr.wikisource.org.
BIGRAMI = @@BIGRAMI@@
UKUPNO = @@UKUPNO@@
MOGUCI_PAROVI = SLOVA * SLOVA   # 26 x 26 = 676 mogućih parova slova

def ocena(tekst):
    """Koliko tekst liči na srpski: što je broj veći (manje negativan), to više liči."""
    # za svaki par susednih slova: verovatnoća = (puta viđen + 1) / (ukupno + 676).
    # +1 sprečava nultu verovatnoću za parove koji se nikad nisu javili. Logaritam pretvara
    # proizvod mnogih verovatnoća u zbir, koji računar obrađuje bez zaokruživanja na nulu
    zbir_log = sum(math.log((BIGRAMI.get(tekst[i:i + 2], 0) + 1) / (UKUPNO + MOGUCI_PAROVI))
                   for i in range(len(tekst) - 1))
    return zbir_log / (len(tekst) - 1)    # prosek po paru

for proba in ["VOZPOLAZIUOSAM", "ZVOPMLUAOIOZSA", "QXZKWJVBNMPLTR"]:
    print(f"{proba:18} {ocena(proba):6.2f}")
'''),
    md("""
Prvi je srpska rečenica, drugi ima **ista slova** samo pomešana, treći je nasumičan: ocena ih lepo razdvaja.

**Prvi pokušaj: Cezar protiv Vižnera.** Kod Cezara ima samo 26 mogućih ključeva (po jedan za svako slovo): isprobamo sve i zadržimo onaj sa najboljom ocenom. Radimo to na dva šifrata iz odeljka 3, onom sa Cezarom (ključ `K`) i onom sa Vižnerom (ključ `PLANINA`), primenjujući **samo jedno** slovo-ključ na ceo tekst.
"""),
    code('''
def razbij_cezara(sifrat):
    """Proba 26 slova-ključeva na celom tekstu: vraća (ocena, slovo, tekst) najboljeg pokušaja."""
    # za svako slovo azbuke dešifrujemo ceo tekst samo tim slovom i računamo ocenu;
    # max bira torku sa najvećim prvim elementom (ocenom)
    return max((ocena(desifruj(sifrat, k)), k, desifruj(sifrat, k)) for k in AZBUKA)

for naziv, tekst in [("Cezar (K)", cezar), ("Vižner (PLANINA)", vizner)]:
    o, k, procitano = razbij_cezara(tekst)
    print(f"{naziv:20} najbolje: {k}  ocena {o:.2f}  {procitano[:45]}...")
'''),
    md("""
@@PRVI_ZAKLJUCAK@@

**Drugi pokušaj: svi ključevi od 3 slova.** Sada nova poruka, šifrovana ključem od **3 slova** koji „zaboravljamo“: od ovde `presretnuto` je sve što vidi onaj ko prisluškuje.
`itertools.product(AZBUKA, repeat=3)` redom daje **sve** kombinacije od tri slova (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

presretnuto = sifruj(normalizuj("Sutra nosim hleb i sir starom mlinaru pored reke pre nego što počne kiša"), "ZEC")
print("Presretnuto:", presretnuto, len(presretnuto), "slova")

def probaj_sve_kljuceve(sifrat, duzina):
    """Proba svaki ključ te dužine: vraća listu (ocena, ključ), od najboljeg."""
    rezultati = []
    # product(AZBUKA, repeat=duzina) daje sve nizove te dužine; "".join ih pretvara u reči
    for slova_kljuca in product(AZBUKA, repeat=duzina):
        proba_kljuc = "".join(slova_kljuca)
        rezultati.append((ocena(desifruj(sifrat, proba_kljuc)), proba_kljuc))
    # torke se sortiraju po prvom elementu (oceni); reverse=True stavlja najvišu na vrh
    return sorted(rezultati, reverse=True)

rang = probaj_sve_kljuceve(presretnuto, 3)
print(len(rang), "isprobanih ključeva (26 x 26 x 26)")
print(f"{'ključ':>7} {'ocena':>10}  početak dešifrovanog teksta")
for o, k in rang[:5]:
    print(f"{k:>7} {o:10.2f}  {desifruj(presretnuto, k)[:40]}")
'''),
    md("""
@@DRUGI_ZAKLJUCAK@@

**A sa dužim ključem?** Svako dodatno slovo množi broj ključeva sa 26. Brojimo, i procenjujemo koliko bi trebalo kad bi računar isprobavao **milijardu ključeva u sekundi** (velikodušna pretpostavka: svaki pokušaj traži i dešifrovanje i ocenjivanje).
"""),
    code('''
PROBA_U_SEKUNDI = 1_000_000_000   # pretpostavka: milijarda ključeva u sekundi
SEKUNDI_U_GODINI = 60 * 60 * 24 * 365

print(f"{'slova':>6} {'mogućih ključeva':>28}  vreme uz milijardu proba u sekundi")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    kljucevi = SLOVA ** n    # za svako mesto, 26 nezavisnih izbora
    sekundi = kljucevi / PROBA_U_SEKUNDI
    if sekundi < 1:
        vreme = "manje od sekunde"
    elif sekundi < 3600:
        vreme = f"{sekundi / 60:.1f} minuta"
    elif sekundi < 3600 * 24:
        vreme = f"{sekundi / 3600:.1f} sati"
    elif sekundi < SEKUNDI_U_GODINI:
        vreme = f"{sekundi / 86400:.1f} dana"
    else:
        vreme = f"{sekundi / SEKUNDI_U_GODINI:,.0f} god."
    print(f"{n:6} {kljucevi:28,}  {vreme}")
'''),
    md("""
Sa 3 ili 4 slova računar završi u tren oka; sa 8 slova treba nekoliko minuta, sa 10 nekoliko dana, sa 12 oko tri godine, a sa 20 slova stotine milijardi godina, desetine puta više od starosti svemira (oko 13,8 milijardi godina).
**Pažnja:** to ne znači da je Vižnerova šifra sa dugim ključem sigurna. Gruba sila je najnaivniji metod: u **četvrtom delu** vidimo kako se dužina ključa nalazi *bez* isprobavanja svih ključeva, i šifra ipak pada.
"""),
    md("""
## 5. Nagoveštaj za četvrti deo: četiri pomešana Cezara

Ključ od 4 slova koristi prvo slovo na položajima 1, 5, 9, 13…, drugo slovo na položajima 2, 6, 10, 14… i tako redom. Ako **znamo** da je ključ dugačak 4, šifrat možemo da složimo u **4 kolone**: u prvu kolonu stavljamo slova sa položaja 1, 5, 9…, u drugu ona sa položaja 2, 6, 10… I u svakoj koloni je pomeraj uvek isti: **to je Cezarova šifra**.

Ovde je ključ poznat; kako se otkriva dužina kad nije, vidimo u četvrtom delu.
"""),
    code('''
KLJUC_5 = "VRBA"    # ključ od 4 slova
DUZINA = len(KLJUC_5)
sifrat_dugacak = sifruj(TEKST, KLJUC_5)

def kolone(tekst, koliko):
    """Deli tekst na `koliko` kolona: prva ima slova 1, 1+koliko, ..., druga 2, 2+koliko, ..."""
    # tekst[j::koliko] kreće od slova j i skače za `koliko` mesta
    return [tekst[j::koliko] for j in range(koliko)]

kolone_sifrata = kolone(sifrat_dugacak, DUZINA)
kolone_otvorenog = kolone(TEKST, DUZINA)

for j in range(DUZINA):
    # da li je kolona j šifrata Cezar kolone j otvorenog teksta, samo sa slovom-ključem j?
    je_cezar = sifruj(kolone_otvorenog[j], KLJUC_5[j]) == kolone_sifrata[j]
    print(f"kolona {j + 1}: {kolone_sifrata[j][:30]}...   da li je Cezar sa slovom-ključem {KLJUC_5[j]}? {je_cezar}")
'''),
    code('''
KOLONA_PROBA = 4    # koliko kolona pravimo: ovde znamo da je ključ dug 4

kolone_proba = kolone(sifrat_dugacak, KOLONA_PROBA)
fig, ose = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, osa in enumerate(ose.flat):    # .flat redom prolazi kroz četiri polja 2x2
    u = ucestalosti(kolone_proba[j])
    maksimum = max(u)
    osa.bar(list(AZBUKA), u, color=["#c9a227" if v == maksimum else "#999" for v in u])
    osa.set_title(f"kolona {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

slovo, procenat = najcesce_slovo(sifrat_dugacak)
print(f"U celom šifratu najčešće slovo je {slovo} sa {procenat:.1f}%.")
for j in range(KOLONA_PROBA):
    slovo, procenat = najcesce_slovo(kolone_proba[j])
    print(f"U koloni {j + 1}: {slovo} sa {procenat:.1f}%.")
'''),
    md("""
@@TREC_ZAKLJUCAK@@

**Probaj sam.** U ćeliji iznad promeni `KOLONA_PROBA` sa 4 na 3 (ili na 5) i ponovo pokreni: kolone više ne odgovaraju krugovima ključa i stubići se vraćaju niski i ujednačeni. Ostaje pitanje: ako dužinu ključa ne znamo, kako se otkriva? Na to odgovara četvrti deo.
"""),
    md(f"""
## Za dalje

- Cela priča, tabela i dve zagonetke su u **[članku trećeg dela]({ART3})**.
- U **[četvrtom delu]({ART4})** vidimo kako se Vižnerova šifra razbija bez isprobavanja svih ključeva.
- Da obnoviš Cezara i analizu učestalosti: [sveska prvog dela]({NB1}).
- Sve epizode serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Priča i poruke u ovoj svesci su izmišljene; bigrami su prebrojani na romanu* Nečista krv *Borisava Stankovića (1910, glave I-XXXIII, sr.wikisource.org, javno vlasništvo).*
"""),
]

PRVI = ("Kod Cezara metod pronalazi ključ `K` i tekst se čita, sa ocenom kakvu ima pravi srpski tekst (-5.48). "
        "Kod Vižnera **najbolje** od 26 slova daje besmislena slova i mnogo nižu ocenu (-9.44): nijedno slovo samo ne može da dešifruje tekst u kome se pomeraj menja sa svakim položajem. "
        "Zato je šifra skoro tri veka važila za nesalomivu.")
DRUGI = ("Na prvom mestu je ključ `ZEC` sa ocenom -5.48, jasno iznad svih ostalih (drugi je -6.20), a dešifrovani tekst se čita: "
         "ključ je pronađen, a da ništa nismo znali o njemu.")
TRECI = ("U celom šifratu raspodela je ravna (najčešće slovo ima samo 7.8%), ali **kolonu po kolonu** vrhovi se vraćaju: najčešće slovo svake kolone ima između 12.6% i 14.1%. "
         "Svaka kolona ima samo jedan pomeraj, pa su njeni vrhovi oni iz srpskog, samo pomereni. Dovoljno je razbiti tekst na pravi način i svaki od četiri dela puca kao Cezar.")

# zamenjujemo @@...@@ u kodu pravim podacima
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TEKST@@", TEKST_DUGACAK).replace("@@BIGRAMI@@", BIGRAM_LITERAL).replace("@@UKUPNO@@", str(BIGRAM_TOTAL))
        cell["source"] = src.splitlines(keepends=True)
    else:
        src = "".join(cell["source"])
        src = src.replace("@@PRVI_ZAKLJUCAK@@", PRVI).replace("@@DRUGI_ZAKLJUCAK@@", DRUGI).replace("@@TREC_ZAKLJUCAK@@", TRECI)
        cell["source"] = src.splitlines(keepends=True)


def run_cells(nb):
    ns = {"__name__": "__main__"}
    count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        count += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout",
                         "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"], cell["execution_count"] = outs, count
        print(f"--- cell {count}")
        print(buf.getvalue())


nb = notebook(cells)
run_cells(nb)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
