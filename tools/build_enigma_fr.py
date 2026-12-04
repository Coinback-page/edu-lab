"""Build the French notebook for 'Cryptographie, partie 7' (la machine Enigma) for the edu-lab repo.

Usage: python tools/build_enigma_fr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy replaces the clean file.
Exercise data (message, crib, key) comes from tools/enigma_fr_data.json.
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
OUT = ROOT / "fr/cryptographie/07-machine-enigma-python.ipynb"
ND = json.loads((Path(__file__).resolve().parent / "enigma_fr_data.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/fr/blog/edu/cryptographie-partie-7/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"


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


EX2 = ND["ex2"]
BON = ND["bonus"]
DEM = ND["demo"]
EX2_GROUPS = " ".join(EX2["cipher"][i:i + 5] for i in range(0, len(EX2["cipher"]), 5))

cells = [
    md(f"""
# La machine Enigma en Python : faire tourner les rotors et exploiter son défaut

Ceci est le laboratoire de la **[partie 7 de la série sur la cryptographie]({ART})** de CoinBack Edu.
L'article raconte l'histoire des machines à rotors, d'Enigma et des cryptanalystes qui l'ont lue, et propose l'énigme à résoudre à la main :
**résolvez-la d'abord là-bas**, sa solution n'est pas ici. Dans ce notebook, vous trouverez des exercices nouveaux, avec d'autres messages et d'autres clés.

L'idée d'Enigma est que l'alphabet de substitution **change à chaque lettre**, donc les fréquences s'aplatissent (les parties 3 et 4 montraient comment on casse un chiffre qui les conserve). Mais la machine a un défaut de construction : **une lettre n'est jamais chiffrée en elle-même**. C'est ce défaut que nous allons exploiter.

Nous ferons quatre choses :

1. construire une petite Enigma I (rotors, réflecteur, anneaux, fiches, avancement des rotors) et la vérifier avec des résultats connus ;
2. faire des expériences : une touche pressée de nombreuses fois, chiffrer et déchiffrer avec la même machine, compter les lettres ;
3. écrire la recherche du **mot probable** (en anglais *crib*) et l'utiliser sur un nouveau message ;
4. (facultatif) essayer les 17 576 positions de départ des rotors et voir combien de temps met un ordinateur.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne cassez rien.
"""),
    md("""
## 1. Les pièces de la machine

Enigma I (la version de l'armée allemande) comprend :

- un **clavier** et un **tableau de connexions** (*Steckerbrett*), qui échange deux à deux certaines lettres avant et après les rotors ;
- **trois rotors** choisis parmi cinq (I, II, III, IV, V). Chaque rotor est un disque avec 26 contacts à l'avant et 26 à l'arrière, reliés par des fils dans un ordre mélangé : c'est une substitution fixe des 26 lettres ;
- un **réflecteur** (ici le modèle B), qui renvoie le courant en arrière à travers les mêmes trois rotors, par un autre chemin. Il relie les lettres **deux à deux** ;
- l'**anneau** (*Ringstellung*) de chaque rotor, qui décale le câblage par rapport aux lettres imprimées, et la **position de départ** lue dans les trois petites fenêtres.

Chaque rotor a une **encoche** : quand il passe sur la lettre de l'encoche, il fait avancer d'un cran le rotor à sa gauche. Les câblages sont ceux, historiques et publics, de l'époque : la sécurité reposait sur la clé du jour (ordre des rotors, anneaux, positions, fiches), pas sur le secret des câblages.

Commençons par les données. Pour ne pas avoir de nombres « magiques » dans le code, nous donnons un nom aux constantes : `ORD_A` est le code numérique de la lettre A, `N_LETTRES` le nombre de lettres de l'alphabet.
"""),
    code('''
import unicodedata

ORD_A = ord("A")      # code numérique de "A" : en le soustrayant, A devient 0, B devient 1, ... Z devient 25
N_LETTRES = 26        # lettres de l'alphabet utilisé par Enigma (ni accents, ni espaces)
N_ROTORS = 3          # rotors dans la machine : gauche, central, droit
GAUCHE, CENTRAL, DROIT = 0, 1, 2   # indices des trois rotors dans les listes

# Câblages historiques des rotors I-V d'Enigma I : la lettre à la position k est celle où aboutit la k-ième lettre
CABLAGES = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Lettre de la fenêtre où le rotor fait avancer celui qui est à sa gauche
ENCOCHES = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Réflecteur B : 13 paires de lettres, chaque lettre est toujours reliée à une autre lettre
REFLECTEUR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# Pour le retour du courant, il faut le câblage à l'envers : à quelle position se trouve une lettre donnée
CABLAGES_INVERSES = {
    nom: [cablage.index(chr(ORD_A + k)) for k in range(N_LETTRES)]
    for nom, cablage in CABLAGES.items()
}

def normaliser(texte):
    """Uniquement des lettres A-Z majuscules : ni accents, ni espaces, ni ponctuation (comme on le faisait vraiment)."""
    # NFD sépare la lettre de son accent ("é" devient "e" + accent)...
    decompose = unicodedata.normalize("NFD", texte)
    # ...donc en ne gardant que les lettres entre A et Z, l'accent disparaît avec les espaces et la ponctuation
    return "".join(c for c in decompose.upper() if "A" <= c <= "Z")

def en_groupes(texte, taille=5):
    """Écrit le texte en groupes de cinq lettres, comme dans les messages radio."""
    # range avec un pas de `taille` saute de cinq en cinq : chaque saut est le début d'un groupe
    return " ".join(texte[i:i + taille] for i in range(0, len(texte), taille))

print("Rotors disponibles :", ", ".join(CABLAGES))
print("Le réflecteur B relie A à", REFLECTEUR_B[0], "et", REFLECTEUR_B[0], "à", REFLECTEUR_B[ord(REFLECTEUR_B[0]) - ORD_A])
'''),
    md("""
## 2. L'avancement des rotors

Avant de chiffrer **chaque** lettre, les rotors avancent. La règle est celle du compteur kilométrique d'une voiture, avec une bizarrerie :

- le rotor **droit** avance toujours ;
- le **central** avance si le droit quitte son encoche, **ou** s'il se trouve lui-même sur sa propre encoche ;
- le **gauche** n'avance que si le central se trouve sur sa propre encoche.

La dernière condition produit le **double pas** (*double stepping*) : quand le rotor central arrive sur l'encoche, à la touche suivante il entraîne le gauche et **avance en même temps que lui**, donc le central bouge sur deux touches consécutives. C'est un défaut mécanique, mais la machine historique l'avait, et si nous ne le reproduisons pas nous n'obtenons pas les mêmes textes chiffrés.
"""),
    code('''
def avancer(positions, rotors):
    """Fait avancer les rotors d'un cran et renvoie les nouvelles positions (liste de trois nombres 0-25)."""
    gauche, central, droit = positions
    # numéros des encoches des rotors central et droit (A = 0, ..., Z = 25)
    encoche_centrale = ord(ENCOCHES[rotors[CENTRAL]]) - ORD_A
    encoche_droite = ord(ENCOCHES[rotors[DROIT]]) - ORD_A
    central_sur_encoche = (central == encoche_centrale)
    # le central avance s'il est entraîné par le droit ou s'il est lui-même sur l'encoche (double pas)
    avance_central = (droit == encoche_droite) or central_sur_encoche
    # le gauche n'est entraîné que par le central quand celui-ci est sur l'encoche
    avance_gauche = central_sur_encoche
    return [
        (gauche + avance_gauche) % N_LETTRES,
        (central + avance_central) % N_LETTRES,
        (droit + 1) % N_LETTRES,              # le droit avance toujours
    ]

def fenetres(positions):
    """Transforme [0, 3, 14] en l'inscription des trois fenêtres : 'ADO'."""
    return "".join(chr(ORD_A + p) for p in positions)

def nombres(lettres):
    """Transforme 'ADO' en la liste [0, 3, 14]."""
    return [ord(c) - ORD_A for c in lettres]
'''),
    md("""
## 3. Le trajet du signal et la fonction `enigma`

Pour chaque lettre :

1. les rotors avancent ;
2. la lettre passe par le tableau de connexions (si elle est reliée, elle est échangée) ;
3. elle traverse les trois rotors de droite à gauche ;
4. elle entre dans le réflecteur, qui la change en une autre ;
5. elle retraverse les trois rotors de gauche à droite, par le chemin inverse ;
6. elle repasse par le tableau de connexions et la lampe s'allume.

L'anneau décale le câblage par rapport à la lettre affichée dans la fenêtre : si un rotor est en position `p` avec l'anneau `a`, le câblage est tourné de `p - a`. On le voit dans la fonction `traverser_rotor`.
"""),
    code('''
def traverser_rotor(lettre, rotor, position, anneau, aller):
    """Fait passer un nombre 0-25 à travers un rotor, à l'aller (vers le réflecteur) ou au retour."""
    decalage = position - anneau     # de combien le câblage est tourné par rapport à l'entrée fixe
    # on entre dans le câblage avec la lettre décalée...
    entree = (lettre + decalage) % N_LETTRES
    if aller:
        sortie = ord(CABLAGES[rotor][entree]) - ORD_A       # à l'aller on lit le câblage
    else:
        sortie = CABLAGES_INVERSES[rotor][entree]           # au retour on lit le câblage à l'envers
    # ...et on retire le décalage à la sortie
    return (sortie - decalage) % N_LETTRES

def table_fiches(fiches):
    """De 'OZ XA PU' à un dictionnaire d'échanges {'O':'Z', 'Z':'O', ...} ; les lettres non reliées restent elles-mêmes."""
    echanges = {}
    for paire in fiches.split():          # split() sépare les paires écrites avec des espaces
        a, b = paire
        echanges[a], echanges[b] = b, a   # l'échange vaut dans les deux sens
    return echanges

def enigma(texte, rotors, anneaux, positions, fiches=""):
    """Chiffre (ou déchiffre : c'est la même opération) un texte avec une Enigma I.

    rotors:    ordre de gauche à droite, par exemple ("I", "II", "III")
    anneaux:   lettres des anneaux de gauche à droite, par exemple "AAA"
    positions: lettres de départ des fenêtres, par exemple "AAA"
    fiches:    paires de lettres échangées, par exemple "AB CD EF"
    """
    echanges = table_fiches(fiches)
    anneaux_num = nombres(anneaux)        # les anneaux sous forme de nombres 0-25
    pos = nombres(positions)              # les positions courantes sous forme de nombres 0-25
    resultat = []
    for lettre in normaliser(texte):
        pos = avancer(pos, rotors)                          # 1. d'abord les rotors avancent, puis le courant passe
        lettre = echanges.get(lettre, lettre)               # 2. tableau de connexions (à l'aller)
        n = ord(lettre) - ORD_A
        for i in (DROIT, CENTRAL, GAUCHE):                  # 3. aller : de droite à gauche
            n = traverser_rotor(n, rotors[i], pos[i], anneaux_num[i], aller=True)
        n = ord(REFLECTEUR_B[n]) - ORD_A                    # 4. réflecteur
        for i in (GAUCHE, CENTRAL, DROIT):                  # 5. retour : de gauche à droite
            n = traverser_rotor(n, rotors[i], pos[i], anneaux_num[i], aller=False)
        lettre = chr(ORD_A + n)
        resultat.append(echanges.get(lettre, lettre))       # 6. tableau de connexions (au retour)
    return "".join(resultat)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Vérifions que c'est bien Enigma

Il ne suffit pas que ça « marche » : une machine fausse d'un seul fil donne des textes différents de l'original. Comparons avec des résultats publiés, à traiter comme des **tests** : si un seul ne correspond pas, `assert` arrête la cellule avec une erreur.

- avec les rotors I-II-III, les anneaux `AAA`, la position `AAA`, cinq pressions de la touche A donnent `BDZGO` ;
- avec les anneaux `BBB`, elles donnent `EWTYX` ;
- la suite des fenêtres (rotors III-II-I, en partant de `ADO`) montre le double pas : `ADP ADQ AER BFS BFT BFU`. Remarquez le saut de `ADQ` à `AER`, puis de `AER` à `BFS`, où le central bouge deux fois de suite.
"""),
    code('''
# Tests 1 et 2 : les deux résultats connus, avec les anneaux AAA et BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Test 3 : la suite des fenêtres avec le double pas
rotors_test = ("III", "II", "I")            # gauche III, central II, droit I
pos = nombres("ADO")                         # on part de ADO et on presse six touches
suite = []
for _ in range(6):
    pos = avancer(pos, rotors_test)          # une touche = un cran
    suite.append(fenetres(pos))
print("Fenêtres :", " ".join(suite))
assert suite == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("Tous les tests sont passés.")
'''),
    md("""
## 4. Expériences

### 4.1 La même touche pressée de nombreuses fois

Dans une substitution simple (César, partie 1), la même lettre donne toujours la même lettre. Ici non : à chaque pression, l'alphabet change. Pressons 10 000 fois la touche `A` et comptons ce qui s'allume.
"""),
    code('''
from collections import Counter

PRESSIONS = 10_000                  # combien de fois nous pressons la même touche
cle = dict(rotors=("II", "I", "V"), anneaux="FQM", positions="DKT", fiches="AB CD")

# même touche "A" répétée : "A" * PRESSIONS est une chaîne de PRESSIONS lettres A
sorties = enigma("A" * PRESSIONS, **cle)
comptage = Counter(sorties)         # combien de fois chaque lettre est sortie

print("Lettres différentes sorties :", len(comptage))
print("Combien de fois le A est sorti :", comptage["A"])
print("Moins fréquente / plus fréquente :", min(comptage.values()), "/", max(comptage.values()))
print("Si elles étaient toutes égales, il y en aurait environ", PRESSIONS // (N_LETTRES - 1), "chacune (les 25 autres lettres)")
assert comptage["A"] == 0            # le A ne sort jamais : une lettre n'est pas chiffrée en elle-même
'''),
    code('''
import matplotlib.pyplot as plt

# un histogramme des 26 lettres : la barre du A est à zéro, les autres sont presque toutes à la même hauteur
lettres = [chr(ORD_A + k) for k in range(N_LETTRES)]
plt.figure(figsize=(9, 3))
plt.bar(lettres, [comptage[c] for c in lettres], color="#888")
plt.title(f"Ce qui s'allume en pressant {PRESSIONS} fois la touche A")
plt.ylabel("fois")
plt.show()
'''),
    md("""
Les 25 autres lettres sortent avec des fréquences presque égales : **les fréquences sont aplaties**, et l'analyse des fréquences (parties 1, 3 et 4) ne sert plus ici. Mais une barre est à zéro : le `A`.

### 4.2 Chiffrer et déchiffrer : la même machine

Le réflecteur rend la machine **réciproque** : si avec un certain réglage la lettre `X` devient `Y`, avec le même réglage `Y` devient `X`. Pour déchiffrer, il suffit donc de remettre les mêmes réglages et d'écrire le texte chiffré.
"""),
    code(f'''
message = "{ND["demo_msg2"]}"
cle = dict(rotors=("V", "III", "II"), anneaux="KAW", positions="MEZ", fiches="AF BG CS DX EK")

chiffre = enigma(message, **cle)
dechiffre = enigma(chiffre, **cle)              # même machine, même clé, on écrit le chiffré

print("Message :", en_groupes(normaliser(message)))
print("Chiffré :", en_groupes(chiffre))
print("Déchiffré :", en_groupes(dechiffre))
assert dechiffre == normaliser(message)         # on retrouve le message
'''),
    md("""
### 4.3 Jamais elle-même, sur 10 000 lettres aléatoires

Pour être sûrs que ce n'est pas un hasard de cette clé : choisissons des **clés au hasard** (ordre des rotors, anneaux, positions et 10 fiches) et des lettres au hasard, et comptons combien de fois la lettre chiffrée coïncide avec la lettre de départ. Le générateur a une graine fixe, donc le résultat est toujours le même.
"""),
    code('''
import random

generateur = random.Random(2026)     # graine fixe : les mêmes nombres aléatoires à chaque exécution
N_FICHES = 10                        # les instructions allemandes prévoyaient 10 câbles

def cle_aleatoire():
    """Une clé d'Enigma I au hasard : rotors, anneaux, positions et 10 fiches."""
    alphabet = [chr(ORD_A + k) for k in range(N_LETTRES)]
    melange = alphabet[:]
    generateur.shuffle(melange)      # alphabet dans un ordre aléatoire : il servira à former les paires
    # on prend les 20 premières lettres (10 paires) du paquet mélangé
    paires = [melange[2 * k] + melange[2 * k + 1] for k in range(N_FICHES)]
    return dict(
        rotors=tuple(generateur.sample(list(CABLAGES), N_ROTORS)),       # 3 rotors sur 5, dans l'ordre
        anneaux="".join(generateur.choice(alphabet) for _ in range(N_ROTORS)),
        positions="".join(generateur.choice(alphabet) for _ in range(N_ROTORS)),
        fiches=" ".join(paires),
    )

LETTRES_TOTALES = 10_000
MORCEAUX = 100                       # 100 clés différentes de 100 lettres chacune
coincidences = 0
for _ in range(MORCEAUX):
    cle = cle_aleatoire()
    # texte de 100 lettres aléatoires (join assemble les lettres tirées une à une)
    texte = "".join(generateur.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(LETTRES_TOTALES // MORCEAUX))
    chiffre = enigma(texte, **cle)
    # zip met côte à côte lettre claire et lettre chiffrée : on compte les cas où elles sont égales
    coincidences += sum(1 for claire, chiffree in zip(texte, chiffre) if claire == chiffree)

print(f"Lettres chiffrées : {LETTRES_TOTALES} ; lettres chiffrées en elles-mêmes : {coincidences}")
print(f"Avec un chiffre au hasard, il y en aurait eu environ {LETTRES_TOTALES // N_LETTRES}")
assert coincidences == 0
'''),
    md("""
Zéro sur 10 000, contre les quelque 385 attendues si la machine choisissait au hasard. Ce n'est pas de la chance : dans le réflecteur et dans le tableau de connexions, les lettres sont reliées **deux à deux** (A avec Y, B avec R...), et une lettre ne peut pas être reliée à elle-même. À chaque touche, la machine entière est un ensemble de 13 échanges entre des lettres différentes.

### Exercice 1 : les fiches ne changent pas la règle

Le résultat ci-dessus était avec des fiches. Cela fonctionne-t-il aussi **sans** (comme la machine de la marine italienne, qui n'avait pas le tableau) et avec **13** fiches (le maximum : elles relient les 26 lettres) ? Écrivez deux essais où vous changez `fiches` et comptez les coïncidences.
"""),
    md("""
<details>
<summary>Indice</summary>

Copiez la cellule précédente et remplacez `cle["fiches"]` après l'avoir générée : pour « aucune fiche », la valeur est la chaîne vide `""` ; pour 13 paires, mélangez l'alphabet et prenez-en les paires avec `range(13)`. Le résultat doit rester zéro.
</details>
"""),
    code('''
# Exercice 1 : essayez ici, par exemple avec des fiches vides
cle = cle_aleatoire()
cle["fiches"] = ""                  # changez cette ligne pour essayer d'autres tableaux de connexions
texte = "".join(generateur.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(1000))
chiffre = enigma(texte, **cle)
print("Coïncidences :", sum(1 for claire, chiffree in zip(texte, chiffre) if claire == chiffree))
'''),
    md(f"""
## 5. Le mot probable (*crib*) et le défaut d'Enigma

Un message militaire a souvent un début ou une formule prévisibles (« rien à signaler », un bulletin météo, une signature). Si nous supposons qu'un **mot probable** se trouve quelque part dans le message, nous pouvons essayer de le placer sous le texte chiffré à chaque position possible :

```
C : ...  T K H E B O X L D N ...       texte chiffré
K :        B R U M E ...                        mot probable, décalé d'une lettre à la fois
```

Si, dans une colonne, la lettre du mot est **égale** à la lettre chiffrée au-dessus, cette position est **impossible** : Enigma ne chiffre jamais une lettre en elle-même. Appelons ce cas une **collision**. Le travail consiste à éliminer les positions qui ont au moins une collision ; celles qui restent sont les candidates. La position est le numéro de la lettre du chiffré sous laquelle commence le mot, en comptant à partir de 1.
"""),
    code('''
def collisions(chiffre, mot, position):
    """Combien de colonnes ont la même lettre au-dessus et en dessous, si le mot commence à la `position` (à partir de 1)."""
    debut = position - 1                                # en Python on compte à partir de 0
    segment = chiffre[debut:debut + len(mot)]           # les lettres du chiffré qui se trouvent au-dessus du mot
    # zip met côte à côte lettre chiffrée et lettre du mot : on compte les colonnes avec la même lettre
    return sum(1 for dessus, dessous in zip(segment, mot) if dessus == dessous)

def positions_sans_collision(chiffre, mot):
    """Toutes les positions (à partir de 1) où le mot probable n'a aucune collision."""
    derniere = len(chiffre) - len(mot) + 1              # au-delà, le mot dépasserait du message
    return [p for p in range(1, derniere + 1) if collisions(chiffre, mot, p) == 0]

def montrer_glissement(chiffre, mot):
    """Affiche, pour chaque position, le nombre de collisions."""
    derniere = len(chiffre) - len(mot) + 1
    for p in range(1, derniere + 1):
        n = collisions(chiffre, mot, p)
        print(f"position {p:2d} : {n} collisions" + ("   <-- possible" if n == 0 else ""))
'''),
    md(f"""
Essayons sur un exemple **construit ici**, avec une clé tirée au hasard : nous chiffrons un rapport, et nous supposons avoir deviné le mot `{DEM["crib"]}`. La fonction écarte une partie des positions fausses, mais **jamais** la vraie (dans la vraie position, le mot est réellement chiffré, donc il n'a aucune collision).
"""),
    code(f'''
rapport = "{DEM["report"]}"
mot = "{DEM["crib"]}"
cle = cle_aleatoire()
chiffre_ex = enigma(rapport, **cle)

position_vraie = normaliser(rapport).index(mot) + 1    # index donne le début, à partir de 0 : on ajoute 1
print("Chiffré :", en_groupes(chiffre_ex))
print("Le mot est bien à la position", position_vraie)
montrer_glissement(chiffre_ex, mot)
assert position_vraie in positions_sans_collision(chiffre_ex, mot)   # la vraie position n'a jamais de collision
'''),
    md(f"""
Remarque : **la vraie position ne peut jamais être écartée**, mais une position fausse peut survivre par chance. Le test élimine, il ne trouve pas : nous le verrons plus loin avec des chiffres.

### Exercice 2 : où se trouve le mot probable ?

Un nouveau message, chiffré avec une clé que nous ne vous disons **pas** ici, et un mot probable que nous savons présent dans le texte (comme un « rien à signaler » en fin de rapport) : `{EX2["crib"]}`.
Le texte chiffré est celui-ci ({len(EX2["cipher"])} lettres) :

```
{EX2_GROUPS}
```

Utilisez les fonctions ci-dessus pour trouver où se trouve le mot. Puis saisissez le numéro dans `ma_position` et exécutez la cellule : elle vous dit seulement si vous avez raison.
"""),
    md("""
<details>
<summary>Indice</summary>

Appelez `montrer_glissement(CHIFFRE_EX2, CRIB_EX2)` et regardez quelles positions ont zéro collision. S'il n'en reste qu'une, c'est elle ; s'il en reste deux ou plus, vérifiez que rien ne vous a échappé (**une seule** collision suffit à écarter une position).
</details>
"""),
    code(f'''
CHIFFRE_EX2 = normaliser("{EX2_GROUPS}")
CRIB_EX2 = "{EX2["crib"]}"

# Essayez ici : par exemple montrer_glissement(CHIFFRE_EX2, CRIB_EX2)

ma_position = None                  # écrivez ici le numéro de la position (à partir de 1)

def verifier(position):
    """Dit seulement si la position est la bonne, sans rien révéler d'autre."""
    justes = positions_sans_collision(CHIFFRE_EX2, CRIB_EX2)
    if position is None:
        print("Écrivez dans ma_position le numéro que vous avez trouvé.")
    elif position in justes and len(justes) == 1:
        print("Juste : c'est la seule position sans collision.")
    else:
        print("Ce n'est pas celle-là : revoyez les collisions.")

verifier(ma_position)
'''),
    md("""
Pour aller plus loin : la clé du message de l'exercice 2 et son déchiffrement se trouvent dans la cellule finale, au bas du notebook, après la statistique et le bonus.

### La force du test : une statistique

Le test des collisions est utile, mais il n'a rien de magique. Avec un mot probable de `L` lettres, une position **fausse** au hasard survit quand, dans les `L` colonnes, les deux lettres sont différentes. Si les lettres étaient aléatoires, chacune est différente avec la probabilité 25/26, donc elle survit avec la probabilité `(25/26)^L`.

Pour `L = 16`, cela vaut environ 0,53 : **plus de la moitié des positions fausses survit**. Mesurons-le avec la machine : chiffrons de nombreux textes aléatoires de 40 lettres avec une clé aléatoire, plaçons un mot probable (pris dans le texte lui-même) à une position aléatoire, et voyons combien de positions **fausses** passent le test.
"""),
    code('''
LONGUEUR_MESSAGE = 40               # lettres par message
ESSAIS = 1000                        # combien de messages nous simulons pour chaque longueur de mot
LONGUEURS_MOT = [4, 8, 12, 16, 20]

def fraction_survivantes(longueur_mot):
    """Parmi les positions fausses, quelle fraction n'a aucune collision ? (mot et texte aléatoires)"""
    survivantes = totales = 0
    for _ in range(ESSAIS):
        cle = cle_aleatoire()
        # texte clair aléatoire : lettres tirées une à une
        clair = "".join(generateur.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(LONGUEUR_MESSAGE))
        derniere = LONGUEUR_MESSAGE - longueur_mot + 1            # positions possibles, de 1 à `derniere`
        vraie = generateur.randint(1, derniere)                   # où nous « cachons » le mot probable
        mot = clair[vraie - 1:vraie - 1 + longueur_mot]
        chiffre = enigma(clair, **cle)
        assert vraie in positions_sans_collision(chiffre, mot)    # la vraie position n'est jamais écartée
        # parmi les autres positions, on compte combien restent sans collision
        fausses = [p for p in range(1, derniere + 1) if p != vraie]
        totales += len(fausses)
        survivantes += sum(1 for p in fausses if collisions(chiffre, mot, p) == 0)
    return survivantes / totales

print("longueur du mot | fausses qui survivent | prévision (25/26)^L")
for L in LONGUEURS_MOT:
    mesuree = fraction_survivantes(L)
    prevision = (N_LETTRES - 1) / N_LETTRES
    print(f"{L:15d} | {mesuree:21.1%} | {prevision ** L:.1%}")
'''),
    md("""
La mesure suit la prévision. Le test **réduit** donc le nombre de positions possibles mais ne suffit pas, avec un mot de 16 lettres, à n'en désigner qu'une : sur l'énigme de l'exercice 2, le message a été choisi exprès pour qu'il ne reste qu'une position. Dans la réalité, il en restait souvent beaucoup, et vérifier chacune avec toutes les clés possibles était un travail de machine. La **bombe** de Turing (la machine de Bletchley Park) a été construite pour automatiser justement cette étape : pour chaque position candidate, écarter les réglages de la machine qui mènent à une contradiction.

### Exercice 3 : mots courts et mots longs

Avec le tableau ci-dessus, répondez : quelle longueur devrait avoir un mot probable pour que moins d'une position fausse sur dix survive ? (Sur des textes aléatoires, la réponse est surprenante.) Changez `LONGUEURS_MOT` (et essayez aussi de réduire `ESSAIS` si c'est lent).
"""),
    md("""
<details>
<summary>Indice</summary>

Cherchez le `L` pour lequel `(25/26)^L` descend sous 0,10 : résolvez avec un logarithme, `L > log(0,10) / log(25/26)`. Puis vérifiez-le avec la fonction.
</details>
"""),
    code('''
# Exercice 3 : essayez ici
import math

# longueur minimale L pour que (25/26)^L soit sous le seuil : on résout l'inégalité avec les logarithmes
SEUIL = 0.10
print("La formule suggère L >=", math.ceil(math.log(SEUIL) / math.log((N_LETTRES - 1) / N_LETTRES)))
'''),
    md("""
## 6. Bonus : essayer toutes les positions de départ

Supposons que nous connaissions l'ordre des rotors et les anneaux, que nous **n'ayons pas** de tableau de connexions (comme la machine de la marine italienne), et que nous sachions où se trouve un mot probable. Il reste à découvrir la **position de départ** : 26 × 26 × 26 = 17 576 possibilités. Un ordinateur les essaie toutes : il déchiffre le message avec chacune et regarde si le mot apparaît au bon endroit.

Construisons un nouvel exemple et voyons combien de temps cela prend.
"""),
    code(f'''
import itertools
import time

# Un nouveau message, avec une clé choisie ici (le chercheur ne la connaît pas, sauf rotors et anneaux)
ROTORS_BONUS = {tuple(BON["rotors"])!r}
ANNEAUX_BONUS = "{BON["rings"]}"
POSITION_SECRETE = "{BON["pos"]}"
MESSAGE_BONUS = "{BON["msg"]}"
MOT_BONUS = "{BON["crib"]}"

clair = normaliser(MESSAGE_BONUS)
chiffre_bonus = enigma(clair, ROTORS_BONUS, ANNEAUX_BONUS, POSITION_SECRETE)   # sans fiches
position_mot = clair.index(MOT_BONUS)                                          # où se trouve le mot (à partir de 0)
print("Chiffré :", en_groupes(chiffre_bonus))

def essayer_toutes_les_positions(chiffre, mot, debut, rotors, anneaux):
    """Essaie les 26^3 positions de départ et renvoie celles qui font apparaître le mot au bon endroit."""
    fin = debut + len(mot)
    trouvees = []
    # product essaie tous les triplets de lettres AAA, AAB, ..., ZZZ
    for triplet in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3):
        positions = "".join(triplet)
        # il suffit de déchiffrer jusqu'à la fin du mot : les lettres suivantes ne servent pas
        if enigma(chiffre[:fin], rotors, anneaux, positions)[debut:] == mot:
            trouvees.append(positions)
    return trouvees

debut_chrono = time.perf_counter()
trouvees = essayer_toutes_les_positions(chiffre_bonus, MOT_BONUS, position_mot, ROTORS_BONUS, ANNEAUX_BONUS)
secondes = time.perf_counter() - debut_chrono

print(f"Positions essayées : {{N_LETTRES ** N_ROTORS}} ; durée : {{secondes:.1f}} secondes")
print("Positions de départ qui font apparaître le mot :", trouvees)
assert POSITION_SECRETE in trouvees
'''),
    md("""
Quelques secondes (sur Colab, cela dépend de la machine). Mais **c'est le cas facile** : ordre des rotors et anneaux connus, aucune fiche.

Que se passe-t-il si nous retirons les simplifications ? En multipliant par ce que nous ne savons pas :

- anneaux inconnus : ×17 576 (mais l'anneau gauche compte peu : le nombre réel est plus bas) ;
- ordre des rotors inconnu : ×60 ;
- avec 10 fiches : ×150 000 milliards environ (150 738 274 937 250).

Le même programme mettrait des temps irréalistes.
"""),
    code('''
FICHES_10_CABLES = 150_738_274_937_250     # façons de relier 10 paires de lettres (valeur théorique)
ORDRES_ROTORS = 60                          # 5 x 4 x 3 : trois rotors choisis parmi cinq, dans l'ordre
COMBINAISONS_ANNEAUX = N_LETTRES ** (N_ROTORS - 1)   # l'anneau gauche ne change rien : 26 x 26 = 676

essayees_par_seconde = N_LETTRES ** N_ROTORS / secondes      # vitesse mesurée ici
tout = (N_LETTRES ** N_ROTORS) * COMBINAISONS_ANNEAUX * ORDRES_ROTORS * FICHES_10_CABLES
SECONDES_PAR_AN = 365 * 24 * 3600
print(f"Clés totales à essayer : {tout:.2e}")
print(f"À cette vitesse ({format(round(essayees_par_seconde), ",").replace(",", " ")} par seconde), il faudrait {tout / essayees_par_seconde / SECONDES_PAR_AN:.1e} années")
'''),
    md(f"""
Voilà pourquoi la force brute ne suffisait pas, même avec les ordinateurs d'aujourd'hui. Il fallait le défaut « jamais elle-même », le mot probable et des machines comme la bombe qui travaillaient sur des **contraintes**, sans essayer les clés une à une.

## 7. Solution de l'exercice 2

Si vous avez résolu l'exercice, ou si vous voulez vérifier, ouvrez ici. **Spoiler pour l'exercice 2.**

<details>
<summary>Solution (à n'ouvrir qu'à la fin)</summary>

Le message de l'exercice 2 a été chiffré avec les rotors {", ".join(EX2["rotors"])} (de gauche à droite), les anneaux `{EX2["rings"]}`, la position de départ `{EX2["pos"]}`, sans fiches. La cellule ci-dessous le déchiffre avec cette clé et montre que le mot probable commence à la position trouvée.
</details>
"""),
    code(f'''
# Solution de l'exercice 2 : même machine, même clé, on écrit le chiffré
cle_ex2 = dict(rotors={tuple(EX2["rotors"])!r}, anneaux="{EX2["rings"]}", positions="{EX2["pos"]}")
dechiffre = enigma(CHIFFRE_EX2, **cle_ex2)
print("Déchiffré :", dechiffre)
print("Positions sans collision :", positions_sans_collision(CHIFFRE_EX2, CRIB_EX2))
print("Le mot commence à la position", dechiffre.index(CRIB_EX2) + 1)
assert positions_sans_collision(CHIFFRE_EX2, CRIB_EX2) == [dechiffre.index(CRIB_EX2) + 1]
'''),
    md(f"""
## Pour aller plus loin

- L'histoire d'Enigma, des autres machines à rotors et l'énigme à résoudre à la main sont dans l'**[article de la partie 7]({ART})**.
- Toutes les parties de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Câblages des rotors et du réflecteur : ceux, historiques, d'Enigma I (source : Crypto Museum). Les messages de ce notebook sont inventés.*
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
