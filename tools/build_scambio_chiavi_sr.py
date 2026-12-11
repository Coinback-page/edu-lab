"""Build the Serbian (Latin script, ekavian) notebook for 'Kriptografija, deseti deo' (razmena ključeva: Diffie-Hellman, RSA, dužina ključeva).

Usage: python tools/build_scambio_chiavi_sr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
Numbers deliberately differ from the article (its puzzle, its worked example and its 3 x 5 example).
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/10-razmena-kljuceva-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/rs/blog/edu/kriptografija-deseti-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

# Brojevi vežbi, rešeni ovde da bi skrivena rešenja u tekstu bila izračunata, nikad ručno otkucana.
EX1_OSNOVA, EX1_IZL, EX1_MOD = 7, 222, 19
EX1_REZ = pow(EX1_OSNOVA, EX1_IZL, EX1_MOD)
EX2_P, EX2_Q, EX2_E, EX2_PORUKA = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_PORUKA < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_SIF = pow(EX2_PORUKA, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_TAJNI_A, EX3_TAJNI_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_TAJNI_A, EX3_P), pow(EX3_G, EX3_TAJNI_B, EX3_P)
EX3_K = pow(EX3_B, EX3_TAJNI_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_TAJNI_B, EX3_P)
# vežbe ne smeju da ponove brojeve iz članka
assert EX3_P not in (13, 53) and EX2_N != 15 and EX3_A not in (7, 12)
assert len(str(2 ** 2048)) == 617   # broj od 2048 bitova ima 617 decimalnih cifara (koristi se u tekstu)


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
# Razmena ključeva u Pythonu: Diffie-Hellman, RSA i dužina ključeva

Ovo je laboratorija uz **[deseti deo serijala o kriptografiji]({ART})** CoinBack Edu.
U članku su istorija i zagonetka koju treba rešiti ručno: **reši je prvo tamo**, ovde njeno rešenje ne postoji. U ovoj svesci koristimo druge brojeve.

Radimo u šest koraka:

1. **aritmetika sata** (ostatak i stepeni), ručno i pomoću `pow()`;
2. **Diffie-Hellmanova razmena ključeva** sa malim brojevima, uz tajne brojeve koje biraš ti;
3. **Eva**, koja prisluškuje javnu liniju, isprobava sve izložioce: koliko vremena treba kako p raste i zašto pravi brojevi imaju oko 617 cifara;
4. **RSA u malom**: pravljenje ključeva od malih prostih brojeva, šifrovanje i dešifrovanje;
5. **faktorizacija** deljenjem i kako vreme raste sa brojem cifara;
6. tri **vežbe** za tebe, sa skrivenim rešenjima.

Da izvršiš ćeliju, klikni na nju i pritisni **Shift + Enter**. Ćelije izvršavaj redom. Možeš da menjaš bilo koji red, ništa ne možeš da pokvariš. Cela sveska radi za manje od pola minuta.
"""),
    md("""
## 1. Aritmetika sata

**Ostatak** deljenja je ono što preostane: 47 podeljeno sa 5 je 9 sa ostatkom 2, jer je 47 = 9 × 5 + 2. U Pythonu se ostatak piše znakom `%`: `47 % 5` je 2.

Sat radi ovako: ako je 9 časova i dodaš 5 sati, brojčanik pokazuje 2, a ne 14. **Modul** je broj sati na brojčaniku (ovde 12): posle svakog punog kruga kreće se ponovo od 0.

**Izložilac** kaže koliko puta se broj (**osnova**) množi sam sa sobom: 2^4 = 2 × 2 × 2 × 2 = 16. U Pythonu se stepenovanje piše sa `**`.

**Prost broj** je broj veći od 1 koji je deljiv samo sa 1 i sa samim sobom (7, 23, 101). Brojčanik razmene ključeva ima prost broj sati, koji zovemo **p**.
"""),
    code('''
# Ostatak i sat od 12 sati
DELJENIK, DELILAC = 47, 5
print(f"{DELJENIK} = {DELJENIK // DELILAC} x {DELILAC} + {DELJENIK % DELILAC}")   # // = celobrojni količnik, % = ostatak

SATI_BROJCANIKA = 12
POCETNI_SAT, SATI_ZA_DODAVANJE = 9, 5
print("sati na brojčaniku:", (POCETNI_SAT + SATI_ZA_DODAVANJE) % SATI_BROJCANIKA)


# Modularni stepen „ručno“: (osnova, izložilac, modul) -> osnova^izložilac mod modul, množeći korak po korak
def stepen_mod_rucno(osnova, izlozilac, modul):
    rezultat = 1
    for _ in range(izlozilac):                      # _ = brojač nam ne treba, samo ponavljanje
        rezultat = (rezultat * osnova) % modul      # ostatak se uzima u svakom koraku: brojevi ostaju mali
    return rezultat


# Stepeni jedne osnove na brojčaniku od P_PRIMER sati: pojavljuju se „nasumično“, bez vidljivog reda
P_PRIMER, OSNOVA_PRIMER = 23, 5
stepeni = [stepen_mod_rucno(OSNOVA_PRIMER, e, P_PRIMER) for e in range(1, P_PRIMER)]   # izložioci od 1 do 22
print(f"stepeni broja {OSNOVA_PRIMER} na brojčaniku od {P_PRIMER} sati:", stepeni)
assert sorted(stepeni) == list(range(1, P_PRIMER))   # 22 stepena su svi brojevi od 1 do 22, svaki po jednom

# Python ima gotovu i mnogo bržu funkciju: pow(osnova, izložilac, modul)
assert all(stepen_mod_rucno(OSNOVA_PRIMER, e, P_PRIMER) == pow(OSNOVA_PRIMER, e, P_PRIMER) for e in range(1, 200))
print("pow() daje iste rezultate")

# Sa 3 argumenta pow() nikad ne računa ogroman broj: završava za nekoliko desetina koraka i sa izložiocem od 100 cifara
OGROMAN_IZLOZILAC = 10 ** 100
print("pow sa izložiocem od 101 cifre:", pow(OSNOVA_PRIMER, OGROMAN_IZLOZILAC, P_PRIMER))
'''),
    md("""
Stepenovanje je **lako i brzo** (`pow`, čak i sa džinovskim brojevima). Vratiti se unazad, to jest iz rezultata naći izložilac, nema prečice: to je **diskretni logaritam**, i sigurnost razmene ključeva počiva na toj težini.

Primeti i ovo: na brojčaniku od 23 sata stepeni broja 5 dodiruju **sve** brojeve od 1 do 22. Osnova 5 je „dobro izabrana“. Ne ponašaju se sve osnove tako: probaj da `OSNOVA_PRIMER` promeniš u 2 ili u 22 i ponovo pokreni (`assert` staje i kaže ti gde).
"""),
    md("""
## 2. Diffie-Hellman sa malim brojevima

Alisa i Bob žele da se dogovore o **ključu** (broju koji niko drugi ne zna) razgovarajući preko linije na kojoj prisluškuje Eva. Postupaju ovako:

1. Objavljuju modul **p** i osnovu **g**.
2. Alisa bira tajni broj **a** i šalje **A = g^a mod p**. Bob bira **b** i šalje **B = g^b mod p**.
3. Alisa računa **B^a mod p**, Bob računa **A^b mod p**. Rezultat je isti, jer oboje dobijaju g^(a·b) mod p: to je **zajednički ključ K**.

Eva zna p, g, A i B, ali ne zna ni a ni b.
"""),
    code('''
P_DH, G_DH = 23, 5              # javni: modul (prost) i osnova
TAJNI_BROJ_ALISE = 9            # Alisin tajni broj: promeni ga (broj od 2 do 21)
TAJNI_BROJ_BOBA = 14            # Bobov tajni broj: promeni i ovaj


# Javni broj: (osnova, tajni broj, modul) -> osnova^tajni broj mod modul, ono što sme da se kaže naglas
def javni_broj(g, tajni_broj, p):
    return pow(g, tajni_broj, p)


A = javni_broj(G_DH, TAJNI_BROJ_ALISE, P_DH)    # Alisa šalje A
B = javni_broj(G_DH, TAJNI_BROJ_BOBA, P_DH)     # Bob šalje B
print(f"Eva čuje: p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

kljuc_alise = pow(B, TAJNI_BROJ_ALISE, P_DH)    # Alisa koristi Bobov broj i svoj tajni broj
kljuc_boba = pow(A, TAJNI_BROJ_BOBA, P_DH)      # Bob koristi Alisin broj i svoj tajni broj
print("Alisin ključ:", kljuc_alise)
print("Bobov ključ: ", kljuc_boba)
assert kljuc_alise == kljuc_boba                # isti ključ, a nijedan tajni broj nikad nije izgovoren

# Ključ se koristi sa običnom šifrom: ovde je to Cezarov pomak (prvi deo serijala).
ALFABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"          # 26 slova bez dijakritika
DUZINA_ALFABETA = len(ALFABET)


# Cezar: (tekst, pomak) -> tekst sa svakim slovom pomerenim napred za „pomak“ mesta (nazad ako je negativan)
def cezar(tekst, pomak):
    return "".join(ALFABET[(ALFABET.index(c) + pomak) % DUZINA_ALFABETA] for c in tekst)


RECI = "SUMRAK"
pomak = kljuc_alise % DUZINA_ALFABETA
assert pomak != 0, "sa pomakom 0 reč se ne bi promenila: izaberi druge tajne brojeve"
sifrovana = cezar(RECI, pomak)                  # Alisa šifruje zajedničkim ključem
print(f"Alisa šifruje {RECI} sa pomakom {pomak}: {sifrovana}")
print("Bob dešifruje:", cezar(sifrovana, -kljuc_boba % DUZINA_ALFABETA))   # -K mod 26 = pomeranje unazad za K
assert cezar(sifrovana, -kljuc_boba % DUZINA_ALFABETA) == RECI
'''),
    md("""
Diffie-Hellman **ne šifruje poruku**: služi samo da se Alisa i Bob dogovore o ključu, koji zatim koriste sa bilo kojom šifrom.

Probaj da promeniš dva tajna broja i ponovo pokreneš. Probaj i sa većim modulom: **p = 101** i **g = 2** (i ovde stepeni broja 2 dodiruju sve brojeve od 1 do 100).
"""),
    md("""
## 3. Eva isprobava sve izložioce

Eva želi da iz A nađe a: traži izložilac koji daje A. Pošto ne zna prečicu, **proba 1, 2, 3, ...** dok `g^izložilac mod p` ne bude jednako A. Broj pokušaja je najviše p − 1.

Sa malim modulom dovoljan je tren. Izmerimo koliko vremena treba kako **p raste**. Biramo proste brojeve sa 3, 4, 5, 6 i 7 cifara i, da bismo izmerili najgori slučaj, tajni broj blizu kraja kruga (Eva mora da isproba skoro sve).
"""),
    code('''
import math
import time
import matplotlib.pyplot as plt


# Provera prostog broja deljenjem: n je prost ako ga nijedan broj od 2 do korena iz n ne deli
def je_prost(n):
    if n < 2:
        return False
    delilac = 2
    while delilac * delilac <= n:           # dovoljno je stići do korena iz n
        if n % delilac == 0:
            return False
        delilac += 1
    return True


# Sledeći prost broj: (n) -> najmanji prost broj veći ili jednak n
def prost_od(n):
    while not je_prost(n):
        n += 1
    return n


# Prosti delioci broja (bez ponavljanja): trebaju za prepoznavanje „dobro izabrane“ osnove
def prosti_delioci(n):
    prosti, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            prosti.add(d)
            n //= d
        d += 1
    if n > 1:
        prosti.add(n)
    return prosti


# Dobro izabrana osnova: najmanje g čiji stepeni dodiruju sve brojeve od 1 do p-1
def nadji_osnovu(p):
    for g in range(2, p):
        # g je dobro ako g^((p-1)/q) mod p nije 1 ni za jedan prost delilac q broja p-1
        if all(pow(g, (p - 1) // q, p) != 1 for q in prosti_delioci(p - 1)):
            return g


# Evin napad: (g, A, p) -> (nađeni izložilac, broj pokušaja), isprobavajući 1, 2, 3, ... jedan po jedan
def diskretni_logaritam(g, A, p):
    vrednost = 1
    for izlozilac in range(1, p):
        vrednost = (vrednost * g) % p       # g^izložilac mod p, korak po korak
        if vrednost == A:
            return izlozilac, izlozilac


CIFRE_ZA_PROBU = [3, 4, 5, 6, 7]            # koliko cifara ima p (svaki red ima jednu više: 10 puta veći broj)
POMAK_OD_KRAJA = 2                          # tajni broj je p - 2: skoro poslednji mogući izložilac
redovi = []                                 # (cifre, p, pokušaji, sekunde)
for cifre in CIFRE_ZA_PROBU:
    p = prost_od(10 ** (cifre - 1))         # najmanji prost broj sa tim brojem cifara
    g = nadji_osnovu(p)
    tajni_broj = p - POMAK_OD_KRAJA
    A_proba = pow(g, tajni_broj, p)
    t0 = time.perf_counter()                # sat visoke rezolucije
    nadjeno, pokusaji = diskretni_logaritam(g, A_proba, p)
    sekunde = time.perf_counter() - t0
    assert pow(g, nadjeno, p) == A_proba    # Eva je našla izložilac koji radi
    redovi.append((cifre, p, pokusaji, sekunde))
    print(f"p sa {cifre} cifara ({p:>8}): {pokusaji:>8} pokušaja, {sekunde:8.4f} sekundi")

cifre_v, p_v, pok_v, sek_v = zip(*redovi)   # zip(*...) razdvaja kolone tabele
fig, osa = plt.subplots(figsize=(6, 3.8))
osa.loglog(p_v, pok_v, "o-", color="#555555")   # logaritamska skala na obe ose: 10 puta veće p = oko 10 puta više pokušaja
osa.set_xlabel("p (logaritamska skala)")
osa.set_ylabel("Evini pokušaji (logaritamska skala)")
osa.set_title("Isprobavanje svih izložilaca")
plt.tight_layout()
plt.show()
'''),
    md("""
Svaka cifra više u p množi pokušaje (i vreme) sa oko **10**. Vreme raste kao p, to jest **eksponencijalno u odnosu na broj cifara**. Izračunajmo to za pravo p.

Broj od **2048 bitova** ima **617 decimalnih cifara**. Koliko bi Evi trebalo istim metodom, čak i ako pretpostavimo računar mnogo brži od našeg?
"""),
    code('''
CIFRE_PRAVOG_P = 617                        # decimalne cifre broja od 2048 bitova
SEKUNDI_U_GODINI = 365 * 24 * 3600
STAROST_UNIVERZUMA_GODINA = 13.8e9          # oko 13,8 milijardi godina
FAKTOR_BRZINE = 10 ** 9                     # velikodušna pretpostavka: milijardu puta brži od našeg koda

sekunde_po_pokusaju = sek_v[-1] / pok_v[-1]                     # izmereno u poslednjem redu
log10_pokusaja = CIFRE_PRAVOG_P - 1                             # oko 10^616 pokušaja
log10_godina = (log10_pokusaja + math.log10(sekunde_po_pokusaju / FAKTOR_BRZINE)
                - math.log10(SEKUNDI_U_GODINI))                 # logaritmi: brojevi su preveliki za float
print(f"pokušaja: oko 10^{log10_pokusaja}")
print(f"godina: oko 10^{log10_godina:.0f}")
print(f"starost univerzuma: oko 10^{math.log10(STAROST_UNIVERZUMA_GODINA):.0f} godina")
assert log10_godina > 500
'''),
    md("""
Zaključak: isprobavanje svih izložilaca nije opcija. Sa p od 7 cifara laptop se snađe za delić sekunde; sa 617 cifara vreme premašuje starost univerzuma za stotine redova veličine.

Poštena napomena: isprobavanje svega je **najgori** metod. Za prave brojeve postoje mnogo pametniji algoritmi koji zahtevaju manje posla. Zato se prave dimenzije biraju mnogo veće nego što bi bilo dovoljno samo protiv isprobavanja svih izložilaca, i zato institucije za standarde, kao NIST, navode 2048 bitova kao najmanju vrednost.
"""),
    md("""
## 4. RSA u malom

RSA (po prvim slovima prezimena Rivest, Shamir i Adleman) je drugi sistem sa javnim ključem: dva različita ključa, jedan za **šifrovanje** (javni) i jedan za **dešifrovanje** (privatni). Pravi se ovako:

1. Izaberi dva prosta broja **p** i **q** i izračunaj **n = p × q**.
2. Izračunaj **φ = (p − 1) × (q − 1)**. To je tajni broj „krugova“ potreban za pravljenje privatnog ključa.
3. Izaberi javni izložilac **e** koji sa φ nema zajedničkih delilaca.
4. Izračunaj privatni izložilac **d** takav da **e × d** daje ostatak 1 pri deljenju sa φ (`pow(e, -1, phi)` to radi).

Javni ključ je par (n, e). Da bi se šifrovao broj **m** manji od n: **c = m^e mod n**. Da bi se dešifrovao: **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # dva tajna prosta broja (sasvim mali: ovo je igračka)
E_RSA = 17                      # javni izložilac
BROJ_ZA_SIFROVANJE = 1234       # mora biti manji od n

assert je_prost(P_RSA) and je_prost(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # javni deo ključa
phi = (P_RSA - 1) * (Q_RSA - 1)                     # čuva se u tajnosti
assert math.gcd(E_RSA, phi) == 1                    # gcd = najveći zajednički delilac: e i phi ne smeju imati nijedan
d = pow(E_RSA, -1, phi)                             # privatni izložilac (inverz od e po modulu phi)
print(f"javni ključ: n = {n}, e = {E_RSA}")
print(f"privatni ključ: d = {d}   (phi = {phi} ostaje tajna)")
assert (E_RSA * d) % phi == 1

assert BROJ_ZA_SIFROVANJE < n
sifrovano = pow(BROJ_ZA_SIFROVANJE, E_RSA, n)       # šifruje se JAVNIM ključem
desifrovano = pow(sifrovano, d, n)                  # dešifruje se PRIVATNIM ključem
print(f"{BROJ_ZA_SIFROVANJE} -> {sifrovano} -> {desifrovano}")
assert desifrovano == BROJ_ZA_SIFROVANJE

# Kratak tekst: svako slovo postaje broj (A = 1, ..., Z = 26) i šifruje se samo
RECI_RSA = "BAKA"
brojevi = [ALFABET.index(c) + 1 for c in RECI_RSA]          # +1 jer bi se 0 šifrovala u 0
sifrovani = [pow(m, E_RSA, n) for m in brojevi]
print(RECI_RSA, "->", brojevi, "->", sifrovani)
nazad = "".join(ALFABET[pow(c, d, n) - 1] for c in sifrovani)
assert nazad == RECI_RSA
print("dešifrovano:", nazad)
'''),
    md("""
Pažnja: slovo A se u reči „BAKA“ pojavljuje dvaput i **oba puta daje isti šifrovani broj**. Šifrovanje slovo po slovo je šifra zamene, a frekvencije slova (četvrti deo serijala) razbijaju je za tren. Pravi RSA šifruje velike blokove, uz dodatne mere. Ovde nas zanima mehanizam.

Sigurnost je u ovome: ko zna samo (n, e) može da dobije d ako uspe da **faktoriše n**, to jest da pronađe p i q. Sa n = 2773 to je lako. Pogledajmo kako raste napor.
"""),
    md("""
## 5. Faktorisanje deljenjem

Najjednostavniji metod je **probno deljenje**: n se deli sa 2, 3, 4, ... dok neko deljenje ne bude bez ostatka. Dovoljno je stići do kvadratnog korena iz n. Sa brojevima od mnogo cifara posao brzo raste. Merimo sa n = p × q, gde p i q imaju 3, 4, 5, 6 i 7 cifara (najgori slučaj: dva činioca su slična).
"""),
    code('''
# Faktorisanje deljenjem: (n) -> (prvi nađeni činilac, broj probanih deljenja); posle 2 samo neparni delioci
def faktorisi(n):
    if n % 2 == 0:
        return 2, 1
    probano = 1
    delilac = 3
    while delilac * delilac <= n:           # iza korena iz n ne može biti manjeg činioca
        probano += 1
        if n % delilac == 0:
            return delilac, probano
        delilac += 2                        # samo neparni brojevi
    return n, probano                       # nema delioca: n je prost


# Eva protiv RSA u malom iz prethodnog odeljka: iz n vraća p i q, pa privatni ključ
cinilac, _ = faktorisi(n)
assert cinilac in (P_RSA, Q_RSA)
phi_od_eve = (cinilac - 1) * (n // cinilac - 1)
d_od_eve = pow(E_RSA, -1, phi_od_eve)
print(f"Eva je faktorisala {n} = {cinilac} x {n // cinilac} i dobila d = {d_od_eve}")
assert d_od_eve == d

# Koliko posao raste sa ciframa
redovi_f = []                               # (cifre od n, probana deljenja, sekunde)
for cifre in [3, 4, 5, 6, 7]:
    prost_p = prost_od(10 ** (cifre - 1))   # manji činilac: prvi prost broj sa „cifre“ cifara
    prost_q = prost_od(prost_p + 1)         # sledeći prost broj: dva činioca su bliska
    broj = prost_p * prost_q
    t0 = time.perf_counter()
    nadjen, probano = faktorisi(broj)
    sekunde = time.perf_counter() - t0
    assert nadjen == prost_p
    redovi_f.append((len(str(broj)), probano, sekunde))
    print(f"n sa {len(str(broj)):>2} cifara: {probano:>8} deljenja, {sekunde:8.4f} sekundi")

cifre_n, deljenja, sekunde_f = zip(*redovi_f)
fig, osa = plt.subplots(figsize=(6, 3.8))
osa.semilogy(cifre_n, deljenja, "o-", color="#555555")   # logaritamska skala po vertikali: prava = eksponencijalni rast
osa.set_xlabel("cifre od n")
osa.set_ylabel("probana deljenja (logaritamska skala)")
osa.set_title("Faktorisanje deljenjem")
plt.tight_layout()
plt.show()

odnos = deljenja[-1] / deljenja[-2]         # koliko puta posao poraste kad n dobije 2 cifre više
print(f"sa 2 cifre više u n posao je oko {odnos:.0f} puta veći")
assert 5 < odnos < 20                       # oko 10 puta na svake 2 cifre: posao raste kao koren iz n
'''),
    md("""
Na svake **dve** cifre više u n posao deljenjem poraste oko **10 puta**: raste kao kvadratni koren iz n. Za n od 617 cifara trebalo bi oko 10^308 deljenja. I ovde postoje metodi mnogo pametniji od probnog deljenja, koje su istraživači koristili da faktorišu brojeve od stotina cifara; ali nijedan poznati metod ne olakšava dobro izabran n od 617 cifara. Zato se RSA ključ tokom godina produžava, umesto da ostane isti.
"""),
    md(f"""
## 6. Tri vežbe za tebe

Prvo probaj sam, zatim otvori rešenje.

**Vežba 1: stepen na brojčaniku.** Koliko je {EX1_OSNOVA}^{EX1_IZL} mod {EX1_MOD}? Izračunaj pomoću `pow`, a zatim, ako želiš, i pomoću `stepen_mod_rucno`.
"""),
    code(f'''
# Vežba 1
print(pow({EX1_OSNOVA}, {EX1_IZL}, {EX1_MOD}))   # zatim probaj da promeniš brojeve
'''),
    md(f"""
<details>
<summary>Rešenje vežbe 1</summary>

Rezultat je **{EX1_REZ}**. Kod `pow({EX1_OSNOVA}, {EX1_IZL}, {EX1_MOD})` ga računa direktno. Ako stepene broja {EX1_OSNOVA} na brojčaniku od {EX1_MOD} sati izračunaš pomoću `stepen_mod_rucno`, vidi se da se ponavljaju u krugovima: zato i ogroman izložilac daje mali broj.
</details>
"""),
    md(f"""
**Vežba 2: tvoj RSA.** Sa p = {EX2_P}, q = {EX2_Q} i e = {EX2_E} nađi n, φ i d, zatim šifruj broj {EX2_PORUKA} i proveri da li se dešifrovanjem vraća {EX2_PORUKA}.
"""),
    code(f'''
# Vežba 2: napiši kod sam, koristeći promenljive iz odeljka 4 kao uzor
P_VEZBA, Q_VEZBA, E_VEZBA, PORUKA_VEZBA = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_PORUKA}
# n = ...
# phi = ...
# d = pow(E_VEZBA, -1, phi)
# sifrovano = ...
'''),
    md(f"""
<details>
<summary>Rešenje vežbe 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (zaista, {EX2_E} × {EX2_D} = {EX2_E * EX2_D} daje ostatak 1 pri deljenju sa {EX2_PHI}).
Broj {EX2_PORUKA} se šifruje u **{EX2_SIF}**, a dešifrovanjem sa d vraća se {EX2_PORUKA}.
</details>
"""),
    md(f"""
**Vežba 3: ti si Eva.** Na javnoj liniji čuješ p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alisa) i B = {EX3_B} (Bob). Pomoću `diskretni_logaritam` nađi Alisin tajni broj, a zatim izračunaj zajednički ključ.
"""),
    code(f'''
# Vežba 3: koristi diskretni_logaritam(g, A, p) iz odeljka 3, a zatim pow(B, a, p)
P_EVA, G_EVA, A_EVA, B_EVA = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Rešenje vežbe 3</summary>

`diskretni_logaritam({EX3_G}, {EX3_A}, {EX3_P})` nalazi a = **{EX3_TAJNI_A}**. Ključ je `pow({EX3_B}, {EX3_TAJNI_A}, {EX3_P})` = **{EX3_K}**. Može da se proveri i s druge strane: Bobov tajni broj je {EX3_TAJNI_B}, a `pow({EX3_A}, {EX3_TAJNI_B}, {EX3_P})` daje isto {EX3_K}.
</details>
"""),
    md(f"""
## Za dalje

- Istorija i zagonetka koju treba rešiti ručno nalaze se u **[članku desetog dela]({ART})**.
- Svi nastavci serijala: **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod licencom MIT, tekstovi CC BY 4.0. Brojevi i reči su izmišljeni za ovu svesku. Navedeni izvori: W. Diffie i M. E. Hellman, „New Directions in Cryptography”, IEEE Transactions on Information Theory, 1976; R. L. Rivest, A. Shamir i L. Adleman, „A Method for Obtaining Digital Signatures and Public-Key Cryptosystems”, Communications of the ACM, 1978; NIST SP 800-57 Part 1 Rev. 5, 2020.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT, "cells:", len(cells))

# Izvrši kopiju da se proveri da svaka ćelija (i svaki assert) radi; čista datoteka ostaje osim sa --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
    t0 = time.time()
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print(f"execution OK ({time.time() - t0:.1f} s including startup)")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
