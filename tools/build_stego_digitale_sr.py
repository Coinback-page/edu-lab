"""Build the Serbian (Latin script, ekavian) notebook for 'Kriptografija, deveti deo' (digitalna steganografija, najmanje značajan bit).

Usage: python tools/build_stego_digitale_sr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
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
OUT = ROOT / "sr/kriptografija/09-digitalna-steganografija-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/rs/blog/edu/kriptografija-deveti-deo/?{UTM}"
SERIES = f"https://coinback.page/rs/blog/edu/?{UTM}"

# Provera aritmetike iz teksta na nivou graditelja (sveska je ponovo proverava pri izvršavanju).
assert 1024 * 768 * 3 == 2_359_296 and 2_359_296 // 8 == 294_912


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
# Digitalna steganografija u Pythonu: sakrivanje bitova u najmanje značajnom bitu

Ovo je laboratorija uz **[deveti deo serijala o kriptografiji]({ART})** na CoinBack Edu.
U članku su tehnika, zagonetka koju treba rešiti rukom i kratka istorija skrovišta (od nevidljivog mastila do mikrotačke): **prvo reši zagonetku tamo**, ovde nema njenog rešenja. U ovoj svesci su drugi podaci i druge reči.

U drugom delu već smo sakrili poruku u boje slike. Ovde idemo dublje, u devet koraka:

1. **piksel je broj**;
2. broj zapisan u **8 bitova** i težina svakog bita;
3. **osam ravni bitova** slike;
4. **kapacitet**: koliko može da se sakrije u sliku, sa računom;
5. crtanje jedne **reči** u poslednjoj ravni: vizuelni napad;
6. sakrivanje **rasutog teksta** pomoću ključa;
7. **brojanje parova vrednosti**, jednostavan statistički test;
8. **šta ga kvari**: zaokruživanje, zamućenje, JPEG;
9. tri **vežbe** za tebe.

Da izvršiš ćeliju, klikni na nju i pritisni **Shift + Enter**. Ćelije izvršavaj redom. Možeš da menjaš bilo koji red, ništa ne možeš da pokvariš.
"""),
    md("""
## 1. Piksel je broj

Digitalna fotografija je mreža kvadratića, **piksela**. Na slici u nijansama sive svaki piksel je **jedan broj od 0 do 255**: 0 je crno, 255 je belo, između su sve sive. Na slici u boji svaki piksel ima tri broja: jedan za crveno, jedan za zeleno i jedan za plavo (RGB).

Da bismo imali šta da gledamo, napravićemo mali pejzaž sa nebom, dva brda i suncem. To nije prava fotografija: crta ga formula, uz malo slučajnog **zrna**, kakvo daje senzor fotoaparata. Generator slučajnih brojeva ima stalno **seme** (*seed*), pa uvek dobijaš isti pejzaž.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

SIRINA, VISINA = 120, 80         # dimenzije pejzaža, u pikselima
SEME_PEJZAZA = 2024              # seme određuje "zrno": isto seme, ista slika
SIGMA_ZRNA = 2.0                 # jačina zrna (koliko nivoa sive vredi smetnja senzora)
CRNA, BELA = 0, 255              # dva kraja skale sive
NIVO_SUNCA = 250                 # svetlosiva boja sunca


# Pejzaž: (širina, visina, seme, sigma) -> numpy matrica celih brojeva 0..255 (uint8)
def pejzaz(sirina, visina, seme, sigma=SIGMA_ZRNA):
    rng = np.random.default_rng(seme)                      # ponovljiv generator slučajnih brojeva
    y, x = np.mgrid[0:visina, 0:sirina]                    # y = broj reda, x = broj kolone svakog piksela
    nebo = 200 - 90 * (y / visina)                         # nebo je tamnije kako se spuštamo ka horizontu
    # linija brda: dva sinusna talasa zbrojena (jedan spor, jedan brži)
    brda = (visina * 0.6 + visina * 0.10 * np.sin(x / sirina * 2 * np.pi * 1.5)
            + visina * 0.06 * np.sin(x / sirina * 2 * np.pi * 4 + 1))
    zemlja = 60 + 80 * (y - brda) / visina                 # zemlja je svetlija kako idemo ka dnu
    slika = np.where(y < brda, nebo, zemlja)               # iznad linije nebo, ispod zemlja
    sunce = (x - 0.72 * sirina) ** 2 + (y - 0.25 * visina) ** 2 < (0.10 * visina) ** 2   # krug
    slika = np.where(sunce, NIVO_SUNCA, slika)
    slika = slika + rng.normal(0, sigma, slika.shape)      # zrno: Gausov šum jačine sigma
    # zaokružimo na cele brojeve i zadržimo vrednosti u opsegu 0..255 (uint8 = ceo broj od 8 bitova bez znaka)
    return np.clip(np.rint(slika), CRNA, BELA).astype(np.uint8)


slika = pejzaz(SIRINA, VISINA, SEME_PEJZAZA)
print("oblik (redovi, kolone):", slika.shape, " tip:", slika.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(slika, cmap="gray", vmin=CRNA, vmax=BELA)    # vmin/vmax: 0 = crno i 255 = belo, bez razvlačenja kontrasta
plt.title("Pejzaž: mreža brojeva")
plt.axis("off")
plt.show()

# Jedan ugao mreže: prvih 6 redova i 10 kolona. To su brojevi i ništa više.
print(slika[:6, :10])   # [:6, :10] = od reda 0 do 5, od kolone 0 do 9
'''),
    md("""
To je cela slika: **brojevi**. Ništa više. Promena jednog broja za 1 (sa 143 na 144, recimo) menja sivu tog piksela za 1 deo od 255.
"""),
    md("""
## 2. Broj u 8 bitova

Računar svaki broj od 0 do 255 zapisuje sa **8 bitova**, to jest osam cifara koje vrede 0 ili 1. Svaka pozicija ima **težinu**, kao decimalne cifre (jedinice, desetice, stotine), samo u stepenima dvojke: sleva udesno **128, 64, 32, 16, 8, 4, 2, 1**. Broj je zbir težina bitova koji su upaljeni.

Primer: `11001000` = 128 + 64 + 8 = **200**.

Poslednji bit, onaj desno, ima težinu 1: to je **najmanje značajan bit** (na engleskom *least significant bit*, LSB). Njegova promena pomera broj za 1, nikad više. Promena prvog bita (levo) pomera ga za 128.
"""),
    code('''
N_BITOVA = 8                                     # bitova u svakom broju (vrednost od 0 do 255)
# Težine: 1 << k znači "jedinica pomerena ulevo za k mesta" = 2 na k. Za k od 7 do 0 -> 128, 64, ... 1.
TEZINE = [1 << k for k in range(N_BITOVA - 1, -1, -1)]
NAJMANJE_ZNACAJAN_BIT = 0                        # ravan/pozicija 0 je poslednji bit, onaj sa težinom 1
print("težine:", TEZINE)


# U binarno: broj 0..255 -> niz od 8 cifara 0/1
def u_binarno(vrednost):
    return format(vrednost, "08b")               # "08b" = binarno, dopunjeno nulama sleva do 8 cifara


# Jedan bit: (broj, pozicija) -> 0 ili 1, pri čemu je pozicija 0 poslednji bit, a 7 prvi
def bit_od(vrednost, pozicija):
    # >> pomera bitove udesno za "pozicija" mesta; & 1 zadržava samo poslednji preostali bit
    return (vrednost >> pozicija) & 1


# Krajevi skale i par 200 / 201
for v in (0, 255, 200, 201):
    # zip spaja svaku težinu sa njenim bitom; zbir težina*bit vraća broj
    obnovljen = sum(tezina * bit for tezina, bit in zip(TEZINE, map(int, u_binarno(v))))
    print(f"{v:3d} = {u_binarno(v)}   (zbir težina upaljenih bitova: {obnovljen})")
    assert obnovljen == v

assert u_binarno(200) == "11001000" and u_binarno(201) == "11001001"
# 200 i 201 se razlikuju samo u poslednjem bitu: siva se menja za 1 od 255, manje od 0,4%
print("razlika 200 -> 201:", 201 - 200, "od", BELA, f"= {100 * 1 / BELA:.2f}%")
print("poslednji bit broja 200:", bit_od(200, 0), "  broja 201:", bit_od(201, 0))
print("prvi bit broja 200:", bit_od(200, 7), "  broja 72:", bit_od(72, 7), "  (72 = 01001000 je 200 bez bita od 128)")
'''),
    md("""
## 3. Osam ravni bitova

Ako iz cele slike uzmemo **samo bit broj 7** (prvi, onaj od 128), dobijamo novu sliku sastavljenu samo od nula i jedinica: **ravan bitova 7**. Zatim ravan 6, i tako do ravni 0, koja skuplja poslednje bitove svih piksela.

Visoke ravni nose oblik slike; poslednja nosi samo najsitniju smetnju. Pogledajmo svih osam.
"""),
    code('''
N_REDOVA_MREZE, N_KOLONA_MREZE = 2, 4            # 8 ravni u mreži 2 x 4


# Ravan bitova: (slika, pozicija bita) -> matrica samo od 0 i 1 istog oblika
def ravan(slika_, pozicija):
    return (slika_ >> pozicija) & 1              # >> dovodi traženi bit na kraj, & 1 odbacuje sve ostale


fig, ose = plt.subplots(N_REDOVA_MREZE, N_KOLONA_MREZE, figsize=(11, 5))
# ose.ravel() slaže 2x4 grafika u niz; ravni idu od 7 (najvažnije) do 0
for osa, pozicija in zip(ose.ravel(), range(N_BITOVA - 1, -1, -1)):
    osa.imshow(ravan(slika, pozicija), cmap="gray", vmin=0, vmax=1)
    osa.set_title(f"ravan {pozicija} (težina {1 << pozicija})", fontsize=9)
    osa.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Gore levo ravan 7 već prikazuje pejzaž (svetlo gore, tamno dole). Što idemo niže, slika se sve više gubi. Poslednja ravan, 0, liči na **šum**: crne i bele tačkice bez oblika. Upravo tu ćemo sakrivati poruke: ako ta ravan već liči na šum, njena promena ne ostavlja uočljive tragove.
"""),
    md("""
## 4. Kapacitet: koliko može da se sakrije

Svaki piksel (ili svaka boja piksela) ima poslednji bit koji možemo da iskoristimo. Zato je kapacitet lako izračunati:

**raspoloživi bitovi = širina × visina × kanali × bitova po kanalu**

**Kanala** ima 1 za sivu i 3 za RGB boju. Kad podelimo sa 8, dobijamo **bajtove**; jedno jednostavno slovo (bez kvačica) zauzima 1 bajt. Slova sa kvačicama (č, ć, š, ž, đ) u UTF-8 zauzimaju po 2 bajta.
"""),
    code('''
BITOVA_U_BAJTU = 8
KANALA_SIVA, KANALA_RGB = 1, 3


# Kapacitet: (širina, visina, kanali, bitova po kanalu) -> broj bitova koji mogu da se sakriju
def kapacitet(sirina, visina, kanali, bitova_po_kanalu=1):
    return sirina * visina * kanali * bitova_po_kanalu


# Račun napisan ručno, za sliku 1024 x 768 u boji, koju u članku iz 1998. koriste i Džonson i Jajodija
bitova_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} piksela;  x 3 kanala = {bitova_1024:,} bitova;  / 8 = {bitova_1024 // BITOVA_U_BAJTU:,} bajtova".replace(",", "."))
assert kapacitet(1024, 768, KANALA_RGB) == 2_359_296
assert kapacitet(1024, 768, KANALA_RGB) // BITOVA_U_BAJTU == 294_912

# Tabela za nekoliko dimenzija
DIMENZIJE = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'dimenzije':>12} {'kanala':>7} {'bitova':>12} {'znakova':>11}")
for sirina, visina in DIMENZIJE:
    for kanala in (KANALA_SIVA, KANALA_RGB):
        bitova = kapacitet(sirina, visina, kanala)
        # // je celobrojno deljenje: koliko celih bajtova staje u "bitova" bitova
        print(f"{sirina:>6} x {visina:<4} {kanala:>7} {bitova:>12,} {bitova // BITOVA_U_BAJTU:>11,}".replace(",", "."))

# Sa 2 bita po kanalu kapacitet se udvostručuje, ali se vrednosti menjaju do 3 (dva bita vrede 2 i 1)
print()
print("1024 x 768 RGB, 1 bit po kanalu:", kapacitet(1024, 768, KANALA_RGB, 1) // BITOVA_U_BAJTU, "bajtova")
print("1024 x 768 RGB, 2 bita po kanalu:", kapacitet(1024, 768, KANALA_RGB, 2) // BITOVA_U_BAJTU, "bajtova (ali se vrednosti menjaju do 3)")
'''),
    md("""
Stranica teksta od oko 2000 znakova staje u malu sliku; u sliku sa 294.912 raspoloživih bajtova stalo bi oko 147 takvih stranica. Cena je to što **svaki sakriveni bit (možda) menja jedan broj**: ako popunimo ceo kapacitet, menjamo otprilike polovinu vrednosti, a statistika slike se menja (videćemo u tački 7).
"""),
    md("""
## 5. Crtanje reči u poslednjoj ravni

Prvi eksperiment: umesto teksta sakrivamo **crtež**. Napisaćemo reč **MORE** kao bitmapu (sliku od nula i jedinica) i upisati je, piksel po piksel, u poslednji bit slike. Da bismo nacrtali slova, treba nam **font u matrici 5×7**: svako slovo je mreža od 5 kolona i 7 redova, `#` = bit 1, `.` = bit 0.

Da promenimo poslednji bit koristićemo dve operacije nad bitovima:
- `vrednost & 0b11111110` **gasi** poslednji bit i ostavlja netaknutih ostalih sedam (*maska*);
- `... | bit` zatim **pali** poslednji bit ako je `bit` jednak 1 (`|` je OR).
"""),
    code('''
SKALA = 3                                        # svaki kvadratić slova postaje blok od 3 x 3 piksela
RAZMAK_KOLONA = 1                                # prazne kolone između slova (pre skaliranja)
MASKA_VISOKIH = 0b11111110                       # zadržava sedam visokih bitova i gasi poslednji
RECI = "MORE"                                    # reč koju crtamo

# Font 5 x 7: jedan red teksta za svaki red slova
FONT = {
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
}


# Reč u bitmapu: (reč, širina, visina, skala) -> 0/1 matrica oblika slike, reč u sredini
def rec_u_bitmapu(rec, sirina, visina, skala=SKALA):
    redova_fonta = 7
    # za svaki red fonta lepimo redove svih slova, razdvojene praznim kolonama
    redovi = []
    for r in range(redova_fonta):
        red = ("." * RAZMAK_KOLONA).join(FONT[slovo][r] for slovo in rec)
        redovi.append([1 if c == "#" else 0 for c in red])   # lista 0/1: # postaje 1, . postaje 0
    mala = np.array(redovi, dtype=np.uint8)
    velika = np.kron(mala, np.ones((skala, skala), dtype=np.uint8))   # kron uvećava: svaki bit postaje blok skala x skala
    mapa = np.zeros((visina, sirina), dtype=np.uint8)                 # pozadina od nula veličine slike
    r0 = (visina - velika.shape[0]) // 2                              # // = celobrojno deljenje: početni red za centriranje
    c0 = (sirina - velika.shape[1]) // 2
    mapa[r0:r0 + velika.shape[0], c0:c0 + velika.shape[1]] = velika   # lepimo reč u sredinu
    return mapa


# Upis u ravan 0: (slika, matrica bitova) -> nova slika kojoj je poslednji bit svakog piksela zamenjen
def upisi_ravan_0(slika_, bitovi):
    return (slika_ & MASKA_VISOKIH) | bitovi     # & gasi poslednji bit, | stavlja novi


mapa_reci = rec_u_bitmapu(RECI, SIRINA, VISINA)
slika_more = upisi_ravan_0(slika, mapa_reci)

# Koliko se slika promenila? Pretvaramo u int16 da bismo mogli da oduzimamo bez "obrtanja" ispod nule (uint8 nema znak)
razlika = np.abs(slika_more.astype(np.int16) - slika.astype(np.int16))
print("najveća razlika:", razlika.max(), "  promenjenih piksela:", int((razlika > 0).sum()), "od", slika.size)
assert razlika.max() <= 1                       # promenjen jedan bit = najviše 1 nivo sive

fig, ose = plt.subplots(1, 3, figsize=(12, 3.4))
ose[0].imshow(slika, cmap="gray", vmin=CRNA, vmax=BELA); ose[0].set_title("original")
ose[1].imshow(slika_more, cmap="gray", vmin=CRNA, vmax=BELA); ose[1].set_title("sa sakrivenom rečju")
ose[2].imshow(ravan(slika_more, NAJMANJE_ZNACAJAN_BIT), cmap="gray", vmin=0, vmax=1); ose[2].set_title("ravan 0 nove slike")
for osa in ose:
    osa.axis("off")
plt.tight_layout()
plt.show()
# čitanje: ravan 0 nove slike je tačno bitmapa koju smo upisali
assert np.array_equal(ravan(slika_more, NAJMANJE_ZNACAJAN_BIT), mapa_reci)
'''),
    md("""
Golim okom prve dve slike su iste (najveća razlika je 1 od 255), ali **ravan 0** prikazuje reč. To je **vizuelni napad**: onome ko sumnja dovoljno je da pogleda poslednju ravan. Ovde se reč vidi zato što smo celu ravan popunili **uređenim** nulama i jedinicama; prava poruka, sa rasutim bitovima nasumičnog izgleda, ne bi se ovako videla. To radimo u tački 6.
"""),
    md("""
## 6. Skriveni tekst, sa rasutim bitovima

U drugom delu bitovi poruke išli su u prve piksele, jedan za drugim. Ovde radimo drugačije: bitovi idu na **rasuta** mesta, nasumičnim redosledom koji zavisi od **ključa** (jednog broja). Ko nema ključ, ne zna gde da gleda, a ravan 0 više ne pokazuje oblike.

Poruci prethodi **zaglavlje** od 16 bitova sa njenom dužinom u bajtovima, da bi čitalac znao gde da stane. Onaj ko piše i onaj ko čita prave **istu permutaciju** (isti nasumični redosled) pomoću istog semena.
"""),
    code('''
BITOVA_ZAGLAVLJA = 16                            # 16 bitova za dužinu teksta (do 65535 bajtova)
KLJUC = 31415                                    # tajno seme: isto seme, ista permutacija
PORUKA = "Svetionik se pali u devet sati."       # probna poruka (nije rešenje nijedne zagonetke)


# Od teksta do bitova: niz znakova -> lista 0/1 (UTF-8, 8 bitova po bajtu, najteži bit prvi)
def tekst_u_bitove(tekst):
    podaci = tekst.encode("utf-8")               # niz znakova -> bajtovi
    return [(bajt >> k) & 1 for bajt in podaci for k in range(N_BITOVA - 1, -1, -1)]   # za svaki bajt, njegovih 8 bitova sleva udesno


# Od bitova do teksta: lista 0/1 -> niz znakova (obrnuta operacija)
def bitovi_u_tekst(bitovi):
    # svaka grupa od 8 bitova postaje bajt: i-ti bit vredi 2 na (7 - i), pa se sabira b << (7 - i)
    podaci = bytes(sum(b << (N_BITOVA - 1 - i) for i, b in enumerate(bitovi[n:n + N_BITOVA])) for n in range(0, len(bitovi), N_BITOVA))
    return podaci.decode("utf-8", errors="replace")   # "replace": ako bajtovi nisu važeći tekst, na njihovo mesto dolazi simbol ?


# Redosled piksela: (koliko piksela, ključ) -> nasumična permutacija indeksa 0..n-1, ista za onoga ko piše i onoga ko čita
def redosled_piksela(n_piksela, kljuc):
    return np.random.default_rng(kljuc).permutation(n_piksela)


# Sakrij: (slika, tekst, ključ) -> nova slika sa zaglavljem i tekstom rasutim po poslednjem bitu
def sakrij_rasuto(slika_, tekst, kljuc):
    bajtova_teksta = len(tekst.encode("utf-8"))
    bitovi = [(bajtova_teksta >> k) & 1 for k in range(BITOVA_ZAGLAVLJA - 1, -1, -1)] + tekst_u_bitove(tekst)   # dužina + tekst
    ravna = slika_.ravel().copy()                # ravel: matrica postaje jedan niz piksela; copy: ne diramo original
    assert len(bitovi) <= ravna.size, "poruka je predugačka za ovu sliku"
    mesta = redosled_piksela(ravna.size, kljuc)[:len(bitovi)]     # prvih len(bitovi) mesta nasumičnog redosleda
    ravna[mesta] = (ravna[mesta] & MASKA_VISOKIH) | np.array(bitovi, dtype=np.uint8)   # ista maska kao ranije, ali samo na tim mestima
    return ravna.reshape(slika_.shape)


# Pročitaj: (slika, ključ) -> tekst pročitan na istim mestima
def procitaj_rasuto(slika_, kljuc):
    ravna = slika_.ravel()
    mesta = redosled_piksela(ravna.size, kljuc)
    poslednji = (ravna[mesta] & 1).tolist()      # & 1 zadržava samo poslednji bit svakog piksela, redosledom ključa
    bajtova_teksta = sum(b << (BITOVA_ZAGLAVLJA - 1 - i) for i, b in enumerate(poslednji[:BITOVA_ZAGLAVLJA]))   # sklapam 16 bitova
    kraj = BITOVA_ZAGLAVLJA + bajtova_teksta * N_BITOVA
    if kraj > len(poslednji):
        return "(zaglavlje nema smisla: da li je ključ pogrešan?)"
    return bitovi_u_tekst(poslednji[BITOVA_ZAGLAVLJA:kraj])


slika_rasuta = sakrij_rasuto(slika, PORUKA, KLJUC)
procitano = procitaj_rasuto(slika_rasuta, KLJUC)
print("pročitano sa pravim ključem:", repr(procitano))
assert procitano == PORUKA
print("pročitano sa pogrešnim ključem:", repr(procitaj_rasuto(slika_rasuta, KLJUC + 1))[:70])

razl = np.abs(slika_rasuta.astype(np.int16) - slika.astype(np.int16))
print("najveća razlika:", razl.max(), " promenjenih piksela:", int((razl > 0).sum()), "od", slika.size)
assert razl.max() <= 1

fig, ose = plt.subplots(1, 2, figsize=(9, 3.4))
ose[0].imshow(ravan(slika, NAJMANJE_ZNACAJAN_BIT), cmap="gray", vmin=0, vmax=1); ose[0].set_title("ravan 0 originala")
ose[1].imshow(ravan(slika_rasuta, NAJMANJE_ZNACAJAN_BIT), cmap="gray", vmin=0, vmax=1); ose[1].set_title("ravan 0 sa porukom")
for osa in ose:
    osa.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Obe ravni 0 liče na šum: golim okom ne može da se razlikuje koja sadrži poruku. A ko čita sa pogrešnim ključem, nalazi samo besmislene znakove. Pažnja ipak: **dobro sakriti od pogleda ne znači sakriti od računanja**. To vidimo sada.
"""),
    md("""
## 7. Parovi vrednosti: jednostavan statistički test

Godine 1999. **Andreas Vestfeld i Andreas Pficman** (*Attacks on Steganographic Systems*) opisali su statistički napad na najmanje značajan bit. Ideja polazi od jedne činjenice: promena poslednjeg bita pomera vrednost **unutar jednog para**, `2k` ↔ `2k+1` (na primer 100 ↔ 101, nikad 101 ↔ 102). Ugrađivanje dakle meša dva broja para, i ako su sakriveni bitovi nasumični (50% nula, 50% jedinica), na kraju se **dve vrednosti svakog para pojavljuju skoro isti broj puta**.

Netaknuta fotografija, naprotiv, često ima neuravnotežene parove. Test prebroji koliko piksela ima svaku vrednost i poredi dva člana svakog para.

**Šta meri hi-kvadrat (χ²) koji računamo.** Za svaki par sa *a* piksela vrednosti `2k` i *b* piksela vrednosti `2k+1`, član `(a − b)² / (a + b)` je mali ako su dva brojanja skoro jednaka, a veliki ako se mnogo razlikuju. Saberemo članove i podelimo brojem parova: to je **ocena**. Kad su parovi jednaki "slučajno", ocena je blizu **1**; mnogo iznad 1 znači jasno neuravnotežene parove, kao na izmenjenoj slici ovakve vrste.

Za testove nam treba veća slika (320 × 240) u kojoj se pojavljuju sve vrednosti. Koristimo dve verzije: **glatku** i **dorađenu** (potamnjenu faktorom 0,62 i zaokruženu, kao kad se fotografija doradi: brojanja vrednosti postaju neujednačena).
"""),
    code('''
SIRINA_VELIKA, VISINA_VELIKA = 320, 240          # veća slika: treba mnogo piksela za stabilnu statistiku
SIGMA_VELIKA = 3.0                               # više zrna, da se pojave sve vrednosti
FAKTOR_TAMNO = 0.62                              # "dorada": svaka vrednost se množi sa 0,62 i zaokružuje
PRAG_BROJANJA = 10                               # preskačemo parove sa manje od 10 piksela ukupno (premala brojanja)
SEME_SLUCAJNO = 99                               # seme nasumičnih bitova koje sakrivamo
UDELI = (0.0, 0.25, 0.5, 1.0)                    # koji deo piksela koristimo za skrivene bitove: 0%, 25%, 50%, 100%

osnova_glatka = pejzaz(SIRINA_VELIKA, VISINA_VELIKA, 5, sigma=SIGMA_VELIKA)
# dorada: množim, zaokružujem (rint), držim u 0..255 i vraćam na uint8
osnova_dorada = np.clip(np.rint(osnova_glatka.astype(float) * FAKTOR_TAMNO), CRNA, BELA).astype(np.uint8)


# Brojanja: slika -> vektor od 256 brojeva, koliko piksela ima svaku vrednost 0..255
def brojanja(slika_):
    return np.bincount(slika_.ravel(), minlength=BELA + 1)


# Ocena parova: slika -> hi-kvadrat podeljen brojem korišćenih parova (oko 1 = parovi jednaki slučajno)
def ocena_parova(slika_):
    h = brojanja(slika_).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = brojanja vrednosti 0,2,4,... ; h[1::2] = brojanja vrednosti 1,3,5,...
    ukupno = a + b
    upotrebljivi = ukupno >= PRAG_BROJANJA       # samo parovi sa dovoljno piksela
    clanovi = (a - b) ** 2 / np.where(upotrebljivi, ukupno, 1)   # np.where izbegava deljenje nulom u odbačenim parovima
    return clanovi[upotrebljivi].sum() / upotrebljivi.sum()


# Nasumično ugrađivanje: (slika, udeo korišćenih piksela, seme) -> slika sa nasumičnim bitovima u poslednjem bitu tog udela piksela
def zalepi_nasumicne_bitove(slika_, udeo, seme):
    rng = np.random.default_rng(seme)
    ravna = slika_.ravel().copy()
    n = int(udeo * ravna.size)                   # koliko piksela menjamo
    mesta = rng.permutation(ravna.size)[:n]      # n nasumičnih mesta
    ravna[mesta] = (ravna[mesta] & MASKA_VISOKIH) | rng.integers(0, 2, n).astype(np.uint8)   # nasumični bitovi 0/1
    return ravna.reshape(slika_.shape)


print(f"{'iskorišćeni udeo':>17} {'glatka':>8} {'dorađena':>10}")
for udeo in UDELI:
    o_glatka = ocena_parova(zalepi_nasumicne_bitove(osnova_glatka, udeo, SEME_SLUCAJNO))
    o_dorada = ocena_parova(zalepi_nasumicne_bitove(osnova_dorada, udeo, SEME_SLUCAJNO))
    print(f"{udeo:>16.0%} {o_glatka:>8.2f} {o_dorada:>10.2f}")

# Histogram nekoliko parova, pre i posle ugrađivanja od 100% (dorađena slika)
stego_100 = zalepi_nasumicne_bitove(osnova_dorada, 1.0, SEME_SLUCAJNO)
PRVA_VREDNOST, N_PRIKAZANIH_PAROVA = 60, 6       # prikazujemo vrednosti 60..71, to jest šest parova
vrednosti = np.arange(PRVA_VREDNOST, PRVA_VREDNOST + 2 * N_PRIKAZANIH_PAROVA)
fig, ose = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for osa, slika_h, naslov in ((ose[0], osnova_dorada, "pre"), (ose[1], stego_100, "posle (100% nasumičnih bitova)")):
    h = brojanja(slika_h)[vrednosti]
    boje = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in vrednosti]   # % 2: ostatak pri deljenju sa 2, 0 = paran (plavo), 1 = neparan (narandžasto)
    osa.bar(vrednosti, h, color=boje)
    osa.set_title(f"{naslov}: parni (plavo) i neparni (narandžasto)")
    osa.set_xticks(vrednosti)
plt.tight_layout()
plt.show()

assert ocena_parova(osnova_dorada) > 10 * ocena_parova(stego_100)    # razlika je ovde jasna
'''),
    md("""
Na dorađenoj slici **pre** ugrađivanja stubići svakog para vrlo se razlikuju; **posle** dve boje svakog para postaju skoro iste, a ocena pada ka 1, postepeno kako raste udeo. Na glatkoj slici ocena kreće niže i manje pada.

Šta **nismo** dokazali:
- ovo je **jednostavan** test, da se shvati ideja. Ako polazna slika već ima skoro jednake parove, ili ako se sakriva malo (mali udeo), ocena nije dovoljna;
- sama ocena ne kaže "ima poruke", kaže samo "ova slika ima statistiku koja podseća na sliku sa nasumičnim bitovima unutra";
- prava otkrivanja, nastala posle članka iz 1999, **rafiniranija su** i rade i sa kratkim porukama. Svrha ove ćelije je da pokaže da sakrivanje u poslednji bit **menja statistiku**, iako oko ne vidi ništa.
"""),
    md("""
## 8. Šta kvari poruku

Na PNG slici svaka vrednost ostaje kakva jeste. Ali mnoge slike na mreži su **JPEG**, format koji smanjuje prostor **odbacivanjem najfinijih detalja**, upravo onih iz poslednjeg bita. Džonson i Jajodija (1998) zato upozoravaju da metode na poslednjem bitu ne podnose kompresiju sa gubitkom. Izmerimo to.

Test: upišemo nasumične bitove u celu ravan 0, zatim sliku podvrgnemo raznim "oštećenjima" i prebrojimo **koliko pročitanih bitova se razlikuje od upisanih**. Da se poruka sačuvala, procenat bi bio 0%. Nasumično izvučen bit greši u 50% slučajeva: ~50% znači da je poruka potpuno izgubljena.
"""),
    code('''
import io
from PIL import Image

KVALITETI_JPEG = (100, 95, 90, 75, 50)           # kvaliteti JPEG-a koje isprobavamo (100 = najbolji)
SEME_PORUKE = 7                                  # seme nasumičnih bitova u testu


# Procenat pogrešnih bitova: (upisani bitovi, pročitana slika) -> % poslednjih bitova različitih od upisanih
def procenat_gresaka(upisani_bitovi, procitana_slika):
    return 100 * float(np.mean((procitana_slika & 1) != upisani_bitovi))   # != poredi piksel po piksel; mean od True/False = udeo različitih


# Oštećenje 1: kvantizacija na umnoške od 4 (svaka vrednost se zaokružuje naniže na najbliži umnožak od 4)
def zaokruzi_na_4(slika_):
    return (slika_ // 4) * 4                     # // = celobrojno deljenje, zatim opet x4: dva poslednja bita postaju 0


# Oštećenje 2: šum +-1 na polovini piksela
def sum_plus_minus_1(slika_, seme=SEME_PORUKE):
    rng = np.random.default_rng(seme)
    korak = rng.integers(-1, 2, slika_.shape) * (rng.random(slika_.shape) < 0.5)   # -1, 0 ili +1, ali samo na polovini piksela
    return np.clip(slika_.astype(np.int16) + korak, CRNA, BELA).astype(np.uint8)


# Oštećenje 3: zamućenje 3 x 3 (svaki piksel postaje prosek sebe i 8 suseda)
def zamuti_3x3(slika_):
    f = np.pad(slika_.astype(float), 1, mode="edge")   # pad: dodaje okvir od 1 piksela kopirajući ivicu
    h, w = slika_.shape
    # zbraja 9 verzija slike pomerenih za -1, 0, +1 vertikalno i horizontalno, pa deli sa 9
    zbir = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(zbir / 9).astype(np.uint8)


# Oštećenje 4: JPEG u memoriji (bez čuvanja fajla): (slika, kvalitet) -> slika posle kompresije i ponovnog otvaranja
def prodji_kroz_jpeg(slika_, kvalitet):
    bafer = io.BytesIO()                         # "fajl" koji živi samo u memoriji
    Image.fromarray(slika_, "L").save(bafer, format="JPEG", quality=kvalitet)   # "L" = siva od 8 bitova
    bafer.seek(0)                                # vraćamo se na početak fajla pre ponovnog čitanja
    return np.array(Image.open(bafer))


# Oštećenje 0, radi poređenja: PNG u memoriji (kompresija bez gubitka)
def prodji_kroz_png(slika_):
    bafer = io.BytesIO()
    Image.fromarray(slika_, "L").save(bafer, format="PNG")
    bafer.seek(0)
    return np.array(Image.open(bafer))


upisani = np.random.default_rng(SEME_PORUKE).integers(0, 2, slika.shape).astype(np.uint8)   # jedan nasumičan bit po pikselu
stego_puna = upisi_ravan_0(slika, upisani)

rezultati = {"PNG (bez gubitka)": procenat_gresaka(upisani, prodji_kroz_png(stego_puna)),
             "zaokruživanje na umnoške od 4": procenat_gresaka(upisani, zaokruzi_na_4(stego_puna)),
             "šum +-1 na polovini piksela": procenat_gresaka(upisani, sum_plus_minus_1(stego_puna)),
             "zamućenje 3x3": procenat_gresaka(upisani, zamuti_3x3(stego_puna))}
for k in KVALITETI_JPEG:
    rezultati[f"JPEG kvalitet {k}"] = procenat_gresaka(upisani, prodji_kroz_jpeg(stego_puna, k))

for naziv, greske in rezultati.items():
    print(f"{naziv:>30}: {greske:5.1f}% pogrešnih bitova")

assert rezultati["PNG (bez gubitka)"] == 0.0                              # PNG čuva sve bitove
assert rezultati["JPEG kvalitet 100"] > 0                                  # ni najbolji kvalitet ne čuva sve bitove
assert all(rezultati[f"JPEG kvalitet {k}"] > 40 for k in KVALITETI_JPEG if k <= 95)   # od kvaliteta 95 naniže poruka je izgubljena

fig, osa = plt.subplots(figsize=(9, 3.6))
osa.barh(list(rezultati.keys())[::-1], list(rezultati.values())[::-1], color="#555555")   # [::-1] obrće redosled, pa je prvi na vrhu
osa.axvline(50, color="#cc3333", linestyle="--")       # 50% = bitovi izvučeni na sreću
osa.set_xlabel("pogrešni bitovi (%)  (crvena linija je 50%: poruka izgubljena)")
plt.tight_layout()
plt.show()
'''),
    md("""
PNG čuva sve (0%). Zaokruživanje, zamućenje ili kompresija sa gubitkom kvare bitove: sa zaokruživanjem na umnoške od 4, zamućenjem i JPEG-om od kvaliteta 95 naniže greška je oko 50%, to jest poruka nestaje; šum od ±1 pogreši oko trećine. Ni JPEG sa kvalitetom 100 nije tačan: na ovoj slici pogrešnih bitova je malo, ali ne nula, a u poruci jedan pogrešan bit može da promeni slovo. Ko hoće poruku koja preživljava ponovnu kompresiju, mora da koristi druge tehnike (koje rade na koeficijentima JPEG-a, ne na pikselima) i da ispravlja greške. Ova laboratorija staje ovde.
"""),
    md("""
## 9. Tri vežbe za tebe

Rešenja nema: nalaziš ih izvršavanjem koda.

**Vežba 1: kapacitet.** Jedna stranica knjige ima oko 2000 znakova bez kvačica. Koliko stranica bi sakrio u sliku 640 × 480 u boji koristeći 1 bit po kanalu? A sa 2 bita? Koristi funkciju `kapacitet`.
"""),
    code('''
# Vežba 1: koliko stranica od 2000 znakova (po 1 bajt) staje u 640 x 480 RGB?
ZNAKOVA_PO_STRANICI = 2000
bitova_za_probu = 1                              # probaj i 2
bajtova_na_raspolaganju = kapacitet(640, 480, KANALA_RGB, bitova_za_probu) // BITOVA_U_BAJTU
print("stranica:", bajtova_na_raspolaganju // ZNAKOVA_PO_STRANICI)
'''),
    md("""
**Vežba 2: druga reč.** `FONT` sadrži samo četiri slova. Dodaj **L** (5 kolona, 7 redova, `#` i `.`) i nacrtaj reč „LOM” (ostala dva slova već postoje) ili neku drugu koja ti se sviđa, definišući slova koja nedostaju. Zatim pogledaj ravan 0.
"""),
    code('''
# Vežba 2: dodaj slova u FONT i promeni MOJA_REC
FONT["L"] = ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]
MOJA_REC = "LOM"                                 # promeni ovu reč (koristi samo slova koja su u FONT-u)
slika_moja = upisi_ravan_0(slika, rec_u_bitmapu(MOJA_REC, SIRINA, VISINA))
plt.figure(figsize=(5, 3.4))
plt.imshow(ravan(slika_moja, NAJMANJE_ZNACAJAN_BIT), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Vežba 3: druga ravan.** Ako bitmapu sakrijemo u ravan 3 umesto u ravan 0, koliko se slika menja (najveća razlika) i od koje tačke oko počinje da vidi reč na površini? Probaj sa ravnima 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Vežba 3: upiši bitmapu u ravan p (ne samo u ravan 0)
PROBNA_RAVAN = 3                                 # promeni od 0 do 7 i ponovo pokreni


# Upis u bilo koju ravan: (slika, bitovi, pozicija) -> slika sa zamenjenim tim bitom
def upisi_u_ravan(slika_, bitovi, pozicija):
    maska = BELA ^ (1 << pozicija)               # ^ = XOR: 255 sa ugašenim samo jednim bitom, onim sa te pozicije
    return (slika_ & maska) | (bitovi << pozicija)   # ugasim taj bit i stavljam novi, pomeren na njegovo mesto


slika_ravan = upisi_u_ravan(slika, mapa_reci, PROBNA_RAVAN)
razlika_ravan = np.abs(slika_ravan.astype(np.int16) - slika.astype(np.int16)).max()
print(f"ravan {PROBNA_RAVAN}: najveća razlika {razlika_ravan}")
plt.figure(figsize=(5, 3.4))
plt.imshow(slika_ravan, cmap="gray", vmin=CRNA, vmax=BELA)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Za dalje

- Tehnika, zagonetka koju treba rešiti rukom i kratka istorija skrovišta (od nevidljivog mastila do mikrotačke) nalaze se u **[članku devetog dela]({ART})**.
- Sve nastavke serijala nalaziš na **[CoinBack Edu]({SERIES})**.

*Tekst i kod: CoinBack Edu. Kod pod licencom MIT, tekstovi CC BY 4.0. Pejzaž generiše formula, a reči i poruke su izmišljene za ovu svesku. Navedeni izvori: N. F. Johnson i S. Jajodia, „Exploring Steganography: Seeing the Unseen”, IEEE Computer, 1998; A. Westfeld i A. Pfitzmann, „Attacks on Steganographic Systems”, Information Hiding, 1999.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT, "cells:", len(cells))

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "--with", "pillow", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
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
