"""Build the Serbian (Latin) notebook for 'Kriptografija, osmi deo' (Lorenzova mašina i Colossus) for the edu-lab repo.

Usage: python tools/build_lorenz_sr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy replaces the clean file.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "sr/kriptografija/08-masina-lorenz-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/rs/blog/edu/kriptografija-osmi-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Data for the exercises, computed here with fixed seeds (the notebook shows only the results).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 as in Tutte (impulse 1 on the left, x = cross = 1); same table as the notebook
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


# Exercise 1: a Serbian city (ASCII letters), a key of seven letters, the cipher the reader must decrypt
EX1_PLAIN = "BEOGRAD"
EX1_KEY = "KBJTZGM"
EX1_CIPHER_SIGNS = [
    "".join("x" if (a ^ b) else "." for a, b in zip(to_bits(p), to_bits(k))) for p, k in zip(EX1_PLAIN, EX1_KEY)
]
EX1_CIPHER_LETTERS = "".join(INV.get(s, "?") for s in EX1_CIPHER_SIGNS)
assert "?" not in EX1_CIPHER_LETTERS, EX1_CIPHER_SIGNS

# Exercise 2: a toy tape. One "chi" wheel of EX2_P pins + noise from a slower wheel that steps only now and then
EX2_P = 17
EX2_ROWS = 14
rng = random.Random(8128)
ex2_chi = [rng.randint(0, 1) for _ in range(EX2_P)]
ex2_noise_wheel = [1 if rng.random() < 0.3 else 0 for _ in range(19)]   # 19 pins, 30% crosses
ex2_motor = [rng.randint(0, 1) for _ in range(11)]
ex2_bits, c, n, m = [], 0, 0, 0
for _ in range(EX2_P * EX2_ROWS):
    ex2_bits.append(ex2_chi[c] ^ ex2_noise_wheel[n])
    if ex2_motor[m]:
        n = (n + 1) % 19
    m = (m + 1) % 11
    c = (c + 1) % EX2_P
EX2_BITS = "".join("x" if b else "." for b in ex2_bits)
EX2_PATTERN = "".join("x" if b else "." for b in ex2_chi)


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
# Lorenzova mašina u Pythonu: Vernam sa točkovima i Tatov metod sa redovima

Ovo je laboratorija uz **[osmi deo serijala o kriptografiji]({ART})** na CoinBack Edu.
U članku su priča o Lorenzovoj mašini (Britanci su je zvali *Tunny*), o Bilu Tatu i o Colossusu, kao i zagonetka koju treba rešiti rukom:
**prvo je reši tamo**, ovde nema njenog rešenja. U ovoj svesci su novi zadaci, sa drugim podacima.

Lorenz je Vernamova šifra iz petog dela sa jednom jedinom razlikom: ključ nije nasumična traka, **proizvodi ga mašina** sa dvanaest točkova. Ključ koji proizvodi mašina ponavlja se, makar i posle dugo vremena, i ima strukturu. Tat ju je našao gledajući samo jedan red tačaka i krstića.

Uradićemo šest stvari:

1. **kod od 5 bitova** teleprintera i **XOR**;
2. malu **Lorenzovu mašinu** sa dvanaest točkova pravih veličina (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37);
3. **dubinu**: dve skoro iste poruke sa istim ključem;
4. **metod sa redovima**: traženje perioda točka upisivanjem ključa u redove različite širine;
5. **brojanje „1+2“**, da shvatimo zašto je bila potrebna mašina (Colossus);
6. zadatke sa novim podacima.

Da pokreneš ćeliju: klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa ne možeš pokvariti.
"""),
    md("""
## 1. Pet bitova po slovu i XOR

Teleprinter ne prenosi slova nego **pet signala** uključeno/isključeno, jer sa 5 bitova ima 2⁵ = 32 kombinacije: 26 slova i 6 posebnih znakova (razmak, novi red...). Na papirnoj traci svaki signal je rupa (**krstić**, `x`, vredi 1) ili ništa (**tačka**, `.`, vredi 0). Pet signala zovu se **impulsi** i numerišu se od 1 do 5 **sleva**, kao što je to radio Tat: impuls 1 je onaj levi.

Pažnja: moderne tabele ovog koda (ITA2) pišu bitove obrnutim redom. Ovde koristimo Tatov redosled.

Sabiranje signala je **XOR**: krstić sa krstićem daje tačku, tačka sa tačkom daje tačku, krstić sa tačkom (ili tačka sa krstićem) daje krstić. To je zbir „bez prenosa“: `1 + 1 = 0`. Šifrat je otvoreni tekst plus ključ, signal po signal. Pošto je `(M + K) + K = M`, **ista** operacija šifruje i dešifruje.
"""),
    code('''
import random

N_IMPULSA = 5            # signala (impulsa) za svako slovo teleprintera
TACKA, KRSTIC = ".", "x"   # traka bez rupe (0) i sa rupom (1), kao na listovima u Bletchley Parku

# Kod od 5 bitova (ITA2) Tatovim redosledom: impuls 1 je levo. Razmak između reči zapisuje se kao "9".
TABELA = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# Preostalih pet znakova od 5 bitova (povratak na početak reda, novi red, promena brojevi/slova, sve tačke) su
# službeni znakovi. Ovde im dajemo zgodna imena da bismo mogli da ispišemo bilo koji šifrat.
SLUZBENI_ZNACI = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
IZ_ZNAKA_U_SLOVO = {znak: slovo for slovo, znak in TABELA.items()}
IZ_ZNAKA_U_SLOVO.update(SLUZBENI_ZNACI)
assert len(IZ_ZNAKA_U_SLOVO) == 2 ** N_IMPULSA      # svih 32 kombinacije imaju ime
IZ_SLOVA_U_ZNAK = {slovo: znak for znak, slovo in IZ_ZNAKA_U_SLOVO.items()}   # obrnuti smer

def u_bitove(tekst):
    """Pretvara tekst (velika slova i 9 za razmak) u listu grupa od po 5 bitova."""
    return [[1 if c == KRSTIC else 0 for c in IZ_SLOVA_U_ZNAK[slovo]] for slovo in tekst]

def u_tekst(grupe):
    """Obrnuto od u_bitove: iz grupa od 5 bitova nazad u slova (službeni znakovi se pojavljuju kao 3 4 + 8 /)."""
    return "".join(IZ_ZNAKA_U_SLOVO["".join(KRSTIC if b else TACKA for b in g)] for g in grupe)

def xor_tekstova(a, b):
    """Zbir signal po signal (XOR) dve liste grupa od 5 bitova iste dužine."""
    # zip spaja grupu iz a sa odgovarajućom grupom iz b; ^ je XOR dva bita
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def znaci(grupe):
    """Ispisuje grupe od 5 bitova kao tačke i krstiće, razdvojene razmacima (da se lepo čitaju)."""
    return " ".join("".join(KRSTIC if b else TACKA for b in g) for g in grupe)

# Primer sa izmišljenom rečju i ključem: svako slovo otvorenog teksta sabira se sa jednim slovom ključa
otvoreni = "NOVISAD"
kljuc = "KMQAWZB"
sifrat = xor_tekstova(u_bitove(otvoreni), u_bitove(kljuc))
print("otvoreni:", znaci(u_bitove(otvoreni)), "  ", otvoreni)
print("ključ   :", znaci(u_bitove(kljuc)), "  ", kljuc)
print("šifrat  :", znaci(sifrat), "  ", u_tekst(sifrat))

# Kad se isti ključ doda dvaput, vraća se otvoreni tekst
nazad = xor_tekstova(sifrat, u_bitove(kljuc))
print("opet sa ključem:", u_tekst(nazad))
assert u_tekst(nazad) == otvoreni
'''),
    md("""
Primeti da šifrat može pasti na službeni znak (`3`, `4`, `+`, `8`, `/`): teleprinteri su ga prenosili kao i svaki drugi. Zato se u porukama koje je šifrovao Lorenz pojavljuju i ti simboli.

Kad bi ključ bio nasumičan i upotrebljen samo jednom, bili bismo u Vernamovoj šifri iz petog dela, koja se ne može razbiti. Ali Lorenz izvlači ključ iz **dvanaest točkova** koji se okreću: da vidimo kako.

## 2. Mala Lorenzova mašina

Mašina ima dvanaest točkova, a svaki ima određen broj **klinova** (*pin*) koji mogu biti podignuti (krstić) ili spušteni (tačka). Svi su različitih dužina, **uzajamno prosti** (nijedan par nema zajedničkih delilaca, pa je pun krug veoma dug):

- pet **chi** točkova (periodi 41, 31, 29, 26, 23), po jedan za svaki impuls, koji napreduju za jedan korak **sa svakim slovom**;
- pet **psi** točkova (periodi 43, 47, 51, 53, 59), po jedan za svaki impuls, koji napreduju **samo ponekad**;
- dva **motorna** točka (61 i 37) koji odlučuju kada: točak od 61 napreduje sa svakim slovom; točak od 37 napreduje kad 61 pokaže krstić; pet psi točkova napreduje kad 37 pokaže krstić.

Za svaki impuls bit ključa je **chi plus psi** (XOR). Pet bitova ključa daje jedno slovo ključa, koje se sabira sa slovom poruke. U ovoj svesci klinove biramo nasumice (sa stalnim semenom, da uvek dobijemo iste rezultate): u pravoj mašini menjali su se svakog dana. Jedna sitnica koja će nam trebati: psi klinove pravimo sa **malo krstića** (15%), jer je Tat primetio da su ih Nemci podešavali sa previše nizova od tri ili više istih znakova zaredom: to je neravnoteža koju naš model preteruje, da bi efekat bio vidljiv.
"""),
    code('''
PERIODI_CHI = (41, 31, 29, 26, 23)     # klinova na pet chi točkova (impulsi 1..5)
PERIODI_PSI = (43, 47, 51, 53, 59)     # klinova na pet psi točkova (impulsi 1..5)
PERIOD_MOTORA_A = 61                   # motorni točak koji se okreće sa svakim slovom
PERIOD_MOTORA_B = 37                   # motorni točak koji upravlja psi točkovima
VER_KRSTICA_CHI = 0.5                  # chi točkovi imaju krstiće i tačke u jednakim delovima
VER_KRSTICA_PSI = 0.15                 # psi točkovi imaju malo krstića (vidi gore)
VER_KRSTICA_MOTORA = 0.5               # i motori: pola krstića, pola tačaka

# Dvanaest točkova ima periode koji su uzajamno prosti: proveravamo najvećim zajedničkim deliocem
from math import gcd
SVI_PERIODI = PERIODI_CHI + PERIODI_PSI + (PERIOD_MOTORA_A, PERIOD_MOTORA_B)
assert len(SVI_PERIODI) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(SVI_PERIODI) for b in SVI_PERIODI[i + 1:])

def nasumicni_klinovi(generator, duzina, ver_krstica):
    """Jedan točak: lista klinova, 1 (krstić) sa verovatnoćom ver_krstica, inače 0 (tačka)."""
    return [1 if generator.random() < ver_krstica else 0 for _ in range(duzina)]

def napravi_tockove(seme, ver_krstica_psi=VER_KRSTICA_PSI):
    """Nasumice bira (sa datim semenom) klinove svih dvanaest točkova."""
    g = random.Random(seme)             # generator sa semenom: isti brojevi pri svakom pokretanju
    return {
        "chi": [nasumicni_klinovi(g, p, VER_KRSTICA_CHI) for p in PERIODI_CHI],
        "psi": [nasumicni_klinovi(g, p, ver_krstica_psi) for p in PERIODI_PSI],
        "motor_a": nasumicni_klinovi(g, PERIOD_MOTORA_A, VER_KRSTICA_MOTORA),
        "motor_b": nasumicni_klinovi(g, PERIOD_MOTORA_B, VER_KRSTICA_MOTORA),
    }

def pocetni_polozaji(seme):
    """Početni položaji dvanaest točkova (u pravoj mašini bili su „tajni“ deo svake poruke)."""
    g = random.Random(seme)
    return {
        "chi": [g.randrange(p) for p in PERIODI_CHI],
        "psi": [g.randrange(p) for p in PERIODI_PSI],
        "motor_a": g.randrange(PERIOD_MOTORA_A),
        "motor_b": g.randrange(PERIOD_MOTORA_B),
    }

def tok_kljuca(tockovi, duzina, pocetak=None):
    """Pravi `duzina` slova ključa (grupa od 5 bitova)."""
    chi = list(pocetak["chi"]) if pocetak else [0] * N_IMPULSA      # položaj svakog chi točka
    psi = list(pocetak["psi"]) if pocetak else [0] * N_IMPULSA      # položaj svakog psi točka
    a = pocetak["motor_a"] if pocetak else 0                        # položaj motora od 61
    b = pocetak["motor_b"] if pocetak else 0                        # položaj motora od 37
    kljuc = []
    for _ in range(duzina):
        # bit svakog impulsa je chi XOR psi, pročitani na trenutnim položajima
        kljuc.append([tockovi["chi"][i][chi[i]] ^ tockovi["psi"][i][psi[i]] for i in range(N_IMPULSA)])
        # psi točkovi napreduju ako motor od 37 pokazuje krstić
        if tockovi["motor_b"][b]:
            psi = [(psi[i] + 1) % PERIODI_PSI[i] for i in range(N_IMPULSA)]
        # točak od 37 napreduje kad točak od 61 pokazuje krstić
        if tockovi["motor_a"][a]:
            b = (b + 1) % PERIOD_MOTORA_B
        a = (a + 1) % PERIOD_MOTORA_A                               # točak od 61 napreduje uvek
        chi = [(chi[i] + 1) % PERIODI_CHI[i] for i in range(N_IMPULSA)]   # chi točkovi napreduju uvek
    return kljuc

TOCKOVI = napravi_tockove(seme=42)
POCETAK = pocetni_polozaji(seme=7)
PORUKA = "NAPAD9U9ZORU9SA9SEVERNE9STRANE9LUKE"
kljuc = tok_kljuca(TOCKOVI, len(PORUKA), POCETAK)
sifrat = u_tekst(xor_tekstova(u_bitove(PORUKA), kljuc))
dešifrovano = u_tekst(xor_tekstova(u_bitove(sifrat), tok_kljuca(TOCKOVI, len(PORUKA), POCETAK)))

print("Poruka     :", PORUKA)
print("Šifrat     :", sifrat)
print("Dešifrovano:", dešifrovano)
assert dešifrovano == PORUKA
'''),
    md("""
Onaj ko prima ima istu mašinu, sa istim klinovima i istim početnim položajima: ponovo pravi isti ključ i ponovo sabira. Ko nema podešavanja vidi samo besmislena slova (i poneki službeni znak).

Posle koliko koraka se ključ **ponavlja**? Za same chi točkove (koji napreduju uvek) to je proizvod perioda, a račun radi Python:
"""),
    code('''
from math import prod

KRUG_CHI = prod(PERIODI_CHI)           # posle toliko slova svih pet chi točkova vraća se na početni položaj
KRUG_PSI = prod(PERIODI_PSI)           # isto za pet psi točkova, kad bi napredovali sa svakim slovom
print(f"Chi: {KRUG_CHI:,} slova pre ponavljanja".replace(",", "."))
print(f"Psi (kad bi napredovali uvek): {KRUG_PSI:,} slova".replace(",", "."))
assert KRUG_CHI == 41 * 31 * 29 * 26 * 23
'''),
    md("""
Više od 22 miliona slova samo za chi točkove: za ono vreme, i za te poruke, praktično ključ koji se nikad ne ponavlja. Pa ipak je razbijen. Razlog je u sledećem delu.

## 3. Dubina: dve poruke, isti ključ

Ako su dve poruke šifrovane **istim ključem** (isto podešavanje točkova), kaže se da su „u dubini“. To je greška ponovne upotrebe trake koju smo videli u petom delu: kad se saberu dva šifrata, **ključ nestaje**, jer je `(M1 + K) + (M2 + K) = M1 + M2`.

Ovde to vidimo na dve skoro iste verzije istog izveštaja: u drugoj se menjaju dve reči. Tamo gde su dva teksta ista zbir daje „sve tačke“ (znak `/`).
"""),
    code('''
M1 = "FLOTA9KRECE9IZ9LUKE9U9CETIRI9SATA9PRAVAC9ISTOK9MORE9MIRNO9BEZ9NEPRIJATELJA"
M2 = "FLOTA9KRECE9IZ9LUKE9U9CETIRI9SATA9PRAVAC9ZAPAD9MORE9BURNO9BEZ9NEPRIJATELJA"
assert len(M1) == len(M2)

# Isto podešavanje točkova (isti ključ) za obe poruke: to je greška
kljuc_dubine = tok_kljuca(TOCKOVI, len(M1), POCETAK)
C1 = xor_tekstova(u_bitove(M1), kljuc_dubine)
C2 = xor_tekstova(u_bitove(M2), kljuc_dubine)

zbir = xor_tekstova(C1, C2)             # = M1 + M2: ključ je nestao
print("C1 + C2 :", u_tekst(zbir))
assert zbir == xor_tekstova(u_bitove(M1), u_bitove(M2))
'''),
    md("""
Znaci `/` su mesta na kojima se dve poruke poklapaju; ostali znaci otkrivaju **gde** se razlikuju. Dešifrant sada pogodi jednu reč u prvoj poruci, ovde `ISTOK`, a zbir mu vraća odgovarajuću reč u drugoj. Iz `C1` i iz te reči dobija i delove ključa: to je trik iz petog dela.
"""),
    code('''
POLOZAJ = M1.index("ISTOK")             # gde reč počinje (našao bi ga isprobavajući sve položaje)
POGODENA = "ISTOK"
deo_zbira = zbir[POLOZAJ:POLOZAJ + len(POGODENA)]
# M2 = (C1 + C2) + M1 : zbiru dodajemo pogođenu reč
M2_deo = u_tekst(xor_tekstova(deo_zbira, u_bitove(POGODENA)))
# ključ na tom mestu = šifrat 1 + pogođena reč
kljuc_deo = xor_tekstova(C1[POLOZAJ:POLOZAJ + len(POGODENA)], u_bitove(POGODENA))
print("Ako je reč u prvoj", POGODENA, "onda je u drugoj", M2_deo)
print("Dobijeni deo ključa:", znaci(kljuc_deo))
assert M2_deo == "ZAPAD"
assert kljuc_deo == kljuc_dubine[POLOZAJ:POLOZAJ + len(POGODENA)]
'''),
    md("""
Sa nekoliko delova ključa u ruci može se tražiti struktura mašine. U avgustu 1941. Britanci su imali upravo to: jedan nemački operator je dvaput poslao skoro istu poruku, sa istim podešavanjem, a iz poređenja je dobijeno oko 4000 slova ključa. Sledeći korak, Tatov, nalazi se u narednom delu.

## 4. Metod sa redovima: ključ ima skriveni period

Uzmimo **samo impuls 1** dugog ključa: to je jedan red tačaka i krstića, `chi1 + psi1`. Bit `chi1` ponavlja se na svakih 41 slova (točak ima 41 klin). Bit `psi1` pomera se samo povremeno i ima malo klinova sa krstićem. Red upisujemo **u redove širine `w`** jedan ispod drugog: ako je `w` jednako 41 (ili njegovom umnošku), svaka kolona uvek vidi isti chi klin, pa kolone postaju skoro iste odozgo nadole. Sa pogrešnim širinama kolone su mešavina.

Da to izmerimo, za svaku širinu `w` brojimo dve stvari:

- **slaganje na rastojanju** `w`: udeo položaja `i` u kojima su bit `i` i bit `i + w` isti (kod nasumičnog ključa: 50%);
- **udeo većine**: u svakoj koloni uzmemo znak koji je češći i brojimo koliko bitova ga deli (kod nasumičnih kolona to je oko 50%, a nešto više kad je redova malo).
"""),
    code('''
import time

DUZINA_KLJUCA = 4000                    # poznata slova ključa (Tat ih je imao oko 4000)
SIRINE = range(2, 61)                   # širine reda koje se isprobavaju
SEME_TOKA = 1                           # seme klinova ovog eksperimenta

tockovi_toka = napravi_tockove(SEME_TOKA)
dugacak_kljuc = tok_kljuca(tockovi_toka, DUZINA_KLJUCA)
# impuls 1 = prvo mesto svake grupe od 5 bitova: jedan red od 4000 bitova
impuls1 = [grupa[0] for grupa in dugacak_kljuc]

def slaganje_na_rastojanju(bitovi, d):
    """Udeo položaja i u kojima je bitovi[i] jednako bitovi[i + d] (autokorelacija na pomaku d)."""
    jednaki = sum(1 for i in range(len(bitovi) - d) if bitovi[i] == bitovi[i + d])
    return jednaki / (len(bitovi) - d)

def udeo_vecine(bitovi, w):
    """Upisuje bitove u redove širine w; za svaku kolonu broji bitove jednake češćem znaku."""
    potpuni_redovi = len(bitovi) // w               # odbacujemo poslednji red ako je nepotpun
    kolone = [bitovi[c:potpuni_redovi * w:w] for c in range(w)]    # kolona c: bitovi c, c+w, c+2w...
    # za svaku kolonu pobednički znak ima toliko bitova koliko iznosi max(krstića, tačaka)
    jednaki = sum(max(sum(kol), len(kol) - sum(kol)) for kol in kolone)
    return jednaki / (potpuni_redovi * w)

slaganja = {w: slaganje_na_rastojanju(impuls1, w) for w in SIRINE}
udeli = {w: udeo_vecine(impuls1, w) for w in SIRINE}
najbolje = sorted(SIRINE, key=slaganja.get, reverse=True)[:5]
print("Širine sa najviše slaganja (w, slaganje, udeo većine):")
for w in najbolje:
    print(f"  w={w:2d}  slaganje {slaganja[w]:.3f}  udeo {udeli[w]:.3f}")
ostali = [slaganja[w] for w in SIRINE if w != 41]
print(f"Prosek slaganja na ostalim širinama: {sum(ostali) / len(ostali):.3f}   (maksimum: {max(ostali):.3f})")
assert najbolje[0] == 41                # 41 je period chi točka impulsa 1
assert slaganja[41] > max(ostali) + 0.1   # i jasno se izdvaja od svih ostalih
'''),
    code('''
import matplotlib.pyplot as plt

fig, ose = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, podaci, naslov in ((ose[0], slaganja, "Slaganje na rastojanju w"), (ose[1], udeli, "Udeo većine")):
    ax.bar(list(podaci), list(podaci.values()), color=["#c8a24a" if w == 41 else "#888888" for w in podaci])
    ax.axhline(0.5, color="black", linewidth=0.6)
    ax.set_xlabel("širina reda w")
    ax.set_title(naslov)
    ax.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
Vrh je na 41, tačno na periodu chi točka impulsa 1. Ključ se ne ponavlja tačno (psi smeta) nego „češće nego slučajno“, a to je Tatu bilo dovoljno.

Pogledajmo i redove, onako kako ih je video on: prvih 8 krugova od po 41 znak. Kolone chi klinova sa krstićem ili tačkom ostaju poravnate:
"""),
    code('''
SIRINA_TATA = 41
for broj in range(8):
    red = impuls1[broj * SIRINA_TATA:(broj + 1) * SIRINA_TATA]
    print("".join(KRSTIC if b else TACKA for b in red))
'''),
    md("""
U Tatovoj priči, međutim, prvi pokušaj bio je sa redovima od **575** znakova (23 × 25), koji su pokazali ponavljanja *po dijagonali*; dijagonala je navela na 574, a 574 = 2 × 7 × 41. Naš program to potvrđuje: pomak 574 je umnožak broja 41 i slaganje je visoko, dok se 575 i 573 (koji pomeraju za jedan položaj u svakom redu) vraćaju blizu slučajnog:
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    napomena = "umnožak broja 41" if d % 41 == 0 else "nije umnožak broja 41"
    print(f"pomak {d:3d}: slaganje {slaganje_na_rastojanju(impuls1, d):.3f}   ({napomena})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert slaganje_na_rastojanju(impuls1, 574) > slaganje_na_rastojanju(impuls1, 575) + 0.1
'''),
    md("""
Dakle **umnošci perioda** (82, 123, 574...) rade jednako dobro kao sam period, a pravi period je **najmanji** koji radi.

Jedno pošteno upozorenje. Naš eksperiment radi dobro jer smo psi klinove izabrali sa malo krstića (u pravoj mašini, napisao je Tat, bilo je previše nizova istih klinova: neravnoteža koja se vidi u podacima). U zadatku 3 videćeš šta se dešava sa uravnoteženim psi klinovima.

## 5. Brojanje „1+2“ i zašto je bio potreban Colossus

Metod sa redovima zahteva ključ koji je **već poznat**. Sa novom porukom imamo samo šifrat `Z = M + chi + psi`. Da bi se uklonili chi točkovi, treba isprobati sve njihove početne položaje. Tat je našao način da to uradi i za sama impulsa 1 i 2:

1. u nizu svakog impulsa pravi se **razlika između susednih slova** (`Δ`: bit `i` plus bit `i + 1`); razlike psi točkova su skoro uvek tačke, jer točak često stoji;
2. sabira se `Δ` impulsa 1 sa `Δ` impulsa 2: ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂);
3. isprobava se svaki početni položaj chi točka 1 (41) i chi točka 2 (31): **41 × 31 = 1271 kombinacija**. Za svaku se računa Δχ₁ + Δχ₂ i broji u koliko se slova poklapa sa ΔZ₁ + ΔZ₂. Prava kombinacija se poklapa nešto **više** od pola puta, ostale oko pola.

To „nešto“ zavisi od teksta i psi točkova. U pravom saobraćaju otvoreni tekst imao je mnogo ponovljenih znakova (razmaci, povratak na početak reda, cifre), pa je ΔM₁ + ΔM₂ uglavnom tačke. Mi to reprodukujemo tekstom **sa udvojenim slovima** (`BBRROODD`, kao u telegramima sa ponovljenim znacima radi sigurnosti): to je izbor našeg modela, služi da signal bude vidljiv. Zatim ćemo probati sa običnim tekstom.
"""),
    code('''
import numpy as np

SLOVA_ZA_1_PLUS_2 = 3000                # dužina poruke koja se analizira
RECI = "FLOTA KRECE IZ LUKE SA DOBRIM VREMENOM I BEZ KONTAKTA SA NEPRIJATELJEM IZVESTAJ OD JUTRA BROD LUKA ZAPAD".split()

def nasumican_tekst(seme, duzina, udvojena):
    """Tekst od nasumičnih reči, dugačak `duzina` znakova; sa udvojena=True svaki znak se ponavlja."""
    g = random.Random(seme)
    znaci_teksta = []
    while len(znaci_teksta) < duzina:
        rec = g.choice(RECI) + "9"
        # u režimu udvojenih svaki znak se piše dvaput (RADIO postaje RRAADDIIOO)
        znaci_teksta += [c for s in rec for c in (s, s)] if udvojena else list(rec)
    return "".join(znaci_teksta[:duzina])

def delta_zbir(bit1, bit2):
    """ΔZ1 + ΔZ2: za svaki par susednih slova, (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bit1[:-1] ^ bit1[1:]) ^ (bit2[:-1] ^ bit2[1:])

def broji_1_plus_2(tekst):
    """Šifruje tekst našim točkovima i isprobava sve 41 x 31 položaje chi točkova 1 i 2."""
    kljuc_teksta = tok_kljuca(TOCKOVI, len(tekst))            # točkovi u ovom eksperimentu kreću od nule
    sifrat_bitovi = np.array(xor_tekstova(u_bitove(tekst), kljuc_teksta))
    dz = delta_zbir(sifrat_bitovi[:, 0], sifrat_bitovi[:, 1])   # ΔZ1 + ΔZ2 šifrata
    chi1, chi2 = np.array(TOCKOVI["chi"][0]), np.array(TOCKOVI["chi"][1])
    polozaji = np.arange(len(tekst))
    rezultati = {}
    for a in range(PERIODI_CHI[0]):                           # svi početni položaji chi 1
        x1 = chi1[(a + polozaji) % PERIODI_CHI[0]]
        for b in range(PERIODI_CHI[1]):                       # i chi 2
            x2 = chi2[(b + polozaji) % PERIODI_CHI[1]]
            rezultati[(a, b)] = float((delta_zbir(x1, x2) == dz).mean())   # udeo poklapanja
    return rezultati

pocetak_brojanja = time.perf_counter()
rezultati = broji_1_plus_2(nasumican_tekst(3, SLOVA_ZA_1_PLUS_2, udvojena=True))
sekunde = time.perf_counter() - pocetak_brojanja

KOMBINACIJA = PERIODI_CHI[0] * PERIODI_CHI[1]
assert len(rezultati) == KOMBINACIJA == 1271
rang_lista = sorted(rezultati, key=rezultati.get, reverse=True)
prosek = sum(rezultati.values()) / KOMBINACIJA
print(f"Isprobanih kombinacija: {KOMBINACIJA} (= 41 x 31), na {SLOVA_ZA_1_PLUS_2} slova, za {sekunde:.2f} sekundi")
print("Prve tri:", [(k, round(rezultati[k], 3)) for k in rang_lista[:3]], f"  prosek: {prosek:.3f}")
assert rang_lista[0] == (0, 0)          # pravi položaj (točkovi kreću od nule)
assert rezultati[rang_lista[0]] > rezultati[rang_lista[1]] + 0.05
'''),
    md("""
Pravi položaj `(0, 0)` izranja usred 1271. Sa običnim tekstom, bez udvojenih slova, prednost skoro nestaje (razlika na zbiru dve Δ teksta je oko 50%), i zato je snaga napada zavisila od načina na koji su poruke pisane:
"""),
    code('''
rezultati_obicni = broji_1_plus_2(nasumican_tekst(3, SLOVA_ZA_1_PLUS_2, udvojena=False))
rang_obican = sorted(rezultati_obicni, key=rezultati_obicni.get, reverse=True)
print("Običan tekst: rezultat pravog položaja", round(rezultati_obicni[(0, 0)], 3),
      "- najbolji rezultat", round(rezultati_obicni[rang_obican[0]], 3),
      "- mesto pravog na rang listi:", rang_obican.index((0, 0)) + 1)
'''),
    md("""
**Zašto Colossus.** Isprobali smo samo 1271 slučaj prva dva impulsa, na poruci od 3000 slova, i računaru je trebao delić sekunde. Ali sa **svih deset** chi i psi točkova, i sa dva motorna, i za poruke koje su menjale podešavanje svakog dana, slučajeva su milioni, a svaki se broji na hiljadama slova. Rukom ili relejima bilo je prespor: Colossus je to radio sa **elektronskim cevima**, čitajući šifrovanu traku brzinom od 5000 znakova u sekundi, i štampao samo najbolje rezultate. Nije bio pametniji: bio je **brz u brojanju**.

Da stekneš predstavu o ručnom radu: brojanje samo jednog slučaja na 3000 slova, jedno slovo u sekundi, trajalo bi oko 50 minuta. Za 1271 slučaj to je više od 44 dana (račun je ispod).
"""),
    code('''
SEKUNDI_PO_SLOVU_RUKOM = 1              # pretpostavka: jedno slovo u sekundi (velikodušna)
sekundi_rukom = KOMBINACIJA * SLOVA_ZA_1_PLUS_2 * SEKUNDI_PO_SLOVU_RUKOM
print(f"Rukom: {sekundi_rukom / 3600:.0f} sati, to jest {sekundi_rukom / 86400:.1f} dana rada bez pauze")
print(f"Naš program: {sekunde:.2f} sekundi ({sekundi_rukom / sekunde:,.0f} puta brže)".replace(",", "."))
assert KOMBINACIJA * SLOVA_ZA_1_PLUS_2 == 3_813_000
'''),
    md(f"""
## 6. Zadaci

Podaci ispod su **novi**: nisu oni iz zagonetke u [članku]({ART}).

### Zadatak 1: dešifruj XOR-om

Šifrovana poruka (sedam slova) je `{EX1_CIPHER_LETTERS}`. Ključ, sedam slova u istom kodu, je `{EX1_KEY}`. To je grad u Srbiji. Koristi funkcije iz odeljka 1.
"""),
    code(f'''
SIFRAT_ZAD1 = "{EX1_CIPHER_LETTERS}"
KLJUC_ZAD1 = "{EX1_KEY}"

# Ovde napiši dešifrovanje (savet: xor_tekstova, u_bitove, u_tekst)
moj_odgovor = ""

print("Tačno!" if moj_odgovor == u_tekst(xor_tekstova(u_bitove(SIFRAT_ZAD1), u_bitove(KLJUC_ZAD1))) else "Još ne: pokušaj ponovo.")
'''),
    md(f"""
### Zadatak 2: nađi period i pročitaj klinove

Traka od **{len(EX2_BITS)} znakova** koju proizvodi igračka: **jedan** chi točak sa određenim brojem klinova, plus smetnja drugog točka koji napreduje samo ponekad, kao psi. Zato se kolone poklapaju **skoro** uvek, ne uvek. Funkcijama iz odeljka 4 nađi:

a) period (**najmanju** širinu na kojoj se kolone poravnavaju);
b) raspored klinova točka: za svaku kolonu, znak koji pobeđuje.
"""),
    code(f'''
TRAKA_ZAD2 = "{EX2_BITS}"
bitovi_zad2 = [1 if c == KRSTIC else 0 for c in TRAKA_ZAD2]

# Savet: izračunaj udeo_vecine(bitovi_zad2, w) i slaganje_na_rastojanju(bitovi_zad2, w) za w od 2 do 40
# i pogledaj grafikon, ili ispiši redove kao u odeljku 4.
moj_period = None                        # ovde upiši širinu koju si našao
moj_raspored = ""                        # klinovi točka, na primer "x...x." (x = krstić, . = tačka)

print("Period tačan!" if moj_period == {EX2_P} else "Period: još ne.")
print("Klinovi tačni!" if moj_raspored == "{EX2_PATTERN}" else "Klinovi: još ne.")
'''),
    md("""
### Zadatak 3: šta ako su psi klinovi uravnoteženi?

Ponovi eksperiment iz odeljka 4 sa `ver_krstica_psi=0.5` (jednako klinova sa krstićem i sa tačkom) i vidi da li vrh na 41 ostaje. Probaj više vrednosti `SEME_TOKA` (1, 2, 3...). Šta zaključuješ o grešci Nemaca koju je Tat iskoristio?
"""),
    code('''
# Zadatak 3: uravnoteženi psi klinovi
VER_PSI_PROBA = 0.5                     # promeni ovu vrednost (na primer 0.15 ili 0.5) i ponovo pokreni
for seme in (1, 2, 3):
    tockovi_proba = napravi_tockove(seme, ver_krstica_psi=VER_PSI_PROBA)
    bitovi_proba = [g[0] for g in tok_kljuca(tockovi_proba, DUZINA_KLJUCA)]
    sl = {w: slaganje_na_rastojanju(bitovi_proba, w) for w in SIRINE}
    prvi = max(sl, key=sl.get)
    print(f"seme {seme}: širina sa najviše slaganja {prvi}, slaganje na 41 = {sl[41]:.3f}, na {prvi} = {sl[prvi]:.3f}")
'''),
    md(f"""
## 7. Rešenja zadataka 1, 2 i 3

**Spoiler.** Otvori tek na kraju.

<details>
<summary>Rešenja (otvori tek na kraju)</summary>

Zadatak 1: grad je Beograd; sa ključem `{EX1_KEY}` dešifrovanje je zbir, slovo po slovo. Ćelija ispod to računa.
Zadatak 2: ćelija računa period i klinove sa trake i poredi ih sa pravim.
Zadatak 3: sa uravnoteženim psi klinovima vrh na 41 obično **nestaje** ili ostaje slab (zavisno od semena). Ako je psi uravnotežen, njegova smetnja je jaka koliko i signal chi točka, a na rastojanju 41 slaganje ostaje blizu 0,5; neravnoteža psi klinova (previše nizova istih znakova) ostavlja ostatak. Tat ju je naveo kao jednu od dve nemačke greške, a druga je dubina dve poruke.
</details>
"""),
    code(f'''
# Rešenje 1
print("Zadatak 1:", u_tekst(xor_tekstova(u_bitove(SIFRAT_ZAD1), u_bitove(KLJUC_ZAD1))))
assert u_tekst(xor_tekstova(u_bitove(SIFRAT_ZAD1), u_bitove(KLJUC_ZAD1))) == "{EX1_PLAIN}"

# Rešenje 2: (najmanja) širina sa najvišim udelom većine, pa pobednički znak po koloni
udeli_zad2 = {{w: udeo_vecine(bitovi_zad2, w) for w in range(2, 41)}}
maksimum = max(udeli_zad2.values())
# period je najmanja širina koja stiže blizu maksimuma (umnošci ga dostižu jednako)
period_zad2 = min(w for w, q in udeli_zad2.items() if q >= maksimum - 0.02)
kolone_zad2 = [bitovi_zad2[c::period_zad2] for c in range(period_zad2)]
raspored_zad2 = "".join(KRSTIC if 2 * sum(kol) > len(kol) else TACKA for kol in kolone_zad2)
print("Zadatak 2: period", period_zad2, "klinovi", raspored_zad2)
assert period_zad2 == {EX2_P}
assert raspored_zad2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Za dalje

- Priča o Lorenzu, o Tatu i o Colossusu, i zagonetka koju treba rešiti rukom nalaze se u **[članku osmog dela]({ART})**.
- Sve nastavke serijala nalaziš na **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod licencom MIT, tekstovi CC BY 4.0. Periodi dvanaest točkova i pravila kretanja su oni Lorenzove mašine SZ42 koje je opisao Tat; klinovi i poruke u ovoj svesci su izmišljeni i izabrani da efekti budu vidljivi.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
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
