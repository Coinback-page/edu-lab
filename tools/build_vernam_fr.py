"""Build (and execute) the French notebook for 'Cryptographie, partie 5' (running key, one-time pad) for the edu-lab repo.

Usage: python tools/build_vernam_fr.py [repo-root]
Writes fr/cryptographie/05-masque-jetable-python.ipynb with its outputs filled in
(the cells are executed in one namespace, stdout captured).
"""
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/cryptographie/05-masque-jetable-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/french_bigrams.json").read_text(encoding="utf-8"))
LIVRE = (ROOT / "tools/bovary_opening.txt").read_text(encoding="utf-8").strip()
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART5 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-5/?{UTM}"
ART6 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-6/?{UTM}"
ART1 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-1/?{UTM}"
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

cells = [
    md(f"""
# Masque jetable en Python : clé tirée d'un livre, clé aléatoire, clé réutilisée

Voici le laboratoire de la **[partie 5 de la série sur la cryptographie]({ART5})** de CoinBack Edu.
L'article explique pourquoi le chiffre de Vernam (le *masque jetable*, en anglais *one-time pad*) est inviolable à trois conditions : la clé doit être **aléatoire**, **aussi longue que le message** et **utilisée une seule fois**.
Il propose aussi deux énigmes : **résolvez-les d'abord là-bas**, leurs solutions ne sont pas ici. Dans ce notebook, tous les messages et toutes les clés sont nouveaux.

Nous ferons cinq choses :

1. chiffrer avec une clé aussi longue que le message mais tirée d'un livre, et voir que l'examen de Kasiski ne trouve plus rien ;
2. laisser l'ordinateur retrouver cette clé, en faisant glisser un mot probable le long du texte chiffré ;
3. chiffrer **comme il faut**, avec une vraie clé aléatoire, en lettres puis en octets ;
4. vérifier que, sans la clé, un même texte chiffré peut dire n'importe quel message de la même longueur ;
5. voir ce qui arrive quand deux messages sont chiffrés avec la **même** clé, comme dans le projet Venona, et lire les deux.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 0. Les outils de base

Comme dans l'article, nous écrivons les messages en lettres de A à Z, **sans accents, espaces ni ponctuation** (`é` devient `E`, `œ` devient `OE`) et nous comptons **A = 0, B = 1, …, Z = 25**.
Chiffrer, c'est **additionner** lettre à lettre le message et la clé, en repartant de A après le Z (par exemple R + G = 17 + 6 = 23 = X) ; déchiffrer, c'est **soustraire**, en ajoutant 26 si le résultat est négatif.

Nous aurons aussi besoin d'un *juge* qui dise si une suite de lettres ressemble à du français. Il se fonde sur les **bigrammes**, c'est-à-dire les couples de lettres consécutives : en français `ES`, `LE`, `EN` sont très fréquents, `QX` ou `ZK` n'existent pas.
Nous avons compté les bigrammes de *Madame Bovary* de Flaubert (environ 540 000 lettres, texte de Wikisource en français, accents retirés).
Pour chaque couple, nous calculons combien il est **plus probable en français que dans des lettres tirées au hasard** (il y a 26 × 26 = 676 couples possibles, donc 1/676 de chances chacun), puis nous faisons la moyenne en prenant le logarithme.
Le **score** obtenu est autour de 0 pour des lettres au hasard et nettement positif (souvent plus de 1) pour du français. Un couple très rare ne compte jamais moins que −2, pour qu'un seul accident ne condamne pas un texte entier.
"""),
    code(f'''
import math
import secrets
import unicodedata
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def normaliser(texte):
    """Seulement des lettres A-Z majuscules : ni accents, ni espaces, ni ponctuation."""
    texte = texte.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    # NFD sépare la lettre de son accent (« é » devient « e » + accent)...
    decompose = unicodedata.normalize("NFD", texte)
    # ...ainsi, en ne gardant que les lettres de A à Z, l'accent disparaît avec les espaces et la ponctuation
    return "".join(c for c in decompose.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # dans Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def lettre_vers_nombre(lettre):
    """A = 0, B = 1, ... Z = 25."""
    return ord(lettre) - ORD_A

def nombre_vers_lettre(nombre):
    """0 = A, 1 = B, ... 25 = Z ; % 26 : après le Z, on repart de A."""
    return chr(nombre % 26 + ORD_A)

def additionner(a, b):
    """Additionne deux textes lettre à lettre (A = 0 ... Z = 25), en repartant de A après le Z."""
    # zip(a, b) met côte à côte les lettres de même position : (a[0], b[0]), (a[1], b[1]), ...
    return "".join(nombre_vers_lettre(lettre_vers_nombre(x) + lettre_vers_nombre(y)) for x, y in zip(a, b))

def soustraire(a, b):
    """Soustrait deux textes lettre à lettre : a moins b ; le % 26 de Python ramène un résultat négatif entre 0 et 25."""
    # même schéma que l'addition, avec un moins : déchiffrer est l'opération inverse de chiffrer
    return "".join(nombre_vers_lettre(lettre_vers_nombre(x) - lettre_vers_nombre(y)) for x, y in zip(a, b))

def repeter(cle, n):
    """Clé courte -> clé de n lettres, en la répétant (PONT devient PONTPONTPONT...)."""
    # on copie la clé assez de fois pour couvrir n lettres, puis [:n] coupe l'excédent
    return (cle * (n // len(cle) + 1))[:n]
'''),
    md("""
Vérifions la logique sur les cas extrêmes. Python sait seulement additionner des **nombres** : `lettre_vers_nombre` transforme chaque lettre en nombre (A = 0 … Z = 25) en soustrayant le code Unicode de A (`ORD_A`, 65). Après l'opération, `% 26` ramène le résultat entre 0 et 25, ce qui revient à repartir de A après le Z. Avec la soustraction, le `%` de Python donne toujours un résultat positif : −25 devient 1.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    somme = lettre_vers_nombre(x) + lettre_vers_nombre(y)
    print(f"{x} + {y} -> {lettre_vers_nombre(x)} + {lettre_vers_nombre(y)} = {somme} ; {somme} % 26 = {somme % 26} -> {nombre_vers_lettre(somme)}")
for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    diff = lettre_vers_nombre(x) - lettre_vers_nombre(y)
    print(f"{x} - {y} -> {lettre_vers_nombre(x)} - {lettre_vers_nombre(y)} = {diff} ; {diff} % 26 = {diff % 26} -> {nombre_vers_lettre(diff)}")
'''),
    code(f'''
# Comptage des couples de lettres dans Madame Bovary (G. Flaubert, 1857), texte de Wikisource en français.
BIGRAMMES = {BIGRAM_LITERAL}
TOTAL = {BIGRAM_TOTAL}

def score(texte):
    """Ressemblance au français : plus le nombre est élevé, plus le texte y ressemble."""
    total = 0.0
    for i in range(len(texte) - 1):    # fenêtre de deux lettres qui avance d'une lettre à la fois
        # probabilité = (fois vues + 1) / (total + 676) ; le +1 évite une probabilité nulle pour les couples jamais vus
        proba = (BIGRAMMES.get(texte[i:i + 2], 0) + 1) / (TOTAL + 676)
        # le logarithme transforme le produit de beaucoup de probabilités en somme, sans arrondi à zéro ;
        # 676 * proba compare au hasard, et max(-2.0, ...) borne l'effet d'un couple très rare
        total += max(-2.0, math.log(676 * proba))
    return total / (len(texte) - 1)

for essai in ["LEPROVISEURENTRA", "RAEUNLSEEEPVTORI", "QXZKWJVBNMPLTRSX"]:
    print(f"{{essai:20}} {{score(essai):6.2f}}")
'''),
    md("""
Le premier texte est du français, le deuxième est le même mélangé, le troisième est du bruit : les scores le disent.
"""),
    md("""
## 1. La clé tirée d'un livre : plus de répétitions

Deux correspondants gardent la même édition d'un livre et utilisent ses lettres, l'une après l'autre, comme clé. C'est la **clé courante** (en anglais *running key*), baptisée ainsi par William Friedman.
Voici le début de *Madame Bovary* (Gustave Flaubert, 1857, première partie, chapitre I ; texte de l'édition Louis Conard, 1910, sur Wikisource, domaine public).
"""),
    code(f'''
TEXTE_LIVRE = """{LIVRE}"""

LIVRE = normaliser(TEXTE_LIVRE)
print(len(LIVRE), "lettres de clé disponibles")
print(LIVRE[:60], "...")
'''),
    md("""
Chiffrons un message de 175 lettres, **nouveau** (il ne vient pas de l'article), avec deux clés différentes : le début du livre, et un mot de quatre lettres répété (PONT).
Nous y avons mis exprès des phrases qui se répètent, comme dans un vrai message, pour voir ce que l'examen de Kasiski en fait.
Rappel de la partie 4 : Kasiski cherche dans le texte chiffré les **séquences répétées** (ici, de quatre lettres). Si la clé revient tous les *n* caractères, deux mots identiques qui tombent à la même place dans un tour de la clé donnent la même séquence chiffrée, et la **distance** entre les deux est un multiple de *n*.
"""),
    code('''
message = normaliser(
    "Les colonnes de l'armée quittent la ville avant le lever du jour. "
    "Les colonnes de l'arrière garde quittent la gare après le coucher du soleil. "
    "Les chevaux des colonnes attendent les ordres de la ville avant le départ")
n = len(message)
print(n, "lettres")

chiffre_livre = additionner(message, LIVRE[:n])
chiffre_pont = additionner(message, repeter("PONT", n))

def sequences_repetees(texte, longueur=4):
    """Séquences de `longueur` lettres qui apparaissent plus d'une fois -> leurs positions."""
    positions = {}
    for i in range(len(texte) - longueur + 1):    # fenêtre qui avance d'une lettre à la fois
        # setdefault crée une liste vide la première fois qu'on voit la séquence, puis on y ajoute la position
        positions.setdefault(texte[i:i + longueur], []).append(i)
    # on ne garde que les séquences vues au moins deux fois
    return {s: p for s, p in positions.items() if len(p) > 1}

def distances(repetees):
    """Écarts entre positions consécutives d'une même séquence, pour toutes les séquences."""
    # zip(pos, pos[1:]) forme les paires de positions voisines ; b - a est la distance
    return [b - a for pos in repetees.values() for a, b in zip(pos, pos[1:])]

for nom, texte in [("clé tirée du livre", chiffre_livre), ("clé PONT", chiffre_pont)]:
    rep = sequences_repetees(texte)
    print(f"{nom:20} : {len(rep)} séquences répétées")

print()
d = distances(sequences_repetees(chiffre_pont))
print("Distances avec la clé PONT :", sorted(Counter(d).items()))
'''),
    md("""
Avec la clé courte, l'examen trouve 25 séquences répétées, et toutes les distances sont des multiples de 4 : on lit la longueur de la clé. Avec la clé du livre, **aucune** répétition : la clé ne revient jamais, il n'y a plus de période à chercher.
Le calcul final de Kasiski est le plus grand diviseur commun des distances :
"""),
    code('''
from math import gcd
from functools import reduce

# reduce applique gcd (plus grand commun diviseur) à toute la liste ; avec la clé courte, un multiple de 4
print("PGCD des distances :", reduce(gcd, d), "-> la clé a 4 lettres (ou un diviseur de 4)")
print("Séquences répétées avec la clé du livre :", sequences_repetees(chiffre_livre))
'''),
    md("""
## 2. Mais la clé est du français : le mot probable fait glisser l'attaque

Le point faible de la clé tirée d'un livre, c'est que **la clé est elle aussi du français**. Si nous devinons un mot du message, nous pouvons le soustraire du texte chiffré : *chiffré moins message donne la clé*. Mais à quelle **position** ? Nous les essayons toutes : le mot probable (en anglais *crib*) glisse le long du texte chiffré, et à chaque position nous obtenons un **fragment de clé**.
À la mauvaise position, le fragment est du bruit ; à la bonne, c'est un morceau de phrase du livre, et notre juge le remarque : son score est élevé.

Message de l'espion : un nouveau texte, chiffré avec les lettres du roman à partir d'un endroit que l'interception ne révèle pas.
"""),
    code('''
secret = normaliser("Le rendez-vous avec le colonel est fixé à minuit près du grand pont de pierre, derrière l'église")
depart_secret = LIVRE.find("NOUSAVIONSLHABITUDE")        # là où les correspondants commencent dans le livre
chiffre = additionner(secret, LIVRE[depart_secret:depart_secret + len(secret)])
print(len(chiffre), "lettres :", chiffre)

def glisser(chiffre, mot, combien=3):
    """Teste `mot` à chaque position -> les meilleurs (score, position, fragment de clé)."""
    essais = []
    for p in range(len(chiffre) - len(mot) + 1):
        # si le mot était ici, chiffré - mot donnerait le fragment de clé utilisé à cet endroit
        fragment = soustraire(chiffre[p:p + len(mot)], mot)
        essais.append((score(fragment), p, fragment))
    # les tuples se trient d'abord sur le score ; reverse=True met le plus haut en tête
    return sorted(essais, reverse=True)[:combien]

mot = "RENDEZVOUS"
print(f"\\nMot probable : {mot}")
for s, p, fragment in glisser(chiffre, mot):
    print(f"  position {p:2}  fragment de clé {fragment:12}  score {s:5.2f}")
'''),
    md("""
Une position se détache nettement des autres. Mais le **score** n'est qu'un indice : pour en être sûr, nous cherchons le fragment dans le livre, que l'espion possède. S'il y figure, **nous connaissons toute la clé** : le fragment nous dit à quel endroit du livre elle commence, et le reste suit.
"""),
    code('''
def retrouver(chiffre, mot):
    """Teste un mot probable -> le message lu si le fragment de clé est dans le livre, sinon None."""
    s, p, fragment = glisser(chiffre, mot, 1)[0]
    ou = LIVRE.find(fragment)    # find donne la position (depuis 0) de la première occurrence, -1 si absente
    print(f"{mot}: position {p}, fragment {fragment}, score {s:.2f}")
    if ou < 0:
        print("  le fragment n'est pas dans le livre : fausse piste")
        return None
    depart = ou - p    # le mot est à la position p du chiffré : la clé commence p lettres avant le fragment
    cle = LIVRE[depart:depart + len(chiffre)]
    print(f"  le fragment est dans le livre, à la lettre {ou} : la clé commence à la lettre {depart}")
    return soustraire(chiffre, cle)

lu = retrouver(chiffre, "RENDEZVOUS")
print("\\nMessage lu :", lu)
print("Juste ?", lu == secret)
'''),
    md("""
Essayons trois autres mots. COLONEL est dans le message ; MINUIT y est aussi, mais il est court ; HOPITAL n'y est pas :
"""),
    code('''
for mot in ["COLONEL", "MINUIT", "HOPITAL"]:
    retrouver(chiffre, mot)
    print()
'''),
    md("""
COLONEL réussit. MINUIT, avec seulement six lettres, tombe sur une fausse piste : un mot court donne trop de fragments qui ressemblent par hasard à du français (c'est pourquoi le programme vérifie dans le livre). HOPITAL, qui n'est pas dans le message, ne mène nulle part. La vérification dans le livre écarte les faux départs.
Voilà pourquoi une clé courante n'est pas sûre, comme Friedman l'avait vu en 1918 : la clé est de la langue, donc **devinable**.
Remarquez ce qui a sauvé le calcul : nous avions le livre, et le livre était écrit en français. Une clé vraiment aléatoire n'a ni l'un ni l'autre.
"""),
    md("""
## 3. Le masque jetable, comme il faut

Il faut une clé **aléatoire**, aussi longue que le message, qu'on n'emploie qu'une fois. En Python, pour des secrets, on utilise le module `secrets`, qui puise dans le hasard du système d'exploitation. Le module `random` est fait pour les simulations : il produit une suite entièrement prévisible à partir de sa « graine », et ne convient donc pas.
"""),
    code('''
import random

def tirer_avec_graine():
    """Huit nombres tirés avec `random` à partir de la graine 1."""
    generateur = random.Random(1)          # la « graine » est 1
    # le tiret bas `_` dit que le numéro du tour ne sert pas : on répète seulement 8 fois
    return [generateur.randrange(26) for _ in range(8)]

print("random avec la même graine, deux fois :")
print(tirer_avec_graine())
print(tirer_avec_graine())

def cle_aleatoire(n):
    """n lettres tirées au hasard, chacune indépendante des autres."""
    # secrets (et non random) demande le hasard au système d'exploitation : il n'est pas prévisible
    return "".join(ALPHABET[secrets.randbelow(26)] for _ in range(n))

print("\\nsecrets, deux tirages :", cle_aleatoire(8), cle_aleatoire(8))
'''),
    code('''
message = normaliser("Rendez-vous à la gare samedi à midi")
cle = cle_aleatoire(len(message))
secret = additionner(message, cle)

print("Message :", message)
print("Clé     :", cle)
print("Chiffré :", secret)
print("Déchiffré :", soustraire(secret, cle))
'''),
    md("""
Relancez la cellule : le texte chiffré change à chaque fois, parce que la clé change.

Les ordinateurs ne chiffrent pas avec des lettres mais avec des **octets** (des nombres de 0 à 255). L'opération est alors le **ou exclusif** (XOR, `^` en Python) : le résultat est 1 si les deux bits sont différents, 0 s'ils sont égaux.
Son avantage : **chiffrer et déchiffrer sont la même opération**, car refaire un XOR avec la même clé l'annule. Il n'y a ni 26 à ajouter, ni signe à retenir.
Avec les octets, nous pouvons même garder accents et ponctuation.
"""),
    code('''
texte = "Rendez-vous à la gare samedi à midi !"
octets = texte.encode("utf-8")              # encode : du texte aux octets ; le « à » en prend deux
cle_octets = secrets.token_bytes(len(octets))    # octets aléatoires fournis par le système

def xor(a, b):
    """XOR octet par octet entre données et clé (même longueur) -> nouveaux octets."""
    # x ^ y est le XOR : chaque bit du résultat vaut 1 seulement si les deux bits diffèrent
    return bytes(x ^ y for x, y in zip(a, b))

chiffre_octets = xor(octets, cle_octets)
# .hex(" ") écrit chaque octet en deux chiffres hexadécimaux (0-9, a-f), séparés par des espaces
print("Message :", octets.hex(" "))
print("Clé     :", cle_octets.hex(" "))
print("Chiffré :", chiffre_octets.hex(" "))

une_fois_de_plus = xor(chiffre_octets, cle_octets)
# decode : des octets au texte
print("\\nEn refaisant le XOR avec la clé :", une_fois_de_plus.decode("utf-8"))
print("Même message ?", une_fois_de_plus == octets)
'''),
    md("""
## 4. Le secret parfait : n'importe quel message de la même longueur

Prenons un texte chiffré de huit lettres (nous l'avons choisi au hasard : peu importe d'où il vient). Pour **chaque** message de huit lettres, nous pouvons calculer la clé qui le fabriquerait : *clé = chiffré moins message*.
"""),
    code('''
interceptee = "KQZMWFRB"

for candidat in ["ARRIVONS", "SORTIRAI", "AVANCONS", "DEMENAGE", "ZZZZZZZZ"]:
    cle = soustraire(interceptee, candidat)
    verification = additionner(candidat, cle)
    print(f"Si le message est {candidat}, la clé est {cle}  (contrôle : {candidat} + clé = {verification})")
'''),
    md("""
Pour chaque message de huit lettres, il y a **une** clé et une seule qui donne exactement ce texte chiffré, et si la clé est tirée au hasard, toutes les clés ont la même probabilité : aucune n'est plus crédible qu'une autre.
Celui qui intercepte apprend la longueur du message, et c'est tout. C'est le **secret parfait** de Shannon. Combien de clés possibles, donc combien de messages possibles ? 26 pour chaque lettre :
"""),
    code('''
for longueur in (8, 20, 30, 100):
    print(f"{longueur:3} lettres : 26^{longueur} = {26 ** longueur:,}".replace(",", " "))
'''),
    md("""
Essayer toutes les clés ne sert à rien : parmi elles, on obtient *tous* les messages de la même longueur, le bon comme les faux, et rien ne permet de les distinguer. (Avec la clé tirée d'un livre, au contraire, presque tous les essais donnaient du bruit : le français de la clé trahissait le message.)

## 5. La clé utilisée deux fois : le projet Venona

Le masque jetable ne résiste que si la clé est employée **une seule fois**. Voyons pourquoi : deux nouveaux messages de 77 lettres chacun, chiffrés avec la **même** clé aléatoire.
"""),
    code('''
m1 = normaliser("Envoyez les renforts au pont du nord avant la nuit, le colonel donnera les ordres au capitaine")
m2 = normaliser("Le général attend votre rapport samedi matin, ne quittez pas le village sans ordre du colonel")
print(len(m1), len(m2), "lettres")

cle = cle_aleatoire(len(m1))
c1 = additionner(m1, cle)
c2 = additionner(m2, cle)
print("C1 :", c1)
print("C2 :", c2)

# L'interception ne voit que C1 et C2. Leur différence, lettre à lettre :
difference = soustraire(c1, c2)
print("\\nC1 moins C2          :", difference)
print("M1 moins M2 (secret) :", soustraire(m1, m2))
print("La clé a disparu ?", difference == soustraire(m1, m2))
'''),
    md("""
La clé s'est effacée de la différence : C1 − C2 = (M1 + K) − (M2 + K) = M1 − M2. L'espion n'a pas trouvé la clé et pourtant il tient désormais **deux textes français entremêlés**, et non plus du bruit.
Là où les deux messages ont la même lettre, il sort un A.

Comment les séparer ? Par le mot probable, comme dans la section 2, avec un petit changement : si un mot est dans le message 1 à la position *p*, la même soustraction donne **le morceau du message 2** à cette position (et réciproquement : *M2 = M1 − (C1 − C2)*).
Le juge note ce morceau : s'il ressemble à du français, c'est que le mot est bien là.

Il y a une difficulté : avec un mot **court**, le juge se laisse tromper par hasard, car il essaie beaucoup de positions.
"""),
    code('''
def glisser_deux(phrase, combien=3):
    """Teste `phrase` à chaque position, dans le message 1 puis dans le 2.
    Renvoie les meilleurs (score, message, position, morceau de l'autre message)."""
    essais = []
    for p in range(len(difference) - len(phrase) + 1):
        d = difference[p:p + len(phrase)]
        autre = soustraire(phrase, d)          # la phrase est dans M1, M2 = M1 - (C1 - C2)
        essais.append((score(autre), 1, p, autre))
        autre = additionner(phrase, d)         # la phrase est dans M2, M1 = M2 + (C1 - C2)
        essais.append((score(autre), 2, p, autre))
    return sorted(essais, reverse=True)[:combien]

for s, dans, p, autre in glisser_deux("RENFORTS"):
    print(f"RENFORTS dans le message {dans}, position {p:2} : l'autre message donne {autre:10}  score {s:5.2f}")
'''),
    md("""
Le premier résultat est du bruit (`GNDEUENA` ne se lit pas) : un mot de huit lettres est trop court pour que le juge s'y fie. Les analystes de Venona partaient de **phrases longues et très probables** (formules, noms, en-têtes). Nous aussi : une phrase d'au moins neuf lettres. Le programme classe chaque résultat en trois :

- **trouvé** : score d'au moins 1 et net avantage sur la deuxième meilleure position ;
- **ambigu** : score d'au moins 1, mais deux positions se valent ; on ne peut pas trancher ;
- **bruit** : score trop bas.
"""),
    code('''
def verdict(phrase):
    """Classe le meilleur résultat pour `phrase` : trouvé, ambigu ou bruit."""
    premier, deuxieme = glisser_deux(phrase, 2)[:2]
    s, dans, p, autre = premier
    if s < 1.0:
        etat = "bruit"
    elif s - deuxieme[0] < 0.3:
        etat = "ambigu"
    else:
        etat = "trouvé"
    print(f"{phrase:22} {etat:7} (score {s:5.2f}, suivant {deuxieme[0]:5.2f})  dans M{dans} position {p:2} -> {autre}")
    return etat, dans, p, autre

phrases = ["ENVOYEZLESRENFORTS", "LECOLONELDONNERA", "NEQUITTEZPASLEVILLAGE", "LEVILLAGE", "VOTRERAPPORT",
           "HOPITALMILITAIRE", "LACOMPAGNIE", "ILFAUTATTENDRE"]
trouves = []
for phrase in phrases:
    etat, dans, p, autre = verdict(phrase)
    if etat == "trouvé":
        trouves.append((phrase, dans, p, autre))
'''),
    md("""
Les phrases qui ne sont dans aucun des deux messages (HOPITALMILITAIRE, LACOMPAGNIE, ILFAUTATTENDRE) donnent du bruit, et VOTRERAPPORT est ambigu : le programme n'invente rien. Les autres trouvent leur place, et **chaque trouvaille livre en même temps un morceau de l'autre message**.
Plaçons tous les morceaux sur deux lignes : un point pour chaque lettre pas encore connue.
"""),
    code('''
# deux listes de « . » longues comme le message : on y écrit les morceaux au fur et à mesure
connu = {1: ["."] * len(m1), 2: ["."] * len(m1)}

def poser(message, position, morceau):
    """Écrit `morceau` dans le message 1 ou 2 à partir de `position`."""
    for i, lettre in enumerate(morceau):
        connu[message][position + i] = lettre

def afficher():
    """Affiche les deux messages tels qu'on les connaît."""
    print("M1 :", "".join(connu[1]))
    print("M2 :", "".join(connu[2]))

for phrase, dans, p, autre in trouves:
    poser(dans, p, phrase)                       # la phrase devinée
    poser(3 - dans, p, autre)                    # 3 - dans : l'autre message (3 - 1 = 2, 3 - 2 = 1) ; le morceau de l'autre message
afficher()
'''),
    md("""
Nous lisons déjà des morceaux : `LEGENERALATTENDVOT…` pour le début du message 2, `DONNERALES…` pour le message 1. Il reste à **allonger**, comme dans l'article : nous complétons un mot que nous entrevoyons (ici, `VOT…` doit être `VOTRE`, et `GENERAL` est suivi de `ATTEND`), et la soustraction nous donne les lettres correspondantes de l'autre message. Si l'autre message s'allonge aussi en français, nous sommes sur la bonne voie ; si c'est du bruit, nous revenons en arrière.
La fonction `allonger` fait cette soustraction ; à nous de proposer les mots.
"""),
    code('''
def allonger(dans, position, mot):
    """Écrit `mot` dans le message `dans` à `position` ; le morceau correspondant de l'autre message s'en déduit."""
    d = difference[position:position + len(mot)]    # tranche de la différence sous le mot
    autre = soustraire(mot, d) if dans == 1 else additionner(mot, d)
    poser(dans, position, mot)
    poser(3 - dans, position, autre)
    print(f"M{dans} position {position:2} {mot}  ->  M{3 - dans} {autre}")

allonger(2, 0, "LEGENERALATTENDVOTRERAPPORT")
allonger(1, 0, "ENVOYEZLESRENFORTSAUPONTDUNORD")
afficher()
'''),
    md("""
Le message 2 commence par `LE GÉNÉRAL ATTEND VOTRE RAPPORT`, et à la même place le message 1 nous donne `ENVOYEZ LES RENFORTS AU PONT DU NORD`. Chaque mot trouvé dans un message donne l'autre : on continue ainsi.
"""),
    code('''
allonger(2, 27, "SAMEDIMATINNEQUITTEZPASLEVILLAGE")
allonger(1, 30, "AVANTLANUITLECOLONELDONNERALES")
afficher()
'''),
    md("""
Il reste la fin des deux messages. Dans le message 2, après `LE VILLAGE` vient naturellement `SANS ORDRE DU COLONEL` ; dans le message 1, après `DONNERA LES` vient `ORDRES AU CAPITAINE`. À chaque fois, l'autre message répond par un morceau de français : la lecture est la bonne.
"""),
    code('''
allonger(2, 59, "SANSORDREDUCOLONEL")
allonger(1, 60, "ORDRESAUCAPITAINE")
afficher()

print()
print("M1 trouvé :", "".join(connu[1]))
print("M2 trouvé :", "".join(connu[2]))
print("M1 juste ?", "".join(connu[1]) == m1, "| M2 juste ?", "".join(connu[2]) == m2)
'''),
    md("""
Contrôle final : la clé que l'on obtient à partir du message 1 et celle qu'on obtient à partir du message 2 doivent être **la même**. C'est la preuve que la lecture est cohérente, et c'est aussi la clé de l'émetteur, que nous n'avons jamais devinée directement.
"""),
    code('''
# avec un message connu, la clé se déduit : clé = chiffré - message
cle_1 = soustraire(c1, "".join(connu[1]))
cle_2 = soustraire(c2, "".join(connu[2]))
print("Clé via M1 :", cle_1)
print("Clé via M2 :", cle_2)
print("Même clé ?", cle_1 == cle_2, "| c'est la vraie clé ?", cle_1 == cle)
'''),
    md("""
Voilà le projet Venona en miniature : personne n'a cassé le chiffre. Une seule faute de procédure, la clé employée deux fois (dans la réalité, des feuilles de clé imprimées en double), a suffi à faire parler deux messages. Dans le vrai projet, il fallait de surcroît casser le code sous-jacent, d'où des années de travail ; mais la porte était ouverte.

Le prix de la perfection est donc celui de la **discipline** : une clé aléatoire, aussi longue que le message, et jamais deux fois. La clé, il faut aussi la faire parvenir à l'autre bout, en personne : le problème du secret passe du message à la clé.
"""),
    md(f"""
## Pour aller plus loin

- L'histoire de Vernam, de Mauborgne et du projet Venona, le secret parfait de Shannon et les deux énigmes sont dans l'**[article de la partie 5]({ART5})**.
- Pour réviser : la **[partie 1]({ART1})** (César et l'analyse des fréquences, avec [son notebook]({NB1})).
- Ensuite, la **[partie 6]({ART6})** : quand la clé parfaite coûte trop cher, ceux qui communiquent tous les jours (les armées, par télégraphe et par radio) cherchent d'autres voies. Nous y suivons un télégramme allemand de 1917.
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Le début de* Madame Bovary *(Gustave Flaubert, 1857, édition Louis Conard 1910) est tiré de Wikisource en français, domaine public ; les bigrammes sont comptés sur le roman entier. Tous les messages de ce notebook sont inventés.*
"""),
]


def execute(cells):
    """Run the code cells in one namespace; store stdout as notebook outputs."""
    ns = {"__name__": "__main__"}
    count = 0
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        count += 1
        cell["execution_count"] = count
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"<cell {count}>", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"name": "stdout", "output_type": "stream", "text": buf.getvalue().splitlines(keepends=True)})
        cell["outputs"] = outs
    return ns


nb = notebook(cells)
ns = execute(cells)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
