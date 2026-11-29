"""Build and execute the French notebook for the Edu article 'Quelle heure est-il dans un réseau crypto ?' (horloges, médiane, ordre).

Usage: python tools/build_network_time_fr.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the French text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/reseaux/01-le-temps-dans-les-reseaux-python.ipynb"
ART = f"https://coinback.page/fr/blog/edu/le-temps-dans-les-reseaux-crypto/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

L = {
    "lang": "fr",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 sur 55"],

    "md_intro": f"""
# Quelle heure est-il dans un réseau ? Horloges, médiane et ordre : le laboratoire

Voici le laboratoire de l'article **[« Quelle heure est-il dans un réseau crypto ? »]({ART})** de CoinBack Edu.
L'article explique qu'un réseau n'a pas besoin de savoir *quelle heure il est*, mais de s'accorder sur *ce qui vient d'abord*, et il raconte la médiane des temps chez Hedera et l'idée de Lamport de 1978.
Nous ne répétons pas les explications ici : **nous les mettons à l'épreuve avec de petites simulations**, avec des chiffres nouveaux, et c'est l'ordinateur qui travaille.

Un petit plan des termes (vous les retrouverez définis au fur et à mesure) :

- **dérive** (en anglais *drift*) : une horloge qui avance un peu trop vite ou trop lentement. Elle se mesure en **ppm** (*parties par million*) : 1 ppm veut dire 1 seconde d'erreur pour un million de secondes ;
- **décalage** (*offset*) : de combien une horloge est en avance ou en retard par rapport à l'heure vraie, à un moment donné ;
- **médiane** : la valeur qui se trouve au milieu quand on range les nombres du plus petit au plus grand ;
- **horloge logique** : un simple compteur qui ne mesure pas le temps, mais compte des *événements* et respecte l'ordre avant/après.

Nous ferons quatre expériences :

1. cinq horloges que personne ne corrige, et de combien elles s'écartent en une journée ;
2. comment deux ordinateurs, qui échangent des messages voyageant à des vitesses imprévisibles, estiment de combien leurs horloges diffèrent ;
3. pourquoi la **médiane** résiste à quelques horloges fausses ou menteuses, et pas la moyenne ;
4. comment mettre une conversation en ordre **sans horloge**, avec les horloges logiques de Lamport.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quel nombre, vous ne cassez rien.
""",
    "md_s0": """
## 0. Préparation

Nous importons deux bibliothèques : **numpy** (calculs sur des listes de nombres) et **matplotlib** (graphiques). La **graine** (*seed*) fait que les nombres « au hasard » sont toujours les mêmes : qui relance le notebook voit les mêmes résultats.
""",
    "md_s1": """
## 1. Les horloges d'un réseau ne restent pas d'accord

Chaque ordinateur a une horloge à quartz, et aucun quartz n'est parfait. Pour chaque horloge, deux nombres comptent :

- le **décalage** initial : de combien de secondes elle est en avance ou en retard au départ ;
- la **dérive** : pour un million de secondes vraies, une horloge à +20 ppm en affiche 1 000 020. En un jour, elle gagne environ 1,7 seconde.

Nous simulons cinq horloges avec des décalages et des dérives tirés au hasard (mais toujours les mêmes, grâce à la graine) et nous regardons comment elles s'éloignent en 24 heures. L'**erreur** d'une horloge, c'est ce qu'elle affiche moins l'heure vraie ; l'**écart** entre horloges (en anglais *spread*) est la différence entre la plus avancée et la plus en retard.
""",
    "md_s1b": """
Personne n'a touché aux horloges, et pourtant en un jour l'écart entre la plus avancée et la plus en retard est passé de moins d'une demi-seconde à presque cinq. Le graphique de droite est presque une droite : la dérive est une erreur qui **s'accumule**.

Que vaut 1 ppm ? Faisons le calcul, et voyons au bout de combien d'heures le réseau a deux horloges qui diffèrent de plus de 3 secondes.
""",
    "md_s1c": """
Avec 50 ppm, une horloge se trompe de 4,32 secondes par jour : ce n'est pas beaucoup, mais assez pour que deux ordinateurs se disputent sur qui a payé en premier, si chacun se fiait à sa propre horloge. C'est pourquoi les réseaux ont besoin d'une méthode pour **mesurer et comparer** les horloges (expérience 2) et d'une façon de **ne trop se fier à aucune** (expérience 3).
""",
    "md_s2": """
## 2. De combien votre horloge avance-t-elle ? Quatre horodatages et un message

Comment un ordinateur (le *client*) estime-t-il de combien son horloge diffère de celle d'un autre (le *serveur*) ? Il échange avec lui un message et note **quatre instants** :

- **T1** : l'heure sur le client quand la requête part ;
- **T2** : l'heure sur le serveur quand la requête arrive ;
- **T3** : l'heure sur le serveur quand la réponse part ;
- **T4** : l'heure sur le client quand la réponse arrive.

Or T2 − T1 mélange deux choses : de combien le serveur est en avance *et* la durée du trajet. T3 − T4 les mélange aussi, mais avec le trajet de signe opposé. En faisant la moyenne des deux quantités, le trajet s'annule (si l'aller et le retour durent autant) et il reste le décalage. La formule est celle du protocole **NTP** (*Network Time Protocol*, RFC 5905, section 8) :

- décalage estimé = ((T2 − T1) + (T3 − T4)) / 2 ;
- délai aller-retour = (T4 − T1) − (T3 − T2) : le temps total moins le temps que le serveur a mis à répondre.

Nous simulons 200 échanges où le serveur a exactement 0,250 seconde d'avance sur le client, et où l'aller et le retour durent des temps aléatoires différents (de 10 à 150 millisecondes).
""",
    "md_s2b": """
L'estimation est souvent proche de 0,250 mais jamais parfaite : elle se trompe de la moitié de la différence entre l'aller et le retour. C'est pourquoi l'erreur ne dépasse jamais **la moitié du délai aller-retour**, et les points du graphique restent dans l'« entonnoir » rouge. Il s'ensuit que les échanges au délai faible sont les plus fiables : l'échange le plus rapide s'est trompé de 2,6 ms, le premier de 14,4 ms.

Faire la moyenne de beaucoup d'échanges marche (ici l'erreur moyenne n'est que de 0,3 ms), parce que les délais aléatoires sont « justes » en moyenne. Mais si le chemin du retour était toujours plus lent que celui de l'aller, par exemple de 80 millisecondes ? Essayons.
""",
    "md_s2c": """
Maintenant l'erreur **ne s'annule plus** : toutes les estimations sont décalées d'environ −40 ms (la moitié des 80 ms en plus), et ni la moyenne ni l'échange le plus rapide ne la corrigent. La formule supposait que l'aller et le retour durent autant en moyenne : si ce n'est pas vrai, aucun calcul sur ces quatre nombres ne peut le découvrir. C'est une vraie limite pour qui mesure le temps depuis l'intérieur d'un réseau, et une raison de plus de ne pas se fier à une seule horloge.
""",
    "md_s3": """
## 3. La médiane : quelques horloges menteuses ne la déplacent pas

Dans l'article, Hedera décide l'heure officielle d'un événement en prenant la **médiane** des instants où les ordinateurs du réseau disent l'avoir reçu ; la documentation de Hedera indique que, même si quelques horloges sont décalées ou si quelques nœuds donnent des heures très éloignées, l'horodatage de consensus n'en est pas sensiblement affecté. Ici nous le voyons avec des chiffres, dans une version très simplifiée (le vrai réseau a un algorithme de consensus que nous ne simulons pas). Le seuil diffère aussi : la documentation de Hedera demande que plus des deux tiers des nœuds soient honnêtes et aient des horloges fiables, alors qu'ici, en regardant seulement la médiane, la limite que nous trouverons est « moins de la moitié ».

Sept ordinateurs enregistrent l'instant où ils ont reçu le même événement. Les honnêtes se trompent de quelques centièmes de seconde. Puis nous faisons mentir (ou tomber en panne) 0, 1, 2, … 6 ordinateurs, tous dans le même sens, d'**une heure** (3600 secondes), ce qui est le pire cas pour la médiane. Nous comparons l'erreur de la **moyenne** (la somme divisée par leur nombre) à celle de la **médiane**.
""",
    "md_s3b": """
Jusqu'à 3 horloges menteuses sur 7, la médiane se trompe de quelques centièmes de seconde (l'erreur des honnêtes), alors que la moyenne est déjà fausse de plus de 1500 secondes. Au quatrième menteur, c'est-à-dire quand les menteurs sont la **majorité**, la médiane aussi finit de leur côté : elle se trompe de 3599,963 secondes. La règle est simple : **la médiane reste entre deux valeurs honnêtes tant que les menteurs sont moins de la moitié**.

Bitcoin utilise la médiane d'une autre manière, pour les horodatages des blocs. D'après le Bitcoin Wiki (la page *Block timestamp*, citée dans l'article), l'horodatage d'un bloc est valide s'il est supérieur à la **médiane des horodatages des 11 blocs précédents**. Pour éviter la confusion : ici l'horodatage est écrit par le mineur qui crée le bloc, et la médiane donne un plancher sous lequel les horodatages des nouveaux blocs ne peuvent pas descendre. Nous simulons une chaîne de 30 blocs, un environ toutes les 10 minutes, avec un peu de « bruit » (les horodatages réels ne sont pas précis). Puis, dans la fenêtre des 11 derniers, nous modifions les horodatages de 0, 1, … 6 blocs, en les avançant de deux heures.
""",
    "md_s3c": """
Avec jusqu'à 5 horodatages truqués sur 11, la médiane bouge (les truqués prennent les places hautes du classement et la médiane glisse un peu vers le haut), mais elle reste **dans l'intervalle des horodatages honnêtes**. Avec 6, la majorité, elle sort de cet intervalle. C'est le même schéma que tout à l'heure, avec une autre mesure.

Les trois dernières lignes montrent la règle proprement dite : un nouveau bloc dont l'horodatage est égal ou inférieur à la médiane est refusé, seul un horodatage **strictement supérieur** passe. Le Bitcoin Wiki précise que les horodatages des blocs ne sont pas exacts et n'ont pas besoin de l'être : ils suffisent à donner l'ordre, avec une précision d'une heure ou deux.
""",
    "md_s4": """
## 4. Mettre en ordre sans horloge : Lamport

L'article rappelle qu'en 1978 Leslie Lamport a montré que dans un système distribué il n'y a pas un temps unique pour tous, mais une relation « **s'est produit avant** ». Nous la construisons ici sur une conversation inventée entre trois ordinateurs. Les règles de Lamport pour l'**horloge logique** sont deux, et chaque ordinateur a un compteur qui part de 0 :

- pour chaque événement (même purement « interne », comme faire un calcul), l'ordinateur augmente son compteur de 1 ;
- quand un ordinateur envoie un message, il y joint son compteur ; celui qui le reçoit met le sien à **un de plus que le plus grand** des deux, le sien et celui du message.

Un événement *a* est « **avant** » *b* s'ils sont sur le même ordinateur et que *a* vient d'abord, ou si *a* est l'envoi d'un message et *b* sa réception, ou par une chaîne de ces deux cas. Deux événements qu'aucune chaîne ne relie sont **concurrents** : aucun des deux ne peut avoir influencé l'autre.

Ci-dessous, 11 événements, écrits dans l'ordre où ils se sont réellement produits ; nous les numérotons avec les règles de Lamport et vérifions qu'ils respectent la chaîne.
""",
    "md_s4b": """
Le contrôle donne `True` : si *x* est avant *y*, le numéro de *x* est toujours plus petit que celui de *y*. La réciproque, en revanche, **ne** tient **pas** : il y a des événements concurrents (19 paires sur 55) et pour certains d'entre eux les numéros diffèrent quand même, parce que les compteurs se contentent de compter. Les numéros de Lamport seuls ne suffisent donc pas à reconnaître les concurrents : ils servent à donner un ordre, pas à dire qui est lié à qui.

Mettons maintenant de vraies horloges dans l'histoire. Supposons que chaque événement ait lieu une seconde après le précédent, mais que les horloges des trois ordinateurs soient désynchronisées : la deuxième est en retard de 5 secondes, la troisième en avance de 2.
""",
    "md_s4c": """
Pour l'horloge murale, le message **m1 est arrivé 3 secondes avant d'être envoyé**, et m3 arrive lui aussi « avant » son envoi. Les numéros de Lamport, eux, placent toujours la réception après l'envoi, comme dans le récit de l'article (« si je vous écris et que vous répondez, la réponse vient après le message, quoi que disent nos horloges »).

En triant par numéro de Lamport, et à égalité par ordinateur, on obtient un **ordre total** sur lequel tous les ordinateurs peuvent s'accorder sans horloge : les événements concurrents sont rangés de façon arbitraire mais identique pour tous, et les événements liés restent dans le bon ordre. Dessinons la conversation : une ligne par ordinateur, les flèches rouges sont les messages, et à côté de chaque événement son numéro de Lamport.
""",
    "md_s4d": """
### Ce qu'il faut retenir

| Question | Outil | Ce que nous avons vu |
|---|---|---|
| Les horloges d'un réseau restent-elles d'accord toutes seules ? | dérive et décalage | non : l'erreur s'accumule (expérience 1) |
| Comment estimer la différence entre deux horloges ? | quatre horodatages (NTP) | le délai du réseau limite la précision, un chemin asymétrique la ruine (expérience 2) |
| Comment se protéger d'horloges fausses ? | la médiane | elle tient tant que les menteurs sont moins de la moitié (expérience 3) |
| Comment ordonner sans horloge ? | horloge logique de Lamport | l'ordre « avant/après » peut exister sans heure (expérience 4) |

### À vous de jouer

- Dans l'expérience 1, mettez `N_CLOCKS = 20` : l'écart entre horloges grandit-il ou reste-t-il semblable ?
- Dans l'expérience 2, changez `EXTRA_BACK_DELAY` en `0.0` : l'erreur disparaît-elle ?
- Dans l'expérience 3, changez `LIE` en `10.0` (dix secondes) : avec 4 menteurs, de combien la médiane se trompe-t-elle ?
- Dans l'expérience 4, changez `WALL_OFFSETS` : quels messages semblent arriver avant de partir ? Les numéros de Lamport changent-ils ?
""",
    "md_end": f"""
## Pour aller plus loin

- L'explication complète (la file d'attente à la poste, la blockchain comme horloge, le DAG de Hedera et l'horodatage de consensus) est dans l'**[article]({ART})**.
- Toutes les parties d'Edu : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Toutes les données de ce notebook sont simulées, avec des graines fixes. Sources : formules des quatre horodatages, RFC 5905, « Network Time Protocol Version 4 » (IETF, 2010), section 8 ; Leslie Lamport, « Time, Clocks, and the Ordering of Events in a Distributed System », Communications of the ACM 21(7), 1978 ; Bitcoin Wiki, page « Block timestamp » (médiane des 11 blocs précédents) ; documentation de Hedera, « Hashgraph consensus algorithms » (horodatage de consensus comme médiane des temps de réception).*
""",

    "c_seed": "la graine : les mêmes nombres « au hasard » à chaque exécution",
    "c_sph": "secondes dans une heure",
    "c_ppm": "1 ppm = 1 partie par million = 0,000001",
    "c_nclocks": "combien d'horloges nous simulons",
    "d_clock_reading": "Heure vraie (secondes) -> heure affichée par une horloge de décalage et dérive donnés.",
    "c_clock_reading": "une horloge à dérive +20 ppm affiche 1,000020 seconde par seconde vraie ; le décalage est l'erreur qu'elle avait déjà à l'instant zéro",
    "c_rng": "générateur de nombres aléatoires : la graine + 1 le rend indépendant des autres expériences",
    "c_offsets": "décalage initial de chaque horloge : un nombre au hasard entre -0,5 et +0,5 seconde",
    "c_drifts": "dérive de chaque horloge : un nombre au hasard entre -50 et +50 ppm",
    "c_time_axis": "un échantillon toutes les 15 minutes (4 par heure), de 0 à 24 heures, en secondes",
    "c_errors": "une ligne par horloge : ce qu'elle affiche moins l'heure vraie (zip associe décalage et dérive de la même horloge)",
    "c_spread": "pour chaque instant : l'horloge la plus avancée moins la plus en retard (axis=0 = comparaison entre les lignes)",
    "l_clock": "Horloge", "l_offset": "décalage", "l_drift": "dérive", "l_after": "après", "l_hours": "heures",
    "l_spread": "écart entre horloges",
    "l_x_hours": "heures écoulées", "l_y_error": "erreur de l'horloge (s)", "l_t_errors": "Erreur de chaque horloge",
    "l_y_spread": "plus avancée - plus en retard (s)", "l_t_spread": "Écart entre horloges",
    "c_perday": "1 ppm = 1 seconde pour un million de secondes, donc sur un jour (86 400 secondes)",
    "l_s_per_day": "secondes par jour",
    "c_threshold": "le seuil : deux horloges qui diffèrent de plus de 3 secondes",
    "c_over": "une liste de vrai/faux : pour chaque instant, l'écart dépasse-t-il le seuil ?",
    "c_argmax": "argmax sur du vrai/faux donne la position du premier « vrai »",
    "l_over_1": "L'écart entre la première et la dernière horloge dépasse", "l_over_2": "après", "l_never": "L'écart ne dépasse jamais",

    "c_true_offset": "le serveur a 0,250 seconde d'avance : c'est ce que le client veut découvrir",
    "c_delays": "le trajet d'un message dure entre 10 et 150 millisecondes (en secondes)",
    "c_processing": "le serveur met 2 millisecondes à répondre",
    "c_start": "une heure quelconque affichée par l'horloge du client au départ",
    "d_exchange": "Une requête et une réponse -> les quatre instants (T1, T2, T3, T4).",
    "c_out": "durée du trajet aller (client -> serveur), au hasard",
    "c_back": "durée du trajet retour, au hasard (plus un éventuel délai supplémentaire)",
    "c_t1": "horloge du client au départ",
    "c_t2": "horloge du serveur à l'arrivée : le trajet, plus l'avance du serveur",
    "c_t3": "horloge du serveur au départ de la réponse",
    "c_t4": "horloge du client à l'arrivée : seulement le client, donc aucun décalage ici",
    "d_estimate": "Les quatre instants -> (décalage estimé, délai aller-retour), en secondes.",
    "c_offset_formula": "la moyenne des deux décalages « pollués par le trajet » : le trajet s'annule si aller = retour",
    "c_delay_formula": "temps total moins le temps passé dans le serveur",
    "c_nex": "nombre d'échanges simulés",
    "c_results": "une paire (décalage estimé, délai) pour chaque échange",
    "c_estimates": "d'une liste de paires à deux vecteurs numpy : les estimations et les délais",
    "c_error": "erreur = estimation moins valeur vraie ; avec numpy la soustraction se fait sur toutes les valeurs d'un coup",
    "l_header_ntp": "no.  décalage estimé (s)  délai (s)  erreur (ms)",
    "c_bound": "contrôle : l'erreur reste-t-elle toujours dans ± la moitié du délai ?",
    "l_bound": "Erreur toujours dans la moitié du délai ?",
    "c_tol": "la petite tolérance évite de faux « non » dus aux arrondis des décimales",
    "c_argmin": "position de l'échange au délai le plus petit",
    "l_mean": "Erreur moyenne de tous les échanges :",
    "l_single": "Erreur du premier échange :",
    "l_best": "Erreur de l'échange le plus rapide (délai",
    "l_worst": "Pire erreur :",
    "c_grid": "une grille de valeurs pour tracer les deux lignes de l'entonnoir",
    "c_envelope": "la limite théorique : erreur = ± délai / 2 (×1000 pour les millisecondes, /2 = ×500)",
    "l_x_delay": "délai aller-retour (ms)", "l_y_error_ms": "erreur de l'estimation (ms)",
    "l_t_ntp": "Plus le trajet est lent, plus l'estimation est incertaine",
    "c_extra": "le chemin du retour est toujours plus lent de 80 millisecondes",
    "c_biased": "les mêmes échanges que tout à l'heure, mais avec un retour toujours plus lent",
    "c_expected": "l'erreur attendue : la moitié de la différence entre aller et retour, avec un signe moins",
    "l_b_expected": "Erreur prévue :", "l_b_mean": "Erreur moyenne :", "l_b_best": "Erreur de l'échange le plus rapide :",

    "c_rows": "combien de lignes du tableau nous affichons",
    "c_maxbad": "au plus 6 blocs truqués (nous essayons de 0 à 6)",
    "c_noise_block": "bruit maximal d'un horodatage honnête : ±120 secondes",
    "c_faultrange": "de 0 à 6 menteurs : range(7) donne 0, 1, … 6",
    "c_nnodes": "sept ordinateurs dans le réseau",
    "c_event_time": "l'instant vrai où l'événement arrive (secondes)",
    "c_noise": "les honnêtes se trompent d'environ 50 millisecondes (écart type)",
    "c_lie": "de combien mentent les menteurs : une heure",
    "c_honest_noise": "l'erreur de chaque ordinateur, la même dans tous les essais (rng.normal : valeurs en cloche)",
    "l_header_median": "menteurs  erreur de la MOYENNE (s)  erreur de la MÉDIANE (s)",
    "c_reported": "l'heure déclarée par chaque ordinateur : vraie + petite erreur",
    "c_faulty": "les premiers « faulty » ordinateurs mentent tous dans le même sens (le pire cas)",
    "c_median": "np.median : la valeur du milieu une fois les nombres rangés",
    "c_semilogy": "échelle logarithmique sur l'axe vertical : on voit ainsi les erreurs minuscules comme les énormes",
    "l_mean_name": "moyenne", "l_median_name": "médiane",
    "c_half": "au-delà de cette ligne les menteurs sont la majorité (4 sur 7)",
    "l_x_faulty": "ordinateurs menteurs sur 7", "l_y_abs_error": "erreur absolue (s, échelle logarithmique)",
    "l_t_median": "Moyenne et médiane avec des horloges menteuses",

    "c_interval": "un bloc toutes les 600 secondes (10 minutes), en moyenne",
    "c_window": "la fenêtre de la règle de Bitcoin : les 11 derniers blocs",
    "c_nblocks": "blocs de la chaîne simulée",
    "c_two_hours": "de combien les blocs truqués sont avancés : deux heures (7200 secondes)",
    "d_mtp": "Liste d'horodatages -> médiane des 11 derniers (la « médiane du passé »).",
    "c_mtp": "timestamps[-11:] = les 11 derniers ; np.median en prend la valeur du milieu",
    "c_chain": "un bloc toutes les 10 minutes, avec un peu de bruit (de -120 à +120 secondes) : les horodatages réels ne sont pas précis",
    "l_clean_mtp": "Médiane de la chaîne honnête (s) :",
    "l_header_mtp": "truqués  médiane (s)  déplacement (s)  dans l'intervalle honnête ?",
    "c_wstart": "où commence la fenêtre des 11 derniers blocs",
    "c_copy": "copie de la chaîne honnête : chaque essai repart ainsi de zéro",
    "c_bad": "le bloc truqué affiche deux heures de plus",
    "c_inside": "la médiane est-elle entre le plus petit et le plus grand des horodatages honnêtes ?",
    "l_candidate": "Nouveau bloc d'horodatage",
    "c_strict": "la règle : valide seulement si STRICTEMENT supérieur à la médiane",

    "l_procs": '"Alice", "Bruno", "Camille"',
    "c_procs": "les trois ordinateurs (ou personnes) de la conversation",
    "c_events": "chaque événement : (nom, qui le fait, type, message). Ils sont dans l'ordre où ils se produisent réellement",
    "d_lamport": "Liste d'événements -> numéro de Lamport de chaque événement.",
    "c_counters": "un compteur par ordinateur, tous à 0",
    "c_sent": "pour chaque message, le compteur avec lequel il est parti",
    "c_rule_receive": "réception : un de plus que le plus grand entre mon compteur et celui joint au message",
    "c_rule_local": "tout autre événement : le compteur monte de 1",
    "c_attach": "à l'envoi, le message emporte le compteur avec lui",
    "d_past": "Liste d'événements -> pour chacun, l'ensemble des événements qui le précèdent vraiment (« avant »).",
    "c_past": "événement -> ensemble des événements qui le précèdent",
    "c_last_on": "le dernier événement vu sur chaque ordinateur",
    "c_send_of": "l'événement d'envoi de chaque message",
    "c_prev": "premier lien : l'événement précédent sur le même ordinateur (avec tout son passé)",
    "c_recv_link": "second lien : l'envoi du message que l'on reçoit (avec tout son passé)",
    "c_causal_pairs": "toutes les paires (x, y) avec x avant y",
    "c_concurrent": "paires sans aucun lien dans aucun sens : événements concurrents",
    "l_header_lamport": "événement  ordinateur  type      Lamport",
    "l_causal_ok": "Si x est avant y, le numéro de x est-il plus petit ?",
    "c_all": "all() est vrai seulement si le contrôle vaut pour chaque paire",
    "l_n_concurrent": "Paires d'événements concurrents :", "l_of": "sur",
    "c_example_conc": "un exemple de paire concurrente aux numéros différents (next prend le premier qui remplit la condition)",
    "l_example_1": "Exemple :", "l_example_2": "et", "l_example_3": "sont concurrents, mais leurs numéros diffèrent",

    "c_wall_offsets": "décalage de chaque horloge murale : Alice exacte, Bruno 5 secondes en retard, Camille 2 secondes en avance",
    "c_true_time": "chaque événement a lieu une seconde après le précédent (1, 2, 3, ...)",
    "c_pairs": "les trois messages : (nom, événement d'envoi, événement de réception)",
    "l_header_wall": "message  heure d'envoi  heure de réception  réception avant l'envoi ?  Lamport",
    "c_flag": "pour l'horloge murale, la réception est-elle avant l'envoi ?",
    "c_total_order": "ordre total : par numéro de Lamport et, à égalité, par ordinateur (l'indice dans l'événement)",
    "l_order": "Ordre convenu :",

    "c_position": "position de chaque événement dans le dessin : (instant vrai, ligne de l'ordinateur)",
    "c_lines": "une ligne horizontale par ordinateur",
    "c_arrows": "une flèche de l'envoi à la réception",
    "c_label": "nom de l'événement et numéro de Lamport, au-dessus du point",
    "l_x_true": "temps vrai (un événement par seconde)", "l_t_lamport": "Une conversation entre trois ordinateurs et les numéros de Lamport",
}

if __name__ == "__main__":
    nt_core.build(L, OUT)
