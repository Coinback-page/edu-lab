"""Construit et exécute le notebook français de 'Cryptographie, partie 2' (stéganographie).

Usage : python tools/build_stego_fr.py [repo-root]
Les cellules de code et l'exécuteur sont dans tools/stego_engine.py ; ce fichier contient les textes français.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-2/?{UTM}"
ART3 = f"https://coinback.page/fr/blog/edu/cryptographie-partie-3/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/fr/cryptographie/"
NB1 = NB + "01-chiffre-de-cesar-python.ipynb"
NB5 = NB + "05-masque-jetable-python.ipynb"

LINES = [
    "Pas grand-chose de neuf au village depuis ton départ.",
    "Hier, le boulanger a chanté faux toute la matinée.",
    "Au marché, on ne parle que de la pluie qui ne s'arrête pas.",
    "Rappelle-toi la vieille horloge de grand-père : elle s'arrête encore à midi.",
    "Et toi, comment se passe l'hiver là-bas ?",
]

IDS = {
    "BITS_PER_BYTE": "BITS_PAR_OCTET",
    "WIDTH": "LARGEUR",
    "HEIGHT": "HAUTEUR",
    "SUN_X": "SOLEIL_X",
    "SUN_Y": "SOLEIL_Y",
    "SUN_R": "SOLEIL_RAYON",
    "LENGTH_BYTES": "OCTETS_LONGUEUR",
    "JPEG_QUALITY": "QUALITE_JPEG",
    "ZOOM_ROWS": "LIGNES_AGRANDIES",
    "SEED": "GRAINE",
    "BYTE_VALUES": "VALEURS_DE_L_OCTET",
    "LINES": "LIGNES", "hide_acr": "cacher_acrostiche", "secret": "secret", "lines": "lignes", "used": "choisies",
    "letter": "lettre", "cands": "candidates", "read_acr": "lire_acrostiche", "text": "texte",
    "ACR_SECRET": "MOT_SECRET", "note": "billet", "acr_words": "mots_billet",
    "ZERO": "ZERO", "ONE": "UN", "text_to_bits": "texte_en_bits", "bits_to_text": "bits_en_texte",
    "bits": "suite", "bit": "chiffre", "data": "donnees", "hide_inv": "cacher_invisible", "invisible": "invisibles",
    "first": "premier", "space": "espace", "rest": "reste", "cover": "couverture", "reveal_inv": "lire_invisible",
    "COVER": "COUVERTURE", "ZW_SECRET": "SECRET_INVISIBLE", "stego_text": "avec_secret",
    "extra_chars": "caracteres_en_plus", "shown": "visible", "suspects": "suspects",
    "red": "rouge", "green": "vert", "blue": "bleu", "original": "originale", "sun": "soleil",
    "CLEAR_LSB": "EFFACE_DERNIER_BIT", "HEADER_BITS": "BITS_EN_TETE", "hide_img": "cacher_dans_image",
    "pixels": "pixels", "payload": "charge", "flat": "a_la_suite", "reveal_img": "lire_dans_image",
    "length": "longueur", "end": "fin", "IMG_SECRET": "MESSAGE", "stego": "avec_message",
    "difference": "difference", "max_diff": "difference_max", "changed": "valeurs_changees",
    "total": "valeurs_totales", "payload_bits": "bits_message", "through": "passer_par", "fmt": "format_image",
    "options": "options", "buffer": "memoire", "png_back": "depuis_png", "jpg_back": "depuis_jpeg", "wrong": "bits_faux",
    "lsb_plane": "plan_dernier_bit", "roughness": "irregularite", "row": "ligne", "values": "valeurs",
    "rough_orig": "irreg_originale", "rough_stego": "irreg_avec_message",
    "normalize": "normaliser", "decomposed": "decompose", "ORD_A": "ORD_A",
    "letter_to_number": "lettre_en_nombre", "number_to_letter": "nombre_en_lettre", "caesar": "cesar",
    "shift": "decalage", "SHIFT": "DECALAGE", "CAE_MESSAGE": "MESSAGE_CESAR", "clean": "propre",
    "encrypted": "chiffre", "stego2": "avec_chiffre", "found": "retrouve", "LONG_TEXT": "TEXTE_LONG",
    "ones_per_bit": "uns_par_bit", "plain": "en_clair", "caesar_bytes": "octets_cesar", "rng": "generateur",
    "key": "cle", "xor_bytes": "octets_xor", "fractions": "parts", "name": "nom",
}

TEXTS = {
    "c_bits_per_byte": "un octet = 8 bits (8 chiffres binaires, chacun 0 ou 1)",
    "c_sun_const": "position du centre du soleil (x, y, de 0 à 1) et son rayon",
    "c_length_bytes": "combien d'octets on utilise pour écrire la longueur du message",
    "c_jpeg_quality": "qualité JPEG de 1 à 100 : 95 est très élevée, presque sans perte visible",
    "c_zoom_rows": "combien de lignes du haut on regarde",
    "c_byte_values": "un octet peut valoir de 0 à 255 : cela fait 256 valeurs",
    "c_acr_bank": "lignes d'une lettre inventée à un ami : chacune commence par une lettre différente",
    "acr_lines": "\n".join(f'    "{l}",' for l in LINES),
    "d_hide_acr": "Mot secret + lignes de texte → lettre dont les initiales des lignes forment le mot.",
    "c_used": "les lignes choisies, dans l'ordre",
    "c_candidates": "lignes qui commencent par la lettre cherchée et pas encore utilisées (l[0] est la première lettre d'une ligne)",
    "e_no_line": "Aucune ligne ne commence par la lettre",
    "c_first": "on prend la première ligne disponible",
    "c_join": "\"\\n\" est le retour à la ligne : les lignes se placent les unes sous les autres",
    "d_read_acr": "Lettre → la première lettre de chaque ligne, à la suite.",
    "c_read_acr": "splitlines() coupe le texte ligne par ligne ; strip() enlève les espaces, ce qui fait sauter les lignes vides",
    "acr_secret": "PHARE",
    "o_read": "Initiales des lignes :",
    "o_stats1": "La lettre compte", "o_stats2": "mots et cache", "o_stats3": "lettres.",

    "c_zero": "espace de largeur nulle (U+200B) : il est là, mais ne prend aucune place à l'écran. Ce sera le bit 0",
    "c_one": "antiliant de largeur nulle (U+200C, « zero-width non-joiner ») : lui non plus ne se voit pas. Ce sera le bit 1",
    "d_text_to_bits": "Texte → chaîne de 0 et de 1 (8 chiffres par octet).",
    "c_text_to_bits": "encode(\"utf-8\") transforme le texte en octets (nombres de 0 à 255) ; format(octet, \"08b\") écrit chaque octet en binaire sur 8 chiffres",
    "d_bits_to_text": "Chaîne de 0 et de 1 → texte (l'inverse de texte_en_bits).",
    "c_bits_to_text": "on lit les chiffres par groupes de 8 (range avec un pas de 8) ; int(groupe, 2) transforme un groupe binaire en nombre ; bytes(...) rassemble les octets",
    "d_hide_inv": "Phrase de couverture + secret → la phrase avec le secret caché après le premier mot.",
    "c_invisible": "chaque chiffre du secret devient un caractère invisible : 1 → UN, 0 → ZERO",
    "c_partition": "partition(\" \") coupe au premier espace : premier mot, l'espace, le reste de la phrase",
    "d_reveal_inv": "Phrase avec caractères invisibles → secret.",
    "c_reveal_inv": "on ne garde que les deux caractères invisibles (les autres ne comptent pas) et chacun redevient un chiffre",
    "bits_demo": "Ok",
    "c_bits_demo": "chaque lettre est un octet, donc 8 chiffres : \"O\" = 01001111",
    "zw_cover": "On se retrouve demain à cinq heures devant la bibliothèque.",
    "zw_secret": "six heures",
    "o_cover": "Couverture :  ", "o_stego": "Avec secret : ",
    "o_equal": "Les deux phrases sont-elles égales pour Python ?",
    "c_equal": "== compare caractère par caractère, et les invisibles comptent",
    "o_len_cover": "Longueur de la couverture :    ", "o_len_stego": "Longueur avec le secret :      ",
    "o_extra": "Caractères en plus :", "o_extra2": "= 8 pour chacun des", "o_extra3": "octets du secret",
    "o_revealed": "Secret relu :",
    "c_show": "pour voir les invisibles, on les remplace par des signes visibles",
    "c_category": "la catégorie Unicode \"Cf\" (format) rassemble les caractères qui ne se voient pas : une ligne de code suffit à les débusquer",
    "o_suspects": "Caractères invisibles trouvés :",
    "c_name": "%04X écrit le code Unicode en hexadécimal ; unicodedata.name en donne le nom",

    "c_size": "largeur et hauteur en pixels (les points de l'image) : une vignette, pour que les calculs restent petits",
    "c_meshgrid": "meshgrid crée deux tableaux avec la position de chaque pixel : x (horizontale) et y (verticale), toutes deux de 0 à 1",
    "c_channels": "chaque couleur est un nombre de 0 à 255 ; ici elle varie doucement d'un pixel à l'autre, comme un ciel au coucher du soleil",
    "c_stack": "stack empile les trois couleurs : tableau hauteur × largeur × 3 (rouge, vert, bleu) ; astype(np.uint8) en fait des entiers de 0 à 255",
    "c_sun": "un disque jaune : le masque est vrai là où le pixel est dans le cercle",
    "o_shape": "Forme :", "o_shape2": "(hauteur, largeur, couleurs)",
    "o_dtype": "Type de nombres :", "o_range": "valeurs de",
    "o_first": "Premier pixel (rouge, vert, bleu) :",
    "c_first_pixel": "trois nombres de 0 à 255",
    "o_binary": "Rouge du premier pixel en binaire :",
    "c_binary": "le chiffre tout à droite est le dernier bit : il pèse 1 sur 255, le changer déplace la couleur d'une unité",

    "c_clear": "en binaire : sept 1 et un 0 à la fin ; avec & on efface le dernier bit et on laisse les sept autres intacts",
    "c_header": "les 16 premiers bits disent combien d'octets fait le message",
    "d_hide_img": "Image (tableau de pixels) + message → nouvelle image avec le message dans le dernier bit des valeurs.",
    "c_payload": "2 octets pour la longueur (to_bytes), puis les octets du message",
    "c_unpack": "frombuffer voit les octets comme un tableau de nombres ; unpackbits sépare chaque octet en 8 valeurs 0/1",
    "c_flatten": "flatten() met toutes les valeurs à la suite (rouge, vert, bleu du premier pixel, puis du deuxième...) et en fait une copie : l'originale ne change pas",
    "e_too_long": "Message trop long pour cette image",
    "c_write": "& efface le dernier bit, | y met le bit du message : seules les premières valeurs changent, une par bit",
    "d_reveal_img": "Image avec message → message caché.",
    "c_read_header": "& 1 ne garde que le dernier bit ; packbits regroupe 8 bits en un octet : on retrouve ainsi la longueur",
    "c_read_message": "les derniers bits des valeurs suivantes : ce sont ceux du message",
    "img_secret": "Rendez-vous au vieux moulin, à six heures.",
    "c_astype_int": "astype(int) : avec des nombres de 0 à 255, \"0 - 1\" donnerait 255 (on repart de zéro) ; en entiers, la différence est juste",
    "o_secret": "Message :", "o_bits": "Bits à cacher :",
    "o_max": "Plus grande différence entre une valeur et son originale :",
    "o_changed": "Valeurs changées :", "o_of": "sur",
    "o_capacity": "Capacité de l'image, environ :", "o_bytes": "octets",
    "o_recovered": "Message retrouvé :",
    "c_plot": "trois cadres : l'originale, l'image avec le message et la différence entre les deux",
    "t_original": "Originale", "t_stego": "Avec le message", "t_diff": "Différence (blanc = changé)",
    "c_no_ticks": "pas de chiffres sur les axes : on ne garde que le cadre",
    "c_red_only": "[:6, :, 0] = les 6 premières lignes, toutes les colonnes, seulement le canal rouge (le numéro 0)",
    "c_diff_plot": "max(axis=2) prend le plus grand changement parmi les trois couleurs ; × 255 le rend blanc",

    "d_through": "Image → enregistrée en mémoire dans le format choisi puis relue (comme si on l'envoyait à quelqu'un).",
    "c_buffer": "un faux fichier en mémoire",
    "c_seek": "ramène le faux fichier au début, pour pouvoir le relire",
    "o_png": "Après l'enregistrement en PNG, le message se lit-il encore ?",
    "c_jpg_compare": "on compare les derniers bits des premières valeurs, ceux du message : != donne vrai là où ils diffèrent, sum les compte",
    "o_jpg1": "Après le JPEG, bits du message changés :", "o_jpg2": "sur", "o_jpg3": "",

    "d_lsb_plane": "Image → image où chaque valeur vaut 0 (dernier bit 0) ou 255 (dernier bit 1) : on ne voit que le dernier bit.",
    "c_lsb_plane": "& 1 ne garde que le dernier bit ; × 255 le rend noir ou blanc",
    "d_roughness": "Ligne de pixels → part des pixels dont le dernier bit diffère de celui du pixel précédent (0 = ordonné, 0,5 = comme le hasard).",
    "c_row_lsb": "le dernier bit de chaque valeur de la ligne : un tableau pixels × 3 couleurs",
    "c_neighbours": "compare chaque pixel au précédent, couleur par couleur (!= donne vrai ou faux) ; mean est la part de \"vrai\"",
    "o_head": "  ligne   originale   avec message",
    "c_zoom": "on agrandit les 6 premières lignes, là où se trouve le message",
    "t_plane_orig": "Dernier bit du rouge, originale (6 premières lignes)", "t_plane_stego": "Dernier bit du rouge, avec le message (6 premières lignes)",

    "d_normalize": "Texte → uniquement des lettres A-Z majuscules, sans accents, espaces ni ponctuation.",
    "c_nfd": "NFD sépare la lettre de son accent (\"é\" devient \"e\" + accent)",
    "c_keep": "on ne garde que les lettres entre A et Z : l'accent disparaît avec les espaces et la ponctuation",
    "c_ord_a": "en Unicode ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. Le % 26 fait repartir de A après le Z.",
    "d_caesar": "Texte (A-Z seulement) et décalage → chaque lettre décalée d'autant de places.",
    "c_caesar": "pour chaque lettre : nombre + décalage, puis de nouveau une lettre",
    "o_shift": "décalée de",

    "c_shift": "la clé de César : de combien de places les lettres se décalent",
    "cae_message": "Retrouvons-nous au vieux pont",
    "o_clean": "Message nettoyé :     ", "o_encrypted": "Chiffré avec César :  ",
    "c_hide_encrypted": "on cache le texte chiffré dans la même image, avec la même fonction",
    "o_found": "Extrait de l'image :",
    "c_brute": "celui qui l'extrait n'a que 26 décalages possibles : il les essaie tous",
    "o_brute": "Décalage et texte obtenu :",

    "long_text": "Demain matin, le marché du village se remplira d'étals : fruits, fromages, tissus et vieux livres. "
                 "Nous flânerons entre les tables sans nous presser, puis nous nous arrêterons au café de la place pour boire un café. "
                 "Si le temps tient, nous monterons dans l'après-midi jusqu'au vieux moulin au bord du ruisseau pour regarder le coucher du soleil.",
    "d_ones": "Octets → pour chacune des 8 positions de bit (la première est la plus haute) la part d'octets qui ont un 1.",
    "c_unpack_rows": "unpackbits donne 8 valeurs 0/1 par octet ; reshape(-1, 8) les range en lignes de 8 : une ligne = un octet",
    "c_mean": "la moyenne de chaque colonne est la part de 1 à cette position",
    "c_seed": "graine fixe : chaque exécution donne le même résultat. Pour un vrai secret, on utiliserait secrets, comme dans la partie 5",
    "c_key": "une clé aléatoire aussi longue que le message, comme dans le chiffre de Vernam",
    "c_xor": "^ est le XOR : il chiffre octet par octet avec la clé",
    "o_stat_head": "Part de 1 à chaque position de l'octet (première colonne = bit le plus haut, dernière = le plus bas)",
    "n_plain": "texte en clair", "n_caesar": "chiffré avec César", "n_xor": "chiffré avec une clé aléatoire",
}

MD = {}
MD["intro"] = """
# Stéganographie en Python : cacher un message dans un texte et dans une image

Voici le laboratoire de la **[partie 2 de la série sur la cryptographie]({ART2})** de CoinBack Edu.
L'article raconte l'histoire d'Histiée et de l'esclave au message sur le crâne rasé, et propose deux énigmes à résoudre en regardant des images :
**résolvez-les d'abord là-bas**, leurs solutions ne sont pas ici. Dans ce notebook, vous trouverez trois nouvelles façons de cacher un message, et c'est l'ordinateur qui travaille.

Deux mots à garder en tête (ils seront expliqués au fur et à mesure) :

- **stéganographie** : cacher *qu'*un message existe ; la cryptographie, elle, cache son *contenu* ;
- **couverture** : le texte ou l'image « innocents » dans lesquels on cache le message.

Nous ferons cinq choses :

1. cacher un mot dans les **initiales des lignes** d'une lettre ordinaire (un *acrostiche*) ;
2. cacher un message dans une phrase avec des **caractères invisibles**, et constater que la phrase paraît identique sans l'être ;
3. cacher un message dans une **image**, en changeant la couleur de quelques points d'*une seule unité* sur 255 ;
4. voir comment **démasquer** le truc, même quand l'œil ne remarque rien ;
5. **chiffrer puis cacher** (avec le chiffre de César de la partie 1) et comprendre pourquoi la stéganographie seule ne suffit pas.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne casserez rien.
"""
MD["s1"] = """
## 1. Un message dans les initiales des lignes

Le truc le plus simple n'a pas besoin d'ordinateur : une lettre qui ressemble à n'importe quelle lettre, où **la première lettre de chaque ligne** forme un mot. On l'appelle un **acrostiche**.
Qui lit la lettre en vitesse y voit un bonjour entre amis ; qui sait où regarder y lit le mot.

Ci-dessous, une petite réserve de lignes et deux fonctions : l'une choisit les bonnes lignes pour le mot secret, l'autre lit les initiales.
"""
MD["s1b"] = """
La lettre se lit comme une lettre : personne ne se douterait de rien. Mais il y a un prix : pour cacher cinq lettres, il faut cinq lignes, soit **une ligne par lettre secrète** ({acr_words} mots pour cinq lettres).
Un long message demande une lettre très longue, et une lettre très longue et un peu bizarre éveille les soupçons. Celui qui cache un message doit toujours choisir entre **combien** cacher et **combien** se faire remarquer.

*À vous :* remplacez `MOT_SECRET` par un autre mot de cinq lettres que l'on peut former avec les lignes de la réserve (par exemple avec les lettres P, H, A, R, E), ou ajoutez des lignes à la réserve.
"""
MD["s2"] = """
## 2. Les caractères invisibles

Un texte, sur un ordinateur, est une suite de **caractères**, et tous les caractères ne se voient pas. La norme Unicode, qui donne un code à chaque caractère de chaque langue, en contient quelques-uns **de largeur nulle** : ils sont là, mais à l'écran ils ne prennent aucune place.

Nous en utilisons deux et nous en faisons un alphabet de deux symboles, comme les chiffres 0 et 1 du système binaire :

- caractère invisible n° 1 → chiffre **0** ;
- caractère invisible n° 2 → chiffre **1**.

Un message devient une suite de 0 et de 1 (chaque lettre occupe un **octet**, soit 8 chiffres), la suite devient une suite de caractères invisibles, et on la glisse dans une phrase quelconque.
"""
MD["s2b"] = """
Les deux phrases, une fois affichées, **paraissent identiques**. Pour Python, elles ne le sont pas : la seconde est plus longue de {extra_chars} caractères, exactement 8 par octet du secret.
Le secret est à l'intérieur, après le premier mot, et un lecteur ne voit rien. Même en copiant-collant la phrase, les caractères invisibles suivent le plus souvent.

Revers de la médaille : **ils ne résistent pas à qui les cherche**. Une vérification d'une ligne les trouve tous. Voyons comment.
"""
MD["s3"] = """
## 3. Un message dans une image

Une image, sur un ordinateur, est un **tableau de pixels** (les points). Chaque pixel a trois nombres de 0 à 255 : combien de rouge, de vert, de bleu. Le nombre 255 s'écrit en binaire `11111111`, le 254 `11111110`.
Entre 254 et 255, seul le **dernier bit** change, celui tout à droite : la différence est d'une seule unité sur 255, un changement qu'aucun œil ne remarque. Le dernier bit de chaque nombre est donc un endroit où **cacher un chiffre**.

La méthode s'appelle **LSB** (de l'anglais *least significant bit*, « bit le moins significatif ») : on remplace le dernier bit de chaque valeur par un bit du message.

Pour ne rien télécharger, nous dessinons l'image nous-mêmes : un ciel au coucher du soleil avec un soleil, de 64 × 48 pixels.
"""
MD["s3b"] = """
Le message est dedans et il se lit, et l'image avec le message est **impossible à distinguer de l'originale à l'œil** : aucune valeur n'a bougé de plus de {max_diff}.
Sur {total} valeurs, seules {changed} ont changé : le message compte {payload_bits} bits et environ la moitié d'entre eux coïncidaient par hasard avec le dernier bit déjà présent, cette moitié n'avait donc besoin d'aucun changement.
Dans le cadre de droite, les pixels changés sont les quelques points blancs des premières lignes, en haut.

**Attention au format.** Le PNG garde chaque valeur identique (il est « sans perte »), donc le message survit. Le JPEG, lui, économise de la place en **approximant** les couleurs : il change justement ces tout petits détails où se cache le message. Après le JPEG, environ la moitié des bits du message sont faux : c'est comme tirer à pile ou face, et le message est perdu.
"""
MD["s4"] = """
## 4. Démasquer le truc

L'œil ne voit rien, mais l'ordinateur, lui, y voit clair : il suffit de regarder **seulement le dernier bit** de chaque valeur. Dans une image dessinée par ordinateur, comme la nôtre, le dernier bit change doucement, par zones, comme les couleurs. Un message, lui, le brouille : ses chiffres ne suivent pas le dessin. (Dans une vraie photo, le bruit du capteur rend déjà le dernier bit irrégulier : il faut alors des tests statistiques, mais l'idée est la même.)

Deux façons de le voir : **dessiner** le « plan du dernier bit » (noir où le bit vaut 0, blanc où il vaut 1 ; ici nous ne regardons que le canal rouge) et **mesurer** son irrégularité, ligne par ligne. Cette discipline s'appelle la **stéganalyse** : la chasse aux messages cachés.
"""
MD["s5"] = """
## 5. Chiffrer puis cacher

Celui qui trouve un message caché en clair, le lit. C'est pourquoi on utilise ensemble stéganographie et cryptographie : d'abord on **chiffre** le message, puis on le cache. Si quelqu'un le découvre, il ne trouve que des lettres sans sens.

Nous utilisons le chiffre de César de la partie 1 : chaque lettre se décale d'un nombre fixe de places dans l'alphabet. D'abord les outils : les lettres deviennent des nombres (A = 0, B = 1, … Z = 25) et, après le Z, on repart de A (le « modulo 26 »).
Essayons les cas extrêmes, ceux où l'on « fait le tour » de l'alphabet, y compris en arrière.
"""
MD["s5b"] = """
Avec `% 26`, en Python, le nombre revient toujours entre 0 et 25, même en partant d'un nombre négatif : A décalée de 3 places en arrière devient X.

Maintenant le message : on le nettoie (majuscules seulement), on le chiffre, on le cache dans la même image et on le ressort, comme le ferait celui qui le découvre.
Il ne sait pas de combien de places les lettres sont décalées, mais il n'y a que 26 décalages possibles : il les essaie tous.
"""
MD["s5c"] = """
On le lit d'un coup d'œil : la ligne 7 est la seule qui a un sens (le message avait été décalé de 7 places en avant, et ici on revient de 7 en arrière). Avec César, le secret reste caché tant que personne ne se doute de rien, mais **dès que quelqu'un le trouve, il tombe en un instant** : la même limite que l'article décrit pour Histiée.

Une dernière chose. L'article dit qu'un texte bien chiffré « paraît aléatoire » et se confond donc avec le bruit d'un fichier. Mesurons-le : dans chaque octet, nous comptons, position par position, la part de bits égaux à 1.
Le texte normal et le texte chiffré avec César laissent des **empreintes** : par exemple, les trois premières colonnes du texte César sont toujours 0.00, 1.00, 0.00, parce que les majuscules commencent toutes par les mêmes chiffres binaires. Un texte chiffré avec une clé aléatoire (le principe du chiffre de Vernam, partie 5) a toutes ses positions autour de 0.50, comme le hasard : aucune empreinte.
Attention : chiffrer retire au message ses *propres* empreintes, pas la trace de l'insertion : dans notre image lisse, le plan du dernier bit resterait irrégulier, comme à la section 4.
"""
MD["summary"] = """
### Ce qu'il faut retenir

| Technique | Où elle se cache | Comment on la démasque |
|---|---|---|
| acrostiche | dans les initiales des lignes | lire les initiales (mais il faut savoir qu'elles sont là) |
| caractères invisibles | dans une phrase, après le premier mot | la longueur ne colle pas ; la catégorie Unicode « Cf » les débusque |
| LSB dans une image | dans le dernier bit de chaque valeur | le plan du dernier bit est irrégulier ; un JPEG le détruit |
| chiffrer puis cacher | comme ci-dessus, mais avec un texte sans sens | un chiffre faible comme César tombe en 26 essais |

La stéganographie cache **qu'**un message existe, la cryptographie cache **ce qu'**il dit : chacune seule a un point faible, ensemble elles se couvrent.
Chiffrer avec une clé vraiment aléatoire, comme dans la partie 5, c'est ce qui rend les bits du message indiscernables du bruit.
"""
MD["links"] = """
## Pour aller plus loin

- L'histoire d'Histiée, l'origine du mot « stéganographie » avec Trithème et les deux énigmes visuelles sont dans l'**[article de la partie 2]({ART2})**.
- Dans la **[partie 3]({ART3})** : le chiffre de Vigenère, où la clé devient un mot.
- Pour réviser César : [le notebook de la partie 1]({NB1}). Pour la clé aléatoire : [le notebook de la partie 5]({NB5}).
- Tous les épisodes de la série : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Les messages, les phrases et l'image de ce notebook sont inventés : l'image est générée par le code, rien n'est téléchargé.*
"""

stego_engine.build({
    "lang": "fr",
    "out": ROOT / "fr/cryptographie/02-steganographie-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
