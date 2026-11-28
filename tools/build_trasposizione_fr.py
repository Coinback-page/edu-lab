"""Build (and execute) the French notebook for 'Cryptographie, partie 6' (columnar transposition) for the edu-lab repo.

Usage: python tools/build_trasposizione_fr.py [repo-root]
Writes fr/cryptographie/06-transposition-en-colonnes-python.ipynb with its outputs filled in
(the cells are executed in one namespace, stdout and matplotlib figures captured).
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/cryptographie/06-transposition-en-colonnes-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/french_bigrams.json").read_text(encoding="utf-8"))
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["fr"]["freq"]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/fr/blog/edu/cryptographie-partie-6/?{UTM}"
ART1 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-1/?{UTM}"
ART5 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-5/?{UTM}"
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
FREQ_ITEMS = [f'"{l}": {FREQ[l]:.2f}' for l in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
FREQ_LITERAL = "FRANCAIS = {\n    " + ",\n    ".join(", ".join(FREQ_ITEMS[i:i + 7]) for i in range(0, 26, 7)) + ",\n}"

cells = [
    md(f"""
# Transposition en colonnes en Python : chiffrer, la reconnaître et la casser

Voici le laboratoire de la **[partie 6 de la série sur la cryptographie]({ART})** de CoinBack Edu.
L'article raconte l'histoire du télégramme Zimmermann (janvier 1917), la différence entre *code* et *chiffre* et l'énigme à résoudre à la main :
**résolvez-la d'abord là-bas**, la solution n'est pas ici. Dans ce notebook, vous trouverez d'autres exercices, avec d'autres messages et d'autres clés.

Le télégramme Zimmermann voyageait dans un **code** : des mots entiers remplacés par des groupes de nombres. Dans la série, nous nous intéressons aussi à l'autre famille de procédés, celle qui **ne change pas les lettres mais les mélange** : la transposition.

Nous ferons quatre choses :

1. écrire la transposition en colonnes en quelques fonctions ;
2. voir, grâce aux fréquences, si un texte chiffré est une transposition ;
3. en casser une en essayant tous les ordres des colonnes, puis voir pourquoi la force brute finit par ne plus suffire ;
4. construire un petit code et voir comment on peut deviner le sens des groupes.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 1. La transposition en colonnes

On choisit un **mot-clé** (par exemple `SAGA`). Le message s'écrit en lignes sous les lettres de la clé, avec autant de colonnes que la clé a de lettres.
Ensuite, on lit les colonnes **dans l'ordre alphabétique des lettres de la clé** : d'abord la colonne sous la lettre la plus proche du A, puis la suivante, et ainsi de suite.
Si une lettre apparaît deux fois (les deux A de `SAGA`), on les lit de gauche à droite.

Si la dernière ligne est incomplète, ce sont les colonnes de gauche qui sont les plus longues.

Les lettres restent les mêmes, seul **l'ordre** change. Commençons par les fonctions : `normaliser` retire les accents, les espaces et la ponctuation, et met tout en majuscules.
"""),
    code('''
import unicodedata

def normaliser(texte):
    """Seulement des lettres A-Z majuscules : ni accents, ni espaces, ni ponctuation."""
    texte = texte.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    # NFD sépare la lettre de son accent (« é » devient « e » + accent)...
    decompose = unicodedata.normalize("NFD", texte)
    # ...ainsi, en ne gardant que les lettres de A à Z, l'accent disparaît avec les espaces et la ponctuation
    return "".join(c for c in decompose.upper() if "A" <= c <= "Z")

def ordre_cle(cle):
    """Numéros des colonnes dans l'ordre où il faut les lire.
    Lettres égales : celle de gauche d'abord."""
    cle = normaliser(cle)
    # on trie les numéros de colonnes 0, 1, 2... avec le critère (lettre de la clé, position) :
    # la lettre décide de l'ordre, la position départage les lettres égales
    return sorted(range(len(cle)), key=lambda i: (cle[i], i))

def chiffrer(texte, cle):
    """Écrit le texte en lignes sous la clé et lit les colonnes dans l'ordre de la clé."""
    texte = normaliser(texte)
    n = len(normaliser(cle))    # n = nombre de colonnes
    # texte[colonne::n] prend une lettre sur n à partir de `colonne` : c'est exactement cette colonne de la grille
    return "".join(texte[colonne::n] for colonne in ordre_cle(cle))

def dechiffrer_avec_ordre(chiffre, ordre):
    """Remet les colonnes en place, sachant dans quel ordre elles ont été lues."""
    n = len(ordre)
    # divmod donne quotient et reste d'un coup : combien de lignes pleines, et combien de colonnes ont une lettre de plus
    lignes_pleines, en_plus = divmod(len(chiffre), n)
    colonnes, debut = {}, 0
    for colonne in ordre:
        longueur = lignes_pleines + (1 if colonne < en_plus else 0)  # les premières colonnes sont plus longues
        colonnes[colonne] = chiffre[debut:debut + longueur]
        debut += longueur
    # on relit la grille ligne par ligne, colonne par colonne (en sautant les cases vides de la dernière ligne)
    return "".join(colonnes[c][r] for r in range(lignes_pleines + 1) for c in range(n) if r < len(colonnes[c]))

def dechiffrer(chiffre, cle):
    """Déchiffre avec la clé : en tire l'ordre des colonnes et les remet en place."""
    return dechiffrer_avec_ordre(chiffre, ordre_cle(cle))

chiffre = chiffrer("Le télégramme part de Berlin", "SAGA")
print(chiffre)
print(dechiffrer(chiffre, "SAGA"))
'''),
    md("""
Le résultat `EEMAELERETENTGMRBILLAPDR` est celui de l'exemple de l'article. Pour voir ce qui se passe, affichons la grille : le texte en lignes, les colonnes numérotées dans l'ordre de lecture.
"""),
    code('''
def afficher_grille(texte, cle):
    """Affiche la grille : la clé, le numéro d'ordre de chaque colonne et le texte écrit en lignes."""
    texte, cle = normaliser(texte), normaliser(cle)
    n = len(cle)
    # enumerate donne (position, colonne) dans l'ordre de lecture : on en tire « la colonne X se lit en N-ième »
    numeros = {col: pos + 1 for pos, col in enumerate(ordre_cle(cle))}
    print("  ".join(cle))
    print("  ".join(str(numeros[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(texte), n):    # on avance de n lettres en n lettres : chaque pas est une ligne
        print("  ".join(texte[r:r + n]))

afficher_grille("Le télégramme part de Berlin", "SAGA")
'''),
    md("""
À vous : changez le message et la clé. Que se passe-t-il si la clé est aussi longue que le message ? Et si elle n'a qu'une seule lettre ?
"""),
    code('''
message = "Le général arrivera demain avec les renforts"
cle = "RADIO"

secret = chiffrer(message, cle)
print("Chiffré :  ", secret)
print("Déchiffré :", dechiffrer(secret, cle))
'''),
    md("""
## 2. Est-ce une transposition ? Les fréquences le disent

Dans la partie 1, nous avons cassé César en comptant les lettres : chaque lettre était remplacée, donc la silhouette des fréquences se déplaçait.
La transposition fait le contraire : **les lettres sont celles de départ**, donc les fréquences restent identiques à celles du français.
C'est un indice précieux : si un cryptogramme a les fréquences d'un texte français mais reste illisible, il est probable que les lettres ont seulement été mélangées.

Comparons trois textes : l'original, le même texte transposé et le même texte chiffré par César. Comme mesure, nous utilisons le khi-deux de la partie 1 : plus il est bas, plus le texte a les fréquences du français.
"""),
    code(f'''
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Fréquences (en %) calculées sur cinq articles de Wikipédia en français, accents retirés (voir la partie 1).
{FREQ_LITERAL}

def frequences(texte):
    """Pourcentage de chaque lettre A-Z dans le texte -> liste de 26 nombres."""
    lettres = normaliser(texte)
    comptage = Counter(lettres)    # Counter compte combien de fois apparaît chaque lettre
    return [100 * comptage[l] / len(lettres) for l in ALPHABET]

def khi_deux(texte):
    """Écart entre les fréquences du texte et celles du français : plus il est bas, plus le texte y ressemble."""
    # pour chaque lettre : (observé - attendu)^2 / attendu ; zip met côte à côte la fréquence observée et sa lettre
    return sum((o - FRANCAIS[l]) ** 2 / FRANCAIS[l] for o, l in zip(frequences(texte), ALPHABET))

def part_voyelles(texte):
    """Pourcentage de voyelles dans le texte."""
    lettres = normaliser(texte)
    # c in "AEIOUY" vaut True ou False ; en additionnant les True (qui valent 1), on compte les voyelles
    return 100 * sum(c in "AEIOUY" for c in lettres) / len(lettres)

ORD_A = ord("A")  # dans Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def lettre_vers_nombre(lettre):
    """A = 0, B = 1, ... Z = 25."""
    return ord(lettre) - ORD_A

def nombre_vers_lettre(nombre):
    """0 = A, 1 = B, ... 25 = Z ; % 26 : après le Z, on repart de A."""
    return chr(nombre % 26 + ORD_A)

def cesar(texte, cle):
    """Décale chaque lettre de `cle` places : Z décalé de 1 devient A."""
    # lettre -> nombre, on ajoute le décalage, nombre -> lettre (le % 26 est dans nombre_vers_lettre)
    return "".join(nombre_vers_lettre(lettre_vers_nombre(c) + cle) for c in normaliser(texte))

# Z décalé de 1 : 25 + 1 = 26, et 26 % 26 = 0 -> A
print("Z décalé de 1 ->", cesar("Z", 1), "; A décalé de 3 ->", cesar("A", 3))

original = ("Commandant, nous avons capté cette nuit un long message de la station radio ennemie. "
            "Le texte parle de navires qui quittent le port à l'aube et de troupes en marche vers la frontière. "
            "Nous demandons des instructions avant que l'ennemi ne change de fréquence.")

echantillons = {{
    "en clair": normaliser(original),
    "transposé (clé CHAMPIONS)": chiffrer(original, "CHAMPIONS"),
    "César (clé 3)": cesar(original, 3),
}}

print(f"{{'texte':32}} {{'khi-deux':>9}} {{'voyelles %':>11}}")
for nom, texte in echantillons.items():
    print(f"{{nom:32}} {{khi_deux(texte):9.1f}} {{part_voyelles(texte):11.1f}}")
'''),
    md("""
Les deux premières lignes affichées vérifient le décalage de César : on transforme la lettre en nombre (A = 0 … Z = 25, en soustrayant le code Unicode de A, `ORD_A`, 65), on ajoute la clé, puis `% 26` fait repartir de A après le Z (Z = 25, 25 + 1 = 26, 26 % 26 = 0 : A).

Le texte transposé a **exactement** les fréquences de l'original (mêmes lettres, même nombre), pas le texte de César : son khi-deux est beaucoup plus haut.
La **part de voyelles** le confirme : en français elle se situe entre 40 et 45 %, et la transposition n'y touche pas, tandis que César la déplace (les voyelles deviennent d'autres lettres).
C'est un test classique des cryptanalystes : regarder combien de lettres sont des voyelles pour comprendre à quel type de chiffre on a affaire.

Attention pourtant : c'est un indice, pas une preuve. Avec très peu de texte, les fréquences oscillent beaucoup, et un chiffre qui combine transposition et substitution cache les deux traces.
"""),
    code('''
import matplotlib.pyplot as plt

fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
# un graphique au-dessus de l'autre pour chaque texte ; zip associe chaque graphique à son texte et à sa couleur
for axe, (nom, texte), couleur in zip(axes, echantillons.items(), ["#c9a227", "#444", "#888"]):
    axe.bar(list(ALPHABET), frequences(texte), color=couleur)
    axe.set_title(nom + " (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
## 3. Force brute : essayer tous les ordres des colonnes

Si l'on sait (ou devine) combien il y a de colonnes, il ne reste qu'à essayer **tous les ordres possibles**. Avec *n* colonnes, il y en a *n*! (factorielle : 1·2·3·…·*n*).
Pour reconnaître le bon ordre, il faut un juge automatique. Nous utilisons les **bigrammes**, c'est-à-dire les couples de lettres consécutives : en français `ES`, `LE`, `EN`, `DE` sont très fréquents, `QX` ou `ZK` n'existent pas.
Nous avons compté les bigrammes de *Madame Bovary* (environ 540 000 lettres, accents retirés) : à chaque candidat, nous donnons un score en additionnant le logarithme de la probabilité de chaque couple (avec un +1 sur chaque couple, pour qu'un couple jamais vu ne mette pas tout à zéro). Plus le score est haut, plus le texte « sonne » français.
"""),
    code(f'''
import math

# Comptage des couples de lettres dans Madame Bovary (G. Flaubert, 1857), texte de Wikisource en français.
BIGRAMMES = {BIGRAM_LITERAL}
TOTAL = {BIGRAM_TOTAL}

def score(texte):
    """Ressemblance au français : plus le nombre est élevé (moins négatif), plus le texte y ressemble."""
    # pour chaque couple de lettres voisines : probabilité = (fois vues + 1) / (total + 676).
    # Le +1 évite une probabilité nulle pour les couples jamais vus. Le logarithme transforme
    # le produit de beaucoup de probabilités en somme, que l'ordinateur gère sans arrondir à zéro
    return sum(math.log((BIGRAMMES.get(texte[i:i + 2], 0) + 1) / (TOTAL + 676))
               for i in range(len(texte) - 1))

for essai in ["LASTATIONRADIOENNEMIE", "ILAENIOMEETNSRDATIOUN", "QXZKWJVBNMPLTRSXQZKJW"]:
    print(f"{{essai:24}} {{score(essai):8.1f}}")
'''),
    md("""
Voici maintenant un message intercepté qui **n'est pas** celui de l'article : il est de nous, la clé a six lettres, donc les ordres possibles sont 6! = 720. Essayons-les tous et gardons les cinq meilleurs.
"""),
    code('''
from itertools import permutations

intercepte = chiffrer("La station radio répète le message chaque nuit avant l'aube", "CODAGE")
print(intercepte, len(intercepte), "lettres")

candidats = []
# permutations(range(6)) génère les 720 façons d'ordonner les colonnes 0..5
for ordre in permutations(range(6)):
    texte = dechiffrer_avec_ordre(intercepte, list(ordre))
    candidats.append((score(texte), ordre, texte))
candidats.sort(reverse=True)    # du score le plus haut : le premier est l'ordre le plus « français »

print(len(candidats), "ordres essayés")
for s, ordre, texte in candidats[:5]:
    print(f"{s:8.1f}  {ordre}  {texte}")
'''),
    md("""
Le premier du classement est le bon message, et on le lit tout de suite. Les autres candidats sont du presque-français : les lettres y sont toutes, mais les syllabes sont coupées.

Cela marche avec 6 colonnes. Et avec 8, 10, 15 ?
"""),
    code('''
from math import factorial

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} colonnes : {factorial(n):>27,} ordres")

# Combien de temps mettrait cet ordinateur ? Mesurons la vitesse sur les 720 ordres de tout à l'heure.
import time
debut = time.perf_counter()
for ordre in permutations(range(6)):
    score(dechiffrer_avec_ordre(intercepte, list(ordre)))
par_seconde = 720 / (time.perf_counter() - debut)
print(f"\\nEnviron {par_seconde:,.0f} candidats par seconde.")
print(f"15 colonnes : environ {factorial(15) / par_seconde / 3600 / 24 / 365:,.0f} ans de calcul.")
'''),
    md("""
Avec 10 colonnes, c'est déjà 3,6 millions d'ordres, avec 15 plus de mille milliards. La force brute s'arrête.

Il existe pourtant un autre chemin, celui qu'employaient à la main les cryptanalystes avec du papier et des ciseaux : **arranger les colonnes petit à petit**, en gardant chaque déplacement qui améliore le texte.
Le programme fait pareil : il part d'un ordre au hasard, échange deux colonnes, **garde l'échange seulement si le score monte**, et recommence jusqu'à ce qu'aucun échange n'améliore (cela s'appelle l'*escalade de colline*, en anglais *hill climbing*).
Il peut rester coincé sur un ordre « presque juste » ; on le relance donc de points de départ au hasard (les *redémarrages*). La graine fixe du générateur aléatoire rend le résultat reproductible.

Le message ci-dessous a environ 200 lettres et une clé de 9 : 9! = 362 880 ordres, mais nous n'en essaierons que quelques dizaines de milliers.
"""),
    code('''
import random

long_message = chiffrer(original, "CHAMPIONS")
n = 9

def monter(chiffre, n, alea):
    """Une escalade : échange deux colonnes, garde l'échange si le score s'améliore."""
    ordre = list(range(n))
    alea.shuffle(ordre)    # on part d'un ordre au hasard : chaque « redémarrage » part d'un point différent
    meilleur = score(dechiffrer_avec_ordre(chiffre, ordre))
    ameliore = True
    # on répète les tours d'échanges tant qu'au moins un échange améliore le score (on est arrivé au sommet)
    while ameliore:
        ameliore = False
        for i in range(n):
            for j in range(i + 1, n):
                ordre[i], ordre[j] = ordre[j], ordre[i]    # échange les colonnes i et j
                s = score(dechiffrer_avec_ordre(chiffre, ordre))
                if s > meilleur:
                    meilleur, ameliore = s, True
                else:
                    ordre[i], ordre[j] = ordre[j], ordre[i]  # annule l'échange
    return meilleur, ordre

alea = random.Random(42)  # graine fixe : même résultat à chaque exécution
# L'escalade peut s'arrêter sur une « colline » basse (un maximum local) : on la refait donc 60 fois
# depuis des points de départ au hasard (redémarrages) et on garde le meilleur résultat
meilleur_absolu = (float("-inf"), None)
for redemarrage in range(1, 61):
    s, ordre = monter(long_message, n, alea)
    if s > meilleur_absolu[0]:
        meilleur_absolu = (s, ordre)
        print(f"redémarrage {redemarrage:2} : score {s:8.1f}  {dechiffrer_avec_ordre(long_message, ordre)[:60]}...")

s, ordre = meilleur_absolu
print()
print(dechiffrer_avec_ordre(long_message, ordre))
print("Bon ordre ?", ordre == ordre_cle("CHAMPIONS"))
'''),
    md("""
Certaines escalades finissent sur un ordre qui n'a de sens qu'à moitié (le texte est juste mais « tourné », avec des colonnes mal placées) ; d'autres arrivent au sommet. C'est pour cela qu'il faut des redémarrages : parmi beaucoup d'essais bon marché, l'un d'eux y arrive.

La méthode ne connaît pas le français : elle ne connaît que les couples de lettres. Cela suffit, si le message est assez long. Avec des messages courts, le juge se trompe, et avec une **double transposition** (on transpose deux fois, avec deux clés), le problème devient beaucoup plus difficile.
"""),
    md("""
## 4. Code ou chiffre ?

Jusqu'ici nous avons travaillé sur les **lettres**. Le télégramme Zimmermann n'était pas ainsi : il était écrit dans un **code**, un livre où à chaque mot (ou phrase) correspond un groupe de nombres.
Celui qui écrivait cherchait le mot dans le livre et copiait le nombre ; celui qui recevait faisait l'inverse. Si le livre est secret, les nombres semblent n'avoir aucun sens.

Construisons un mini-livre **inventé** (sans aucun lien avec les vrais livres de l'époque) : une colonne pour chiffrer, une pour déchiffrer.
"""),
    code('''
import random

MOTS = ["STOP", "ARRIVENT", "PARTENT", "SOLDATS", "NAVIRES", "VIVRES", "CHEMINDEFER", "PONT",
        "NORD", "SUD", "DEMAIN", "CESOIR", "PORT", "VILLE", "ATTAQUE", "ATTENDEZ",
        "CONFIRMEZ", "ORDRE", "URGENT", "SECRET", "ESCADRON", "MESSAGE"]

alea = random.Random(1917)
# sample tire des nombres tous différents (sans répétition) : deux mots n'auront jamais le même groupe
groupes = alea.sample(range(1000, 10000), len(MOTS))   # un groupe de 4 chiffres par mot
CODE = dict(zip(MOTS, groupes))                         # mot -> groupe (pour chiffrer)
LIVRE_INVERSE = {g: m for m, g in CODE.items()}         # groupe -> mot (pour déchiffrer)

def coder(phrase):
    """Phrase -> groupes de 4 chiffres, un par mot."""
    return " ".join(str(CODE[mot]) for mot in phrase.split())

def decoder(texte):
    """Groupes de chiffres -> phrase, avec le livre inverse."""
    return " ".join(LIVRE_INVERSE[int(g)] for g in texte.split())

signal = coder("NAVIRES ARRIVENT PORT DEMAIN STOP")
print(signal)
print(decoder(signal))
'''),
    md("""
Un code a un grand avantage : il est court et rapide à utiliser. Mais il a deux points faibles :

- **il ne change jamais** : le même mot est toujours le même groupe, donc plus on intercepte de messages, plus on apprend ;
- **il ne contient pas tous les mots** : un nom absent s'écrit par morceaux, lettre par lettre (ou syllabe par syllabe), avec des groupes spéciaux.

Le second point est justement ce qui arriva dans le télégramme : dans le livre de code utilisé pour le tronçon vers le Mexique, le mot *Arizona* manquait, et il fut écrit avec quatre groupes, un par morceau du nom (*Texas*, lui, en demanda deux).
Faisons-le aussi, avec une petite table de syllabes inventée.
"""),
    code('''
SYLLABES = {}
alea = random.Random(7)
for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    SYLLABES[a] = alea.randrange(100, 1000)                  # lettre seule
    for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        SYLLABES[a + b] = alea.randrange(10000, 100000)      # couple de lettres
INVERSE = {g: s for s, g in SYLLABES.items()}    # dictionnaire retourné : nombre -> morceau de nom

def decouper(nom):
    """Coupe le nom en couples de lettres ; l'éventuelle lettre restante reste seule."""
    nom = normaliser(nom)
    # range(0, len, 2) avance de deux en deux : nom[i:i + 2] est le couple qui commence en i
    return [nom[i:i + 2] for i in range(0, len(nom), 2)]

def ecrire_par_morceaux(nom):
    """Nom -> liste des nombres du livre, un par morceau de 1-2 lettres."""
    return [SYLLABES[p] for p in decouper(nom)]

morceaux = ecrire_par_morceaux("Gallipoli")
print(decouper("Gallipoli"), "->", morceaux)
print("Reconstitué :", "".join(INVERSE[g] for g in morceaux))
'''),
    md("""
Le nom coûte maintenant cinq groupes, et ces groupes sont rares : celui qui intercepte les messages les remarque tout de suite, parce qu'ils apparaissent à un endroit où il y a d'ordinaire un mot « normal ».

### Comment deviner le sens d'un groupe

Un code se casse comme un puzzle : avec les **fréquences** et le **contexte**. Simulons 30 messages courts interceptés, écrits avec une structure fixe (sujet, action, lieu, moment, et à la fin STOP). Nous ne connaissons pas le livre : nous ne voyons que les nombres.
"""),
    code('''
alea = random.Random(30)
sujets = ["SOLDATS", "NAVIRES", "VIVRES", "ESCADRON"]
actions = ["ARRIVENT", "PARTENT", "ATTENDEZ"]
lieux = ["PORT", "VILLE", "PONT", "CHEMINDEFER"]
moments = ["DEMAIN", "CESOIR"]

messages = []
for _ in range(30):
    phrase = [alea.choice(sujets), alea.choice(actions), alea.choice(lieux), alea.choice(moments), "STOP"]
    messages.append(coder(" ".join(phrase)).split())       # liste de groupes

for m in messages[:5]:
    print(" ".join(map(str, m)))
print("...")
'''),
    code('''
# un seul Counter sur tous les groupes de tous les messages (deux « for » imbriqués : d'abord les messages, puis les groupes)
tous = Counter(g for m in messages for g in m)
print("Groupes les plus fréquents :")
for groupe, fois in tous.most_common(5):
    print(f"  {groupe} : {fois} fois")

a_la_fin = Counter(m[-1] for m in messages)    # m[-1] est le dernier élément de la liste
print("\\nDernier groupe de chaque message :", dict(a_la_fin))
print("Premier groupe :", Counter(m[0] for m in messages).most_common(4))
'''),
    md("""
Un seul groupe apparaît 30 fois, exactement une fois par message, et toujours **à la fin** : c'est un signe de ponctuation, presque certainement STOP.
De même, les quatre groupes qui ouvrent les messages sont les sujets, et ceux qui les suivent sont les verbes. Plus il arrive de messages, plus le livre se reconstitue.
Vérifions si notre hypothèse est juste (nous, ici, nous avons le livre).
"""),
    code('''
hypothese = a_la_fin.most_common(1)[0][0]
print("Hypothèse : le groupe", hypothese, "est", LIVRE_INVERSE[int(hypothese)])
'''),
    md("""
Voici la différence de fond :

| | Code | Chiffre |
|---|---|---|
| Ce qu'il remplace | des mots entiers, par des groupes de nombres | des lettres, ou un mélange de lettres |
| Il faut | un livre (le « dictionnaire » secret) | une règle et une clé |
| Il se casse avec | les fréquences des groupes et le contexte, pour reconstituer le livre | les fréquences des lettres, les bigrammes, des essais sur la clé |
| Faiblesse | beaucoup de trafic = livre découvert ; mots manquants à écrire par morceaux | clés courtes ou messages longs |

Dans l'histoire réelle, les deux systèmes se rencontrent : un code peut être durci en ajoutant ensuite une clé secrète aux nombres, et un texte transposé peut passer par un deuxième tour de chiffrement.
"""),
    md(f"""
## Pour aller plus loin

- L'histoire complète du télégramme, la transposition en colonnes et l'énigme sont dans l'**[article de la partie 6]({ART})**.
- Pour réviser : la **[partie 1]({ART1})** (César et l'analyse des fréquences, avec [son notebook]({NB1})) et la **[partie 5]({ART5})**.
- Dans la partie 7 arrive Enigma.
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Les fréquences des lettres sont des valeurs approchées ; les bigrammes sont comptés sur* Madame Bovary *de Flaubert (Wikisource en français). Les livres de code de ce notebook sont inventés.*
"""),
]


def execute(cells):
    """Run the code cells in one namespace; store stdout and matplotlib figures as notebook outputs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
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
        for num in plt.get_fignums():
            fig = plt.figure(num)
            png = io.BytesIO()
            fig.savefig(png, format="png", dpi=80)
            outs.append({"data": {"image/png": base64.b64encode(png.getvalue()).decode(),
                                  "text/plain": ["<Figure size 800x560 with 3 Axes>"]},
                         "metadata": {}, "output_type": "display_data"})
        plt.close("all")
        cell["outputs"] = outs
    return ns


nb = notebook(cells)
ns = execute(cells)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
