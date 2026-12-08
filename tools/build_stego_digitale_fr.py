"""Build the French notebook for 'Cryptographie, partie 9' (stéganographie numérique, bit de poids faible) for the edu-lab repo.

Usage: python tools/build_stego_digitale_fr.py [repo-root] [--keep-outputs]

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
OUT = ROOT / "fr/cryptographie/09-steganographie-numerique-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/fr/blog/edu/cryptographie-partie-9/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

# Builder-level check of the arithmetic quoted in the markdown (the notebook asserts it again when executed).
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
            "language": "fr",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# Stéganographie numérique en Python : cacher des bits dans le bit de poids faible

Voici le laboratoire de la **[partie 9 de la série sur la cryptographie]({ART})** de CoinBack Edu.
L'article présente la technique, une énigme à résoudre à la main et une courte histoire (de l'encre invisible au micropoint) : **résolvez l'énigme là-bas d'abord**, sa solution n'est pas ici. Dans ce notebook, nous utilisons d'autres données et d'autres mots.

Dans la partie 2, nous avions déjà caché un message dans les couleurs d'une image. Ici nous allons plus loin, en neuf étapes :

1. un **pixel est un nombre** ;
2. un nombre écrit en **8 bits**, et le poids de chaque bit ;
3. les **huit plans de bits** d'une image ;
4. la **capacité** : ce qu'une image peut cacher, calcul à l'appui ;
5. dessiner un **mot** dans le dernier plan : l'attaque visuelle ;
6. cacher un **texte dispersé** avec une clé ;
7. le **comptage des paires de valeurs**, un test statistique simple ;
8. **ce qui détruit le message** : arrondis, flou, JPEG ;
9. trois **exercices** pour vous.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Exécutez les cellules dans l'ordre. Vous pouvez changer n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 1. Un pixel est un nombre

Une photographie numérique est une grille de petits carrés, les **pixels**. Dans une image en noir et blanc (en niveaux de gris), chaque pixel est **un nombre de 0 à 255** : 0 est noir, 255 est blanc, et entre les deux se trouvent tous les gris. Dans une image en couleurs, chaque pixel a trois nombres : un pour le rouge, un pour le vert, un pour le bleu (RVB).

Pour avoir quelque chose à regarder, nous générons un petit paysage avec un ciel, des collines et un soleil. Ce n'est pas une vraie photo : une formule le dessine, avec un peu de **grain** aléatoire, comme celui du capteur d'un appareil photo. Le générateur aléatoire a une **graine** (*seed*) fixe : vous obtenez donc toujours le même paysage.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

LARGEUR, HAUTEUR = 120, 80       # dimensions du paysage, en pixels
GRAINE_PAYSAGE = 2024            # la graine fixe le "grain" : même graine, même image
SIGMA_GRAIN = 2.0                # amplitude du grain (la perturbation du capteur, en niveaux de gris)
NOIR, BLANC = 0, 255             # les deux extrémités des niveaux de gris
NIVEAU_SOLEIL = 250              # gris très clair du soleil


# Paysage : (largeur, hauteur, graine, sigma) -> matrice numpy d'entiers 0..255 (uint8)
def paysage(largeur, hauteur, graine, sigma=SIGMA_GRAIN):
    rng = np.random.default_rng(graine)                    # générateur aléatoire reproductible
    y, x = np.mgrid[0:hauteur, 0:largeur]                  # y = numéro de ligne, x = numéro de colonne, pour chaque pixel
    ciel = 200 - 90 * (y / hauteur)                        # le ciel s'assombrit en descendant vers l'horizon
    # la ligne des collines : deux ondes sinus additionnées (une lente, une plus rapide)
    collines = (hauteur * 0.6 + hauteur * 0.10 * np.sin(x / largeur * 2 * np.pi * 1.5)
                + hauteur * 0.06 * np.sin(x / largeur * 2 * np.pi * 4 + 1))
    terre = 60 + 80 * (y - collines) / hauteur             # la terre s'éclaircit en descendant vers le bas
    img = np.where(y < collines, ciel, terre)              # au-dessus de la ligne le ciel, en dessous la terre
    soleil = (x - 0.72 * largeur) ** 2 + (y - 0.25 * hauteur) ** 2 < (0.10 * hauteur) ** 2   # un cercle
    img = np.where(soleil, NIVEAU_SOLEIL, img)
    img = img + rng.normal(0, sigma, img.shape)            # grain : bruit gaussien d'amplitude sigma
    # on arrondit à des entiers et on garde les valeurs dans 0..255 (uint8 = entier sur 8 bits sans signe)
    return np.clip(np.rint(img), NOIR, BLANC).astype(np.uint8)


img = paysage(LARGEUR, HAUTEUR, GRAINE_PAYSAGE)
print("forme (lignes, colonnes) :", img.shape, " type :", img.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(img, cmap="gray", vmin=NOIR, vmax=BLANC)     # vmin/vmax : 0 = noir et 255 = blanc, sans étirer les contrastes
plt.title("Le paysage : une grille de nombres")
plt.axis("off")
plt.show()

# Un coin de la grille : les 6 premières lignes et 10 colonnes. Ce sont des nombres, rien d'autre.
print(img[:6, :10])   # [:6, :10] = de la ligne 0 à la 5, de la colonne 0 à la 9
'''),
    md("""
Voilà toute l'image : des **nombres**, rien de plus. Changer un nombre de 1 (de 143 à 144, par exemple) change le gris de ce pixel de 1 sur 255.
"""),
    md("""
## 2. Un nombre en 8 bits

L'ordinateur écrit chaque nombre de 0 à 255 avec **8 bits**, c'est-à-dire huit chiffres qui valent 0 ou 1. Chaque position a un **poids**, comme les chiffres décimaux (unités, dizaines, centaines) mais en puissances de 2 : de gauche à droite **128, 64, 32, 16, 8, 4, 2, 1**. Le nombre est la somme des poids des bits qui valent 1.

Exemple : `11001000` = 128 + 64 + 8 = **200**.

Le dernier bit, celui de droite, pèse 1 : c'est le **bit de poids faible** (en anglais *least significant bit*, LSB). Le changer déplace le nombre de 1, jamais plus. Changer le premier bit (à gauche) le déplace de 128.
"""),
    code('''
N_BITS = 8                                       # bits par nombre (une valeur de 0 à 255)
# Les poids : 1 << k signifie "un 1 décalé de k places vers la gauche" = 2 puissance k. Avec k de 7 à 0 -> 128, 64, ... 1.
POIDS = [1 << k for k in range(N_BITS - 1, -1, -1)]
BIT_DE_POIDS_FAIBLE = 0                          # le plan/la position 0 est le dernier bit, celui qui pèse 1
print("poids :", POIDS)


# En binaire : nombre 0..255 -> chaîne de 8 chiffres 0/1
def en_binaire(valeur):
    return format(valeur, "08b")                 # "08b" = binaire, complété par des zéros à gauche jusqu'à 8 chiffres


# Un bit : (nombre, position) -> 0 ou 1, la position 0 étant le dernier bit et la 7 le premier
def bit_de(valeur, position):
    # >> décale les bits vers la droite de "position" places ; & 1 ne garde que le dernier bit restant
    return (valeur >> position) & 1


# Les extrémités et le couple 200 / 201
for v in (0, 255, 200, 201):
    # zip associe chaque poids à son bit ; en sommant poids*bit on retrouve le nombre
    reconstruit = sum(poids * bit for poids, bit in zip(POIDS, map(int, en_binaire(v))))
    print(f"{v:3d} = {en_binaire(v)}   (somme des poids des bits à 1 : {reconstruit})")
    assert reconstruit == v

assert en_binaire(200) == "11001000" and en_binaire(201) == "11001001"
# 200 et 201 ne diffèrent que par le dernier bit : le gris change de 1 sur 255, moins de 0,4 %
print("différence 200 -> 201 :", 201 - 200, "sur", BLANC, f"= {100 * 1 / BLANC:.2f} %".replace(".", ","))
print("dernier bit de 200 :", bit_de(200, 0), "  de 201 :", bit_de(201, 0))
print("premier bit de 200 :", bit_de(200, 7), "  de 72 :", bit_de(72, 7), "  (72 = 01001000 est 200 sans le bit de 128)")
'''),
    md("""
## 3. Les huit plans de bits

Si nous prenons dans toute l'image **uniquement le bit numéro 7** (le premier, celui de 128), nous obtenons une nouvelle image faite seulement de 0 et de 1 : le **plan de bits 7**. Puis le plan 6, et ainsi de suite jusqu'au plan 0, qui rassemble les derniers bits de tous les pixels.

Les plans élevés portent la forme de l'image ; le dernier ne porte que la perturbation la plus fine. Regardons les huit.
"""),
    code('''
N_LIGNES_GRILLE, N_COLONNES_GRILLE = 2, 4        # 8 plans dans une grille 2 x 4


# Plan de bits : (image, position du bit) -> matrice de 0 et de 1 de même forme
def plan(image, position):
    return (image >> position) & 1               # >> amène le bit voulu tout au bout, & 1 jette tous les autres


fig, axes = plt.subplots(N_LIGNES_GRILLE, N_COLONNES_GRILLE, figsize=(11, 5))
# axes.ravel() met les 2x4 graphiques à la suite ; les plans vont du 7 (le plus important) au 0
for axe, position in zip(axes.ravel(), range(N_BITS - 1, -1, -1)):
    axe.imshow(plan(img, position), cmap="gray", vmin=0, vmax=1)
    axe.set_title(f"plan {position} (poids {1 << position})", fontsize=9)
    axe.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
En haut à gauche, le plan 7 montre déjà le paysage (clair en haut, sombre en bas). Plus on descend, plus l'image se perd. Le dernier plan, le 0, ressemble à du **bruit** : des points blancs et noirs sans forme. C'est exactement là que nous allons cacher les messages : si ce plan ressemble déjà à du bruit, le modifier ne laisse pas de trace évidente.
"""),
    md("""
## 4. Capacité : ce qu'on peut cacher

Chaque pixel (ou chaque couleur d'un pixel) a un dernier bit que nous pouvons utiliser. La capacité est donc simple à calculer :

**bits disponibles = largeur × hauteur × canaux × bits utilisés par canal**

Les **canaux** sont 1 pour le gris et 3 pour la couleur RVB. En divisant par 8 on obtient des **octets** ; un caractère de texte simple (une lettre sans accent) occupe 1 octet. Les lettres accentuées en UTF-8 en occupent 2.
"""),
    code('''
BITS_PAR_OCTET = 8
CANAUX_GRIS, CANAUX_RVB = 1, 3


# Capacité : (largeur, hauteur, canaux, bits utilisés par canal) -> nombre de bits que l'on peut cacher
def capacite(largeur, hauteur, canaux, bits_utilises=1):
    return largeur * hauteur * canaux * bits_utilises


# Le calcul fait à la main, pour l'image 1024 x 768 en couleurs que Johnson et Jajodia utilisent dans leur article de 1998
bits_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} pixels ;  x 3 canaux = {bits_1024:,} bits ;  / 8 = {bits_1024 // BITS_PAR_OCTET:,} octets".replace(",", "\\u202f"))
assert capacite(1024, 768, CANAUX_RVB) == 2_359_296
assert capacite(1024, 768, CANAUX_RVB) // BITS_PAR_OCTET == 294_912

# Le tableau pour quelques dimensions
DIMENSIONS = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'dimensions':>12} {'canaux':>7} {'bits':>12} {'caractères':>11}")
for largeur, hauteur in DIMENSIONS:
    for canaux in (CANAUX_GRIS, CANAUX_RVB):
        bits = capacite(largeur, hauteur, canaux)
        # // est la division entière : combien d'octets entiers tiennent dans "bits" bits
        print(f"{largeur:>6} x {hauteur:<4} {canaux:>7} {bits:>12,} {bits // BITS_PAR_OCTET:>11,}".replace(",", "\\u202f"))

# Utiliser 2 bits par canal double la capacité, mais change les valeurs jusqu'à 3 (deux bits valent 2 et 1)
print()
print("1024 x 768 RVB, 1 bit par canal :", capacite(1024, 768, CANAUX_RVB, 1) // BITS_PAR_OCTET, "octets")
print("1024 x 768 RVB, 2 bits par canal :", capacite(1024, 768, CANAUX_RVB, 2) // BITS_PAR_OCTET, "octets (mais les valeurs changent jusqu'à 3)")
'''),
    md("""
Une page de texte d'environ 2000 caractères tient dans une petite image ; une image avec 294 912 octets disponibles en contiendrait environ 147 comme celle-là. Le prix à payer est que **chaque bit caché change (peut-être) un nombre** : si l'on remplit toute la capacité, on change environ la moitié des valeurs, et la statistique de l'image change (nous le verrons au point 7).
"""),
    md("""
## 5. Dessiner un mot dans le dernier plan

Première expérience : au lieu d'un texte, nous cachons un **dessin**. Nous écrivons le mot **PHARE** sous forme de bitmap (une image de 0 et de 1) et nous le plaçons, pixel par pixel, dans le dernier bit de l'image. Pour dessiner les lettres, il nous faut une **police à matrice 5×7** : chaque lettre est une grille de 5 colonnes et 7 lignes, `#` = bit 1, `.` = bit 0.

Pour changer le dernier bit, nous utilisons deux opérations sur les bits :
- `valeur & 0b11111110` **met à zéro** le dernier bit et laisse intacts les sept autres (le *masque*) ;
- `... | bit` **allume** ensuite le dernier bit si `bit` vaut 1 (`|` est le OU).
"""),
    code('''
ECHELLE = 3                                      # chaque petit carré de la lettre devient un bloc de 3 x 3 pixels
ESPACE_COLONNES = 1                              # colonnes vides entre deux lettres (avant l'échelle)
MASQUE_HAUTS = 0b11111110                        # garde les sept bits hauts et met le dernier à zéro
MOT = "PHARE"                                    # le mot à dessiner

# La police 5 x 7 : une ligne de texte pour chaque ligne de la lettre
POLICE = {
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
}


# Mot en bitmap : (mot, largeur, hauteur, échelle) -> matrice 0/1 de la forme de l'image, mot au centre
def mot_en_bitmap(mot, largeur, hauteur, echelle=ECHELLE):
    lignes_police = 7
    lignes = []
    # pour chaque ligne de la police on colle les lignes de toutes les lettres, séparées par des colonnes vides
    for r in range(lignes_police):
        ligne = ("." * ESPACE_COLONNES).join(POLICE[lettre][r] for lettre in mot)
        lignes.append([1 if c == "#" else 0 for c in ligne])   # liste de 0/1 : # devient 1, . devient 0
    petite = np.array(lignes, dtype=np.uint8)
    grande = np.kron(petite, np.ones((echelle, echelle), dtype=np.uint8))   # kron agrandit : chaque bit devient un bloc echelle x echelle
    carte = np.zeros((hauteur, largeur), dtype=np.uint8)                    # fond de zéros de la taille de l'image
    r0 = (hauteur - grande.shape[0]) // 2                                   # // = division entière : ligne de départ pour centrer
    c0 = (largeur - grande.shape[1]) // 2
    carte[r0:r0 + grande.shape[0], c0:c0 + grande.shape[1]] = grande        # colle le mot au centre
    return carte


# Écrire dans le plan 0 : (image, matrice de bits) -> nouvelle image dont le dernier bit de chaque pixel est remplacé
def ecrire_plan_0(image, bits):
    return (image & MASQUE_HAUTS) | bits         # & met le dernier bit à zéro, | y place le nouveau


carte_mot = mot_en_bitmap(MOT, LARGEUR, HAUTEUR)
img_phare = ecrire_plan_0(img, carte_mot)

# De combien l'image a-t-elle changé ? On passe en int16 pour pouvoir soustraire sans "tour" sous zéro (uint8 n'a pas de signe)
difference = np.abs(img_phare.astype(np.int16) - img.astype(np.int16))
print("différence maximale :", difference.max(), "  pixels changés :", int((difference > 0).sum()), "sur", img.size)
assert difference.max() <= 1                    # un seul bit changé = au plus 1 niveau de gris

fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
axes[0].imshow(img, cmap="gray", vmin=NOIR, vmax=BLANC); axes[0].set_title("originale")
axes[1].imshow(img_phare, cmap="gray", vmin=NOIR, vmax=BLANC); axes[1].set_title("avec le mot caché")
axes[2].imshow(plan(img_phare, BIT_DE_POIDS_FAIBLE), cmap="gray", vmin=0, vmax=1); axes[2].set_title("plan 0 de la nouvelle image")
for axe in axes:
    axe.axis("off")
plt.tight_layout()
plt.show()
# la lecture : le plan 0 de la nouvelle image est exactement la bitmap que nous avions écrite
assert np.array_equal(plan(img_phare, BIT_DE_POIDS_FAIBLE), carte_mot)
'''),
    md("""
À l'œil, les deux premières images sont identiques (la différence maximale est 1 sur 255), mais le **plan 0** montre le mot. C'est l'**attaque visuelle** : celui qui soupçonne quelque chose n'a qu'à regarder le dernier plan. Ici le mot se voit parce que nous avons écrit tout le plan avec des 0 et des 1 **ordonnés** ; un vrai message, aux bits dispersés et d'aspect aléatoire, ne se verrait pas ainsi. C'est ce que nous faisons au point 6.
"""),
    md("""
## 6. Un texte caché, avec des bits dispersés

Dans la partie 2, les bits du message allaient dans les premiers pixels, l'un après l'autre. Ici nous faisons autrement : les bits vont à des endroits **dispersés**, dans un ordre aléatoire qui dépend d'une **clé** (un nombre). Qui n'a pas la clé ne sait pas où regarder, et le plan 0 ne montre plus de formes.

Le message est précédé d'un **en-tête** de 16 bits qui donne sa longueur en octets, pour que le lecteur sache où s'arrêter. Celui qui écrit et celui qui lit génèrent la **même permutation** (le même ordre aléatoire) avec la même graine.
"""),
    code('''
BITS_ENTETE = 16                                 # 16 bits pour écrire la longueur du texte (jusqu'à 65535 octets)
CLE = 31415                                      # la graine secrète : même graine, même permutation
MESSAGE = "Le phare s'allume à neuf heures."     # un message d'essai (ce n'est la solution d'aucune énigme)


# Du texte aux bits : chaîne -> liste de 0/1 (UTF-8, 8 bits par octet, bit le plus lourd en premier)
def texte_en_bits(texte):
    donnees = texte.encode("utf-8")              # chaîne -> octets
    return [(octet >> k) & 1 for octet in donnees for k in range(N_BITS - 1, -1, -1)]   # pour chaque octet, ses 8 bits de gauche à droite


# Des bits au texte : liste de 0/1 -> chaîne (l'opération inverse)
def bits_en_texte(bits):
    # chaque groupe de 8 bits redevient un octet : le i-ème bit vaut 2 puissance (7 - i), donc on somme b << (7 - i)
    donnees = bytes(sum(b << (N_BITS - 1 - i) for i, b in enumerate(bits[n:n + N_BITS])) for n in range(0, len(bits), N_BITS))
    return donnees.decode("utf-8", errors="replace")   # "replace" : si les octets ne sont pas du texte valide, met un symbole à leur place


# Ordre des pixels : (nombre de pixels, clé) -> permutation aléatoire des indices 0..n-1, identique pour qui écrit et pour qui lit
def ordre_pixels(n_pixels, cle):
    return np.random.default_rng(cle).permutation(n_pixels)


# Cacher : (image, texte, clé) -> nouvelle image avec en-tête et texte dispersés dans le dernier bit
def cacher_disperse(image, texte, cle):
    octets_texte = len(texte.encode("utf-8"))
    bits = [(octets_texte >> k) & 1 for k in range(BITS_ENTETE - 1, -1, -1)] + texte_en_bits(texte)   # longueur + texte
    plate = image.ravel().copy()                 # ravel : la matrice devient une seule file de pixels ; copy : on ne touche pas à l'original
    assert len(bits) <= plate.size, "message trop long pour cette image"
    places = ordre_pixels(plate.size, cle)[:len(bits)]          # les len(bits) premières places de l'ordre aléatoire
    plate[places] = (plate[places] & MASQUE_HAUTS) | np.array(bits, dtype=np.uint8)   # même masque qu'avant, mais seulement à ces places
    return plate.reshape(image.shape)


# Lire : (image, clé) -> texte lu aux mêmes places
def lire_disperse(image, cle):
    plate = image.ravel()
    places = ordre_pixels(plate.size, cle)
    derniers = (plate[places] & 1).tolist()      # & 1 ne garde que le dernier bit de chaque pixel, dans l'ordre de la clé
    octets_texte = sum(b << (BITS_ENTETE - 1 - i) for i, b in enumerate(derniers[:BITS_ENTETE]))   # je reconstitue les 16 bits
    fin = BITS_ENTETE + octets_texte * N_BITS
    if fin > len(derniers):
        return "(en-tête absurde : la clé est-elle fausse ?)"
    return bits_en_texte(derniers[BITS_ENTETE:fin])


img_dispersee = cacher_disperse(img, MESSAGE, CLE)
lu = lire_disperse(img_dispersee, CLE)
print("lu avec la bonne clé :", repr(lu))
assert lu == MESSAGE
print("lu avec une mauvaise clé :", repr(lire_disperse(img_dispersee, CLE + 1))[:70])

diff = np.abs(img_dispersee.astype(np.int16) - img.astype(np.int16))
print("différence maximale :", diff.max(), " pixels changés :", int((diff > 0).sum()), "sur", img.size)
assert diff.max() <= 1

fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
axes[0].imshow(plan(img, BIT_DE_POIDS_FAIBLE), cmap="gray", vmin=0, vmax=1); axes[0].set_title("plan 0 original")
axes[1].imshow(plan(img_dispersee, BIT_DE_POIDS_FAIBLE), cmap="gray", vmin=0, vmax=1); axes[1].set_title("plan 0 avec le message")
for axe in axes:
    axe.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Les deux plans 0 ressemblent à du bruit : à l'œil, impossible de dire lequel contient le message. Et qui lit avec la mauvaise clé ne trouve que des caractères absurdes. Attention pourtant : **bien cacher à la vue ne veut pas dire cacher aux calculs**. Nous le voyons maintenant.
"""),
    md("""
## 7. Les paires de valeurs : un test statistique simple

En 1999, **Andreas Westfeld et Andreas Pfitzmann** (*Attacks on Steganographic Systems*) ont décrit une attaque statistique contre le bit de poids faible. L'idée part d'un fait : changer le dernier bit déplace une valeur **à l'intérieur d'une paire**, `2k` ↔ `2k+1` (par exemple 100 ↔ 101, jamais 101 ↔ 102). L'insertion mélange donc les deux nombres de la paire, et si les bits cachés sont aléatoires (50 % de zéros, 50 % de uns), à la fin **les deux valeurs de chaque paire apparaissent presque le même nombre de fois**.

Une photo intacte, elle, a souvent des paires déséquilibrées. Le test compte combien de pixels ont chaque valeur et compare les deux membres de chaque paire.

**Ce que mesure le khi-deux (χ²) que nous calculons.** Pour chaque paire avec *a* pixels de valeur `2k` et *b* de valeur `2k+1`, le terme `(a − b)² / (a + b)` est petit si les deux comptages sont presque égaux et grand s'ils sont très différents. Nous additionnons les termes et divisons par le nombre de paires : cela donne le **score**. Avec des paires égales "par hasard", le score reste proche de **1** ; bien au-dessus de 1, les paires sont nettement déséquilibrées, comme dans une image non modifiée de ce genre.

Pour les tests, il faut une image plus grande (320 × 240) où toutes les valeurs sont présentes. Nous en utilisons deux versions : une **lisse** et une **retouchée** (assombrie d'un facteur 0,62 puis arrondie, comme lorsqu'on retouche une photo : les comptages des valeurs deviennent irréguliers).
"""),
    code('''
LARGEUR_GRANDE, HAUTEUR_GRANDE = 320, 240        # une image plus grande : il faut beaucoup de pixels pour des statistiques stables
SIGMA_GRANDE = 3.0                               # plus de grain, pour que toutes les valeurs apparaissent
FACTEUR_SOMBRE = 0.62                            # la "retouche" : chaque valeur est multipliée par 0,62 puis arrondie
SEUIL_COMPTAGE = 10                              # on saute les paires qui ont moins de 10 pixels au total (comptages trop petits)
GRAINE_ALEA = 99                                 # graine des bits aléatoires que nous cachons
PARTS = (0.0, 0.25, 0.5, 1.0)                    # quelle part des pixels sert aux bits cachés : 0 %, 25 %, 50 %, 100 %

image_lisse = paysage(LARGEUR_GRANDE, HAUTEUR_GRANDE, 5, sigma=SIGMA_GRANDE)
# retouche : je multiplie, j'arrondis (rint), je garde dans 0..255 et je repasse en uint8
image_retouchee = np.clip(np.rint(image_lisse.astype(float) * FACTEUR_SOMBRE), NOIR, BLANC).astype(np.uint8)


# Comptages : image -> vecteur de 256 nombres, combien de pixels ont chaque valeur 0..255
def comptages(image):
    return np.bincount(image.ravel(), minlength=BLANC + 1)


# Score des paires : image -> khi-deux divisé par le nombre de paires utilisées (environ 1 = paires égales par hasard)
def score_paires(image):
    h = comptages(image).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = comptages de 0,2,4,... ; h[1::2] = comptages de 1,3,5,...
    total = a + b
    utilisables = total >= SEUIL_COMPTAGE        # seulement les paires qui ont assez de pixels
    termes = (a - b) ** 2 / np.where(utilisables, total, 1)   # np.where évite les divisions par zéro dans les paires écartées
    return termes[utilisables].sum() / utilisables.sum()


# Insertion aléatoire : (image, part de pixels utilisés, graine) -> image avec des bits aléatoires dans le dernier bit de cette part de pixels
def coller_bits_aleatoires(image, part, graine):
    rng = np.random.default_rng(graine)
    plate = image.ravel().copy()
    n = int(part * plate.size)                   # combien de pixels nous changeons
    places = rng.permutation(plate.size)[:n]     # n places au hasard
    plate[places] = (plate[places] & MASQUE_HAUTS) | rng.integers(0, 2, n).astype(np.uint8)   # bits aléatoires 0/1
    return plate.reshape(image.shape)


print(f"{'part utilisée':>14} {'lisse':>8} {'retouchée':>10}")
for part in PARTS:
    s_lisse = score_paires(coller_bits_aleatoires(image_lisse, part, GRAINE_ALEA))
    s_retouche = score_paires(coller_bits_aleatoires(image_retouchee, part, GRAINE_ALEA))
    print(f"{part:>13.0%} {s_lisse:>8.2f} {s_retouche:>10.2f}".replace(".", ","))

# Histogramme de quelques paires, avant et après l'insertion à 100 % (image retouchée)
stego_100 = coller_bits_aleatoires(image_retouchee, 1.0, GRAINE_ALEA)
PREMIERE_VALEUR, N_PAIRES_MONTREES = 60, 6       # nous montrons les valeurs 60..71, soit six paires
valeurs = np.arange(PREMIERE_VALEUR, PREMIERE_VALEUR + 2 * N_PAIRES_MONTREES)
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for axe, image, titre in ((axes[0], image_retouchee, "avant"), (axes[1], stego_100, "après (100 % de bits aléatoires)")):
    h = comptages(image)[valeurs]
    couleurs = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in valeurs]   # % 2 : reste de la division par 2, 0 = pair (bleu), 1 = impair (orange)
    axe.bar(valeurs, h, color=couleurs)
    axe.set_title(f"{titre} : pairs (bleu) et impairs (orange)")
    axe.set_xticks(valeurs)
plt.tight_layout()
plt.show()

assert score_paires(image_retouchee) > 10 * score_paires(stego_100)    # la différence est nette ici
'''),
    md("""
Dans l'image retouchée, **avant**, les barres de chaque paire sont très différentes ; **après**, les deux couleurs de chaque paire deviennent presque égales et le score descend vers 1, progressivement quand la part augmente. Dans l'image lisse, le score part plus bas et descend moins.

Ce que nous n'avons **pas** démontré :
- ce test est **simple**, fait pour comprendre l'idée. Si l'image de départ a déjà des paires presque égales, ou si l'on cache peu (la part est basse), le score ne suffit pas ;
- un score seul ne dit pas "il y a un message", il dit seulement "cette image a une statistique qui rappelle celle d'une image contenant des bits aléatoires" ;
- les vrais détecteurs, nés après l'article de 1999, sont **plus raffinés** et fonctionnent même avec des messages courts. Le but de cette cellule est de montrer que cacher dans le dernier bit **change la statistique**, même si l'œil ne voit rien.
"""),
    md("""
## 8. Ce qui détruit le message

Dans une image PNG, chaque valeur reste telle quelle. Mais beaucoup d'images en ligne sont des **JPEG**, un format qui économise de la place en **jetant les détails les plus fins**, justement ceux du dernier bit. Johnson et Jajodia (1998) avertissent d'ailleurs que les méthodes sur le dernier bit ne résistent pas à la compression avec perte. Mesurons-le.

Le test : nous écrivons des bits aléatoires dans tout le plan 0, puis nous faisons subir à l'image plusieurs "dégâts" et nous comptons **combien de bits lus diffèrent de ceux écrits**. Si le message survivait, le pourcentage serait 0 %. Un bit tiré au hasard se trompe dans 50 % des cas : environ 50 % signifie que le message est entièrement perdu.
"""),
    code('''
import io
from PIL import Image

QUALITES_JPEG = (100, 95, 90, 75, 50)            # qualités JPEG à essayer (100 = la meilleure)
GRAINE_MESSAGE = 7                               # graine des bits aléatoires du test


# Pourcentage de bits faux : (bits écrits, image lue) -> % de derniers bits différents de ceux qu'on a écrits
def pourcentage_erreurs(bits_ecrits, image_lue):
    return 100 * float(np.mean((image_lue & 1) != bits_ecrits))   # != compare pixel par pixel ; la moyenne de Vrai/Faux = la part de différents


# Dégât 1 : quantification en multiples de 4 (arrondit chaque valeur au multiple de 4 inférieur)
def arrondir_a_4(image):
    return (image // 4) * 4                      # // = division entière, puis x4 : les deux derniers bits deviennent 0


# Dégât 2 : bruit de +-1 sur la moitié des pixels
def bruit_plus_moins_1(image, graine=GRAINE_MESSAGE):
    rng = np.random.default_rng(graine)
    pas = rng.integers(-1, 2, image.shape) * (rng.random(image.shape) < 0.5)   # -1, 0 ou +1, mais seulement sur la moitié des pixels
    return np.clip(image.astype(np.int16) + pas, NOIR, BLANC).astype(np.uint8)


# Dégât 3 : flou 3 x 3 (chaque pixel devient la moyenne de lui-même et de ses 8 voisins)
def flou_3x3(image):
    f = np.pad(image.astype(float), 1, mode="edge")   # pad : ajoute un cadre de 1 pixel en copiant le bord
    h, w = image.shape
    # additionne les 9 versions de l'image décalées de -1, 0, +1 à la verticale et à l'horizontale, puis divise par 9
    somme = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(somme / 9).astype(np.uint8)


# Dégât 4 : JPEG en mémoire (sans enregistrer de fichier) : (image, qualité) -> image après compression et réouverture
def passer_par_jpeg(image, qualite):
    tampon = io.BytesIO()                        # un "fichier" qui n'existe qu'en mémoire
    Image.fromarray(image, "L").save(tampon, format="JPEG", quality=qualite)   # "L" = gris sur 8 bits
    tampon.seek(0)                               # on revient au début du fichier avant de le relire
    return np.array(Image.open(tampon))


# Dégât 0, pour comparer : PNG en mémoire (compression sans perte)
def passer_par_png(image):
    tampon = io.BytesIO()
    Image.fromarray(image, "L").save(tampon, format="PNG")
    tampon.seek(0)
    return np.array(Image.open(tampon))


bits_ecrits = np.random.default_rng(GRAINE_MESSAGE).integers(0, 2, img.shape).astype(np.uint8)   # un bit aléatoire par pixel
stego_pleine = ecrire_plan_0(img, bits_ecrits)

resultats = {"PNG (sans perte)": pourcentage_erreurs(bits_ecrits, passer_par_png(stego_pleine)),
             "arrondi à des multiples de 4": pourcentage_erreurs(bits_ecrits, arrondir_a_4(stego_pleine)),
             "bruit +-1 sur la moitié des pixels": pourcentage_erreurs(bits_ecrits, bruit_plus_moins_1(stego_pleine)),
             "flou 3x3": pourcentage_erreurs(bits_ecrits, flou_3x3(stego_pleine))}
for q in QUALITES_JPEG:
    resultats[f"JPEG qualité {q}"] = pourcentage_erreurs(bits_ecrits, passer_par_jpeg(stego_pleine, q))

for nom, erreurs in resultats.items():
    print(f"{nom:>34} : {erreurs:5.1f} % de bits faux".replace(".", ","))

assert resultats["PNG (sans perte)"] == 0.0                                 # le PNG conserve tous les bits
assert resultats["JPEG qualité 100"] > 0                                     # même la qualité maximale ne conserve pas tous les bits
assert all(resultats[f"JPEG qualité {q}"] > 40 for q in QUALITES_JPEG if q <= 95)   # à partir de la qualité 95 vers le bas, le message est perdu

fig, axe = plt.subplots(figsize=(9, 3.6))
axe.barh(list(resultats.keys())[::-1], list(resultats.values())[::-1], color="#555555")   # [::-1] inverse l'ordre, pour que le premier soit en haut
axe.axvline(50, color="#cc3333", linestyle="--")      # 50 % = bits tirés au hasard
axe.set_xlabel("bits faux (%)  (la ligne rouge est à 50 % : message perdu)")
plt.tight_layout()
plt.show()
'''),
    md("""
Le PNG conserve tout (0 %). Arrondir, flouter ou compresser avec perte abîme les bits : avec l'arrondi en multiples de 4, le flou et le JPEG de qualité 95 ou moins, l'erreur est d'environ 50 %, c'est-à-dire que le message disparaît ; le bruit de ±1 en fausse à peu près un tiers. Même le JPEG de qualité 100 n'est pas exact : dans cette image les bits faux sont peu nombreux mais pas nuls, et dans un message un seul bit faux peut changer une lettre. Pour qu'un message survive à une recompression, il faut d'autres techniques (qui travaillent sur les coefficients du JPEG, pas sur les pixels) et corriger les erreurs. Ce laboratoire s'arrête ici.
"""),
    md("""
## 9. Trois exercices pour vous

Les solutions ne sont pas données : vous les trouvez en exécutant le code.

**Exercice 1 : capacité.** Une page de livre compte environ 2000 caractères sans accents. Combien de pages cacheriez-vous dans une image 640 × 480 en couleurs avec 1 bit par canal ? Et avec 2 bits ? Utilisez la fonction `capacite`.
"""),
    code('''
# Exercice 1 : combien de pages de 2000 caractères (1 octet chacun) tiennent dans 640 x 480 RVB ?
CARACTERES_PAR_PAGE = 2000
bits_utilises_essai = 1                          # essayez aussi 2
octets_disponibles = capacite(640, 480, CANAUX_RVB, bits_utilises_essai) // BITS_PAR_OCTET
print("pages :", octets_disponibles // CARACTERES_PAR_PAGE)
'''),
    md("""
**Exercice 2 : un autre mot.** La `POLICE` ne contient que cinq lettres. Ajoutez le **L** (5 colonnes, 7 lignes, `#` et `.`) et dessinez le mot "PERLE" (les autres lettres y sont déjà) ou un autre mot de votre choix, en définissant les lettres qui manquent. Puis regardez le plan 0.
"""),
    code('''
# Exercice 2 : ajoutez des lettres à POLICE et changez MOT_A_MOI
POLICE["L"] = ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]
MOT_A_MOI = "PERLE"                              # changez ce mot (n'utilisez que des lettres présentes dans la POLICE)
img_a_moi = ecrire_plan_0(img, mot_en_bitmap(MOT_A_MOI, LARGEUR, HAUTEUR))
plt.figure(figsize=(5, 3.4))
plt.imshow(plan(img_a_moi, BIT_DE_POIDS_FAIBLE), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Exercice 3 : un autre plan.** Si nous cachons la bitmap dans le plan 3 au lieu du plan 0, de combien l'image change-t-elle (différence maximale) et à partir de quand l'œil commence-t-il à voir le mot en surface ? Essayez avec les plans 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Exercice 3 : écrivez la bitmap dans le plan p (pas seulement dans le plan 0)
PLAN_ESSAI = 3                                   # changez de 0 à 7 et relancez


# Écrire dans un plan quelconque : (image, bits, position) -> image dont ce bit est remplacé
def ecrire_dans_plan(image, bits, position):
    masque = BLANC ^ (1 << position)             # ^ = XOR : 255 avec un seul bit éteint, celui de la position
    return (image & masque) | (bits << position) # je mets ce bit à zéro et j'y place le nouveau, décalé à sa place


img_plan = ecrire_dans_plan(img, carte_mot, PLAN_ESSAI)
diff_plan = np.abs(img_plan.astype(np.int16) - img.astype(np.int16)).max()
print(f"plan {PLAN_ESSAI} : différence maximale {diff_plan}")
plt.figure(figsize=(5, 3.4))
plt.imshow(img_plan, cmap="gray", vmin=NOIR, vmax=BLANC)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Pour aller plus loin

- La technique, l'énigme à résoudre à la main et une courte histoire (de l'encre invisible au micropoint) sont dans l'**[article de la partie 9]({ART})**.
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Le paysage est généré par une formule, les mots et les messages sont inventés pour ce notebook. Sources citées : N. F. Johnson et S. Jajodia, « Exploring Steganography: Seeing the Unseen », IEEE Computer, 1998 ; A. Westfeld et A. Pfitzmann, « Attacks on Steganographic Systems », Information Hiding, 1999.*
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
