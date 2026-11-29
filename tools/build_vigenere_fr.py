"""Build and execute the French notebook for 'Cryptographie, partie 3' (chiffre de Vigenère).

Usage: python tools/build_vigenere_fr.py [repo-root]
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
OUT = ROOT / "fr/cryptographie/03-chiffre-de-vigenere-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/french_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-3/?{UTM}"
ART4 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-4/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/fr/cryptographie/01-chiffre-de-cesar-python.ipynb"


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


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

TEXTE_LONG = (
    "Chaque matin, avant que le soleil ne se lève au-dessus des toits du village, Hélène poussait la porte de la "
    "boulangerie et allumait le four. L'odeur du pain chaud montait lentement dans la rue, et les premiers voisins "
    "venaient chercher leur baguette en bâillant. Hélène connaissait tout le monde : elle savait qui aimait la mie "
    "bien blanche, qui préférait la croûte très cuite, et qui oubliait chaque semaine son porte-monnaie sur le "
    "comptoir. Vers neuf heures, quand la file des clients devenait plus courte, elle servait un café à la vieille "
    "couturière d'en face, et les deux femmes parlaient du temps, des enfants et des projets de l'été. L'après-midi, "
    "la boulangère traversait la place pour aller cueillir des herbes dans le jardin derrière l'église, car elle "
    "aimait glisser un peu de romarin dans sa pâte à brioche. Au retour, elle trouvait souvent un petit mot glissé "
    "sous la porte : une commande pour un anniversaire, un gâteau pour une fête de famille, ou simplement un "
    "remerciement. Le soir, une fois les volets fermés, elle s'asseyait derrière le comptoir et préparait la pâte "
    "du lendemain, en écoutant la radio à voix basse. Elle ne se plaignait jamais de se lever si tôt : le village "
    "dormait encore, la rue était silencieuse, et ces heures calmes lui appartenaient."
)

cells = [
    md(f"""
# Quand César ne suffit plus : le laboratoire sur le chiffre de Vigenère

Voici le laboratoire de la **[partie 3 de la série sur la cryptographie]({ART3})** de CoinBack Edu.
L'article raconte l'histoire d'Alberti, de Bellaso et de Vigenère, présente la table et propose deux énigmes à résoudre avec papier et crayon : **résolvez-les d'abord là-bas**, leurs solutions ne sont pas ici.
Dans ce notebook, c'est l'ordinateur qui travaille, sur des exemples nouveaux : d'autres clés, d'autres messages.

Une petite carte des termes (vous les retrouverez définis au fur et à mesure) :

- **texte clair** : le message avant de le chiffrer ; **texte chiffré** : après ;
- **clé** : le mot qui décide *de combien* décaler chaque lettre (chez César c'était un seul nombre, ici c'est un mot) ;
- **fréquence** : combien de fois, sur cent lettres, une certaine lettre apparaît.

Nous ferons cinq choses :

1. chiffrer et déchiffrer avec un mot-clé, par le même calcul que celui qu'on fait sur la table ;
2. afficher la **table de Vigenère** et vérifier qu'elle donne les mêmes résultats que le calcul ;
3. voir avec un graphique **pourquoi le comptage des lettres ne marche plus** ;
4. essayer **toutes** les clés courtes, et compter pourquoi, avec une clé longue, c'est impossible ;
5. entrevoir l'astuce de la partie 4 : une clé de 4 lettres fait **quatre chiffres de César mélangés**.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 0. Les outils de base : des lettres qui deviennent des nombres

Pour que l'ordinateur puisse calculer, chaque lettre devient un nombre : A = 0, B = 1, … Z = 25. Chiffrer, c'est **additionner** au nombre de la lettre celui de la lettre de la clé ; si l'on dépasse 25, on repart de 0 (on dit « modulo 26 »). Déchiffrer, c'est **soustraire**.

Le message est toujours « nettoyé » de la même façon : tout en majuscules, sans accents, espaces ni ponctuation. `normaliser` s'en charge.
"""),
    code('''
import unicodedata

def normaliser(texte):
    """Texte quelconque -> seulement des lettres A-Z majuscules, sans accents, espaces ni ponctuation."""
    texte = texte.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    # NFD sépare la lettre de son accent (« é » devient « e » + accent)...
    decompose = unicodedata.normalize("NFD", texte)
    # ...ainsi, en ne gardant que les lettres de A à Z, l'accent disparaît avec les espaces et la ponctuation
    return "".join(c for c in decompose.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # dans Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
LETTRES = 26      # les lettres de l'alphabet que nous utilisons : de A à Z

def lettre_vers_nombre(lettre):
    """Lettre -> nombre : A = 0, B = 1, ... Z = 25."""
    return ord(lettre) - ORD_A

def nombre_vers_lettre(nombre):
    """Nombre -> lettre : 0 = A, 1 = B, ... Le % 26 fait repartir de A après le Z."""
    return chr(nombre % LETTRES + ORD_A)

print(normaliser("Ça va, où est l'œuf ?"))
print(lettre_vers_nombre("D"), nombre_vers_lettre(3))
'''),
    md("""
### Le calcul, pas à pas

Python connaît les lettres sous forme de codes numériques (Unicode) : `ord("A")` vaut 65, `ord("B")` 66, et ainsi de suite jusqu'à `ord("Z")` = 90. Nous voulons A = 0, donc nous retranchons `ORD_A`. Pour revenir en arrière, du nombre à la lettre, on rajoute `ORD_A`.
Le `% 26` (« reste de la division par 26 ») fait repartir de A après le Z.
Essayons les cas extrêmes : A + A (rien ne bouge), Z + Z (dépasse 25 et doit « faire le tour »), puis les soustractions, dont une qui descend sous zéro. En Python, le `%` donne toujours un résultat de 0 à 25, même avec un nombre négatif.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = lettre_vers_nombre(x) + lettre_vers_nombre(y)
    print(f"{x} + {y} :  {lettre_vers_nombre(x)} + {lettre_vers_nombre(y)} = {n},  {n} % 26 = {n % LETTRES}  ->  {nombre_vers_lettre(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = lettre_vers_nombre(x) - lettre_vers_nombre(y)
    print(f"{x} - {y} :  {lettre_vers_nombre(x)} - {lettre_vers_nombre(y)} = {n},  {n} % 26 = {n % LETTRES}  ->  {nombre_vers_lettre(n)}")
'''),
    md("""
## 1. Chiffrer et déchiffrer avec un mot-clé

Le chiffre de Vigenère est un César dont le décalage **change à chaque lettre** : on écrit le mot-clé sous le message, répété autant de fois qu'il faut, et chaque lettre du message se décale de la valeur de la lettre de la clé située dessous (A = 0 cran, B = 1 cran, C = 2 crans, …).

- `repeter_cle` allonge la clé jusqu'à la longueur du message ;
- `chiffrer` additionne lettre à lettre ; `dechiffrer` soustrait.
"""),
    code('''
def repeter_cle(cle, n):
    """Clé courte -> clé longue de n lettres, en la répétant en boucle (PHARE devient PHAREPHAREPHARE...)."""
    # on copie la clé assez de fois pour couvrir n lettres, puis on coupe le surplus avec [:n]
    return (cle * (n // len(cle) + 1))[:n]

def chiffrer(texte, cle):
    """Chiffre avec Vigenère : chaque lettre se décale de la valeur de la lettre de la clé située dessous."""
    longue = repeter_cle(cle, len(texte))
    # zip(texte, longue) place côte à côte les lettres de même position : (texte[0], longue[0]), (texte[1], longue[1]), ...
    return "".join(nombre_vers_lettre(lettre_vers_nombre(t) + lettre_vers_nombre(k)) for t, k in zip(texte, longue))

def dechiffrer(chiffre, cle):
    """Déchiffre avec Vigenère : l'opération inverse, on soustrait au lieu d'additionner."""
    longue = repeter_cle(cle, len(chiffre))
    # le % 26 dans nombre_vers_lettre remet aussi d'aplomb les résultats négatifs
    return "".join(nombre_vers_lettre(lettre_vers_nombre(c) - lettre_vers_nombre(k)) for c, k in zip(chiffre, longue))

message = normaliser("Le train part à sept heures du quai deux")
cle = "PHARE"
chiffre = chiffrer(message, cle)

# on affiche les trois textes l'un sous l'autre, par groupes de 20 lettres, pour voir quelle clé tombe sous quelle lettre
longue = repeter_cle(cle, len(message))
for i in range(0, len(message), 20):
    print("Clair :  ", message[i:i + 20])
    print("Clé :    ", longue[i:i + 20])
    print("Chiffré :", chiffre[i:i + 20])
    print()

print("Déchiffré :", dechiffrer(chiffre, cle))
print("On retrouve le message ?", dechiffrer(chiffre, cle) == message)
'''),
    md("""
**Un cas particulier.** Si la clé n'a **qu'une lettre**, chaque lettre se décale toujours de la même quantité : c'est exactement le chiffre de César. Le Vigenère est donc un César « à plusieurs vitesses ».
Avec la clé `D` (D = 3) on obtient le César de décalage 3 ; avec la clé `A` (A = 0) rien ne change.
"""),
    code('''
print(chiffrer("BONJOURMONDE", "D"))   # César de décalage 3 : chaque lettre avance de 3 crans
print(chiffrer("BONJOURMONDE", "A"))   # A = 0 cran : le texte reste identique
print(chiffrer("BONJOURMONDE", "DA"))  # deux lettres : on décale de 3, puis de 0, puis de 3, puis de 0...
'''),
    md("""
## 2. La table de Vigenère, affichée par l'ordinateur

Dans l'article, la table est un outil à toucher. Ici nous la **construisons** : la ligne de la lettre-clé `K` est l'alphabet qui commence par `K`. Pour chiffrer, on cherche la lettre claire dans la colonne du haut, la lettre-clé dans la ligne de gauche, et on lit le croisement.

Nous la construisons avec le calcul précédent : dans la ligne `K` et la colonne `T` se trouve la lettre `T + K`. Puis nous vérifions, sur **les 676 cases** (26 × 26), que lire la table et faire l'addition donnent le même résultat.
"""),
    code('''
ALPHABET = "".join(nombre_vers_lettre(n) for n in range(LETTRES))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# une ligne par lettre-clé : la ligne K contient, dans l'ordre, T + K pour chaque lettre T de l'alphabet
table = {k: "".join(nombre_vers_lettre(lettre_vers_nombre(t) + lettre_vers_nombre(k)) for t in ALPHABET) for k in ALPHABET}

print("    " + " ".join(ALPHABET))          # l'en-tête : les lettres claires, en colonnes
for k in ALPHABET:
    print(f"{k}   " + " ".join(table[k]))   # à gauche la lettre-clé, puis sa ligne

# vérification : la case (ligne k, colonne t) est toujours égale au résultat de chiffrer(t, k)
tout_egal = all(table[k][lettre_vers_nombre(t)] == chiffrer(t, k) for k in ALPHABET for t in ALPHABET)
print("\\nLa table et le calcul donnent toujours le même résultat ?", tout_egal)
'''),
    md("""
À noter : chaque ligne est un chiffre de César (l'alphabet décalé), et chaque lettre apparaît **une seule fois** par ligne et par colonne. C'est pourquoi la lettre claire ne se « perd » pas : en connaissant la lettre-clé, on la retrouve dans sa ligne.
"""),
    md("""
## 3. Pourquoi le comptage des lettres ne marche plus

Avec César, la lettre la plus fréquente du texte chiffré est celle en laquelle s'est transformée la lettre la plus fréquente de la langue (en français, le **E**) : il suffit de compter, c'est la méthode d'al-Kindi. Voyons-le sur un vrai texte, puis chiffrons le même texte avec Vigenère et comparons.

Le texte est un court récit **écrit pour ce laboratoire** (environ 1 000 lettres). Nous calculons la fréquence de chaque lettre, en pourcentage.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TEXTE = normaliser("""@@TEXTE@@""")
print(len(TEXTE), "lettres")

def frequences(texte):
    """Pour chaque lettre A-Z, le pourcentage de fois où elle apparaît dans le texte."""
    # Counter compte combien de fois chaque lettre apparaît ; .get(l, 0) donne 0 pour les lettres jamais présentes
    comptage = Counter(texte)
    return [100 * comptage.get(l, 0) / len(texte) for l in ALPHABET]

def lettre_la_plus_frequente(texte):
    """La lettre qui apparaît le plus souvent et son pourcentage."""
    f = frequences(texte)
    # max avec key=... cherche l'indice du pourcentage le plus haut ; puis on repasse de l'indice à la lettre
    i = max(range(LETTRES), key=lambda n: f[n])
    return ALPHABET[i], f[i]

cesar = chiffrer(TEXTE, "K")            # clé d'une seule lettre : c'est un César (K = 10 crans)
vigenere = chiffrer(TEXTE, "VOILIER")   # clé de 7 lettres : un vrai Vigenère

for nom, texte in [("en clair", TEXTE), ("César (K)", cesar), ("Vigenère (VOILIER)", vigenere)]:
    lettre, pourcentage = lettre_la_plus_frequente(texte)
    print(f"{nom:20} lettre la plus fréquente : {lettre}  {pourcentage:.1f} %")
print(f"Si toutes les lettres étaient égales, ce serait {100 / LETTRES:.1f} % chacune.")
'''),
    code('''
fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # trois graphiques l'un sur l'autre, avec la même échelle verticale
for axe, (titre, texte) in zip(axes, [("Texte en clair", TEXTE),
                                      ("Chiffré avec César (clé K)", cesar),
                                      ("Chiffré avec Vigenère (clé VOILIER)", vigenere)]):
    f = frequences(texte)
    maximum = max(f)
    # les barres les plus hautes en or, les autres en gris : on voit ainsi où sont les pics
    axe.bar(list(ALPHABET), f, color=["#c9a227" if v == maximum else "#999" for v in f])
    axe.set_title(titre, fontsize=10)
    axe.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
Dans le premier graphique, il y a des pics nets (le **E** domine, puis les voyelles et quelques consonnes) et des lettres presque absentes. Avec César, le dessin est **identique mais décalé** : les pics sont les mêmes, à d'autres endroits. Avec Vigenère, les pics **s'aplatissent**, parce qu'une même lettre claire devient, selon sa position, des lettres différentes.

Le comptage ne marche que si chaque lettre chiffrée dépend d'**un seul** décalage. Nous le mettons à l'épreuve dans la section suivante.
"""),
    md("""
## 4. Essayer toutes les clés

Si la clé est courte, un ordinateur peut **essayer toutes les clés**. Pour reconnaître quel essai donne un texte français, nous utilisons les **bigrammes** : les couples de lettres consécutives. En français `ES`, `LE`, `EN` sont très fréquents, `QX` n'existe pas.
Nous avons compté les bigrammes de *Madame Bovary* de Flaubert (plus de 500 000 lettres ; on ne compte que les couples à l'intérieur d'un mot). Pour chaque couple, nous calculons combien il est **plus probable en français que dans des lettres tirées au hasard**, puis nous faisons la moyenne en prenant le logarithme.
Le **score** est négatif ou proche de 0 pour des lettres au hasard et nettement positif pour du français. Un couple très rare ne compte jamais moins que −2, pour qu'un seul accident ne condamne pas un texte entier. La moyenne par couple permet de comparer des textes de longueurs différentes.
"""),
    code('''
import math

# Comptage des couples de lettres dans Madame Bovary (G. Flaubert, 1857), environ 418 000 couples.
BIGRAMMES = @@BIGRAMMES@@
TOTAL = @@TOTAL@@
COUPLES_POSSIBLES = LETTRES * LETTRES   # 26 x 26 = 676 couples de lettres possibles
PLANCHER = -2.0                          # un couple très rare ne compte jamais moins que cela

def score(texte):
    """Ressemblance au français : plus le nombre est élevé, plus le texte y ressemble (négatif ou proche de 0 = lettres au hasard)."""
    total = 0.0
    for i in range(len(texte) - 1):    # fenêtre de deux lettres qui avance d'une lettre à la fois
        # probabilité = (fois vues + 1) / (total + 676) ; le +1 évite une probabilité nulle pour les couples jamais vus
        proba = (BIGRAMMES.get(texte[i:i + 2], 0) + 1) / (TOTAL + COUPLES_POSSIBLES)
        # le logarithme transforme le produit de beaucoup de probabilités en somme, sans arrondi à zéro ;
        # COUPLES_POSSIBLES * proba compare au hasard, et max(PLANCHER, ...) borne l'effet d'un couple très rare
        total += max(PLANCHER, math.log(COUPLES_POSSIBLES * proba))
    return total / (len(texte) - 1)    # moyenne par couple

for essai in ["LETRAINPARTALASEPT", "RLNTEIAPTARLAESTAP", "QXZKWJVBNMPLTRSXQZ"]:
    print(f"{essai:20} {score(essai):6.2f}")
'''),
    md("""
Le premier est une phrase française, le deuxième a les **mêmes lettres** mélangées, le troisième est au hasard : le score les sépare nettement.

**Premier essai : César contre Vigenère.** Avec César, il n'y a que 26 clés possibles (une par lettre) : nous les essayons toutes et gardons celle qui donne le meilleur score. Faisons-le sur les deux textes chiffrés de la section 3, celui de César (clé `K`) et celui de Vigenère (clé `VOILIER`), en appliquant **une seule** lettre-clé à tout le texte.
"""),
    code('''
def casser_cesar(chiffre):
    """Essaie les 26 lettres-clés sur tout le texte : renvoie (score, lettre, texte) de l'essai le meilleur."""
    # pour chaque lettre de l'alphabet, on déchiffre tout le texte avec cette seule lettre et on calcule le score ;
    # max choisit le tuple dont le premier élément (le score) est le plus haut
    return max((score(dechiffrer(chiffre, k)), k, dechiffrer(chiffre, k)) for k in ALPHABET)

for nom, texte in [("César (K)", cesar), ("Vigenère (VOILIER)", vigenere)]:
    s, k, lu = casser_cesar(texte)
    print(f"{nom:20} meilleur : {k}  score {s:.2f}  {lu[:45]}...")
'''),
    md("""
Avec César, la méthode retrouve la clé `K` et le texte se lit, avec un score de vrai français. Avec Vigenère, la **meilleure** des 26 lettres donne des lettres sans sens et un score bien plus bas : aucune lettre seule ne peut déchiffrer un texte dont le décalage change à chaque position.
C'est pourquoi ce chiffre a résisté pendant environ trois siècles.

**Deuxième essai : toutes les clés de 3 lettres.** Voici maintenant un message nouveau, chiffré avec une clé de **3 lettres** que nous « oublions » : à partir d'ici, la variable `intercepte` est tout ce que voit celui qui espionne.
`itertools.product(ALPHABET, repeat=3)` produit, l'une après l'autre, **toutes** les combinaisons de trois lettres (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

intercepte = chiffrer(normaliser("Je viens chercher le pain de seigle chez le boulanger avant que la neige ne tombe"), "MER")
print("Intercepté :", intercepte, len(intercepte), "lettres")

def essayer_toutes_les_cles(chiffre, longueur):
    """Essaie chaque clé de cette longueur : renvoie la liste (score, clé), de la meilleure à la pire."""
    resultats = []
    # product(ALPHABET, repeat=longueur) donne toutes les suites de cette longueur ; "".join les transforme en mots
    for lettres_cle in product(ALPHABET, repeat=longueur):
        cle_essai = "".join(lettres_cle)
        resultats.append((score(dechiffrer(chiffre, cle_essai)), cle_essai))
    # les tuples se trient d'après leur premier élément (le score) ; reverse=True met le plus haut en tête
    return sorted(resultats, reverse=True)

classement = essayer_toutes_les_cles(intercepte, 3)
print(len(classement), "clés essayées (26 x 26 x 26)")
print(f"{'clé':>5} {'score':>7}  début du texte déchiffré")
for s, k in classement[:5]:
    print(f"{k:>5} {s:7.2f}  {dechiffrer(intercepte, k)[:40]}")
'''),
    md("""
En première place, un score nettement plus haut que les autres, et le texte déchiffré **se lit** : la clé est trouvée, sans rien savoir d'elle.

**Et avec une clé plus longue ?** Chaque lettre de plus multiplie le nombre de clés par 26. Comptons, et estimons le temps qu'il faudrait si l'ordinateur essayait **un milliard de clés par seconde** (une hypothèse généreuse : chaque essai demande aussi de déchiffrer et de calculer le score).
"""),
    code('''
ESSAIS_PAR_SECONDE = 1_000_000_000   # hypothèse : un milliard de clés par seconde
SECONDES_PAR_AN = 60 * 60 * 24 * 365

print(f"{'lettres':>8} {'clés possibles':>28}  temps à un milliard d'essais par seconde")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    cles = LETTRES ** n    # pour chaque place, 26 choix indépendants
    secondes = cles / ESSAIS_PAR_SECONDE
    if secondes < 1:
        temps = "moins d'une seconde"
    elif secondes < 3600:
        temps = f"{secondes / 60:.1f} minutes"
    elif secondes < 3600 * 24:
        temps = f"{secondes / 3600:.1f} heures"
    elif secondes < SECONDES_PAR_AN:
        temps = f"{secondes / 86400:.1f} jours"
    else:
        temps = f"{secondes / SECONDES_PAR_AN:,.0f} ans"
    print(f"{n:8} {cles:28,}  {temps}")
'''),
    md("""
Avec 3 ou 4 lettres, l'ordinateur termine en un éclair ; avec 8 lettres il faut quelques minutes, avec 10 quelques jours, avec 12 environ trois ans, avec 20 lettres des centaines de milliards d'années, soit des dizaines de fois l'âge de l'Univers (environ 13,8 milliards d'années).
**Attention :** cela ne veut pas dire que le Vigenère à clé longue soit sûr. La force brute est la méthode la plus naïve : dans la **partie 4**, nous verrons comment trouver la longueur de la clé *sans* les essayer toutes, et le chiffre tombe quand même.
"""),
    md("""
## 5. Un indice pour la partie 4 : quatre Césars mélangés

Une clé de 4 lettres utilise la première lettre aux positions 1, 5, 9, 13… la deuxième aux positions 2, 6, 10, 14… et ainsi de suite. Si l'on **sait** que la clé fait 4 lettres, on peut ranger le texte chiffré en **4 colonnes** : dans la première, les lettres des positions 1, 5, 9… ; dans la deuxième, celles des positions 2, 6, 10… Et dans chaque colonne le décalage est toujours le même : **c'est un chiffre de César**.

Ici la clé est connue ; comment on découvre sa longueur quand on l'ignore, nous le verrons dans la partie 4.
"""),
    code('''
CLE_5 = "ROSE"    # une clé de 4 lettres
LONGUEUR = len(CLE_5)
chiffre_long = chiffrer(TEXTE, CLE_5)

def colonnes(texte, combien):
    """Découpe le texte en `combien` colonnes : la 1re a les lettres 1, 1+combien, ..., la 2e les lettres 2, 2+combien, ..."""
    # texte[j::combien] part de la lettre j et saute de `combien` en `combien`
    return [texte[j::combien] for j in range(combien)]

colonnes_chiffrees = colonnes(chiffre_long, LONGUEUR)
colonnes_claires = colonnes(TEXTE, LONGUEUR)

for j in range(LONGUEUR):
    # la colonne j du chiffré est-elle le César de la colonne j du clair avec la seule lettre-clé j ?
    est_un_cesar = chiffrer(colonnes_claires[j], CLE_5[j]) == colonnes_chiffrees[j]
    print(f"colonne {j + 1} : {colonnes_chiffrees[j][:30]}...   est un César avec la lettre-clé {CLE_5[j]} ? {est_un_cesar}")
'''),
    code('''
COLONNES_ESSAI = 4    # combien de colonnes nous faisons : ici nous savons que la clé fait 4 lettres

colonnes_essai = colonnes(chiffre_long, COLONNES_ESSAI)
fig, axes = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, axe in enumerate(axes.flat):    # .flat parcourt les quatre cases du 2x2 l'une après l'autre
    f = frequences(colonnes_essai[j])
    maximum = max(f)
    axe.bar(list(ALPHABET), f, color=["#c9a227" if v == maximum else "#999" for v in f])
    axe.set_title(f"colonne {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

lettre, pourcentage = lettre_la_plus_frequente(chiffre_long)
print(f"Dans le texte chiffré entier, la lettre la plus fréquente est {lettre} avec {pourcentage:.1f} %.")
for j in range(COLONNES_ESSAI):
    lettre, pourcentage = lettre_la_plus_frequente(colonnes_essai[j])
    print(f"Dans la colonne {j + 1} : {lettre} avec {pourcentage:.1f} %.")
'''),
    md("""
Dans le texte entier, la distribution est plate, mais **colonne par colonne** les pics reviennent : chaque colonne n'a qu'un seul décalage, donc ses pics sont ceux du français, simplement décalés. Il suffit de découper le texte comme il faut et chacun des quatre morceaux se casse comme un César.

**À vous.** Dans la cellule ci-dessus, changez `COLONNES_ESSAI` de 4 à 3 (ou à 5) et relancez : les colonnes ne correspondent plus aux tours de la clé et les barres redeviennent basses et uniformes. Reste une question : si l'on ne connaît pas la longueur de la clé, comment la découvrir ? La partie 4 y répond.
"""),
    md(f"""
## Pour aller plus loin

- L'histoire complète, la table et les deux énigmes sont dans l'**[article de la partie 3]({ART3})**.
- Dans la **[partie 4]({ART4})**, nous voyons comment on casse le Vigenère sans essayer toutes les clés.
- Pour réviser César et l'analyse des fréquences : [le notebook de la partie 1]({NB1}).
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Le récit et les messages de ce notebook sont inventés ; les bigrammes sont comptés sur* Madame Bovary *de Gustave Flaubert (1857, parties I-III, fr.wikisource.org, domaine public).*
"""),
]

# les marqueurs @@...@@ des cellules de code sont remplacés par les vraies données
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TEXTE@@", TEXTE_LONG).replace("@@BIGRAMMES@@", BIGRAM_LITERAL).replace("@@TOTAL@@", str(BIGRAM_TOTAL))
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
