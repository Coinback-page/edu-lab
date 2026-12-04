"""Build the Serbian (Latin) notebook for 'Kriptografija, sedmi deo' (mašina Enigma) for the edu-lab repo.

Usage: python tools/build_enigma.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs, like the other notebooks). The builder then executes
a copy of it with nbconvert to check that every cell and every assert runs; with --keep-outputs
the executed copy replaces the clean file.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/07-masina-enigma-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/rs/blog/edu/kriptografija-sedmi-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"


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




cells = [
    md(f"""
# Mašina Enigma u Pythonu: okretanje rotora i iskorišćavanje njene mane

Ovo je laboratorija uz **[sedmi deo serijala o kriptografiji]({ART})** na CoinBack Edu.
U članku su priča o rotornim mašinama, o Enigmi i o kriptolozima koji su je pročitali, kao i zagonetka koju treba rešiti rukom:
**prvo je reši tamo**, ovde nema njenog rešenja. U ovoj svesci su novi zadaci, sa drugim porukama i drugim ključevima.

Ideja Enigme je da se alfabet zamene **menja sa svakim slovom**, pa se učestalosti slova izravnavaju (u trećem i četvrtom delu videli smo kako se razbija šifra koja ih čuva). Ali mašina ima konstrukcijsku manu: **slovo se nikad ne šifruje samim sobom**. Na tome je počivao rad onih koji su je dešifrovali.

Uradićemo četiri stvari:

1. napraviti malu Enigmu I (rotori, reflektor, prstenovi, utikači, korak rotora) i proveriti je poznatim rezultatima;
2. izvesti eksperimente: isti taster pritisnut mnogo puta, šifrovanje i dešifrovanje istom mašinom, brojanje slova;
3. napisati traženje **verovatne reči** (na engleskom *crib*) i primeniti ga na novu poruku;
4. (neobavezno) isprobati svih 17.576 početnih položaja rotora i videti koliko računaru treba.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
    md("""
## 1. Delovi mašine

Enigma I (verzija nemačke vojske) ima:

- **tastaturu** i **tablu sa utikačima** (*Steckerbrett*), koja pre i posle rotora zamenjuje neka slova u parovima;
- **tri rotora** izabrana od pet (I, II, III, IV, V). Svaki rotor je disk sa 26 kontakata sa prednje i 26 sa zadnje strane, spojenih žicama u izmešanom redosledu: to je stalna zamena 26 slova;
- **reflektor** (ovde model B), koji vraća struju natrag kroz ista tri rotora, drugim putem. Povezuje slova **u parove**;
- **prsten** (*Ringstellung*) svakog rotora, koji pomera ožičenje u odnosu na odštampana slova, i **početni položaj** koji se vidi u tri prozorčića.

Svaki rotor ima **zarez**: kad prođe kroz slovo zareza, pomera za jedno mesto rotor levo od sebe. Ožičenja su istorijska i javna: bezbednost je počivala na dnevnom ključu (redosled rotora, prstenovi, položaji, utikači), a ne na tajnosti mašine.

Počnimo od podataka. Da u kodu ne bi bilo „magičnih“ brojeva, konstantama dajemo imena: `ORD_A` je brojčani kod slova A, `N_SLOVA` broj slova alfabeta.
"""),
    code('''
import unicodedata

ORD_A = ord("A")      # brojčani kod slova "A": kad ga oduzmemo, A postaje 0, B postaje 1, ... Z postaje 25
N_SLOVA = 26          # slova alfabeta koji Enigma koristi (bez kvačica, bez razmaka)
N_ROTORA = 3          # rotora u mašini: levi, srednji, desni
LEVI, SREDNJI, DESNI = 0, 1, 2   # indeksi tri rotora u listama

# Istorijska ožičenja rotora I-V Enigme I: slovo na mestu k je ono u koje prelazi k-to slovo
OZICENJA = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Slovo u prozorčiću na kome rotor pomera rotor levo od sebe
ZAREZI = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Reflektor B: 13 parova slova, slovo je uvek povezano sa drugim, različitim slovom
REFLEKTOR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# Za povratak struje treba obrnuto ožičenje: na kom mestu se nalazi dato slovo
OBRNUTA_OZICENJA = {
    ime: [ozicenje.index(chr(ORD_A + k)) for k in range(N_SLOVA)]
    for ime, ozicenje in OZICENJA.items()
}

def normalizuj(tekst):
    """Samo velika slova A-Z: bez kvačica, razmaka i interpunkcije (kao što se zaista radilo)."""
    # NFD odvaja slovo od njegove kvačice ("š" postaje "s" + kvačica)...
    razlozeno = unicodedata.normalize("NFD", tekst)
    # ...pa zadržavanjem samo slova od A do Z kvačica nestaje, zajedno sa razmacima i interpunkcijom
    return "".join(c for c in razlozeno.upper() if "A" <= c <= "Z")

def u_grupe(tekst, velicina=5):
    """Ispisuje tekst u grupama od po pet slova, kao u radio-porukama."""
    # range sa korakom `velicina` skače po pet: svaki skok je početak jedne grupe
    return " ".join(tekst[i:i + velicina] for i in range(0, len(tekst), velicina))

print("Dostupni rotori:", ", ".join(OZICENJA))
print("Reflektor B povezuje A sa", REFLEKTOR_B[0], "i", REFLEKTOR_B[0], "sa", REFLEKTOR_B[ord(REFLEKTOR_B[0]) - ORD_A])
'''),
    md("""
## 2. Korak rotora

Pre šifrovanja **svakog** slova rotori napreduju. Pravilo je kao kod brojača kilometara u automobilu, sa jednom neobičnošću:

- **desni** rotor napreduje uvek;
- **srednji** napreduje ako desni upravo napušta svoj zarez, **ili** ako se on sâm nalazi na svom zarezu;
- **levi** napreduje samo ako se srednji nalazi na svom zarezu.

Poslednji uslov dovodi do **dvostrukog koraka** (*double stepping*): kad srednji rotor stigne na zarez, pri sledećem tasteru povlači levi i **napreduje zajedno sa njim**, pa se srednji pomera u dva uzastopna tastera. To je mehanička mana, ali ju je istorijska mašina imala, i ako je ne reprodukujemo, ne dobijamo iste šifrate.
"""),
    code('''
def napreduj(polozaji, rotori):
    """Pomera rotore za jedan korak i vraća nove položaje (lista od tri broja 0-25)."""
    levi, srednji, desni = polozaji
    # brojevi zareza srednjeg i desnog rotora (A = 0, ..., Z = 25)
    zarez_srednjeg = ord(ZAREZI[rotori[SREDNJI]]) - ORD_A
    zarez_desnog = ord(ZAREZI[rotori[DESNI]]) - ORD_A
    srednji_na_zarezu = (srednji == zarez_srednjeg)
    # srednji napreduje ako ga povuče desni ili ako je on sâm na zarezu (dvostruki korak)
    napreduje_srednji = (desni == zarez_desnog) or srednji_na_zarezu
    # levi se povlači samo kad je srednji na zarezu
    napreduje_levi = srednji_na_zarezu
    return [
        (levi + napreduje_levi) % N_SLOVA,
        (srednji + napreduje_srednji) % N_SLOVA,
        (desni + 1) % N_SLOVA,              # desni napreduje uvek
    ]

def prozorcici(polozaji):
    """Pretvara [0, 3, 14] u ispis tri prozorčića: 'ADO'."""
    return "".join(chr(ORD_A + p) for p in polozaji)

def brojevi(slova):
    """Pretvara 'ADO' u listu [0, 3, 14]."""
    return [ord(c) - ORD_A for c in slova]
'''),
    md("""
## 3. Put signala i funkcija `enigma`

Za svako slovo:

1. rotori napreduju;
2. slovo prolazi kroz tablu sa utikačima (ako je povezano, zamenjuje se);
3. prolazi kroz tri rotora, zdesna nalevo;
4. ulazi u reflektor, koji ga menja u drugo;
5. prolazi opet kroz tri rotora, sleva nadesno, obrnutim putem;
6. ponovo prolazi kroz tablu sa utikačima i pali se lampica.

Prsten pomera ožičenje u odnosu na slovo prikazano u prozorčiću: ako je rotor na položaju `p` sa prstenom `a`, ožičenje je zarotirano za `p - a`. To se vidi u funkciji `prodji_rotor`.
"""),
    code('''
def prodji_rotor(slovo, rotor, polozaj, prsten, napred):
    """Propušta broj 0-25 kroz rotor, na putu napred (ka reflektoru) ili na povratku."""
    pomeraj = polozaj - prsten     # za koliko je ožičenje zarotirano u odnosu na stalan ulaz
    # ulazi se u ožičenje sa pomerenim slovom...
    ulaz = (slovo + pomeraj) % N_SLOVA
    if napred:
        izlaz = ord(OZICENJA[rotor][ulaz]) - ORD_A       # na putu napred čita se ožičenje
    else:
        izlaz = OBRNUTA_OZICENJA[rotor][ulaz]            # na povratku čita se obrnuto ožičenje
    # ...a pomeraj se na izlazu oduzima
    return (izlaz - pomeraj) % N_SLOVA

def tabela_utikaca(utikaci):
    """Iz 'OZ XA PU' pravi rečnik zamena {'O':'Z', 'Z':'O', ...}; nepovezana slova ostaju ista."""
    zamene = {}
    for par in utikaci.split():       # split() razdvaja parove napisane sa razmacima
        a, b = par
        zamene[a], zamene[b] = b, a   # zamena važi u oba smera
    return zamene

def enigma(tekst, rotori, prstenovi, polozaji, utikaci=""):
    """Šifruje (ili dešifruje: to je ista operacija) tekst Enigmom I.

    rotori:    redosled sleva udesno, na primer ("I", "II", "III")
    prstenovi: slova prstenova sleva udesno, na primer "AAA"
    polozaji:  početna slova prozorčića, na primer "AAA"
    utikaci:   parovi zamenjenih slova, na primer "AB CD EF"
    """
    zamene = tabela_utikaca(utikaci)
    prstenovi_br = brojevi(prstenovi)     # prstenovi kao brojevi 0-25
    poz = brojevi(polozaji)               # trenutni položaji kao brojevi 0-25
    rezultat = []
    for slovo in normalizuj(tekst):
        poz = napreduj(poz, rotori)                      # 1. prvo rotori napreduju, pa struja prolazi
        slovo = zamene.get(slovo, slovo)                 # 2. tabla sa utikačima (na putu napred)
        n = ord(slovo) - ORD_A
        for i in (DESNI, SREDNJI, LEVI):                 # 3. put napred: zdesna nalevo
            n = prodji_rotor(n, rotori[i], poz[i], prstenovi_br[i], napred=True)
        n = ord(REFLEKTOR_B[n]) - ORD_A                  # 4. reflektor
        for i in (LEVI, SREDNJI, DESNI):                 # 5. povratak: sleva nadesno
            n = prodji_rotor(n, rotori[i], poz[i], prstenovi_br[i], napred=False)
        slovo = chr(ORD_A + n)
        rezultat.append(zamene.get(slovo, slovo))        # 6. tabla sa utikačima (na povratku)
    return "".join(rezultat)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Proveravamo da li je zaista Enigma

Nije dovoljno da „radi“: mašina pogrešna za samo jednu žicu daje drugačije šifrate od originala. Poredimo sa objavljenim rezultatima, koje tretiramo kao **testove**: ako se i jedan ne poklopi, `assert` zaustavlja ćeliju greškom.

- sa rotorima I-II-III, prstenovima `AAA` i položajem `AAA`, pet pritisaka tastera A daje `BDZGO`;
- sa prstenovima `BBB` daje `EWTYX`;
- niz prozorčića (rotori III-II-I, polazeći od `ADO`) pokazuje dvostruki korak: `ADP ADQ AER BFS BFT BFU`. Primeti skok sa `ADQ` na `AER`, pa sa `AER` na `BFS`, gde se srednji rotor pomera dvaput zaredom.
"""),
    code('''
# Test 1 i 2: dva poznata rezultata, sa prstenovima AAA i BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Test 3: niz prozorčića sa dvostrukim korakom
rotori_proba = ("III", "II", "I")           # levi III, srednji II, desni I
poz = brojevi("ADO")                         # polazimo od ADO i pritiskamo šest tastera
niz = []
for _ in range(6):
    poz = napreduj(poz, rotori_proba)        # jedan taster = jedan korak
    niz.append(prozorcici(poz))
print("Prozorčići:", " ".join(niz))
assert niz == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("Svi testovi su prošli.")
'''),
    md("""
## 4. Eksperimenti

### 4.1 Isti taster pritisnut mnogo puta

Kod jednostavne zamene (Cezar, prvi deo) isto slovo uvek daje isto slovo. Ovde ne: pri svakom pritisku menja se alfabet. Pritisnimo 10.000 puta taster `A` i izbrojimo šta se pali.
"""),
    code('''
from collections import Counter

PRITISAKA = 10_000                  # koliko puta pritiskamo isti taster
kljuc = dict(rotori=("II", "I", "V"), prstenovi="FQM", polozaji="DKT", utikaci="AB CD")

# isti taster "A" ponovljen: "A" * PRITISAKA je niz od PRITISAKA slova A
izlazi = enigma("A" * PRITISAKA, **kljuc)
brojanje = Counter(izlazi)          # koliko puta je izašlo svako slovo

print("Različitih slova koja su izašla:", len(brojanje))
print("Koliko puta je izašlo A:", brojanje["A"])
print("Najređe / najčešće:", min(brojanje.values()), "/", max(brojanje.values()))
print("Da su sva jednako česta, bilo bi oko", PRITISAKA // (N_SLOVA - 1), "svakog (ostalih 25 slova)")
assert brojanje["A"] == 0            # A nikad ne izlazi: slovo se ne šifruje samim sobom
'''),
    code('''
import matplotlib.pyplot as plt

# histogram sa 26 slova: stubić slova A je visok nula, ostali su skoro svi iste visine
slova = [chr(ORD_A + k) for k in range(N_SLOVA)]
plt.figure(figsize=(9, 3))
plt.bar(slova, [brojanje[c] for c in slova], color="#888")
plt.title(f"Šta se pali kad se {PRITISAKA} puta pritisne taster A")
plt.ylabel("puta")
plt.show()
'''),
    md("""
Ostalih 25 slova izlaze sa skoro jednakim učestalostima: **učestalosti su izravnate**, i analiza učestalosti (delovi 1, 3 i 4) ovde ne pomaže. Ali jedan stubić je na nuli: slovo `A`.

### 4.2 Šifrovanje i dešifrovanje: ista mašina

Reflektor čini mašinu **recipročnom**: ako se sa nekim podešavanjem slovo `X` pretvara u `Y`, sa istim podešavanjem se `Y` pretvara u `X`. Zato je za dešifrovanje dovoljno vratiti ista podešavanja i ukucati šifrat.
"""),
    code('''
poruka = "Jutarnji raport: sve je mirno, nema kretanja"
kljuc = dict(rotori=("V", "III", "II"), prstenovi="KAW", polozaji="MEZ", utikaci="AF BG CS DX EK")

sifrat = enigma(poruka, **kljuc)
desifrovano = enigma(sifrat, **kljuc)           # ista mašina, isti ključ, ukucava se šifrat

print("Poruka:     ", u_grupe(normalizuj(poruka)))
print("Šifrat:     ", u_grupe(sifrat))
print("Dešifrovano:", u_grupe(desifrovano))
assert desifrovano == normalizuj(poruka)        # dobijamo poruku nazad
'''),
    md("""
### 4.3 Nikad samim sobom, na 10.000 nasumičnih slova

Da bismo bili sigurni da to nije slučajnost jednog ključa: biramo **nasumične ključeve** (redosled rotora, prstenove, položaje i 10 utikača) i nasumična slova, pa brojimo koliko se puta šifrovano slovo poklapa sa polaznim. Generator ima stalno seme, pa je rezultat uvek isti.
"""),
    code('''
import random

generator = random.Random(2026)     # stalno seme: isti nasumični brojevi pri svakom izvršavanju
N_UTIKACA = 10                      # nemačka uputstva predviđala su 10 kablova

def nasumican_kljuc():
    """Nasumičan ključ Enigme I: rotori, prstenovi, položaji i 10 utikača."""
    alfabet = [chr(ORD_A + k) for k in range(N_SLOVA)]
    pomesano = alfabet[:]
    generator.shuffle(pomesano)      # alfabet nasumičnim redom: od njega pravimo parove
    # uzimamo prvih 20 slova (10 parova) iz promešanog špila
    parovi = [pomesano[2 * k] + pomesano[2 * k + 1] for k in range(N_UTIKACA)]
    return dict(
        rotori=tuple(generator.sample(list(OZICENJA), N_ROTORA)),       # 3 rotora od 5, po redu
        prstenovi="".join(generator.choice(alfabet) for _ in range(N_ROTORA)),
        polozaji="".join(generator.choice(alfabet) for _ in range(N_ROTORA)),
        utikaci=" ".join(parovi),
    )

UKUPNO_SLOVA = 10_000
DELOVA = 100                         # 100 različitih ključeva po 100 slova
poklapanja = 0
for _ in range(DELOVA):
    kljuc = nasumican_kljuc()
    # tekst od 100 nasumičnih slova (join spaja slova birana jedno po jedno)
    tekst = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(UKUPNO_SLOVA // DELOVA))
    sifrat = enigma(tekst, **kljuc)
    # zip stavlja jedno uz drugo otvoreno i šifrovano slovo: brojimo slučajeve kad su ista
    poklapanja += sum(1 for otvoreno, sifrovano in zip(tekst, sifrat) if otvoreno == sifrovano)

print(f"Šifrovanih slova: {UKUPNO_SLOVA}; slova šifrovanih samim sobom: {poklapanja}")
print(f"Kod nasumične šifre izašlo bi ih oko {UKUPNO_SLOVA // N_SLOVA}")
assert poklapanja == 0
'''),
    md("""
Nula na 10.000, naspram oko 385 koliko bismo očekivali da mašina bira nasumice. To nije sreća: u reflektoru i na tabli sa utikačima slova su povezana **u parove** (A sa Y, B sa R...), a slovo ne može biti povezano samo sa sobom. Pri svakom tasteru cela mašina je skup od 13 zamena između različitih slova.

### Vežba 1: utikači ne menjaju pravilo

Rezultat gore bio je sa utikačima. Važi li i **bez** njih (kao kod mašine italijanske mornarice, koja nije imala tablu) i sa **13** utikača (najviše: povezuju svih 26 slova)? Napiši dva pokušaja u kojima menjaš `utikaci` i izbroj poklapanja.
"""),
    md("""
<details>
<summary>Nagoveštaj</summary>

Kopiraj prethodnu ćeliju i zameni `kljuc["utikaci"]` pošto ga napraviš: za „bez utikača“ vredi prazan niz `""`; za 13 parova promešaj alfabet i uzmi parove pomoću `range(13)`. Rezultat mora ostati nula.
</details>
"""),
    code('''
# Vežba 1: probaj ovde, na primer sa praznim utikačima
kljuc = nasumican_kljuc()
kljuc["utikaci"] = ""             # promeni ovaj red da probaš druge table sa utikačima
tekst = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(1000))
sifrat = enigma(tekst, **kljuc)
print("Poklapanja:", sum(1 for otvoreno, sifrovano in zip(tekst, sifrat) if otvoreno == sifrovano))
'''),
    md("""
## 5. Verovatna reč (*crib*) i mana Enigme

Vojna poruka često ima predvidljiv početak ili formulu („nema novosti“, vremenski izveštaj, potpis). Ako zamislimo da se negde u poruci nalazi **verovatna reč**, možemo da probamo da je stavimo ispod šifrata na svaki mogući položaj:

```
S: ...  S E S U X T B C J O N G ...      šifrat
V:         N E M A N ...                  verovatna reč, pomerana za jedno slovo
```

Ako je u nekoj koloni slovo reči **isto** kao šifrovano slovo iznad, taj položaj je **nemoguć**: Enigma nikad ne šifruje slovo samim sobom. Taj slučaj zovemo **sudar**. Posao je da odbacimo položaje sa bar jednim sudarom; oni koji ostanu su kandidati. Položaj je broj slova šifrata ispod kog reč počinje, računajući od 1.
"""),
    code('''
def sudari(sifrat, rec, polozaj):
    """Koliko kolona ima isto slovo gore i dole, ako reč počinje na `polozaj` (od 1)."""
    pocetak = polozaj - 1                                # u Pythonu se broji od 0
    odsecak = sifrat[pocetak:pocetak + len(rec)]         # slova šifrata koja stoje iznad reči
    # zip stavlja jedno uz drugo slovo šifrata i slovo reči: brojimo kolone sa istim slovom
    return sum(1 for gore, dole in zip(odsecak, rec) if gore == dole)

def polozaji_bez_sudara(sifrat, rec):
    """Svi položaji (od 1) na kojima verovatna reč nema nijedan sudar."""
    poslednji = len(sifrat) - len(rec) + 1               # iza ovog položaja reč bi izašla iz poruke
    return [p for p in range(1, poslednji + 1) if sudari(sifrat, rec, p) == 0]

def prikazi_klizanje(sifrat, rec):
    """Ispisuje, za svaki položaj, broj sudara."""
    poslednji = len(sifrat) - len(rec) + 1
    for p in range(1, poslednji + 1):
        n = sudari(sifrat, rec, p)
        print(f"položaj {p:2d}: sudara {n}" + ("   <-- moguć" if n == 0 else ""))
'''),
    md("""
Probajmo na primeru **napravljenom ovde**, sa nasumično izabranim ključem: šifrujemo izveštaj i pretpostavljamo da pogađamo reč `RADIOVEZAUKVARU`. Funkcija odbacuje deo pogrešnih položaja, ali **nikad** pravi (na pravom je reč zaista šifrovana, pa nema sudara).
"""),
    code('''
izvestaj = "SEKTOR ZAPAD RADIO VEZA U KVARU POPRAVKA U TOKU NEMA KONTAKTA"
rec = "RADIOVEZAUKVARU"
kljuc = nasumican_kljuc()
sifrat_pr = enigma(izvestaj, **kljuc)

pravi_polozaj = normalizuj(izvestaj).index(rec) + 1    # index kaže gde počinje, od 0: dodajemo 1
print("Šifrat:", u_grupe(sifrat_pr))
print("Reč je zaista na položaju", pravi_polozaj)
prikazi_klizanje(sifrat_pr, rec)
assert pravi_polozaj in polozaji_bez_sudara(sifrat_pr, rec)   # pravi položaj nikad nema sudara
'''),
    md("""
Napomena: **pravi položaj ne može nikad biti odbačen**, ali pogrešan položaj može preživeti sticajem okolnosti. Test odbacuje, ne nalazi: to ćemo videti dalje na brojevima.

### Vežba 2: gde je verovatna reč?

Nova poruka, šifrovana ključem koji ti ovde **ne** kažemo, i verovatna reč za koju znamo da je u tekstu (kao „nema novosti“ na kraju izveštaja): `NEMANOVOSTIUNOCI`.
Šifrat je ovaj (33 slova):

```
SESUX TBCJO NGCIO FTHOP WOPNN XUMRR TWS
```

Pomoću gornjih funkcija nađi gde je reč. Zatim upiši broj u `moj_polozaj` i pokreni ćeliju: kaže ti samo da li si u pravu.
"""),
    md("""
<details>
<summary>Nagoveštaj</summary>

Pozovi `prikazi_klizanje(SIFRAT_V2, REC_V2)` i vidi koji položaji imaju nula sudara. Ako ostane samo jedan, to je on; ako ostanu dva ili više, proveri da ti nije nešto promaklo (dovoljan je **jedan** sudar da se položaj odbaci).
</details>
"""),
    code('''
SIFRAT_V2 = normalizuj("SESUX TBCJO NGCIO FTHOP WOPNN XUMRR TWS")
REC_V2 = "NEMANOVOSTIUNOCI"

# Probaj ovde: na primer prikazi_klizanje(SIFRAT_V2, REC_V2)

moj_polozaj = None             # upiši ovde broj položaja (od 1)

def proveri(polozaj):
    """Kaže samo da li je položaj pravi, ne otkrivajući ništa drugo."""
    pravi = polozaji_bez_sudara(SIFRAT_V2, REC_V2)
    if polozaj is None:
        print("Upiši u moj_polozaj broj koji si našao.")
    elif polozaj in pravi and len(pravi) == 1:
        print("Tačno: to je jedini položaj bez sudara.")
    else:
        print("Nije taj: pogledaj ponovo sudare.")

proveri(moj_polozaj)
'''),
    md("""
Ako želiš dalje: ključ poruke iz vežbe 2 i njeno dešifrovanje nalaze se u završnoj ćeliji, na dnu sveske, posle statistike i bonusa.

### Koliko je test jak? Statistika

Test sudara je koristan, ali nije čaroban. Sa verovatnom rečju od `L` slova, **pogrešan** položaj slučajno preživljava kad su u svih `L` kolona dva slova različita. Ako su slova nasumična, svako je različito sa verovatnoćom 25/26, pa položaj preživljava sa verovatnoćom `(25/26)^L`.

Za `L = 16` to je oko 0,53: **više od polovine pogrešnih položaja preživi**. Izmerimo to mašinom: šifrujemo mnogo nasumičnih tekstova od 40 slova nasumičnim ključem, stavljamo verovatnu reč (uzetu iz samog teksta) na nasumičan položaj i gledamo koliko **pogrešnih** položaja prođe test.
"""),
    code('''
DUZINA_PORUKE = 40            # slova po poruci
POKUSAJA = 1000                # koliko poruka simuliramo za svaku dužinu reči
DUZINE_RECI = [4, 8, 12, 16, 20]

def udeo_preziveli(duzina_reci):
    """Među pogrešnim položajima, koji udeo nema nijedan sudar? (reč i tekst nasumični)"""
    preziveli = ukupno = 0
    for _ in range(POKUSAJA):
        kljuc = nasumican_kljuc()
        # nasumičan otvoreni tekst: slova birana jedno po jedno
        otvoreno = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(DUZINA_PORUKE))
        poslednji = DUZINA_PORUKE - duzina_reci + 1       # mogući položaji, od 1 do `poslednji`
        pravi = generator.randint(1, poslednji)           # gde "krijemo" verovatnu reč
        rec = otvoreno[pravi - 1:pravi - 1 + duzina_reci]
        sifrat = enigma(otvoreno, **kljuc)
        assert pravi in polozaji_bez_sudara(sifrat, rec)  # pravi položaj nikad nije odbačen
        # među ostalim položajima brojimo koliko ih ostaje bez sudara
        pogresni = [p for p in range(1, poslednji + 1) if p != pravi]
        ukupno += len(pogresni)
        preziveli += sum(1 for p in pogresni if sudari(sifrat, rec, p) == 0)
    return preziveli / ukupno

print("dužina reči | pogrešni koji prežive | predviđanje (25/26)^L")
for L in DUZINE_RECI:
    izmereno = udeo_preziveli(L)
    predvidjanje = (N_SLOVA - 1) / N_SLOVA
    print(f"{L:11d} | {izmereno:21.1%} | {predvidjanje ** L:.1%}")
'''),
    md("""
Merenje prati predviđanje. Test dakle **smanjuje** broj mogućih položaja, ali sa rečju od 16 slova ne dovodi do samo jednog: kod zagonetke iz vežbe 2 poruka je namerno izabrana da ostane samo jedan položaj. U stvarnosti ih je često ostajalo mnogo, a provera svakog od njih sa svim mogućim ključevima bila je posao za mašinu. **Bombe** (Tjuringova mašina iz Bletchley Parka) napravljena je da automatizuje upravo taj korak: za svaki položaj kandidat, odbacuje podešavanja mašine koja vode do protivrečnosti.

### Vežba 3: kratke i duge reči

Pomoću tabele gore odgovori: koliko dugačka treba da bude verovatna reč da bi manje od jednog pogrešnog položaja od deset preživelo? (Na nasumičnim tekstovima odgovor je iznenađujući.) Promeni `DUZINE_RECI` (a ako je sporo, smanji i `POKUSAJA`).
"""),
    md("""
<details>
<summary>Nagoveštaj</summary>

Traži `L` za koje `(25/26)^L` pada ispod 0,10: reši logaritmom, `L > log(0,10) / log(25/26)`. Zatim proveri funkcijom.
</details>
"""),
    code('''
# Vežba 3: probaj ovde
import math

# najmanja dužina L za koju je (25/26)^L ispod praga: nejednačina se rešava logaritmima
PRAG = 0.10
print("Formula sugeriše L >=", math.ceil(math.log(PRAG) / math.log((N_SLOVA - 1) / N_SLOVA)))
'''),
    md("""
## 6. Bonus: isprobavanje svih početnih položaja

Pretpostavimo da znamo redosled rotora i prstenove, da **nemamo** tablu sa utikačima (kao mašina italijanske mornarice) i da znamo gde se nalazi verovatna reč. Ostaje da otkrijemo **početni položaj**: 26 × 26 × 26 = 17.576 mogućnosti. Računar ih sve isproba: dešifruje poruku sa svakim i proverava da li se na pravom mestu pojavljuje reč.

Napravimo novi primer i vidimo koliko vremena treba.
"""),
    code('''
import itertools
import time

# Nova poruka, sa ključem izabranim ovde (istraživač ga ne zna, osim rotora i prstenova)
ROTORI_BONUS = ("IV", "I", "III")
PRSTENOVI_BONUS = "DKM"
TAJNI_POLOZAJ = "QXB"
PORUKA_BONUS = "Popodnevni izvestaj nista novo na severnom frontu"
REC_BONUS = "NISTANOVO"

otvoreno = normalizuj(PORUKA_BONUS)
sifrat_bonus = enigma(otvoreno, ROTORI_BONUS, PRSTENOVI_BONUS, TAJNI_POLOZAJ)   # bez utikača
polozaj_reci = otvoreno.index(REC_BONUS)                                         # gde je reč (od 0)
print("Šifrat:", u_grupe(sifrat_bonus))

def probaj_sve_polozaje(sifrat, rec, pocetak, rotori, prstenovi):
    """Isprobava 26^3 početnih položaja i vraća one zbog kojih se reč pojavljuje na pravom mestu."""
    kraj = pocetak + len(rec)
    nadjeni = []
    # product isprobava sve trojke slova AAA, AAB, ..., ZZZ
    for trojka in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3):
        polozaji = "".join(trojka)
        # dovoljno je dešifrovati do kraja reči: slova posle nisu potrebna
        if enigma(sifrat[:kraj], rotori, prstenovi, polozaji)[pocetak:] == rec:
            nadjeni.append(polozaji)
    return nadjeni

pocetak_merenja = time.perf_counter()
nadjeni = probaj_sve_polozaje(sifrat_bonus, REC_BONUS, polozaj_reci, ROTORI_BONUS, PRSTENOVI_BONUS)
sekundi = time.perf_counter() - pocetak_merenja

print(f"Isprobanih položaja: {N_SLOVA ** N_ROTORA}; vreme: {sekundi:.1f} sekundi")
print("Početni položaji zbog kojih se reč pojavljuje:", nadjeni)
assert TAJNI_POLOZAJ in nadjeni
'''),
    md("""
Nekoliko sekundi (na Colabu zavisi od mašine). Ali **ovo je laki slučaj**: redosled rotora i prstenovi poznati, nema utikača.

Šta se dešava kad ukinemo pojednostavljenja? Množimo onim što ne znamo:

- nepoznati prstenovi: ×17.576 (ali levi prsten malo znači: stvarni broj je manji);
- nepoznat redosled rotora: ×60;
- sa 10 utikača: ×oko 150 hiljada milijardi (150.738.274.937.250).

Isti program bi trajao nerealno dugo.
"""),
    code('''
UTIKACI_10_KABLOVA = 150_738_274_937_250     # načina da se poveže 10 parova slova (teorijska vrednost)
REDOSLEDI_ROTORA = 60                         # 5 x 4 x 3: tri rotora od pet, po redu
KOMBINACIJE_PRSTENOVA = N_SLOVA ** (N_ROTORA - 1)   # levi prsten ništa ne menja: 26 x 26 = 676

probanih_u_sekundi = N_SLOVA ** N_ROTORA / sekundi      # brzina izmerena ovde
sve = (N_SLOVA ** N_ROTORA) * KOMBINACIJE_PRSTENOVA * REDOSLEDI_ROTORA * UTIKACI_10_KABLOVA
SEKUNDI_GODINA = 365 * 24 * 3600
print(f"Ukupno ključeva za isprobavanje: {sve:.2e}")
print(f"Pri ovoj brzini ({probanih_u_sekundi:,.0f} u sekundi) trebalo bi {sve / probanih_u_sekundi / SEKUNDI_GODINA:.1e} godina")
'''),
    md("""
Zato gruba sila nije bila dovoljna, čak ni sa današnjim računarima. Bili su potrebni mana „nikad samim sobom“, verovatna reč i mašine poput bombe koje su radile na **ograničenjima**, ne isprobavajući ključeve jedan po jedan.

## 7. Rešenje vežbe 2

Ako si rešio, ili želiš da proveriš, otvori ovde. **Spoiler za vežbu 2.**

<details>
<summary>Rešenje (otvori tek na kraju)</summary>

Poruka iz vežbe 2 šifrovana je rotorima II, IV, I (sleva udesno), prstenovima `MWF`, početnim položajem `YGK`, bez utikača. Ćelija ispod je dešifruje tim ključem i pokazuje da verovatna reč počinje na nađenom položaju.
</details>
"""),
    code('''
# Rešenje vežbe 2: ista mašina, isti ključ, ukucava se šifrat
kljuc_v2 = dict(rotori=("II", "IV", "I"), prstenovi="MWF", polozaji="YGK")
desifrovano = enigma(SIFRAT_V2, **kljuc_v2)
print("Dešifrovano:", desifrovano)
print("Položaji bez sudara:", polozaji_bez_sudara(SIFRAT_V2, REC_V2))
print("Reč počinje na položaju", desifrovano.index(REC_V2) + 1)
'''),
    md(f"""
## Za dalje

- Priča o Enigmi i drugim rotornim mašinama i zagonetka koju treba rešiti rukom su u **[članku sedmog dela]({ART})**.
- Sve nastavke serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Ožičenja rotora i reflektora: istorijska ožičenja Enigme I (izvor: Crypto Museum). Poruke u ovoj svesci su izmišljene.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=600", str(copy)]
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print("execution OK")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
