"""Construit et exécute le notebook français de « Cryptographie, partie 4 » (comment le chiffre de Vigenère est tombé : Kasiski, indice de coïncidence, colonnes).

Usage : python tools/build_kasiski_fr.py [racine-du-dépôt]
Le script exécute lui-même chaque cellule de code (pas besoin de Jupyter) et range les sorties dans le .ipynb.
Le code commun aux cinq langues est dans tools/kasiski_core.py ; ce fichier contient tout ce qui est écrit en français.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/cryptographie/04-methode-de-kasiski-python.ipynb"
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["fr"]["freq"]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-4/?{UTM}"
ART5 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-5/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/fr/cryptographie/01-chiffre-de-cesar-python.ipynb"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/fr/cryptographie/03-chiffre-de-vigenere-python.ipynb"

# Voltaire, Candide ou l'Optimisme (1759), chapitre I : le début. Domaine public ; texte de fr.wikisource.org (édition Garnier, 1877).
TEXTE = ("Il y avait en Vestphalie, dans le château de M. le baron de Thunder-ten-tronckh, un jeune garçon à qui la nature "
         "avait donné les mœurs les plus douces. Sa physionomie annonçait son âme. Il avait le jugement assez droit, avec "
         "l’esprit le plus simple ; c’est, je crois, pour cette raison qu’on le nommait Candide. Les anciens domestiques de "
         "la maison soupçonnaient qu’il était fils de la sœur de monsieur le baron et d’un bon et honnête gentilhomme du "
         "voisinage, que cette demoiselle ne voulut jamais épouser parce qu’il n’avait pu prouver que soixante et onze "
         "quartiers, et que le reste de son arbre généalogique avait été perdu par l’injure du temps. Monsieur le baron "
         "était un des plus puissants seigneurs de la Vestphalie, car son château avait une porte et des fenêtres. Sa "
         "grande salle même était ornée d’une tapisserie. Tous les chiens de ses basses-cours composaient une meute dans "
         "le besoin ; ses palefreniers étaient ses piqueurs ; le vicaire du village était son grand aumônier. Ils "
         "l’appelaient tous Monseigneur, et ils riaient quand il faisait des contes. Madame la baronne, qui pesait environ "
         "trois cent cinquante livres, s’attirait par là une très-grande considération, et faisait les honneurs de la "
         "maison avec une dignité qui la rendait encore plus respectable.")

V = {
    # --- outils
    "c_ord_a": 'dans Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "les lettres de l'alphabet que nous utilisons, de A à Z",
    "c_group": "le texte chiffré s'écrit par groupes de 5 lettres, comme dans les messages d'autrefois",
    "f_normalize": "normaliser", "a_text": "texte", "a_letter": "lettre", "a_number": "nombre",
    "d_normalize": "Texte quelconque -> seulement des lettres A-Z en majuscules, sans accents, espaces ni ponctuation.",
    "normalize_body": (
        "    texte = texte.replace(\"œ\", \"oe\").replace(\"Œ\", \"OE\").replace(\"æ\", \"ae\")  # ces ligatures ne se décomposent pas toutes seules\n"
        "    # NFD sépare la lettre de son accent (« é » devient « e » + accent)...\n"
        "    decompose = unicodedata.normalize(\"NFD\", texte.upper())\n"
        "    # ...ainsi, en ne gardant que les caractères entre A et Z, l'accent disparaît avec les espaces et la ponctuation\n"
        "    return \"\".join(c for c in decompose if \"A\" <= c <= \"Z\")"),
    "f_to_num": "lettre_en_nombre", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "nombre_en_lettre",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. Le % 26 fait repartir de A après le Z.",
    "c_mod": "le reste de la division par 26 retombe toujours entre 0 et 25, même pour un nombre négatif",
    "f_encrypt": "chiffrer", "a_key": "cle", "a_shift": "decalage",
    "d_encrypt": "Texte en clair + clé -> texte chiffré (Vigenère) : chaque lettre avance du nombre de crans que vaut la lettre de la clé.",
    "c_enumerate": "enumerate donne la position i en même temps que la lettre",
    "c_key_cycle": "le % fait repartir la clé de sa première lettre après la dernière",
    "f_decrypt": "dechiffrer",
    "d_decrypt": "Texte chiffré + clé -> texte en clair : le même calcul, mais avec un moins.",
    "c_minus": "retirer le décalage annule celui qu'on a fait en chiffrant",
    "f_groups": "en_groupes",
    "d_groups": "Texte -> le même texte coupé en groupes de 5 lettres, plus facile à lire.",
    "c_groups": "range(0, len, 5) donne les positions 0, 5, 10, ... : à partir de chacune on découpe un morceau de 5 lettres",
    "c_smoke": "petit test : ABC avec la clé BCD donne BDF, et en sens inverse on retombe sur ABC",
    # --- message
    "c_source": "# Voltaire, Candide ou l'Optimisme (1759), chapitre I, le début. Domaine public (fr.wikisource.org, édition Garnier 1877).",
    "v_text": "texte", "v_plain": "en_clair", "v_cipher": "chiffre",
    "text": TEXTE, "key": "CITRON",
    "c_key": "6 lettres, un mot que le lecteur ne connaît pas",
    "w_letters": "lettres", "preview": "96",
    "c_roundtrip": "si le chiffrement est juste, déchiffrer redonne le texte de départ (sinon Python s'arrête)",
    # --- Kasiski
    "c_min_seq": "on cherche des séquences d'au moins 3 lettres",
    "c_max_key": "on essaie des longueurs de clé de 2 à 12",
    "long_seq": "5", "c_long_seq": "une répétition de 5 lettres n'arrive presque jamais par hasard",
    "c_shown": "on n'en montre que 5 au maximum",
    "w_long_found": "répétitions de 5 lettres (on en montre 5 au plus)",
    "c_list_slice": "list(...)[:5] ne garde que les 5 premiers éléments",
    "w_right_letters": "Lettres de clé justes :",
    "c_right_short": "combien de lettres de la clé trouvée coïncident avec les vraies",
    "f_repeated": "sequences_repetees",
    "d_repeated": "Texte -> dictionnaire {séquence : positions} pour les séquences qui apparaissent au moins deux fois (positions comptées depuis 1).",
    "c_defaultdict": "dictionnaire qui crée tout seul une liste vide pour chaque nouvelle séquence",
    "c_window": "une fenêtre qui avance d'une lettre à la fois le long du texte",
    "c_pos1": "on compte depuis 1, comme dans l'article",
    "c_keep2": "on ne garde que les séquences vues au moins deux fois",
    "f_distances": "distances", "a_repeated": "repetees",
    "d_distances": "Dictionnaire des répétitions -> liste de toutes les distances entre deux apparitions d'une même séquence.",
    "c_pairs": "toutes les paires d'apparitions : si une séquence apparaît 3 fois, il y a 3 paires",
    "f_multiples": "multiples", "a_dists": "dists",
    "d_multiples": "Liste de distances -> {L : combien de distances sont des multiples de L}, pour L de 2 à 12.",
    "c_multiples": "d % L == 0 veut dire que d se divise par L sans reste ; sum(1 for ...) compte les cas où cela arrive",
    "f_estimate": "longueur_kasiski",
    "d_estimate": "Liste de distances -> la longueur qui divise plus de distances que le hasard.",
    "c_excess": "une distance quelconque est multiple de L avec la probabilité 1/L : le hasard en divise len/L. Ce qui compte, c'est l'excédent sur le hasard.",
    "c_max_key_fn": "max avec key= choisit le L dont l'excédent est le plus grand",
    "v_repeated": "repetees", "v_dists": "dists",
    "w_seq3": "séquences de 3 lettres répétées", "w_dists": "distances",
    "c_long_repeats": "Les longues répétitions n'arrivent presque jamais par hasard : regardons-les d'abord.",
    "v_long": "longues", "w_positions": "positions", "w_distances": "distances",
    "c_one_seq": "distances entre toutes les paires de cette seule séquence",
    "v_counts": "comptes",
    "c_chance": "combien de distances seraient divisibles par L si c'étaient des nombres au hasard",
    "w_header": "longueur | divisibles | au hasard | excédent",
    "c_bar": "une barre de # aussi longue que l'excédent",
    "w_estimate": "Longueur estimée par Kasiski :",
    "v_estimate": "longueur",
    # --- IC
    "f_ic": "indice_coincidence",
    "d_ic": "Texte -> probabilité que deux lettres tirées au hasard (sans remise) soient égales.",
    "c_counter": "Counter compte combien de fois apparaît chaque lettre",
    "c_ic_formula": "pour chaque lettre : c paires ordonnées (c * (c - 1)) ; on divise par toutes les paires possibles, n * (n - 1)",
    "f_mean_ic": "indice_moyen",
    "d_mean_ic": "Texte et longueur L -> la moyenne de l'indice de coïncidence des L colonnes.",
    "c_columns": "texte[i::L] prend une lettre sur L, à partir de la i-ème : c'est la colonne i",
    "v_freq": "FRANCAIS",
    "c_total_freq": "les pourcentages du tableau font environ 100 : on divise par le total pour avoir des probabilités",
    "c_lang_ic": "somme des carrés des probabilités : deux lettres égales dans un texte français",
    "c_random_ic": "si les 26 lettres avaient toutes la même probabilité",
    "w_lang_ic": "Indice du français :", "w_random_ic": "lettres au hasard :",
    "c_zip": "zip associe chaque longueur à sa valeur",
    "c_bar_ic": "une barre plus longue pour un indice plus haut",
    "c_line": "ligne en tirets : l'indice d'un vrai texte français",
    "w_lang_line": "français", "w_random_line": "lettres au hasard",
    "w_x_label": "longueur de clé essayée", "w_y_label": "indice de coïncidence moyen",
    "c_close": "« proche du maximum » veut dire au moins 90 % de la valeur la plus haute",
    "c_highest": "l'indice le plus haut trouvé parmi toutes les longueurs essayées",
    "c_next": "next prend la première longueur (la plus courte) dont l'indice est proche du maximum",
    "w_first_high": "Première longueur à l'indice proche du maximum :",
    # --- khi-deux
    "f_chi": "distance_khi2", "a_column": "colonne",
    "d_chi": "Colonne et décalage -> distance au français (khi-deux) : plus elle est petite, plus la colonne, remise en arrière, ressemble au français.",
    "c_observed": "combien de fois la colonne contient la lettre qui, remise en arrière, deviendrait plain_letter",
    "c_expected": "combien de fois on attendrait plain_letter dans une colonne française aussi longue",
    "c_chi_term": "chaque lettre ajoute (observées - attendues)^2 / attendues : beaucoup de grands écarts = peu de français",
    "f_best_shift": "meilleur_decalage",
    "d_best_shift": "Colonne -> (meilleur décalage, les deux plus petites distances).",
    "c_all_shifts": "on essaie les 26 décalages possibles",
    "c_index_min": "index trouve la position de la plus petite valeur ; sorted(...)[:2] garde les deux meilleures",
    "f_find_key": "trouver_cle",
    "d_find_key": "Texte chiffré et longueur L -> la clé de L lettres (une lettre par colonne).",
    "c_column_i": "la colonne i contient les lettres chiffrées avec la i-ème lettre de la clé",
    "w_column": "colonne", "w_letter_key": "lettre de clé", "w_distance_best": "meilleure distance",
    "w_distance_second": "deuxième",
    "v_found": "cle_trouvee", "w_found_key": "Clé trouvée :", "w_real_key": "vraie clé :",
    "read_len": "120", "w_all_good": "Le texte déchiffré est-il identique à l'original ?",
    # --- échecs
    "c_short_len": "36 lettres = seulement 6 lettres par colonne",
    "w_rep_short": "Séquences répétées trouvées :",
    "c_rep_short": "avec si peu de texte il n'y en a aucune : Kasiski n'a rien à mesurer",
    "c_tell_length": "On aide la méthode : on lui donne nous-mêmes la bonne longueur. Les colonnes sont trop courtes quand même.",
    "c_long_key": "# Changeons la clé : une phrase entière (le premier vers d'une fable de La Fontaine), c'est-à-dire une clé longue.",
    "long_key": "MAITRECORBEAUSURUNARBREPERCHE", "w_letters_key": "lettres de clé",
    "f_best_ic_length": "longueur_par_indice",
    "d_best_ic": "Texte -> la longueur (de 2 à 40) dont l'indice de coïncidence moyen est le plus haut.",
    "c_best_ic": "max avec key= choisit le L pour lequel indice_moyen est le plus grand",
    "c_sizes": "le même texte, coupé à des longueurs différentes : de moins en moins de lettres par colonne",
    "c_kasiski_best": "la longueur qui divise le plus de distances (\"--\" s'il n'y a aucune répétition)",
    "c_right": "combien de lettres de la clé trouvée coïncident avec les vraies",
    "w_kasiski_says": "Kasiski dit", "w_ic_says": "l'indice dit", "w_key_letters_ok": "lettres de clé justes",
    "c_given_length": "on donne à la méthode la bonne longueur, 29",
    "c_bar_scale": "chaque # vaut 0.0025 d'indice (indice × 400) : les barres tiennent ainsi sur une ligne",
    "c_max_tried": "on essaie des longueurs jusqu'à 40 : avec une clé longue, la bonne longueur n'est pas petite",
    "freq_table": K.freq_literal(FREQ, "FRANCAIS"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# La méthode de Kasiski en Python : comment tombe le chiffre de Vigenère

Voici le laboratoire de la **[partie 4 de la série sur la cryptographie]({ART4})** de CoinBack Edu.
L'article raconte Babbage, Kasiski et propose deux énigmes à résoudre avec les outils interactifs : **résolvez-les d'abord là-bas**, leurs messages et leurs clés ne sont pas ici.
Dans ce notebook, il y a un message nouveau, chiffré avec une clé nouvelle, et c'est l'ordinateur qui travaille : vous regardez comment il s'y prend.

Un petit plan des termes (chacun sera défini à nouveau en chemin) :

- **texte en clair** et **texte chiffré** : le message avant et après le chiffrement ;
- **clé** : le mot qui décide de combien chaque lettre avance ; elle se répète en boucle, elle a donc une **longueur** ;
- **colonne** : les lettres du texte chiffré chiffrées avec la *même* lettre de la clé (ensemble, c'est un chiffre de César) ;
- **répétition** et **distance** : un morceau de texte chiffré qui revient, et le nombre de lettres entre les deux apparitions.

Nous ferons quatre choses :

1. **Kasiski en automatique** : l'ordinateur cherche les séquences répétées, mesure les distances et propose la longueur de la clé ;
2. **indice de coïncidence** : une seconde mesure, indépendante, pour confirmer la longueur ;
3. **colonnes et khi-deux** : on découpe en colonnes, une par lettre de la clé, et on casse chaque colonne comme un César : la clé et le texte sortent tout seuls ;
4. **quand la méthode perd prise** : un message trop court, une clé trop longue.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne cassez rien.
"""),
        K.md("""
## 0. Les outils : les lettres comme des nombres

Comme dans la partie 3, chaque lettre est un nombre : A = 0, B = 1, … Z = 25. Chiffrer avec la clé, c'est **additionner** lettre par lettre le message et la clé (la clé se répète en boucle) ;
si l'on dépasse 25, on repart de 0 (on dit « modulo 26 »). Déchiffrer, c'est **soustraire**.
Les fonctions ci-dessous font cela et s'appellent `chiffrer` et `dechiffrer`. Nous construirons toutes les autres fonctions du notebook en chemin.
"""),
        K.code(tools),
        K.md("""
### Le calcul, pas à pas

Python connaît les lettres sous forme de codes numériques (Unicode) : `ord("A")` vaut 65, `ord("B")` 66, et ainsi de suite jusqu'à `ord("Z")` = 90. Nous voulons A = 0, donc nous soustrayons `ORD_A`.
Le `% 26` (« reste de la division par 26 ») fait repartir de A après le Z. Essayons les cas extrêmes : deux A, deux Z (la somme dépasse 25 et doit « faire le tour »), et A moins Z, qui descend sous zéro :
en Python, le `%` donne toujours un résultat de 0 à 25, même avec un nombre négatif.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Deux Z font 50, et 50 % 26 = 24, c'est-à-dire Y. A moins Z fait −25, et −25 % 26 = 1, c'est-à-dire B : chiffrer est une addition qui tourne en rond.
"""),
        K.md("""
## 1. Un message nouveau

Le texte à chiffrer est le début de *Candide ou l'Optimisme* de Voltaire (1759, domaine public, texte de fr.wikisource.org) : 1 027 lettres une fois nettoyé.
La clé a six lettres et elle est nouvelle (ce n'est aucune de celles de l'article). Nous la mettons dans une constante `KEY` uniquement pour chiffrer : **à partir d'ici l'ordinateur doit se comporter comme un ennemi** qui ne tient en main que `chiffre`, sans connaître ni le texte ni la clé.
Le vrai texte ne sert qu'à la fin, pour vérifier si nous avons deviné juste.
"""),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, en automatique

L'idée de l'article, en une ligne : si la même séquence de lettres du texte en clair tombe deux fois dans la même phase de la clé, elle est chiffrée de la même façon, et revient identique dans le texte chiffré.
La **distance** entre les deux apparitions est alors un **multiple de la longueur de la clé**. Ici l'ordinateur cherche *toutes* les séquences de 3 lettres qui se répètent, calcule toutes les distances et compte, pour chaque longueur de 2 à 12, combien de distances elle divise.

Deux avertissements. Une séquence de 3 lettres peut aussi se répéter par pur hasard : ce sont des « distances parasites », qui se divisent au hasard. Et les petites longueurs (2, 3) divisent beaucoup de distances simplement parce qu'elles sont petites.
Les répétitions de 5 lettres, en revanche, sont presque toujours vraies : nous les affichons à part.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
L'ordinateur a trouvé 104 séquences de 3 lettres répétées, soit 143 distances. Il y a six répétitions de 5 lettres, par exemple `RJNKB` à distance 84 et `EHKTT` à distance 918 : toutes deux multiples de 6 (84 = 6 × 14, 918 = 6 × 153), comme `VVHGG` (156 = 6 × 26) et `RVIBK` (102 = 6 × 17).

Comment lire le tableau : « divisibles » est le nombre de distances, sur 143, qui sont des multiples de cette longueur ; « au hasard » le nombre que l'on attendrait si les distances étaient des nombres quelconques (143 divisé par la longueur) ; « excédent » la différence, c'est-à-dire ce que la longueur explique *au-delà du hasard*.
Le 3 divise `129` distances, autant que le 6, mais pour des nombres quelconques on en aurait vu `47.7` : excédent `81.3`. Le 6 en divise lui aussi `129`, contre `23.8` pour le hasard : excédent `105.2`, le plus haut. Le 2 (`133`, excédent `61.5`) et le 12 (`55.1`) sont gonflés par le 6, dont l'un est un diviseur et l'autre un multiple : c'est le même phénomène qui, dans l'article, fait préférer le 4 au 2. La longueur estimée est 6.
"""),
        K.md("""
## 3. L'indice de coïncidence : un second avis

Kasiski regarde les *répétitions*. Une autre mesure regarde les *fréquences* : l'**indice de coïncidence** (William Friedman, 1922). C'est une probabilité : si je tire au hasard deux lettres du même texte, quelle est la probabilité qu'elles soient égales ?

- Dans un texte **français**, certaines lettres sont bien plus courantes que les autres (E, A, S, I), donc il arrive souvent de tirer deux lettres égales : l'indice est élevé.
- Dans un texte **chiffré avec plusieurs alphabets**, les lettres sont mélangées et toutes à peu près aussi probables : l'indice se rapproche de 1/26, celui de lettres au hasard.

Si l'on découpe le texte chiffré en colonnes de la **bonne longueur**, chaque colonne est un seul chiffre de César : elle a de nouveau la forme du français, et l'indice de la colonne remonte. Avec une mauvaise longueur, chaque colonne mélange des décalages différents et l'indice reste bas.
Nous calculons donc la moyenne de l'indice sur les colonnes, pour chaque longueur essayée, et nous la regardons sur un graphique. Pour la référence « français », nous utilisons le tableau de fréquences du notebook de la partie 1.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
Comment lire : le français a un indice de `0.079`, des lettres au hasard `0.038`. Avec la longueur 6, l'indice moyen des colonnes monte à `0.078`, tout près du français ; c'est pareil pour 12 (`0.078`), un multiple de 6 : couper encore les colonnes en deux ne les mélange pas avec des décalages différents.
Les longueurs 2 et 3, qui avaient pour Kasiski un excédent élevé, restent ici à `0.050` et `0.055` : chacune de leurs colonnes mêle encore plusieurs décalages. La règle « la première longueur dont l'indice atteint au moins 90 % du maximum » donne 6.
Kasiski et l'indice de coïncidence sont deux mesures indépendantes, l'une regarde les répétitions et l'autre les fréquences, et elles s'accordent : la clé a 6 lettres.
"""),
        K.md("""
## 4. Colonnes et khi-deux : la clé sort toute seule

Avec la longueur en main, chaque colonne est un chiffre de César, et l'analyse des fréquences s'en charge, comme dans la partie 1, ici faite par l'ordinateur.
Pour chaque décalage possible (26), nous comparons la colonne, remise en arrière, aux fréquences du français. La comparaison s'appelle **khi-deux** (χ²) : pour chaque lettre, on prend l'écart entre le nombre de fois où elle apparaît et le nombre de fois où l'on *s'attendrait* à la voir dans un texte français de cette longueur,
on le met au carré (ainsi les écarts en plus et en moins comptent pareil et les grands pèsent lourd) et on divise par le nombre attendu (ainsi le même écart pèse plus sur une lettre rare que sur une lettre courante). On additionne les 26 lettres. **Plus le total est petit, plus la colonne ressemble au français.** Le décalage au total le plus petit donne la lettre de la clé. Dans le programme, nous appelons ce total la « distance » au français : ce n'est pas la distance entre deux répétitions vue plus haut.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
Pour chaque colonne, le meilleur décalage a une petite distance (de `14.8` à `31.4`), alors que le deuxième est très loin (au moins `600.4`) : aucun doute. La clé trouvée est `CITRON`, identique à la vraie, et le texte déchiffré commence par `ILYAVAITENVESTPHALIE` : « Il y avait en Vestphalie », sans espaces puisque nous les avions retirés.
L'ordinateur a cassé le chiffre de Vigenère en quatre étapes (répétitions, indice, colonnes, khi-deux) sans connaître ni la clé ni la langue au-delà du tableau des fréquences.
"""),
        K.md("""
## 5. Quand la méthode perd prise

Jusqu'ici tout va bien parce que le message est assez long et la clé assez courte. Retirons ces deux conforts, l'un après l'autre.

**Un message trop court.** Nous ne gardons que les 36 premières lettres du texte chiffré.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
Avec 36 lettres, l'ordinateur ne trouve aucune séquence répétée : Kasiski n'a rien à mesurer. Même en lui donnant la bonne longueur, les colonnes ont 6 lettres et le khi-deux choisit presque au hasard : la clé trouvée est `CIFNBN`, et trois lettres sur six sont justes (C, I, N). Le texte obtenu ne se lit pas.
"""),
        K.md("""
**Une clé trop longue.** Maintenant la clé n'est plus un mot mais un vers entier, 29 lettres, et le texte (1 027 lettres) est le même qu'avant.
Pour voir comment on perd prise, nous coupons le message à des longueurs différentes et nous demandons à chaque fois à Kasiski, à l'indice de coïncidence (que cette fois nous essayons jusqu'à 40) et au khi-deux ce qu'ils en pensent.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Lisons les lignes. **Kasiski** donne une réponse différente à chaque découpe (3, 2, 2, 10) et ne devine jamais 29 : avec une clé de 29 lettres, le tour ne revient qu'une fois toutes les 29 lettres, 1 027 lettres contiennent moins de 36 tours, et presque toutes les répétitions qu'il trouve sont dues au hasard.
L'**indice de coïncidence**, essayé jusqu'à 40, dit 29 trois fois sur quatre, mais avec 150 lettres (environ 5 par colonne) il se trompe et répond 34 : les colonnes sont trop petites pour que ses valeurs soient fiables. Et même quand la longueur est juste, il faut au **khi-deux** des colonnes assez fournies : les lettres de clé justes sont `0/29` avec 150 lettres (la mauvaise longueur n'aide pas), `23/29` avec 300, `27/29` avec 450 et `29/29` avec tout le texte.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
La première ligne est ce que l'ordinateur lit avec 300 lettres et la bonne longueur, la seconde est le vrai texte. On reconnaît le français (`ALSAVAOTENVLSTPHALIE` au lieu de `ILYAVAITENVESTPHALIE`), mais chaque lettre fausse dans la clé abîme une lettre du texte sur 29 : il reste plein d'erreurs.
Pour casser une clé longue, il faut plus de lettres de message, ou un mot probable à deviner à la main (le mot probable de la partie 5).
"""),
        K.md("""
### Ce qu'il faut retenir

| Étape | Ce qu'elle mesure | Quand elle tient | Quand elle cède |
|---|---|---|---|
| Kasiski | distances entre séquences répétées | texte long, clé courte | texte court, clé longue : peu de vraies répétitions |
| Indice de coïncidence | à quel point une colonne ressemble à la langue | même avec des colonnes courtes, pourvu qu'on essaie un large éventail de longueurs | colonnes d'une ou deux lettres : les valeurs deviennent trop instables |
| Khi-deux | le décalage qui rend la colonne « française » | environ 15 à 20 lettres par colonne, ou plus | moins de lettres par colonne : la lettre de clé relève du pari |

En une ligne : le chiffre de Vigenère tient tant que le texte est court *par rapport à la clé*. Pour ne plus avoir aucune répétition, il suffit d'une clé aussi longue que le message : c'est la partie 5.
"""),
        K.md(f"""
## Pour aller plus loin

- L'histoire de Babbage et de Kasiski, les outils et les deux énigmes sont dans l'**[article de la partie 4]({ART4})**.
- Dans la **[partie 5]({ART5})** : que se passe-t-il quand la clé est aussi longue que le message et ne se répète jamais (clé tirée d'un livre, masque jetable).
- Pour réviser César et l'analyse des fréquences : [le notebook de la partie 1]({NB1}) ; pour le chiffre de Vigenère pas à pas : [le notebook de la partie 3]({NB3}).
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Le message d'exemple est le début de* Candide ou l'Optimisme *de Voltaire (1759, domaine public, fr.wikisource.org, édition Garnier) ; la clé longue est le premier vers de la fable* Le Corbeau et le Renard *de La Fontaine. Les fréquences des lettres du français sont des valeurs approchées, comptées sur cinq articles de Wikipédia en français (voir tools/letter_frequencies.json), les mêmes que dans la partie 1.*
"""),
    ]
    return cells


if __name__ == "__main__":
    nb = K.notebook(build(), "fr")
    CHECKS = ["104 séquences", "143 distances", "RJNKB: positions [4, 88], distances [84]", "EHKTT: positions [77, 995], distances [918]",
              "VVHGG: positions [213, 369], distances [156]", "RVIBK: positions [534, 636], distances [102]",
              "129", "47.7", "81.3", "23.8", "105.2", "133", "61.5", "55.1", "Longueur estimée par Kasiski : 6",
              "0.079", "0.038", "0.078", "0.050", "0.055", "Première longueur à l'indice proche du maximum : 6",
              "14.8", "31.4", "600.4", "Clé trouvée : CITRON", "ILYAVAITENVESTPHALIE", "True",
              "Séquences répétées trouvées : 0", "Clé trouvée : CIFNBN", "Lettres de clé justes : 3 / 6",
              "Kasiski dit  3 | l'indice dit 34 | lettres de clé justes 0/29", "Kasiski dit  2 | l'indice dit 29 | lettres de clé justes 23/29",
              "Kasiski dit  2 | l'indice dit 29 | lettres de clé justes 27/29", "Kasiski dit 10 | l'indice dit 29 | lettres de clé justes 29/29",
              "ALSAVAOTENVLSTPHALIE"]
    K.finish(nb, OUT, CHECKS)
