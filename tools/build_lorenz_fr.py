"""Build the French notebook for 'Cryptographie, partie 8' (la machine Lorenz et Colossus) for the edu-lab repo.

Usage: python tools/build_lorenz_fr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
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
OUT = ROOT / "fr/cryptographie/08-machine-lorenz-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/fr/blog/edu/cryptographie-partie-8/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Données des exercices, calculées ici avec des graines fixes (le notebook n'affiche que les résultats).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 comme chez Tutte (impulsion 1 à gauche, x = croix = 1)
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


# Exercice 1 : un nom de ville de six lettres, une clé de six lettres, le chiffré que le lecteur doit déchiffrer
EX1_PLAIN = "NANTES"
EX1_KEY = "KBJTZG"
EX1_CIPHER_SIGNS = [
    "".join("x" if (a ^ b) else "." for a, b in zip(to_bits(p), to_bits(k))) for p, k in zip(EX1_PLAIN, EX1_KEY)
]
EX1_CIPHER_LETTERS = "".join(INV.get(s, "?") for s in EX1_CIPHER_SIGNS)
assert "?" not in EX1_CIPHER_LETTERS, EX1_CIPHER_SIGNS

# Exercice 2 : un ruban jouet. Une roue chi de EX2_P chevilles + un bruit venant d'une roue plus lente qui n'avance que de temps en temps
EX2_P = 17
EX2_ROWS = 14
rng = random.Random(8128)
ex2_chi = [rng.randint(0, 1) for _ in range(EX2_P)]
ex2_noise_wheel = [1 if rng.random() < 0.3 else 0 for _ in range(19)]   # 19 chevilles, 30 % de croix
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
            "language": "fr",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# La machine Lorenz en Python : le Vernam à roues et la méthode en lignes de Tutte

Ceci est le laboratoire de la **[partie 8 de la série sur la cryptographie]({ART})** de CoinBack Edu.
L'article raconte l'histoire de la machine Lorenz (les Britanniques l'appelaient *Tunny*), de William Tutte et de Colossus, et propose l'énigme à résoudre à la main :
**résolvez-la d'abord là-bas**, sa solution n'est pas ici. Dans ce notebook, vous trouverez des exercices nouveaux, avec d'autres données.

La Lorenz, c'est le chiffre de Vernam de la partie 5 avec une seule différence : la clé n'est pas un ruban aléatoire, elle est **produite par une machine** à douze roues. Une clé produite par une machine finit par se répéter, même si c'est après longtemps, et elle a une structure. Tutte la trouva en regardant une seule ligne de points et de croix.

Nous ferons six choses :

1. le **code à 5 bits** des téléscripteurs et le **XOR** ;
2. une petite **machine Lorenz** à douze roues, avec les vraies tailles (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37) ;
3. la **profondeur** : deux messages presque identiques avec la même clé ;
4. la **méthode en lignes** : trouver la période d'une roue en écrivant la clé sur des lignes de largeur différente ;
5. le **comptage « 1+2 »**, pour comprendre pourquoi il fallut une machine (Colossus) ;
6. des exercices avec de nouvelles données.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez changer n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 1. Cinq bits par lettre, et le XOR

Un téléscripteur ne transmet pas des lettres mais **cinq signaux** allumé/éteint, parce qu'avec 5 bits on obtient 2⁵ = 32 combinaisons : 26 lettres et 6 signes spéciaux (espace, retour à la ligne...). Sur une bande de papier, chaque signal est un trou (**croix**, `x`, vaut 1) ou rien (**point**, `.`, vaut 0). Les cinq signaux s'appellent les **impulsions** et se numérotent de 1 à 5 **à partir de la gauche**, comme le faisait Tutte : l'impulsion 1 est celle de gauche.

Attention : les tables modernes de ce code (ITA2) écrivent les bits dans l'ordre inverse. Ici, nous utilisons l'ordre de Tutte.

L'addition entre signaux est le **XOR** : croix avec croix donne point, point avec point donne point, croix avec point (ou point avec croix) donne croix. C'est une addition « sans retenue » : `1 + 1 = 0`. Le chiffré est le clair plus la clé, signal par signal. Comme `(M + K) + K = M`, la **même** opération chiffre et déchiffre.
"""),
    code('''
import random

N_IMPULSIONS = 5          # signaux (impulsions) pour chaque lettre du téléscripteur
POINT, CROIX = ".", "x"   # ruban sans trou (0) et avec trou (1), comme sur les feuilles de Bletchley

# Le code à 5 bits (ITA2) dans l'ordre de Tutte : impulsion 1 à gauche. L'espace entre les mots s'écrit "9".
TABLE = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# Les cinq autres signes à 5 bits (retour chariot, nouvelle ligne, changement chiffres/lettres, tous points) sont
# des signes de service. Nous leur donnons ici des noms de commodité pour pouvoir afficher n'importe quelle clé chiffrée.
SIGNES_DE_SERVICE = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
DU_SIGNE_A_LA_LETTRE = {signe: lettre for lettre, signe in TABLE.items()}
DU_SIGNE_A_LA_LETTRE.update(SIGNES_DE_SERVICE)
assert len(DU_SIGNE_A_LA_LETTRE) == 2 ** N_IMPULSIONS      # les 32 combinaisons ont toutes un nom
DE_LA_LETTRE_AU_SIGNE = {lettre: signe for signe, lettre in DU_SIGNE_A_LA_LETTRE.items()}   # le sens inverse

def en_bits(texte):
    """Transforme un texte (lettres majuscules et 9 pour l'espace) en une liste de groupes de 5 bits."""
    return [[1 if c == CROIX else 0 for c in DE_LA_LETTRE_AU_SIGNE[lettre]] for lettre in texte]

def en_texte(groupes):
    """L'inverse de en_bits : des groupes de 5 bits aux lettres (les signes de service apparaissent comme 3 4 + 8 /)."""
    return "".join(DU_SIGNE_A_LA_LETTRE["".join(CROIX if b else POINT for b in g)] for g in groupes)

def xor_textes(a, b):
    """Addition signal par signal (XOR) de deux listes de groupes de 5 bits de même longueur."""
    # zip met côte à côte un groupe de a et le groupe correspondant de b ; ^ est le XOR sur deux bits
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def signes(groupes):
    """Écrit les groupes de 5 bits en points et croix, séparés par des espaces (pour bien les lire)."""
    return " ".join("".join(CROIX if b else POINT for b in g) for g in groupes)

# Un exemple avec un mot et une clé inventés : chaque lettre du clair s'additionne à une lettre de la clé
clair = "BREST"
cle = "KMQAW"
chiffre = xor_textes(en_bits(clair), en_bits(cle))
print("clair  :", signes(en_bits(clair)), "  ", clair)
print("clé    :", signes(en_bits(cle)), "  ", cle)
print("chiffré:", signes(chiffre), "  ", en_texte(chiffre))

# En additionnant deux fois la même clé, on retrouve le clair
retour = xor_textes(chiffre, en_bits(cle))
print("avec la clé de nouveau :", en_texte(retour))
assert en_texte(retour) == clair
'''),
    md("""
Remarquez que le chiffré peut tomber sur un signe de service (`3`, `4`, `+`, `8`, `/`) : les téléscripteurs le transmettaient comme n'importe quel autre. C'est pourquoi ces symboles apparaissent aussi dans les messages chiffrés par la Lorenz.

Si la clé était aléatoire et utilisée une seule fois, nous serions dans le Vernam de la partie 5, qu'on ne peut pas casser. Mais la Lorenz tire sa clé de **douze roues** qui tournent : voyons comment.

## 2. Une petite Lorenz

La machine a douze roues, chacune avec un certain nombre de **chevilles** (*pins*) qui peuvent être relevées (croix) ou abaissées (point). Elles ont toutes des longueurs différentes, **premières entre elles** (aucun couple n'a de diviseur commun, donc le tour complet est très long) :

- cinq roues **chi** (périodes 41, 31, 29, 26, 23), une par impulsion, qui avancent d'un cran **à chaque lettre** ;
- cinq roues **psi** (périodes 43, 47, 51, 53, 59), une par impulsion, qui n'avancent **que parfois** ;
- deux roues **moteur** (61 et 37) qui décident quand : la roue de 61 avance à chaque lettre ; la roue de 37 avance quand la 61 montre une croix ; les cinq psi avancent quand la 37 montre une croix.

Pour chaque impulsion, le bit de clé est le **chi plus le psi** (XOR). Cinq bits de clé donnent une lettre de clé, qui s'ajoute à la lettre du message. Dans ce notebook, nous choisissons les chevilles au hasard (avec une graine fixe, pour obtenir toujours les mêmes résultats) : dans la vraie machine, elles changeaient chaque jour. Un détail qui nous servira : nous fabriquons les chevilles psi avec **peu de croix** (15 %), parce que Tutte remarqua que les Allemands les réglaient avec trop de suites de trois signes égaux ou plus : c'est un déséquilibre que notre modèle exagère, pour rendre l'effet visible.
"""),
    code('''
PERIODES_CHI = (41, 31, 29, 26, 23)    # chevilles des cinq roues chi (impulsions 1..5)
PERIODES_PSI = (43, 47, 51, 53, 59)    # chevilles des cinq roues psi (impulsions 1..5)
PERIODE_MOTEUR_A = 61                  # roue moteur qui tourne à chaque lettre
PERIODE_MOTEUR_B = 37                  # roue moteur qui commande les psi
PROB_CROIX_CHI = 0.5                   # les roues chi ont autant de croix que de points
PROB_CROIX_PSI = 0.15                  # les roues psi ont peu de croix (voir ci-dessus)
PROB_CROIX_MOTEUR = 0.5                # les moteurs aussi : moitié croix, moitié points

# Les douze roues ont des périodes premières entre elles deux à deux : nous le vérifions avec le plus grand commun diviseur
from math import gcd
TOUTES_LES_PERIODES = PERIODES_CHI + PERIODES_PSI + (PERIODE_MOTEUR_A, PERIODE_MOTEUR_B)
assert len(TOUTES_LES_PERIODES) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(TOUTES_LES_PERIODES) for b in TOUTES_LES_PERIODES[i + 1:])

def chevilles_aleatoires(generateur, longueur, prob_croix):
    """Une roue : liste de chevilles, 1 (croix) avec la probabilité prob_croix, 0 (point) sinon."""
    return [1 if generateur.random() < prob_croix else 0 for _ in range(longueur)]

def construire_roues(graine, prob_croix_psi=PROB_CROIX_PSI):
    """Choisit au hasard (avec la graine donnée) les chevilles des douze roues."""
    g = random.Random(graine)           # générateur avec graine : mêmes nombres à chaque exécution
    return {
        "chi": [chevilles_aleatoires(g, p, PROB_CROIX_CHI) for p in PERIODES_CHI],
        "psi": [chevilles_aleatoires(g, p, prob_croix_psi) for p in PERIODES_PSI],
        "moteur_a": chevilles_aleatoires(g, PERIODE_MOTEUR_A, PROB_CROIX_MOTEUR),
        "moteur_b": chevilles_aleatoires(g, PERIODE_MOTEUR_B, PROB_CROIX_MOTEUR),
    }

def positions_initiales(graine):
    """Les positions de départ des douze roues (dans la vraie machine, c'était la partie « secrète » de chaque message)."""
    g = random.Random(graine)
    return {
        "chi": [g.randrange(p) for p in PERIODES_CHI],
        "psi": [g.randrange(p) for p in PERIODES_PSI],
        "moteur_a": g.randrange(PERIODE_MOTEUR_A),
        "moteur_b": g.randrange(PERIODE_MOTEUR_B),
    }

def flux_de_cle(roues, longueur, depart=None):
    """Produit `longueur` lettres de clé (groupes de 5 bits), en faisant tourner les roues."""
    chi = list(depart["chi"]) if depart else [0] * N_IMPULSIONS    # position de chaque roue chi
    psi = list(depart["psi"]) if depart else [0] * N_IMPULSIONS    # position de chaque roue psi
    a = depart["moteur_a"] if depart else 0                        # position du moteur de 61
    b = depart["moteur_b"] if depart else 0                        # position du moteur de 37
    cle = []
    for _ in range(longueur):
        # le bit de chaque impulsion est chi XOR psi, lus aux positions actuelles
        cle.append([roues["chi"][i][chi[i]] ^ roues["psi"][i][psi[i]] for i in range(N_IMPULSIONS)])
        # les psi avancent si la roue moteur de 37 montre une croix
        if roues["moteur_b"][b]:
            psi = [(psi[i] + 1) % PERIODES_PSI[i] for i in range(N_IMPULSIONS)]
        # la roue de 37 avance quand la roue de 61 montre une croix
        if roues["moteur_a"][a]:
            b = (b + 1) % PERIODE_MOTEUR_B
        a = (a + 1) % PERIODE_MOTEUR_A                             # la roue de 61 avance toujours
        chi = [(chi[i] + 1) % PERIODES_CHI[i] for i in range(N_IMPULSIONS)]   # les chi avancent toujours
    return cle

ROUES = construire_roues(graine=42)
DEPART = positions_initiales(graine=7)
MESSAGE = "ATTAQUE9A9L9AUBE9PAR9LE9COTE9NORD9DU9PORT"
cle_du_message = flux_de_cle(ROUES, len(MESSAGE), DEPART)
chiffre = en_texte(xor_textes(en_bits(MESSAGE), cle_du_message))
dechiffre = en_texte(xor_textes(en_bits(chiffre), flux_de_cle(ROUES, len(MESSAGE), DEPART)))

print("Message :", MESSAGE)
print("Chiffré :", chiffre)
print("Déchiffré :", dechiffre)
assert dechiffre == MESSAGE
'''),
    md("""
Celui qui reçoit a une machine identique, avec les mêmes chevilles et les mêmes positions de départ : il régénère la même clé et additionne de nouveau. Celui qui n'a pas les réglages ne voit que des lettres (et quelques signes de service) sans sens.

Combien de tours faut-il pour que la clé **se répète** ? Pour les seules roues chi (qui avancent toujours), c'est le produit des périodes, et Python fait le calcul :
"""),
    code('''
from math import prod

TOUR_CHI = prod(PERIODES_CHI)          # après autant de lettres, les cinq chi reviennent toutes à leur position initiale
TOUR_PSI = prod(PERIODES_PSI)          # idem pour les cinq psi, si elles bougeaient à chaque lettre
print(f"Chi : {TOUR_CHI:,} lettres avant de se répéter".replace(",", " "))
print(f"Psi (si elles avançaient toujours) : {TOUR_PSI:,} lettres".replace(",", " "))
assert TOUR_CHI == 41 * 31 * 29 * 26 * 23
'''),
    md("""
Plus de 22 millions de lettres pour les seules chi : pour l'époque, et pour ces messages, pratiquement une clé qui ne se répète jamais. Et pourtant, elle fut percée. La raison est dans la suite.

## 3. Profondeur : deux messages, même clé

Si deux messages sont chiffrés avec **la même clé** (même réglage des roues), on dit qu'ils sont « en profondeur ». C'est l'erreur de la réutilisation du ruban que nous avons vue dans la partie 5 : en additionnant les deux chiffrés, **la clé disparaît**, parce que `(M1 + K) + (M2 + K) = M1 + M2`.

Ici, nous le voyons avec deux versions presque identiques d'un même rapport : dans la seconde, deux mots changent. Là où les deux textes sont égaux, la somme donne « tout en points » (le signe `/`).
"""),
    code('''
M1 = "LA9FLOTTE9PART9DE9TOULON9A9QUATRE9HEURES9CAP9AU9SUD9PAS9DE9CONTACT9ENNEMI"
M2 = "LA9FLOTTE9PART9DE9TOULON9A9QUATRE9HEURES9CAP9AU9EST9PAS9DE9CONTACT9AERIEN"
assert len(M1) == len(M2)

# Le même réglage des roues (la même clé) pour les deux : voilà l'erreur
cle_profondeur = flux_de_cle(ROUES, len(M1), DEPART)
C1 = xor_textes(en_bits(M1), cle_profondeur)
C2 = xor_textes(en_bits(M2), cle_profondeur)

somme = xor_textes(C1, C2)               # = M1 + M2 : la clé a disparu
print("C1 + C2 :", en_texte(somme))
assert somme == xor_textes(en_bits(M1), en_bits(M2))
'''),
    md("""
Les signes `/` sont les endroits où les deux messages coïncident ; les autres signes révèlent **où** ils diffèrent. Un cryptanalyste devine maintenant un mot dans le premier message, ici `SUD`, et la somme lui rend le mot correspondant dans le second. À partir de `C1` et du mot, il retrouve aussi des morceaux de clé : c'est l'astuce de la partie 5.
"""),
    code('''
POSITION = M1.index("SUD")              # où le mot commence (on la trouverait en essayant toutes les positions)
DEVINE = "SUD"
morceau_somme = somme[POSITION:POSITION + len(DEVINE)]
# M2 = (C1 + C2) + M1 : on ajoute à la somme le mot deviné
M2_morceau = en_texte(xor_textes(morceau_somme, en_bits(DEVINE)))
# la clé à cet endroit = chiffré 1 + mot deviné
cle_morceau = xor_textes(C1[POSITION:POSITION + len(DEVINE)], en_bits(DEVINE))
print("Si le mot du premier est", DEVINE, "alors dans le second il y a", M2_morceau)
print("Morceau de clé récupéré :", signes(cle_morceau))
assert M2_morceau == "EST"
assert cle_morceau == cle_profondeur[POSITION:POSITION + len(DEVINE)]
'''),
    md("""
Avec quelques morceaux de clé en main, on peut chercher la structure de la machine. En août 1941, les Britanniques eurent exactement cela : un opérateur allemand avait envoyé deux fois presque le même message, avec le même réglage, et de la comparaison on tira environ 4 000 lettres de clé. L'étape suivante, celle de Tutte, est dans la section qui suit.

## 4. La méthode en lignes : la clé a une période cachée

Prenons **seulement l'impulsion 1** d'une longue clé : c'est une seule ligne de points et de croix, `chi1 + psi1`. Le bit `chi1` se répète toutes les 41 lettres (la roue a 41 chevilles). Le bit `psi1` ne bouge que de temps en temps et a peu de chevilles à croix. Écrivons la ligne **en lignes de largeur `w`**, l'une sous l'autre : si `w` vaut 41 (ou l'un de ses multiples), chaque colonne voit toujours la même cheville chi, et les colonnes deviennent presque identiques de haut en bas. Avec de mauvaises largeurs, les colonnes sont un mélange.

Pour le mesurer, nous comptons, pour chaque largeur `w`, deux choses :

- l'**accord à distance** `w` : la fraction des positions `i` où le bit `i` et le bit `i + w` sont égaux (avec une clé aléatoire : 50 %) ;
- la **part de la majorité** : dans chaque colonne, on prend le signe le plus fréquent et on compte combien de bits le partagent (avec des colonnes aléatoires, c'est environ 50 %, et un peu plus quand il y a peu de lignes).
"""),
    code('''
import time

LONGUEUR_CLE = 4000                     # lettres de clé connues (Tutte en eut environ 4 000)
LARGEURS = range(2, 61)                 # largeurs de ligne à essayer
GRAINE_FLUX = 1                         # graine des chevilles de cette expérience

roues_flux = construire_roues(GRAINE_FLUX)
cle_longue = flux_de_cle(roues_flux, LONGUEUR_CLE)
# impulsion 1 = première position de chaque groupe de 5 bits : une seule ligne de 4 000 bits
impulsion1 = [groupe[0] for groupe in cle_longue]

def accord_a_distance(bits, d):
    """Fraction des positions i où bits[i] est égal à bits[i + d] (autocorrélation à l'écart d)."""
    egaux = sum(1 for i in range(len(bits) - d) if bits[i] == bits[i + d])
    return egaux / (len(bits) - d)

def part_majorite(bits, w):
    """Écrit les bits en lignes de largeur w ; pour chaque colonne, compte les bits égaux au signe le plus fréquent."""
    lignes_completes = len(bits) // w               # on écarte la dernière ligne si elle est incomplète
    colonnes = [bits[c:lignes_completes * w:w] for c in range(w)]    # la colonne c : bits c, c+w, c+2w...
    # pour chaque colonne, le signe gagnant a autant de bits que max(croix, points)
    egaux = sum(max(sum(col), len(col) - sum(col)) for col in colonnes)
    return egaux / (lignes_completes * w)

accords = {w: accord_a_distance(impulsion1, w) for w in LARGEURS}
parts = {w: part_majorite(impulsion1, w) for w in LARGEURS}
meilleures = sorted(LARGEURS, key=accords.get, reverse=True)[:5]
print("Largeurs avec le plus d'accord (w, accord, part de la majorité) :")
for w in meilleures:
    print(f"  w={w:2d}  accord {accords[w]:.3f}  part {parts[w]:.3f}")
autres = [accords[w] for w in LARGEURS if w != 41]
print(f"Moyenne de l'accord sur les autres largeurs : {sum(autres) / len(autres):.3f}   (maximum : {max(autres):.3f})")
assert meilleures[0] == 41              # 41 est la période de la roue chi de l'impulsion 1
assert accords[41] > max(autres) + 0.1  # et elle se détache nettement de toutes les autres
'''),
    code('''
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, donnees, titre in ((axes[0], accords, "Accord à distance w"), (axes[1], parts, "Part de la majorité")):
    ax.bar(list(donnees), list(donnees.values()), color=["#c8a24a" if w == 41 else "#888888" for w in donnees])
    ax.axhline(0.5, color="black", linewidth=0.6)
    ax.set_xlabel("largeur de ligne w")
    ax.set_title(titre)
    ax.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
Le pic est à 41, **la** périodicité de la roue chi de l'impulsion 1. La clé ne se répète pas exactement (le psi perturbe), mais « plus souvent que par hasard », et cela suffisait à Tutte.

Regardons aussi les lignes, comme il les aurait vues : les 8 premiers tours de 41 signes. Les colonnes des chevilles chi à croix ou à point restent alignées :
"""),
    code('''
LARGEUR_TUTTE = 41
for numero in range(8):
    ligne = impulsion1[numero * LARGEUR_TUTTE:(numero + 1) * LARGEUR_TUTTE]
    print("".join(CROIX if b else POINT for b in ligne))
'''),
    md("""
Dans le récit de Tutte, pourtant, le premier essai fut avec des lignes de **575** signes (23 × 25), qui montraient des répétitions *en diagonale* ; la diagonale suggéra 574, et 574 = 2 × 7 × 41. Notre programme le confirme : l'écart 574 est un multiple de 41 et l'accord est élevé, tandis que 575 et 573 (qui décalent d'une position à chaque ligne) restent proches du hasard :
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    note = "multiple de 41" if d % 41 == 0 else "pas un multiple de 41"
    print(f"écart {d:3d} : accord {accord_a_distance(impulsion1, d):.3f}   ({note})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert accord_a_distance(impulsion1, 574) > accord_a_distance(impulsion1, 575) + 0.1
'''),
    md("""
Donc **les multiples de la période** (82, 123, 574...) conviennent aussi bien que la période elle-même, et la vraie période est **la plus petite** qui fonctionne.

Une mise en garde honnête. Notre expérience marche bien parce que nous avons choisi des chevilles psi avec peu de croix (dans la vraie machine, écrivit Tutte, il y avait trop de suites de chevilles égales : un déséquilibre qui se voit dans les données). Dans l'exercice 3, vous verrez ce qui se passe avec des chevilles psi équilibrées.

## 5. Le comptage « 1+2 » et pourquoi il fallut Colossus

La méthode en lignes exige une clé **déjà connue**. Avec un nouveau message, on n'a que le chiffré `Z = M + chi + psi`. Pour retirer les roues chi, il faut essayer toutes leurs positions initiales. Tutte trouva une façon de le faire même pour les seules impulsions 1 et 2 :

1. de la suite de chaque impulsion, on fait la **différence entre lettres voisines** (`Δ` : le bit `i` plus le bit `i + 1`) ; les différences des roues psi sont presque toujours des points, parce que la roue reste souvent immobile ;
2. on additionne `Δ` de l'impulsion 1 avec `Δ` de l'impulsion 2 : ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂) ;
3. on essaie chaque position de départ de la roue chi 1 (41) et de la chi 2 (31) : **41 × 31 = 1271 combinaisons**. Pour chacune, on calcule Δχ₁ + Δχ₂ et on compte dans combien de lettres il coïncide avec ΔZ₁ + ΔZ₂. La bonne combinaison coïncide un peu **plus** d'une fois sur deux, les autres environ une fois sur deux.

Le « un peu » dépend du texte et des psi. Dans le trafic réel, le texte en clair avait beaucoup de signes répétés (espaces, retours à la ligne, chiffres), donc ΔM₁ + ΔM₂ est surtout fait de points. Nous le reproduisons avec un texte **à lettres doublées** (`RRAADDIIOO`, comme dans les télégrammes aux signes répétés par sécurité) : c'est un choix de notre modèle, pour rendre le signal visible. Ensuite, nous essaierons avec un texte normal.
"""),
    code('''
import numpy as np

LETTRES_UN_PLUS_DEUX = 3000             # longueur du message à analyser
MOTS = "LA FLOTTE PART DE TOULON AVEC BEAU TEMPS ET AUCUN CONTACT ENNEMI RAPPORT DU MATIN NAVIRE PORT OUEST".split()

def texte_aleatoire(graine, longueur, doubles):
    """Un texte français fait de mots au hasard, long de `longueur` signes ; avec doubles=True chaque signe est répété."""
    g = random.Random(graine)
    signes_texte = []
    while len(signes_texte) < longueur:
        mot = g.choice(MOTS) + "9"
        # en mode doubles, chaque signe est écrit deux fois (RADIO devient RRAADDIIOO)
        signes_texte += [c for s in mot for c in (s, s)] if doubles else list(mot)
    return "".join(signes_texte[:longueur])

def delta_somme(bits1, bits2):
    """ΔZ1 + ΔZ2 : pour chaque couple de lettres voisines, (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bits1[:-1] ^ bits1[1:]) ^ (bits2[:-1] ^ bits2[1:])

def compte_1_plus_2(texte):
    """Chiffre le texte avec nos roues et essaie toutes les 41 x 31 positions des roues chi 1 et chi 2."""
    cle_texte = flux_de_cle(ROUES, len(texte))                # les roues partent de zéro dans cette expérience
    chiffre_bits = np.array(xor_textes(en_bits(texte), cle_texte))
    dz = delta_somme(chiffre_bits[:, 0], chiffre_bits[:, 1])  # ΔZ1 + ΔZ2 du chiffré
    chi1, chi2 = np.array(ROUES["chi"][0]), np.array(ROUES["chi"][1])
    positions = np.arange(len(texte))
    scores = {}
    for a in range(PERIODES_CHI[0]):                          # toutes les positions de départ de la chi 1
        x1 = chi1[(a + positions) % PERIODES_CHI[0]]
        for b in range(PERIODES_CHI[1]):                      # et de la chi 2
            x2 = chi2[(b + positions) % PERIODES_CHI[1]]
            scores[(a, b)] = float((delta_somme(x1, x2) == dz).mean())   # fraction de coïncidences
    return scores

debut_comptage = time.perf_counter()
scores = compte_1_plus_2(texte_aleatoire(3, LETTRES_UN_PLUS_DEUX, doubles=True))
secondes = time.perf_counter() - debut_comptage

COMBINAISONS = PERIODES_CHI[0] * PERIODES_CHI[1]
assert len(scores) == COMBINAISONS == 1271
classement = sorted(scores, key=scores.get, reverse=True)
moyen = sum(scores.values()) / COMBINAISONS
print(f"Combinaisons essayées : {COMBINAISONS} (= 41 x 31), sur {LETTRES_UN_PLUS_DEUX} lettres, en {secondes:.2f} secondes")
print("Les trois premières :", [(k, round(scores[k], 3)) for k in classement[:3]], f"  moyenne : {moyen:.3f}")
assert classement[0] == (0, 0)          # la vraie position (les roues partent de zéro)
assert scores[classement[0]] > scores[classement[1]] + 0.05
'''),
    md("""
La bonne position `(0, 0)` émerge au milieu de 1271. Avec un texte normal, sans lettres doublées, l'avantage disparaît presque (la différence sur la somme des deux Δ de texte est d'environ 50 %), et c'est pourquoi la force de l'attaque dépendait de la façon dont les messages étaient écrits :
"""),
    code('''
scores_normaux = compte_1_plus_2(texte_aleatoire(3, LETTRES_UN_PLUS_DEUX, doubles=False))
classement_normal = sorted(scores_normaux, key=scores_normaux.get, reverse=True)
print("Texte normal : score de la vraie position", round(scores_normaux[(0, 0)], 3),
      "- meilleur score", round(scores_normaux[classement_normal[0]], 3),
      "- rang de la vraie :", classement_normal.index((0, 0)) + 1)
'''),
    md("""
**Pourquoi Colossus.** Nous n'avons essayé que les 1271 cas des deux premières impulsions, sur un message de 3 000 lettres, et l'ordinateur y a mis une fraction de seconde. Mais avec **toutes les dix** roues chi et psi, plus les deux moteur, et pour des messages dont le réglage changeait chaque jour, les cas deviennent des millions, chacun à compter sur des milliers de lettres. À la main ou avec des relais, c'était trop lent : Colossus le faisait avec des **tubes électroniques**, en lisant la bande chiffrée à 5 000 caractères par seconde, et n'imprimait que les meilleurs scores. Il n'était pas plus malin : il était **très rapide pour compter**.

Pour donner une idée du travail à la main : compter un seul cas sur 3 000 lettres, à une lettre par seconde, prendrait environ 50 minutes. Pour 1271 cas, ce serait plus de 44 jours (calcul ci-dessous).
"""),
    code('''
SECONDES_PAR_LETTRE_A_LA_MAIN = 1       # hypothèse : une lettre par seconde (généreuse)
secondes_a_la_main = COMBINAISONS * LETTRES_UN_PLUS_DEUX * SECONDES_PAR_LETTRE_A_LA_MAIN
print(f"À la main : {secondes_a_la_main / 3600:.0f} heures, soit {secondes_a_la_main / 86400:.1f} jours de travail sans pause")
print(f"Notre programme : {secondes:.2f} secondes ({secondes_a_la_main / secondes:,.0f} fois plus rapide)".replace(",", " "))
assert COMBINAISONS * LETTRES_UN_PLUS_DEUX == 3_813_000
'''),
    md(f"""
## 6. Exercices

Les données ci-dessous sont **nouvelles** : ce ne sont pas celles de l'énigme de l'[article]({ART}).

### Exercice 1 : déchiffrez avec le XOR

Le message chiffré (six lettres) est `{EX1_CIPHER_LETTERS}`. La clé, six lettres dans le même code, est `{EX1_KEY}`. C'est une ville française. Utilisez les fonctions de la section 1.
"""),
    code(f'''
CHIFFRE_EX1 = "{EX1_CIPHER_LETTERS}"
CLE_EX1 = "{EX1_KEY}"

# Écrivez ici le déchiffrement (indice : xor_textes, en_bits, en_texte)
ma_reponse = ""

print("Juste !" if ma_reponse == en_texte(xor_textes(en_bits(CHIFFRE_EX1), en_bits(CLE_EX1))) else "Pas encore : réessayez.")
'''),
    md(f"""
### Exercice 2 : trouvez la période et lisez les chevilles

Un ruban de **{len(EX2_BITS)} signes** produit par un jouet : **une** roue chi avec un certain nombre de chevilles, plus une perturbation venant d'une seconde roue qui n'avance que de temps en temps, comme le psi. Les colonnes se superposent donc **presque** toujours, pas toujours. Avec les fonctions de la section 4, trouvez :

a) la période (la **plus petite** largeur à laquelle les colonnes s'alignent) ;
b) le dessin des chevilles de la roue : pour chaque colonne, le signe qui l'emporte.
"""),
    code(f'''
RUBAN_EX2 = "{EX2_BITS}"
bits_ex2 = [1 if c == CROIX else 0 for c in RUBAN_EX2]

# Indice : calculez part_majorite(bits_ex2, w) et accord_a_distance(bits_ex2, w) pour w de 2 à 40
# et regardez le graphique, ou affichez les lignes comme dans la section 4.
ma_periode = None                        # écrivez ici la largeur que vous avez trouvée
mon_dessin = ""                          # les chevilles de la roue, par exemple "x...x." (x = croix, . = point)

print("Période juste !" if ma_periode == {EX2_P} else "Période : pas encore.")
print("Chevilles justes !" if mon_dessin == "{EX2_PATTERN}" else "Chevilles : pas encore.")
'''),
    md("""
### Exercice 3 : et si les chevilles psi étaient équilibrées ?

Refaites l'expérience de la section 4 avec `prob_croix_psi=0.5` (autant de chevilles à croix que de chevilles à point) et regardez si le pic de 41 reste. Essayez plusieurs valeurs de `GRAINE_FLUX` (1, 2, 3...). Que concluez-vous sur l'erreur des Allemands exploitée par Tutte ?
"""),
    code('''
# Exercice 3 : chevilles psi équilibrées
PROB_PSI_ESSAI = 0.5                    # changez cette valeur (par exemple 0.15 ou 0.5) et relancez
for graine in (1, 2, 3):
    roues_essai = construire_roues(graine, prob_croix_psi=PROB_PSI_ESSAI)
    bits_essai = [g[0] for g in flux_de_cle(roues_essai, LONGUEUR_CLE)]
    acc = {w: accord_a_distance(bits_essai, w) for w in LARGEURS}
    premier = max(acc, key=acc.get)
    print(f"graine {graine} : largeur avec le plus d'accord {premier}, accord à 41 = {acc[41]:.3f}, à {premier} = {acc[premier]:.3f}")
'''),
    md("""
## 7. Solutions des exercices 1 à 3

**Spoiler.** N'ouvrez qu'à la fin.

<details>
<summary>Solutions (n'ouvrez qu'à la fin)</summary>

Exercice 1 : la ville est Nantes ; avec la clé `KBJTZG`, le déchiffrement est la somme, lettre par lettre. La cellule ci-dessous la calcule.
Exercice 2 : la cellule calcule la période et les chevilles à partir du ruban et les compare aux vraies.
Exercice 3 : avec des chevilles psi équilibrées, le pic de 41 **disparaît** en général ou reste faible (selon la graine). Si le psi est équilibré, sa perturbation est aussi forte que le signal de la chi et, à la distance 41, l'accord reste proche de 0,5 ; c'est le déséquilibre des chevilles psi (trop de suites de signes égaux) qui laisse un résidu. Tutte l'indiqua comme l'une des deux erreurs allemandes, l'autre étant la profondeur de deux messages.
</details>
"""),
    code(f'''
# Solution 1
print("Exercice 1 :", en_texte(xor_textes(en_bits(CHIFFRE_EX1), en_bits(CLE_EX1))))
assert en_texte(xor_textes(en_bits(CHIFFRE_EX1), en_bits(CLE_EX1))) == "{EX1_PLAIN}"

# Solution 2 : la largeur (la plus petite) avec la part de majorité la plus haute, puis le signe gagnant par colonne
parts_ex2 = {{w: part_majorite(bits_ex2, w) for w in range(2, 41)}}
maximum = max(parts_ex2.values())
# la période est la plus petite largeur proche du maximum (les multiples l'atteignent aussi)
periode_ex2 = min(w for w, q in parts_ex2.items() if q >= maximum - 0.02)
colonnes_ex2 = [bits_ex2[c::periode_ex2] for c in range(periode_ex2)]
dessin_ex2 = "".join(CROIX if 2 * sum(col) > len(col) else POINT for col in colonnes_ex2)
print("Exercice 2 : période", periode_ex2, "chevilles", dessin_ex2)
assert periode_ex2 == {EX2_P}
assert dessin_ex2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Pour aller plus loin

- L'histoire de la Lorenz, de Tutte et de Colossus, et l'énigme à résoudre à la main sont dans l'**[article de la partie 8]({ART})**.
- Toutes les parties de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Les périodes des douze roues et les règles de mouvement sont celles de la Lorenz SZ42 décrites par Tutte ; les chevilles et les messages de ce notebook sont inventés et choisis pour rendre les effets visibles.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Exécute une copie pour valider que chaque cellule (et chaque assert) passe ; garde le fichier propre sauf --keep-outputs.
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
