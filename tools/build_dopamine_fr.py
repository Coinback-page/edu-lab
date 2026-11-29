"""Build and execute the French notebook for the Edu article 'Dopamine et day trading' (erreur de prédiction, incertitude, marche aléatoire).

Usage: python tools/build_dopamine_fr.py [repo-root]
The code cells are shared with the other languages (tools/dopamine_core.py); this file holds the French text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dopamine_core
from dopamine_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/neurosciences/01-dopamine-erreur-de-prediction-python.ipynb"
ART = f"https://coinback.page/fr/blog/edu/dopamine-day-trading/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

L = {
    "lang": "fr",
    "check": ["0.960", "0.040", "0.972", "+0.028", "-0.972", "+1.028", "29 essais", "9 essais", "4 essais", "0.099", "0.718",
              "-1.000", "0.250", "0.497", "0.175", "surprises positives   3", "74", "80", "132 sur 250", "+0.10",
              "seed 5: surprises positives  73   négatives  82"],

    "md_intro": f"""
# Dopamine : l'erreur de prédiction, l'incertitude et un cours inventé (laboratoire Python)

Voici le laboratoire de l'article **[« Dopamine et day trading : pourquoi une bougie verte fait autant de bien »]({ART})** de CoinBack Edu.
L'article raconte le singe et le jus, le signal le plus fort à 50/50 et les deux énigmes à résoudre à la main.
Nous ne répétons pas les explications ici : **nous les mettons à l'épreuve avec de petites simulations**, avec de nouveaux chiffres, et c'est l'ordinateur qui travaille.

Une petite carte des termes (chacun est expliqué au fil du texte) :

- **attente** : la quantité de récompense que l'on s'attend à recevoir, en chiffres ;
- **erreur de prédiction** (δ, la lettre grecque « delta ») : la récompense obtenue moins l'attente. C'est la « surprise » de l'article, écrite sous forme de calcul ;
- **taux d'apprentissage** (α, « alpha ») : un nombre entre 0 et 1 qui dit quelle part de l'erreur on retient à chaque fois ;
- **incertitude** : de combien le résultat peut changer d'une fois à l'autre.

Nous ferons trois expériences :

1. apprendre une attente pas à pas et voir l'erreur s'éteindre ;
2. refaire le singe : la surprise passe du jus à la lumière et, quand le jus ne vient pas, l'erreur devient négative ;
3. regarder l'incertitude (pourquoi 50/50 est le cas le plus incertain) et un graphique de cours **inventé**, pour comprendre pourquoi le hasard garde la surprise vivante.

Ce laboratoire parle du fonctionnement du signal, pas de la façon de gagner de l'argent : il ne contient ni conseil de trading ni conseil médical. Toutes les données sont simulées.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez changer n'importe quel nombre, vous ne cassez rien.
""",
    "md_s0": """
## 0. Préparation

Nous importons deux bibliothèques : **numpy** (calculs sur des séries de nombres) et **matplotlib** (graphiques). Le **seed** (la graine) fait que les nombres « au hasard » sont toujours les mêmes : quiconque relance le notebook voit les mêmes résultats.
""",
    "md_s1": """
## 1. L'erreur de prédiction et la façon dont on apprend l'attente

L'idée de l'article en une ligne : **δ = récompense − attente**. Si l'on reçoit plus que prévu, δ est positif ; si l'on reçoit moins, il est négatif ; si l'on reçoit exactement ce qui était prévu, il est nul.

Mais d'où vient l'attente ? Elle s'apprend. La règle la plus simple (on l'appelle la règle de Rescorla et Wagner, 1972) est : **nouvelle attente = ancienne attente + α × δ**. Avec α = 0,3, par exemple, à chaque essai l'attente se rapproche du résultat de 30 % de la distance qui les sépare.

Nous simulons un singe qui reçoit dix fois la même goutte de jus. Nous mesurons la goutte en « unités » : une goutte vaut 1. L'attente part de 0, parce qu'au début le singe ne sait rien.
""",
    "md_s1b": """
La première fois, l'erreur est 1 : toute la goutte est une surprise. À chaque essai l'erreur diminue de 30 % : 1, puis 0,7, puis 0,49... Après dix essais l'attente est presque 1 et l'erreur est 0,040 : le jus n'est plus une nouvelle.

Mettons maintenant à l'épreuve l'attente apprise, avec trois résultats différents.
""",
    "md_s1c": """
Le jus attendu donne une erreur presque nulle (+0,028). Le jus qui manque donne une erreur presque aussi grande qu'une goutte entière, mais **négative** (−0,972) ; une double goutte donne une erreur juste au-dessus de 1.

Une précision : ce calcul est symétrique, un vrai neurone ne l'est pas. Dans l'article, nous rappelions que les neurones de la dopamine s'activent lentement même au repos : ils ont donc peu de marge pour descendre. Pour eux, le « moins » est un silence, pas un grand nombre négatif.

Et le taux α ? Essayons trois valeurs et comptons combien d'essais il faut pour que l'erreur passe sous 0,05.
""",
    "md_s1d": """
Avec α = 0,1 il faut 29 essais, avec α = 0,3 il en suffit 9, avec α = 0,6 seulement 4. Un α élevé apprend vite, mais il a un prix : il suit chaque résultat, même ceux qui ne sont dus qu'au hasard. Avec un petit α, l'attente fait une sorte de moyenne sur beaucoup d'essais. Dans la section 3, nous utiliserons un petit α (0,05) pour cette raison précise.
""",
    "md_s2": """
## 2. Le singe et le jus, pas à pas

Dans l'article, la dopamine « se déplace » : d'abord elle se déclenche au jus, ensuite à la lumière. Un modèle simple sait reproduire ce déplacement. On l'appelle l'apprentissage par **différences temporelles** (en anglais *temporal difference*, TD), et Schultz, Dayan et Montague l'ont relié aux neurones en 1997.

Nous découpons chaque essai en 12 **pas** de temps (de 0 à 11). La lumière s'allume au pas 3 et le jus arrive au pas 8. À chaque pas, nous gardons une **valeur** : la quantité de jus que l'on attend à partir de là. L'erreur à un pas est :

**δ = récompense qui vient d'arriver + valeur de ce pas − valeur du pas précédent**

(le « poids » GAMMA = 1 dit qu'un jus qui arrive plus tard compte autant qu'un jus qui arrive tout de suite). Les valeurs avant la lumière restent à 0 : le singe ne peut pas savoir quand la lumière va s'allumer. Après chaque pas, on met à jour la valeur du pas précédent, toujours avec la règle de la section 1.

Le tableau montre l'erreur au pas de la lumière et au pas du jus, pour quelques essais.
""",
    "md_s2b": """
La première fois, toute l'erreur est sur le jus (1,000) et la lumière ne fait rien. Ensuite la surprise **se déplace vers l'arrière** : à l'essai 10, le jus ne surprend presque plus (0,040) alors que l'erreur à la lumière grandit encore (0,099) ; à l'essai 20, la lumière est à 0,718 et à l'essai 60 à 1,000, tandis que le jus est à 0,000.

Si, après l'apprentissage, la lumière s'allume et que le jus **n'arrive pas**, l'erreur au pas du jus est −1,000 : la barre rouge du troisième graphique est la « promesse non tenue » de l'article.

Attention à ne pas exagérer : c'est un modèle de manuel, qui reproduit le schéma, pas un tableau que les neurones garderaient en mémoire. Il sert à comprendre l'idée, pas à décrire chaque détail du cerveau.
""",
    "md_s3": """
## 3. L'incertitude : pourquoi 50/50 est le cas le plus difficile

Dans l'article, un second signal, plus lent, est le plus fort quand la probabilité du jus est d'une sur deux. Voyons d'où vient la forme de cette courbe.

Une récompense qui arrive avec une **probabilité p** vaut 1 (la goutte) ou 0 (rien). De combien change-t-elle d'une fois à l'autre ? La mesure classique est la **variance**, qui pour un résultat oui/non s'écrit avec une formule très courte : **p × (1 − p)**. Essayons onze probabilités, de 0 à 1.
""",
    "md_s3b": """
La variance vaut 0 quand le résultat est sûr (p = 0 ou p = 1), elle grandit vers le milieu et atteint son maximum, 0,250, à p = 0,5. Elle est symétrique : 0,1 et 0,9 donnent la même valeur (0,090).

Mais ce n'est que le calcul. Voyons ce qui arrive à un apprenant : pour chaque p, nous simulons 4000 essais, nous laissons l'attente se stabiliser (α = 0,05) et nous mesurons, sur la seconde moitié, la **taille moyenne de l'erreur** (sans le signe).
""",
    "md_s3c": """
Ici aussi le pic est à p = 0,5 (0,497) et l'erreur disparaît aux extrémités, où le résultat est sûr. À p = 0,1 elle vaut 0,175. Même le meilleur apprenant, face à une pièce équilibrée, ne peut pas ramener la surprise à zéro : il peut seulement deviner la moyenne, et chaque lancer reste une surprise d'environ une demi-goutte.

Une mise en garde honnête : nous ne simulons pas des neurones. Nous dessinons la formule p × (1 − p) et l'erreur moyenne d'un apprenant, et la forme rappelle la courbe illustrative de l'article. Le signal lent que Fiorillo, Tobler et Schultz ont mesuré chez les singes est autre chose.
""",
    "md_s4": """
## 4. Un graphique de cours inventé : le hasard garde la surprise vivante

Dernière expérience. Un **cours qui bouge au hasard** (en anglais *random walk*, « marche aléatoire ») change chaque jour d'une quantité tirée au hasard, sans lien avec les jours précédents. Il n'y a ici aucun vrai marché : les cours sont **inventés** et partent de 100.

Notre apprenant s'attend, pour le lendemain, à la variation qu'il a apprise des jours passés (même règle que dans la section 1, avec α = 0,2). Une **surprise** est un jour où son erreur dépasse 0,5 en valeur absolue : positive si le cours a monté plus que prévu, négative s'il a monté moins (ou baissé). Comparons deux séries de 250 jours : la marche aléatoire et une série **prévisible**, qui monte de 0,8 chaque jour.
""",
    "md_s4b": """
Dans la série prévisible il n'y a que 3 surprises, au début, puis l'apprenant a pris le pli. Dans la marche aléatoire il y en a 154 sur 250 jours : 74 agréables et 80 désagréables. Les jours verts sont 132 sur 250, et la corrélation entre une variation et la suivante est faible (+0,10) : hier ne dit presque rien sur aujourd'hui.

Changeons le seed pour voir si nous avons simplement eu de la chance.
""",
    "md_s4c": """
Avec chaque seed, les surprises positives sont entre 73 et 80 et les négatives entre 71 et 83 : le résultat ne dépend pas du seed.

Sur les graphiques, l'erreur de la série prévisible s'éteint en quelques jours. Celle de la marche aléatoire ne s'éteint jamais : chaque jour est un petit pari sur un nombre qu'aucune attente ne peut deviner, et environ une fois sur deux la surprise est agréable.

C'est là le point, et il faut le lire dans le bon sens. **Cela explique pourquoi un graphique qui bouge au hasard garde le signal allumé et fait « ressentir » quelque chose à chaque bougie. Cela ne dit rien sur la façon de gagner de l'argent** : dans la marche aléatoire, personne n'a de talent à montrer, et pourtant les belles surprises arrivent quand même. Le plaisir d'une bougie verte, à lui seul, n'est pas la preuve d'avoir compris le marché.
""",
    "md_end": f"""
## Pour aller plus loin

- L'histoire complète (Trieste, le singe de Schultz, le day trading vu à travers les données, les deux énigmes) est dans l'**[article]({ART})**.
- Tous les épisodes d'Edu : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Toutes les données de ce notebook sont simulées, avec des seeds fixes : aucun vrai cours, aucun conseil financier ou médical. Lectures : R. A. Rescorla et A. R. Wagner (1972), « A theory of Pavlovian conditioning », dans Black et Prokasy (dir.), Classical Conditioning II ; R. S. Sutton (1988), « Learning to predict by the methods of temporal differences », Machine Learning 3, 9-44 ; W. Schultz, P. Dayan et P. R. Montague (1997), « A neural substrate of prediction and reward », Science 275, 1593-1599 ; C. D. Fiorillo, P. N. Tobler et W. Schultz (2003), « Discrete coding of reward probability and uncertainty by dopamine neurons », Science 299, 1898-1902.*
""",

    "c_seed": "seed : les mêmes nombres « au hasard » à chaque exécution",
    "d_pe": "Récompense obtenue et attente -> erreur de prédiction (δ).",
    "c_pe": "positive si l'on reçoit plus que prévu, négative si moins, nulle si c'est exactement ce qui était prévu",
    "d_learn": "Liste de récompenses, taux α et attente de départ -> liste de (attente avant l'essai, erreur).",
    "c_start": "l'attente de départ : au début on ne sait rien",
    "c_history": "ici nous gardons, pour chaque essai, le couple (attente, erreur)",
    "c_err": "la surprise de cet essai",
    "c_update": "règle de Rescorla et Wagner : on avance d'une fraction α de l'erreur vers le résultat",
    "c_drop": "une goutte de jus vaut 1 « unité »",
    "c_alpha": "taux d'apprentissage : à chaque fois on apprend 30 % de l'erreur",
    "c_ntrials": "combien de fois le singe reçoit la goutte",
    "c_list_mult": "[DROP] * 10 est une liste avec dix fois la même valeur",
    "l_hdr_learn": "essai  attente  erreur",
    "c_enumerate": "enumerate numérote les essais : 1, 2, 3... (start=1 pour commencer à 1)",
    "c_after": "l'attente après le dernier essai (mise à jour une fois de plus)",
    "c_final": "même règle que tout à l'heure, appliquée au résultat du dernier essai",
    "l_final": "Attente finale :",
    "l_same": "Exactement une goutte :", "l_none": "Pas de jus :", "l_double": "Deux gouttes :",
    "c_alphas": "trois taux d'apprentissage à comparer",
    "c_quiet": "sous ce seuil, nous considérons l'erreur comme « éteinte »",
    "c_nshown": "combien d'essais nous dessinons dans le graphique",
    "d_quiet": "Taux α -> nombre d'essais après lesquels l'erreur passe sous le seuil QUIET.",
    "c_while": "on répète tant que l'erreur est encore assez grande",
    "c_errors_only": "des couples (attente, erreur) nous ne gardons que l'erreur ; le tiret bas _ ignore la première valeur",
    "l_quiet_after": "erreur sous 0,05 après", "l_trials": "essais",
    "l_x_trial": "essai", "l_y_error": "erreur de prédiction", "l_t_alpha": "À quelle vitesse l'erreur s'éteint",
    "c_nsteps": "pas de temps dans chaque essai (de 0 à 11)",
    "c_cue": "la lumière s'allume à ce pas",
    "c_reward_step": "le jus arrive à ce pas",
    "c_gamma": "poids du futur : 1 = un jus qui arrive plus tard compte autant qu'un jus qui arrive tout de suite",
    "c_alpha_td": "taux d'apprentissage du modèle pas à pas",
    "c_ntd": "combien d'essais nous simulons",
    "c_trials_shown": "les essais dont nous affichons l'erreur",
    "d_trial": "Valeurs (à mettre à jour), taille de la récompense et α -> erreur à chaque pas de l'essai.",
    "c_zeros": "une erreur par pas, toutes à 0 au départ",
    "c_reward_at": "le jus n'arrive qu'au pas REWARD_STEP",
    "c_td_error": "erreur = récompense qui vient d'arriver + valeur de ce pas - valeur du pas précédent",
    "c_only_after_cue": "avant la lumière, le singe ne sait pas que quelque chose va commencer : ces valeurs restent à 0",
    "c_values": "valeur de chaque pas (jus attendu à partir de là), 0 au départ",
    "l_hdr_td": "essai  erreur à la lumière  erreur au jus",
    "c_copy": "copy() garde une copie : errors sera écrasé à l'essai suivant",
    "c_omission": "essai de contrôle sans jus, sur une copie des valeurs : ainsi ce que nous avons appris ne change pas",
    "l_omission": "Erreur au pas du jus quand le jus manque :",
    "l_p_first": "Premier essai", "l_p_learned": "Après l'apprentissage", "l_p_omission": "Lumière, mais pas de jus",
    "c_zip": "zip associe chaque graphique à ses données et à son titre",
    "l_x_step": "pas", "l_cue": "lumière", "l_juice": "jus",
    "d_var": "Probabilité p de recevoir la goutte -> variance du résultat (0 ou 1).",
    "c_var": "p × (1 - p) : maximale quand p = 0,5 et nulle quand p = 0 ou p = 1",
    "c_linspace": "np.linspace(0, 1, 11) donne 11 nombres régulièrement espacés de 0 à 1 : 0, 0,1, 0,2... 1",
    "l_hdr_var": "probabilité  variance",
    "c_ncoins": "essais simulés pour chaque probabilité",
    "c_alpha_coin": "petit α : l'attente fait la moyenne sur beaucoup d'essais",
    "d_mae": "Probabilité p et générateur de nombres aléatoires -> taille moyenne de l'erreur une fois stabilisée.",
    "c_bernoulli": "rng.random(n) < p est « vrai » avec probabilité p : nous le transformons en 1.0 (jus) ou 0.0 (rien)",
    "c_half": "nous écartons la première moitié, pendant laquelle l'attente se stabilise encore",
    "c_rng": "générateur de nombres aléatoires avec un seed fixe",
    "c_listcomp": "une mesure par probabilité (la « list comprehension » est une boucle écrite sur une ligne)",
    "l_hdr_sim": "probabilité  erreur moyenne (sans signe)",
    "c_vector": "variance marche aussi sur toute la série d'un coup, car numpy calcule élément par élément",
    "l_t_var": "Formule p × (1 - p)", "l_t_sim": "Erreur moyenne d'un apprenant",
    "l_x_p": "probabilité du jus",
    "c_ndays": "jours simulés",
    "c_start_price": "cours inventé de départ",
    "c_alpha_price": "taux d'apprentissage de l'apprenant",
    "c_threshold": "une variation de plus d'un demi-point par rapport au prévu est une « surprise »",
    "d_random": "Seed -> 250 variations quotidiennes au hasard (moyenne 0, écart typique 1).",
    "c_normal": "normal(0, 1, n) : n nombres au hasard en forme de cloche, centrés sur 0 ; les jours ne dépendent pas les uns des autres",
    "d_count": "Variations quotidiennes -> (surprises positives, surprises négatives, liste des erreurs).",
    "c_sum_if": "ajoute 1 pour chaque erreur qui dépasse le seuil",
    "c_full": "np.full : 250 fois le même nombre, une hausse régulière et prévisible",
    "l_random": "Marche aléatoire", "l_steady": "Hausse régulière",
    "l_pos": "surprises positives", "l_neg": "négatives",
    "c_green": "(random_walk > 0) est une série de vrai/faux ; sum() compte les « vrai »",
    "l_green": "Jours de variation positive :", "l_of": "sur",
    "c_corr": "corrélation entre la variation d'un jour et celle du lendemain (proche de 0 = aucun lien)",
    "l_corr": "Corrélation entre jours consécutifs :",
    "c_seeds": "cinq seeds différents : le résultat change-t-il beaucoup ?",
    "c_cumsum": "cumsum additionne les variations l'une après l'autre : c'est le cours jour après jour",
    "l_invented": "cours inventés", "l_x_day": "jour", "l_y_price": "cours",
    "c_ylim": "même intervalle vertical pour toutes les erreurs",
}

if __name__ == "__main__":
    dopamine_core.build(L, OUT)
