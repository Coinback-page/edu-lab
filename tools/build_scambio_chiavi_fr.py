"""Build the French notebook for 'Cryptographie, partie 10' (échange de clés : Diffie-Hellman, RSA, longueur des clés).

Usage: python tools/build_scambio_chiavi_fr.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
Numbers deliberately differ from the article (its puzzle, its worked example and its 3 x 5 example).
"""
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/cryptographie/10-echange-de-cles-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/fr/blog/edu/cryptographie-partie-10/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

# Numbers of the exercises, solved here so that the hidden solutions in the markdown are computed, never typed by hand.
EX1_BASE, EX1_EXP, EX1_MOD = 7, 222, 19
EX1_RES = pow(EX1_BASE, EX1_EXP, EX1_MOD)
EX2_P, EX2_Q, EX2_E, EX2_MSG = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_MSG < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_CHIF = pow(EX2_MSG, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_SECRET_A, EX3_SECRET_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_SECRET_A, EX3_P), pow(EX3_G, EX3_SECRET_B, EX3_P)
EX3_K = pow(EX3_B, EX3_SECRET_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_SECRET_B, EX3_P)
# the three exercises must not reuse the article's numbers
assert EX3_P not in (13, 53) and EX2_N != 15 and EX3_A not in (7, 12)
assert len(str(2 ** 2048)) == 617   # a 2048-bit number has 617 decimal digits (used in the text)


def fr(s):
    """French typography in prose: no-break space before : ; ? ! » and after «."""
    s = re.sub(r" ([:;?!»])", " \\1", s)
    return s.replace("« ", "« ")


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": fr(src.strip("\n")).splitlines(keepends=True)}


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
# Échange de clés en Python : Diffie-Hellman, RSA et longueur des clés

Voici le laboratoire de la **[partie 10 de la série sur la cryptographie]({ART})** de CoinBack Edu.
L'article contient l'histoire et l'énigme à résoudre à la main : **résolvez-la d'abord là-bas**, sa solution n'est pas ici. Dans ce notebook, nous utilisons d'autres nombres.

Nous avançons en six étapes :

1. l'**arithmétique de l'horloge** (reste et puissances), à la main puis avec `pow()` ;
2. l'**échange de clés de Diffie-Hellman** avec de petits nombres, les secrets étant choisis par vous ;
3. **Ève**, qui intercepte sur la ligne publique, essaie tous les exposants : combien de temps faut-il quand p grandit, et pourquoi les vrais nombres ont environ 617 chiffres ;
4. un **RSA miniature** : générer les clés avec de petits nombres premiers, chiffrer et déchiffrer ;
5. la **factorisation** par division et la croissance du temps avec le nombre de chiffres ;
6. trois **exercices** pour vous, avec les solutions cachées.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Exécutez les cellules dans l'ordre. Vous pouvez changer n'importe quelle ligne, vous ne cassez rien. Tout le notebook s'exécute en moins d'une minute.
"""),
    md("""
## 1. L'arithmétique de l'horloge

Le **reste** d'une division est ce qui reste : 47 divisé par 5 donne 9 et il reste 2, car 47 = 9 × 5 + 2. En Python, le reste s'écrit avec `%` : `47 % 5` vaut 2.

Une horloge fonctionne ainsi : s'il est 9 heures et que vous ajoutez 5 heures, le cadran affiche 2, pas 14. Le **module** est le nombre d'heures du cadran (ici 12) : après chaque tour complet, on repart de 0.

Un **exposant** dit combien de fois un nombre (la **base**) est multiplié par lui-même : 2^4 = 2 × 2 × 2 × 2 = 16. En Python, la puissance s'écrit `**`.

Un **nombre premier** est un nombre supérieur à 1 divisible seulement par 1 et par lui-même (7, 23, 101). Le cadran de l'échange de clés a un nombre premier d'heures, que nous appelons **p**.
"""),
    code('''
# Reste et horloge de 12 heures
DIVIDENDE, DIVISEUR = 47, 5
print(f"{DIVIDENDE} = {DIVIDENDE // DIVISEUR} x {DIVISEUR} + {DIVIDENDE % DIVISEUR}")   # // = quotient entier, % = reste

HEURES_CADRAN = 12
HEURE_DE_DEPART, HEURES_A_AJOUTER = 9, 5
print("heure sur le cadran :", (HEURE_DE_DEPART + HEURES_A_AJOUTER) % HEURES_CADRAN)


# Puissance modulaire « à la main » : (base, exposant, module) -> base^exposant mod module, une multiplication à la fois
def puissance_mod_a_la_main(base, exposant, module):
    resultat = 1
    for _ in range(exposant):                       # _ = on n'a pas besoin du compteur, seulement de la répétition
        resultat = (resultat * base) % module       # on garde le reste à chaque étape : les nombres restent petits
    return resultat


# Les puissances d'une base sur un cadran de P_EXEMPLE heures : elles sortent en désordre, sans ordre apparent
P_EXEMPLE, BASE_EXEMPLE = 23, 5
puissances = [puissance_mod_a_la_main(BASE_EXEMPLE, e, P_EXEMPLE) for e in range(1, P_EXEMPLE)]   # exposants de 1 à 22
print(f"puissances de {BASE_EXEMPLE} sur un cadran de {P_EXEMPLE} heures :", puissances)
assert sorted(puissances) == list(range(1, P_EXEMPLE))   # les 22 puissances sont tous les nombres de 1 à 22, chacun une fois

# Python a une fonction toute prête et bien plus rapide : pow(base, exposant, module)
assert all(puissance_mod_a_la_main(BASE_EXEMPLE, e, P_EXEMPLE) == pow(BASE_EXEMPLE, e, P_EXEMPLE) for e in range(1, 200))
print("pow() donne les mêmes résultats")

# Avec 3 arguments, pow() ne calcule jamais le nombre énorme : quelques dizaines d'étapes suffisent, même avec un exposant de 100 chiffres
EXPOSANT_ENORME = 10 ** 100
print("pow avec un exposant de 101 chiffres :", pow(BASE_EXEMPLE, EXPOSANT_ENORME, P_EXEMPLE))
'''),
    md("""
Calculer la puissance est **facile et rapide** (`pow`, même avec des nombres géants). Revenir en arrière, c'est-à-dire retrouver l'exposant à partir du résultat, n'a pas de raccourci : c'est le **logarithme discret**, et la sécurité de l'échange de clés repose sur cette difficulté.

Remarquez aussi une chose : sur le cadran de 23 heures, les puissances de 5 touchent **tous** les nombres de 1 à 22. La base 5 est « bien choisie ». Ce n'est pas le cas de toutes les bases : remplacez `BASE_EXEMPLE` par 2 ou par 22 et relancez (l'`assert` s'arrête et vous dit où).
"""),
    md("""
## 2. Diffie-Hellman avec de petits nombres

Alice et Bob veulent se mettre d'accord sur une **clé** (un nombre secret) en parlant sur une ligne où Ève intercepte tout. Voici leur méthode :

1. Ils rendent publics le module **p** et la base **g**.
2. Alice choisit un nombre secret **a** et envoie **A = g^a mod p**. Bob choisit **b** et envoie **B = g^b mod p**.
3. Alice calcule **B^a mod p**, Bob calcule **A^b mod p**. Le résultat est le même, car tous deux obtiennent g^(a·b) mod p : c'est la **clé commune K**.

Ève connaît p, g, A et B, mais ni a ni b.
"""),
    code('''
P_DH, G_DH = 23, 5              # publics : module (premier) et base
SECRET_ALICE = 9                # le secret d'Alice : changez-le (un nombre de 2 à 21)
SECRET_BOB = 14                 # le secret de Bob : changez aussi celui-ci


# Nombre public : (base, secret, module) -> base^secret mod module, ce qu'on peut dire à voix haute
def nombre_public(g, secret, p):
    return pow(g, secret, p)


A = nombre_public(G_DH, SECRET_ALICE, P_DH)    # Alice envoie A
B = nombre_public(G_DH, SECRET_BOB, P_DH)      # Bob envoie B
print(f"Ève entend : p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

cle_alice = pow(B, SECRET_ALICE, P_DH)         # Alice utilise le nombre de Bob et son propre secret
cle_bob = pow(A, SECRET_BOB, P_DH)             # Bob utilise le nombre d'Alice et son propre secret
print("clé d'Alice :", cle_alice)
print("clé de Bob :  ", cle_bob)
assert cle_alice == cle_bob                    # la même clé, sans qu'aucun secret ait jamais été dit

# La clé s'utilise avec un chiffre ordinaire : ici le décalage de César (partie 1 de la série).
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LONGUEUR_ALPHABET = len(ALPHABET)


# César : (texte, décalage) -> texte dont chaque lettre est décalée vers l'avant de « décalage » places (vers l'arrière si négatif)
def cesar(texte, decalage):
    return "".join(ALPHABET[(ALPHABET.index(c) + decalage) % LONGUEUR_ALPHABET] for c in texte)


MOT = "SOLEIL"
decalage = cle_alice % LONGUEUR_ALPHABET
assert decalage != 0, "avec un décalage de 0 le mot ne changerait pas : choisissez d'autres secrets"
chiffre = cesar(MOT, decalage)                 # Alice chiffre avec la clé commune
print(f"Alice chiffre {MOT} avec un décalage de {decalage} : {chiffre}")
print("Bob déchiffre :", cesar(chiffre, -cle_bob % LONGUEUR_ALPHABET))   # -K mod 26 = reculer de K places
assert cesar(chiffre, -cle_bob % LONGUEUR_ALPHABET) == MOT
'''),
    md("""
Diffie-Hellman **ne chiffre pas le message** : il sert seulement à mettre Alice et Bob d'accord sur une clé, qu'ils utilisent ensuite avec un chiffre quelconque.

Changez les deux secrets et relancez. Essayez aussi avec un module plus grand : **p = 101** et **g = 2** (ici aussi, les puissances de 2 touchent tous les nombres de 1 à 100).
"""),
    md("""
## 3. Ève essaie tous les exposants

Ève veut retrouver a à partir de A : elle cherche l'exposant qui donne A. Sans raccourci connu, elle **essaie 1, 2, 3, ...** jusqu'à ce que `g^exposant mod p` vaille A. Le nombre d'essais est au plus p − 1.

Avec un petit module, c'est instantané. Mesurons le temps nécessaire quand **p grandit**. Nous choisissons des nombres premiers de 3, 4, 5, 6 et 7 chiffres et, pour mesurer le pire cas, un secret proche de la fin du tour (Ève doit alors en essayer presque tous).
"""),
    code('''
import math
import time
import numpy as np
import matplotlib.pyplot as plt


# Primalité par division : n est premier si aucun nombre de 2 à la racine de n ne le divise
def est_premier(n):
    if n < 2:
        return False
    diviseur = 2
    while diviseur * diviseur <= n:         # il suffit d'aller jusqu'à la racine de n
        if n % diviseur == 0:
            return False
        diviseur += 1
    return True


# Premier suivant : (n) -> le plus petit nombre premier supérieur ou égal à n
def premier_a_partir_de(n):
    while not est_premier(n):
        n += 1
    return n


# Diviseurs premiers d'un nombre (sans répétition) : ils servent à reconnaître une base « bien choisie »
def diviseurs_premiers(n):
    premiers, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            premiers.add(d)
            n //= d
        d += 1
    if n > 1:
        premiers.add(n)
    return premiers


# Base bien choisie : le plus petit g dont les puissances touchent tous les nombres de 1 à p-1
def trouver_base(p):
    for g in range(2, p):
        # g convient si g^((p-1)/q) mod p ne vaut 1 pour aucun diviseur premier q de p-1
        if all(pow(g, (p - 1) // q, p) != 1 for q in diviseurs_premiers(p - 1)):
            return g


# Attaque d'Ève : (g, A, p) -> (exposant trouvé, nombre d'essais), en essayant 1, 2, 3, ... un par un
def logarithme_discret(g, A, p):
    valeur = 1
    for exposant in range(1, p):
        valeur = (valeur * g) % p           # g^exposant mod p, une étape à la fois
        if valeur == A:
            return exposant, exposant


CHIFFRES_A_ESSAYER = [3, 4, 5, 6, 7]        # nombre de chiffres de p (chaque ligne en a un de plus : 10 fois plus grand)
ECART_A_LA_FIN = 2                          # le secret est p - 2 : presque le dernier exposant possible
lignes = []                                 # (chiffres, p, essais, secondes)
for chiffres in CHIFFRES_A_ESSAYER:
    p = premier_a_partir_de(10 ** (chiffres - 1))   # le plus petit nombre premier ayant ce nombre de chiffres
    g = trouver_base(p)
    secret = p - ECART_A_LA_FIN
    A_test = pow(g, secret, p)
    t0 = time.perf_counter()                # horloge à haute résolution
    trouve, essais = logarithme_discret(g, A_test, p)
    secondes = time.perf_counter() - t0
    assert pow(g, trouve, p) == A_test      # Ève a trouvé un exposant qui convient
    lignes.append((chiffres, p, essais, secondes))
    print(f"p à {chiffres} chiffres ({p:>8}) : {essais:>8} essais, {secondes:8.4f} secondes")

chiffres_v, p_v, essais_v, sec_v = zip(*lignes)   # zip(*...) sépare les colonnes du tableau
fig, axe = plt.subplots(figsize=(6, 3.8))
axe.loglog(p_v, essais_v, "o-", color="#555555")   # échelle logarithmique sur les deux axes : 10 fois p = environ 10 fois les essais
axe.set_xlabel("p (échelle logarithmique)")
axe.set_ylabel("essais d'Ève (échelle logarithmique)")
axe.set_title("Essayer tous les exposants")
plt.tight_layout()
plt.show()
'''),
    md("""
Chaque chiffre de plus dans p multiplie les essais (et le temps) par environ **10**. Le temps croît comme p, donc de façon **exponentielle par rapport au nombre de chiffres**. Faisons le calcul pour un vrai p.

Un nombre de **2048 bits** a **617 chiffres décimaux**. Combien de temps Ève mettrait-elle avec la même méthode, en supposant même un ordinateur bien plus rapide que le nôtre ?
"""),
    code('''
CHIFFRES_P_REEL = 617                       # chiffres décimaux d'un nombre de 2048 bits
SECONDES_PAR_AN = 365 * 24 * 3600
AGE_UNIVERS_ANS = 13.8e9                    # environ 13,8 milliards d'années
FACTEUR_VITESSE = 10 ** 9                   # hypothèse généreuse : un milliard de fois plus rapide que notre code

secondes_par_essai = sec_v[-1] / essais_v[-1]                  # mesuré sur la dernière ligne
log10_essais = CHIFFRES_P_REEL - 1                              # environ 10^616 essais
log10_annees = (log10_essais + math.log10(secondes_par_essai / FACTEUR_VITESSE)
                - math.log10(SECONDES_PAR_AN))                  # logarithmes : les nombres sont trop grands pour des float
print(f"essais : environ 10^{log10_essais}")
print(f"années : environ 10^{log10_annees:.0f}")
print(f"âge de l'univers : environ 10^{math.log10(AGE_UNIVERS_ANS):.0f} ans")
assert log10_annees > 500
'''),
    md("""
Conclusion : essayer tous les exposants n'est pas envisageable. Avec un p de 7 chiffres, un ordinateur portable s'en sort en quelques secondes ; avec 617 chiffres, le temps dépasse l'âge de l'univers de plusieurs centaines d'ordres de grandeur.

Une précision honnête : tout essayer est la méthode **la plus mauvaise**. Pour les vrais nombres, il existe des algorithmes bien plus malins, qui demandent moins de travail. C'est pourquoi les vraies tailles sont choisies bien plus grandes que ce qui suffirait contre le seul essai de tous les exposants, et pourquoi l'ANSSI recommande 3072 bits ou plus pour les nouvelles clés.
"""),
    md("""
## 4. RSA miniature

RSA (d'après les initiales de Rivest, Shamir et Adleman) est un autre système à clé publique : deux clés différentes, l'une pour **chiffrer** (publique) et l'autre pour **déchiffrer** (privée). On le génère ainsi :

1. Choisissez deux nombres premiers **p** et **q** et calculez **n = p × q**.
2. Calculez **φ = (p − 1) × (q − 1)**. C'est le nombre secret de « tours » qui sert à construire la clé privée.
3. Choisissez un exposant public **e** qui n'a aucun diviseur commun avec φ.
4. Calculez l'exposant privé **d** tel que **e × d** laisse le reste 1 dans la division par φ (`pow(e, -1, phi)` le fait).

La clé publique est le couple (n, e). Pour chiffrer un nombre **m** inférieur à n : **c = m^e mod n**. Pour déchiffrer : **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # les deux nombres premiers secrets (minuscules : c'est un jouet)
E_RSA = 17                      # exposant public
NOMBRE_A_CHIFFRER = 1234        # doit être inférieur à n

assert est_premier(P_RSA) and est_premier(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # partie publique de la clé
phi = (P_RSA - 1) * (Q_RSA - 1)                     # gardé secret
assert math.gcd(E_RSA, phi) == 1                    # gcd = plus grand commun diviseur : e et phi ne doivent pas en avoir
d = pow(E_RSA, -1, phi)                             # exposant privé (inverse de e modulo phi)
print(f"clé publique : n = {n}, e = {E_RSA}")
print(f"clé privée :   d = {d}   (phi = {phi} reste secret)")
assert (E_RSA * d) % phi == 1

assert NOMBRE_A_CHIFFRER < n
chiffre_rsa = pow(NOMBRE_A_CHIFFRER, E_RSA, n)      # chiffre avec la clé PUBLIQUE
dechiffre_rsa = pow(chiffre_rsa, d, n)              # déchiffre avec la clé PRIVÉE
print(f"{NOMBRE_A_CHIFFRER} -> {chiffre_rsa} -> {dechiffre_rsa}")
assert dechiffre_rsa == NOMBRE_A_CHIFFRER

# Un texte court : chaque lettre devient un nombre (A = 1, ..., Z = 26) et est chiffrée seule
MOT_RSA = "BANANE"
nombres = [ALPHABET.index(c) + 1 for c in MOT_RSA]          # +1 car 0 serait chiffré en 0
chiffres_rsa = [pow(m, E_RSA, n) for m in nombres]
print(MOT_RSA, "->", nombres, "->", chiffres_rsa)
retour = "".join(ALPHABET[pow(c, d, n) - 1] for c in chiffres_rsa)
assert retour == MOT_RSA
print("déchiffré :", retour)
'''),
    md("""
Attention : le A apparaît deux fois dans « BANANE » et **donne chaque fois le même nombre chiffré** (il en va de même pour le N). Chiffrer lettre par lettre revient à un chiffre de substitution, et les fréquences des lettres (partie 4 de la série) le cassent en un instant. Le vrai RSA chiffre de grands blocs, avec des précautions supplémentaires. Ici, c'est le mécanisme qui nous intéresse.

La sécurité tient à ceci : qui ne connaît que (n, e) peut retrouver d s'il réussit à **factoriser n**, c'est-à-dire à retrouver p et q. Avec n = 2773, c'est facile. Voyons comment l'effort augmente.
"""),
    md("""
## 5. Factoriser par division

La méthode la plus simple est la **division d'essai** : on essaie de diviser n par 2, 3, 4, ... jusqu'à ce qu'une division tombe juste. Il suffit d'aller jusqu'à la racine carrée de n. Avec des nombres de beaucoup de chiffres, le travail augmente vite. Mesurons avec n = p × q, où p et q ont 3, 4, 5, 6 et 7 chiffres (pire cas : les deux facteurs sont proches).
"""),
    code('''
# Factorisation par division : (n) -> (premier facteur trouvé, divisions essayées) ; diviseurs impairs après le 2
def factoriser(n):
    if n % 2 == 0:
        return 2, 1
    essayes = 1
    diviseur = 3
    while diviseur * diviseur <= n:         # au-delà de la racine de n, il ne peut pas y avoir de facteur plus petit
        essayes += 1
        if n % diviseur == 0:
            return diviseur, essayes
        diviseur += 2                       # seulement des nombres impairs
    return n, essayes                       # aucun diviseur : n est premier


# Ève contre le RSA miniature de la section précédente : elle retrouve p et q à partir de n, puis la clé privée
facteur, _ = factoriser(n)
assert facteur in (P_RSA, Q_RSA)
phi_d_eve = (facteur - 1) * (n // facteur - 1)
d_d_eve = pow(E_RSA, -1, phi_d_eve)
print(f"Ève a factorisé {n} = {facteur} x {n // facteur} et en a déduit d = {d_d_eve}")
assert d_d_eve == d

# Croissance du travail avec le nombre de chiffres
lignes_f = []                               # (chiffres de n, divisions essayées, secondes)
for chiffres in [3, 4, 5, 6, 7]:
    premier_p = premier_a_partir_de(10 ** (chiffres - 1))   # plus petit facteur : le premier ayant « chiffres » chiffres
    premier_q = premier_a_partir_de(premier_p + 1)          # le premier suivant : les deux facteurs sont proches
    nombre = premier_p * premier_q
    t0 = time.perf_counter()
    trouve, essayes = factoriser(nombre)
    secondes = time.perf_counter() - t0
    assert trouve == premier_p
    lignes_f.append((len(str(nombre)), essayes, secondes))
    print(f"n à {len(str(nombre)):>2} chiffres : {essayes:>8} divisions, {secondes:8.4f} secondes")

chiffres_n, divisions, secondes_f = zip(*lignes_f)
fig, axe = plt.subplots(figsize=(6, 3.8))
axe.semilogy(chiffres_n, divisions, "o-", color="#555555")   # échelle logarithmique à la verticale : une droite = croissance exponentielle
axe.set_xlabel("chiffres de n")
axe.set_ylabel("divisions essayées (échelle logarithmique)")
axe.set_title("Factoriser par division")
plt.tight_layout()
plt.show()

rapport = divisions[-1] / divisions[-2]     # de combien le travail augmente quand n gagne 2 chiffres
print(f"avec 2 chiffres de plus dans n, le travail est environ {rapport:.0f} fois plus grand")
assert 5 < rapport < 20                     # environ 10 fois tous les 2 chiffres : le travail croît comme la racine de n
'''),
    md("""
Tous les **deux** chiffres de plus dans n, le travail par division est multiplié par environ **10** : il croît comme la racine carrée de n. Pour un n de 617 chiffres, il faudrait environ 10^308 divisions. Là aussi, il existe des méthodes bien plus malignes que la division d'essai, que des chercheurs ont utilisées pour factoriser des nombres de plusieurs centaines de chiffres ; mais aucune méthode connue ne rend facile un n bien choisi de 617 chiffres. C'est pourquoi la clé RSA s'allonge avec les années au lieu de rester la même.

Les recommandations vont dans ce sens. L'ANSSI, l'agence française de cybersécurité, demande dans son guide de mars 2026 des modules RSA d'au moins 3072 bits pour toute utilisation à partir de 2031, et recommande de le faire dès maintenant.
"""),
    md(f"""
## 6. Trois exercices pour vous

Essayez d'abord seul, puis ouvrez la solution.

**Exercice 1 : une puissance sur le cadran.** Combien font {EX1_BASE}^{EX1_EXP} mod {EX1_MOD} ? Calculez-le avec `pow`, puis, si vous voulez, avec `puissance_mod_a_la_main`.
"""),
    code(f'''
# Exercice 1
print(pow({EX1_BASE}, {EX1_EXP}, {EX1_MOD}))   # puis essayez de changer les nombres
'''),
    md(f"""
<details>
<summary>Solution de l'exercice 1</summary>

Le résultat est **{EX1_RES}**. Le code `pow({EX1_BASE}, {EX1_EXP}, {EX1_MOD})` le calcule directement. En essayant les puissances de {EX1_BASE} sur le cadran de {EX1_MOD} heures avec `puissance_mod_a_la_main`, on voit qu'elles se répètent par tours : c'est pourquoi même un exposant énorme donne un petit nombre.
</details>
"""),
    md(f"""
**Exercice 2 : votre propre RSA.** Avec p = {EX2_P}, q = {EX2_Q} et e = {EX2_E}, trouvez n, φ et d, puis chiffrez le nombre {EX2_MSG} et vérifiez qu'en déchiffrant vous retrouvez {EX2_MSG}.
"""),
    code(f'''
# Exercice 2 : écrivez le code vous-même, en prenant les variables de la section 4 comme modèle
P_EX, Q_EX, E_EX, MSG_EX = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_MSG}
# n = ...
# phi = ...
# d = pow(E_EX, -1, phi)
# chiffre = ...
'''),
    md(f"""
<details>
<summary>Solution de l'exercice 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (en effet {EX2_E} × {EX2_D} = {EX2_E * EX2_D} laisse le reste 1 dans la division par {EX2_PHI}).
Le nombre {EX2_MSG} se chiffre en **{EX2_CHIF}**, et en déchiffrant avec d on retrouve {EX2_MSG}.
</details>
"""),
    md(f"""
**Exercice 3 : vous êtes Ève.** Sur une ligne publique, vous entendez p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alice) et B = {EX3_B} (Bob). Trouvez le secret d'Alice avec `logarithme_discret`, puis calculez la clé commune.
"""),
    code(f'''
# Exercice 3 : utilisez logarithme_discret(g, A, p) de la section 3, puis pow(B, a, p)
P_EVE, G_EVE, A_EVE, B_EVE = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Solution de l'exercice 3</summary>

`logarithme_discret({EX3_G}, {EX3_A}, {EX3_P})` trouve a = **{EX3_SECRET_A}**. La clé est `pow({EX3_B}, {EX3_SECRET_A}, {EX3_P})` = **{EX3_K}**. On peut vérifier de l'autre côté : le secret de Bob est {EX3_SECRET_B} et `pow({EX3_A}, {EX3_SECRET_B}, {EX3_P})` donne le même {EX3_K}.
</details>
"""),
    md(f"""
## Pour aller plus loin

- L'histoire et l'énigme à résoudre à la main se trouvent dans l'**[article de la partie 10]({ART})**.
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes sous licence CC BY 4.0. Les nombres et les mots sont inventés pour ce notebook. Sources citées : W. Diffie et M. E. Hellman, « New Directions in Cryptography », IEEE Transactions on Information Theory, 1976 ; R. L. Rivest, A. Shamir et L. Adleman, « A Method for Obtaining Digital Signatures and Public-Key Cryptosystems », Communications of the ACM, 1978 ; NIST SP 800-57 Part 1 Rev. 5, 2020 ; ANSSI, « Règles et recommandations concernant le choix et le dimensionnement des mécanismes cryptographiques », ANSSI-PG-083, 20 mars 2026.*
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
