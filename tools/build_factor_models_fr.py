"""Construit le notebook français pour « Modèles à facteurs dynamiques » (série Marchés) in the edu-lab repo.

Utilisation : python tools/build_factor_models_fr.py [repo-root]
Puis exécuter : uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py fr/marches/01-modeles-a-facteurs-dynamiques-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "fr/marches/01-modeles-a-facteurs-dynamiques-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/fr/blog/edu/modeles-facteurs-dynamiques-crypto/?{UTM}"
SERIES = f"https://coinback.page/fr/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="la même graine pour les trois marchés : ils ne diffèrent que par leurs paramètres",
    k_scen_mean="corrélation moyenne sur les paires, sans la diagonale (comme à la section 2)",
    k_scen_mem="dernière valeur : la mémoire à un jour de chaque crypto, puis la moyenne",
    colon=" :",
    c_seed="graine fixe : chaque exécution donne les mêmes nombres",
    c_days="nombre de jours simulés",
    c_coins="nombre de cryptos simulées",
    c_burn="premiers jours écartés : le facteur part de zéro et doit d'abord atteindre son régime normal",
    c_spec="intensité des nouvelles propres à chaque crypto (partie spécifique)",
    c_phi="mémoire du facteur : à quel point celui d'aujourd'hui dépend de celui d'hier (entre 0 et 1)",
    d_factor="Génère le facteur de marché jour après jour : m d'aujourd'hui = phi x m d'hier + un choc aléatoire.",
    k_shock="le choc a une intensité sqrt(1 - phi^2) : ainsi le facteur a toujours une variance de 1, quel que soit phi",
    k_ar="la partie « dynamique » : la valeur d'aujourd'hui se souvient de celle d'hier",
    k_burn="on jette le démarrage",
    d_coins="Rendement de chaque crypto = charge x facteur + partie spécifique. Renvoie un tableau jours x cryptos.",
    k_specific="un choc indépendant pour chaque crypto et chaque jour : son « histoire propre »",
    k_outer="np.outer multiplie chaque valeur du facteur par chaque charge : on obtient un tableau jours x cryptos",
    k_rng="le générateur de nombres aléatoires, lancé avec la graine : même graine, mêmes nombres",
    k_loads="une charge par crypto, entre 0,4 (peu sensible) et 1,6 (très sensible)",
    k_names="noms inventés : sim01, sim02... (ce sont des cryptos simulées, elles n'existent pas)",
    k_display="affiche toutes les colonnes du tableau, sans points de suspension au milieu",
    p_simulated="DONNÉES SIMULÉES : aucune vraie crypto, aucune donnée de marché.",
    p_shape="(jours, cryptos)",
    t_factor="Le facteur de marché caché (simulé)",
    l_load="charge",
    t_two_coins="Deux cryptos simulées : la plus sensible et la moins sensible au facteur",
    x_day="jour",
    k_pick="argmax/argmin : la position de la charge la plus haute et de la plus basse",
    d_lag1="Corrélation entre la série d'aujourd'hui et celle d'hier (mémoire à un jour).",
    k_lag1="x[:-1] ce sont les jours 0 à n-2, x[1:] les jours 1 à n-1 : chaque valeur est placée face à la suivante",
    k_sameseed="même graine à chaque tour : seul phi change, la comparaison est donc équitable",
    p_memory="corrélation entre aujourd'hui et hier",
    k_zip="zip associe chaque graphique (ax) à sa valeur de phi",
    k_corr="le tableau des corrélations entre toutes les paires de cryptos (de -1 à +1)",
    k_offdiag="la diagonale est la corrélation d'une crypto avec elle-même (toujours 1) : ~np.eye l'écarte",
    k_nofactor="la même expérience avec le facteur éteint (tout à zéro) : il ne reste que les histoires propres",
    p_mean_corr="Corrélation moyenne entre deux cryptos, avec le facteur",
    p_mean_corr_nofactor="Corrélation moyenne entre deux cryptos, sans le facteur",
    t_with="Avec le facteur commun",
    t_without="Sans facteur (histoires propres seulement)",
    k_vminmax="l'échelle de couleurs va toujours de -1 à +1, pour que les deux graphiques soient comparables",
    l_corr="corrélation",
    d_pca="Retrouve, à partir des seuls rendements, les directions de mouvement commun (composantes principales).",
    k_standardise="chaque crypto est ramenée à une moyenne de 0 et un écart de 1, pour qu'aucune ne compte plus simplement parce qu'elle oscille plus",
    k_cov="matrice de covariance : comment les cryptos varient ensemble (après standardisation, elle coïncide avec les corrélations)",
    k_eigh="valeurs propres et vecteurs propres : les vecteurs sont les directions, les valeurs disent quelle part de variation chacune explique",
    k_order="np.argsort trie du plus petit au plus grand ; [::-1] inverse : la composante la plus importante d'abord",
    k_scores="projeter les données sur une direction donne une série temporelle : le facteur estimé",
    p_shares="Part de variation expliquée par les premières composantes",
    p_component="composante",
    k_sign="le signe d'une composante est arbitraire (+ ou - désignent la même direction) : on l'aligne sur le vrai facteur, uniquement pour la comparaison",
    p_recovered="Corrélation entre facteur estimé et vrai facteur",
    t_scree="Quelle part de variation explique chaque composante",
    x_component="composante",
    y_share="% de variation",
    k_lambda="une mini-fonction : ramène une série à une moyenne de 0 et un écart de 1",
    l_true="vrai",
    l_estimated="estimé",
    t_compare="Vrai facteur et facteur estimé (120 premiers jours)",
    d_loads="Estime la charge de chaque crypto : de combien elle bouge, en moyenne, quand le facteur bouge de 1.",
    k_unit="le facteur estimé a une échelle arbitraire : on le ramène à un écart de 1",
    k_slope="pente de la droite de régression = covariance(crypto, facteur) / variance(facteur)",
    k_scale="les charges estimées sont dans l'échelle du facteur estimé (écart de 1) : pour comparer, on multiplie les vraies par l'écart du vrai facteur",
    h_true="charge vraie",
    h_estimated="charge estimée",
    p_corr_loads="Corrélation entre charges vraies et charges estimées",
    k_share="part de la variation de chaque crypto due au facteur : charge^2 / (charge^2 + partie spécifique^2)",
    p_most="Crypto la plus « de marché »",
    p_least="Crypto la plus « à part »",
    k_diagonal="la diagonale : avec une estimation parfaite, tous les points seraient sur cette ligne",
    t_loads="Charges estimées et charges vraies",
    d_scenario="Simule un marché avec la mémoire phi et des charges multipliées par load_scale ; renvoie quatre mesures.",
    k_scen="trois marchés simulés : calme, sous stress (plus de mémoire et charges plus fortes), et plus de mémoire seulement",
    s_calm="calme",
    s_stress="stress",
    s_stress_phi="plus de mémoire seule",
    p_scale="échelle des charges",
    p_corr="corrélation moyenne",
    p_pc1="comp. 1",
    p_ac="mémoire moyenne",
    c_phi_lag="mémoire faible du facteur : le pic au bon décalage se voit ainsi plus facilement",
    c_load_min="charge minimale (peu sensible)",
    c_load_max="charge maximale (très sensible)",
    c_lag_load="charge avec lequel la crypto en retard suit le facteur",
    c_max_lag="décalages essayés : de -MAX_LAG à +MAX_LAG jours",
    c_delay="jours de retard avec lesquels la crypto réagit au facteur",
    k_newseed="une autre graine, pour ne pas réutiliser les nombres d'avant",
    k_delayed="la crypto d'aujourd'hui réagit au facteur d'il y a DELAY jours (on retire les DELAY derniers jours du facteur)",
    k_today="le facteur, aligné sur les jours de la crypto",
    d_cross="Corrélation entre x et y quand y est décalée de « lag » jours (lag positif : y arrive après x).",
    k_shift="on raccourcit les deux séries pour que les jours comparés soient les bons",
    p_lag="décalage",
    k_best="max avec key : le décalage qui donne la corrélation la plus élevée",
    p_best="Décalage avec la corrélation la plus élevée",
    x_lag="décalage (jours)",
    t_cross="Corrélation entre facteur et crypto pour chaque décalage",
)

cells = [
    md(f"""
# Modèles à facteurs dynamiques en Python : faire apparaître le facteur caché

Voici le laboratoire de l'**[article sur les modèles à facteurs dynamiques]({ART})** de CoinBack Edu. L'article contient l'idée (quelques facteurs cachés qui font bouger beaucoup de séries), son histoire, un exemple détaillé et deux énigmes à résoudre au crayon : **lisez-le d'abord, ses nombres et ses solutions ne sont pas repris ici**. Dans ce notebook, nous menons de nouvelles expériences.

**Toutes les données de ce notebook sont simulées**, produites par l'ordinateur avec une graine fixe : il n'y a aucune vraie crypto, aucune donnée de marché, et rien de ce que vous verrez ne dit quoi que ce soit sur l'évolution d'un prix. Cela sert seulement à observer un mécanisme de l'intérieur : dans une expérience simulée, **on connaît la vérité** (le facteur et les charges) et on peut vérifier si les méthodes la retrouvent.

Nous ferons cinq choses :

1. simuler un facteur de marché avec de la mémoire et douze cryptos qui le suivent ;
2. regarder le tableau des corrélations et comprendre pourquoi « tout bouge ensemble » ;
3. retrouver le facteur caché à partir **uniquement** des rendements des cryptos ;
4. estimer la sensibilité de chaque crypto au facteur et la comparer aux vraies charges ;
5. changer les conditions (marché calme, marché sous stress, réactions décalées) et voir ce qui change.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quel nombre, vous ne cassez rien.

*Ce laboratoire est éducatif : il décrit une méthode statistique, il ne donne ni conseil financier ni prévision de prix.*
"""),
    md("""
## 1. Un facteur avec de la mémoire et douze cryptos simulées

Repartons de l'idée : le rendement d'une crypto un jour donné est

**rendement = charge × facteur + partie spécifique**

Le **facteur** *m* est l'état du marché, que nous n'observons pas. La **charge** dit à quel point la crypto le ressent. La **partie spécifique** est son histoire propre, indépendante des autres.

C'est ici qu'entre le mot « dynamique » : le facteur n'est pas un jet de dé indépendant chaque jour, il a de la **mémoire**. Nous utilisons la règle la plus simple :

**m d'aujourd'hui = φ × m d'hier + un choc aléatoire**

avec φ (la lettre grecque *phi*) entre 0 et 1. Avec φ proche de 0, le facteur oublie hier ; avec φ proche de 1, il traîne longtemps. Dans le code, les cryptos s'appellent `sim01`, `sim02`... et sont inventées.
"""),
    code(SETUP, T),
    md("""
Chaque ligne du tableau est un jour et chaque colonne une crypto simulée : ce sont des nombres comme les « rendements quotidiens en % » de l'article, mais produits par le programme. Nous dessinons le facteur (que dans la réalité nous ne verrions pas) et deux cryptos : celle qui a la charge la plus élevée et celle qui a la plus faible.
"""),
    code(PLOT1, T),
    md("""
La crypto à forte charge suit la forme du facteur, avec beaucoup de « bruit » par-dessus : c'est sa partie spécifique. Celle à faible charge le suit beaucoup moins. Aucune des deux n'est identique au facteur.

### La mémoire, mesurée

La valeur de φ se lit dans une mesure simple : la **corrélation entre aujourd'hui et hier** de la série (l'*autocorrélation* à un jour). Si elle est proche de 0, hier ne dit rien d'aujourd'hui ; si elle est proche de 1, aujourd'hui est presque pareil qu'hier. Essayons trois valeurs de φ, tout le reste égal.
"""),
    code(MEMORY, T),
    md("""
Avec cette règle, la corrélation entre aujourd'hui et hier est proche de φ (pas identique : nous n'avons que 500 jours, et un échantillon fini fluctue). Avec φ = 0, le graphique est un nuage de points sans lien ; avec φ = 0,9, il a de longues vagues lentes. **Le facteur est le même genre d'objet ; seule change sa capacité à se souvenir.**

## 2. Pourquoi tout bouge ensemble : le tableau des corrélations

La **corrélation** entre deux séries va de -1 (elles vont en sens opposés) à +1 (toujours dans le même sens). Avec 12 cryptos, il y a 66 paires : nous les mettons dans un tableau coloré (rouge = corrélation positive, bleu = négative). À côté, la même expérience avec le facteur éteint.
"""),
    code(CORR, T),
    md("""
Les cryptos sont construites avec des parties spécifiques **indépendantes** : il n'y a aucun lien direct entre elles. Pourtant, avec le facteur allumé, presque chaque paire est positivement corrélée : la seule chose qu'elles partagent est le facteur. Avec le facteur éteint, le tableau est presque vide : les petites valeurs qui restent sont du pur hasard d'un échantillon fini.

Voilà la réponse à la question d'ouverture de l'article : **pour voir « tout au rouge en même temps », il ne faut pas 12 causes, une seule, cachée, suffit.**

## 3. Retrouver le facteur à partir des seuls rendements

Dans la vie réelle, nous n'avons pas le facteur : nous n'avons que le tableau des rendements. Peut-on remonter au facteur ? L'article évoque la méthode des **composantes principales** (Stock et Watson). L'idée : chercher la combinaison des séries qui varie le plus ; s'il existe un facteur commun, cette combinaison lui ressemble.

Le calcul, en bref : on standardise chaque série, on calcule la matrice de covariance et on en cherche les directions principales avec `np.linalg.eigh`. Inutile de suivre l'algèbre : il faut voir que ça marche.
"""),
    code(PCA, T),
    md("""
Deux choses à remarquer. D'abord : la première composante explique à elle seule une part bien plus grande que les autres, qui sont toutes proches les unes des autres (c'est le « bruit » des histoires propres). Ensuite : le facteur estimé est très proche du vrai facteur, **alors que la méthode ne l'a jamais vu**. Le signe est la seule chose que nous avons dû aligner à la main, parce que +facteur et −facteur décrivent la même direction.

Avec des données réelles, la vérité n'est pas là : c'est pourquoi, avant de faire confiance à un facteur, on regarde des graphiques en barres comme celui-ci (« combien y a-t-il de facteurs ? ») et on compare plusieurs méthodes, comme le dit l'article dans ses limites.

## 4. Estimer les charges : à quel point chaque crypto est « de marché »

Maintenant que nous avons un facteur estimé, nous pouvons faire pour chaque crypto une **régression** : chercher la droite qui relie son rendement au facteur. La pente de la droite est l'estimation de sa charge. Ici, nous comparons avec les vraies charges, que dans le monde simulé nous connaissons.
"""),
    code(LOADS, T),
    md("""
Les charges estimées sont proches des vraies (les points sont près de la diagonale). Remarquez le mot « échelle » : un facteur caché peut être multiplié par 2 et les charges divisées par 2 sans rien changer d'observable, donc **son échelle est une convention** : nous l'avons fixée à un écart de 1.

Le dernier tableau est la séparation de l'article, sous forme statistique : pour chaque crypto, quelle part de la variation vient du marché et quelle part lui est propre. Une crypto à forte charge est « plus de marché » ; une à faible charge fait davantage cavalier seul. **Cela décrit le passé de cet échantillon, pas ce qui va arriver.**

## 5. Ce qui change quand les conditions changent

Deux boutons, deux effets différents :

- les **charges** (à quel point les cryptos ressentent le facteur) décident de leur corrélation entre elles ;
- la **mémoire** φ décide de combien chaque série ressemble à elle-même la veille.

Nous simulons trois marchés fictifs : un marché « calme » (mémoire faible, charges faibles), un marché « sous stress » (mémoire élevée et charges élevées : toutes les cryptos réagissent fortement au facteur) et un marché avec plus de mémoire mais les mêmes charges faibles que le premier. L'article dit, dans ses limites, que sous stress les corrélations augmentent souvent : ici, nous le construisons à la main.
"""),
    code(REGIMES, T),
    md("""
Comparez les trois lignes. Entre « calme » et « plus de mémoire seule », la corrélation moyenne entre cryptos **ne change presque pas** (seule la mémoire moyenne de chaque série change). Ce qui fait monter la corrélation et la part de la première composante, ce sont les **charges** : quand toutes les cryptos ressentent davantage le facteur, le tableau devient presque entièrement rouge. C'est la version simulée de « sous stress, tout bouge ensemble ».

## 6. Le vrai côté « dynamique » : la réaction décalée

Jusqu'ici chaque crypto réagissait au facteur le même jour. Le modèle dynamique de l'article admet aussi des réactions décalées. Pour faire ressortir l'effet, nous utilisons un facteur à faible mémoire. Nous construisons une crypto qui réagit au facteur **avec deux jours de retard** et nous mesurons la corrélation entre facteur et crypto en faisant glisser une série par rapport à l'autre (la **corrélation croisée**).
"""),
    code(LAG, T),
    md("""
En regardant seulement « le même jour » (décalage 0), la corrélation est faible : un observateur naïf dirait que la crypto n'a rien à voir avec le facteur. Elle apparaît au contraire très nettement au bon décalage. **Si vous ne cherchez pas le retard, vous ne voyez pas le lien** : c'est le sens de « dynamique » dans l'article.

Une précaution : ici, nous avons construit le retard nous-mêmes et nous le connaissons exactement. Dans des données réelles, les retards ne sont pas fixes et changent avec le temps, et rien de tout cela ne dit ce que fera un prix : cela sert à décrire un lien déjà observé, pas à produire un signal sur lequel agir.

## À vous de jouer

- Dans la première cellule, changez `PHI` en 0.1 puis en 0.95 et relancez tout : qu'est-ce qui change dans le graphique du facteur ? Et dans les corrélations entre cryptos ?
- Mettez `N_COINS` à 3 puis à 100 : le facteur estimé devient-il plus précis ou moins ? (Avec plus de séries, le bruit des histoires propres se moyenne.)
- Dans la section 6, changez `DELAY` en 0 puis en 4 : où est le pic ?
- Mettez `SIGMA_SPEC` à 3 : les histoires propres deviennent beaucoup plus fortes. Que devient la part de la première composante ?
"""),
    md(f"""
## Pour aller plus loin

- L'idée, l'histoire (de la psychologie au *nowcasting*), l'exemple détaillé et les deux énigmes sont dans l'**[article]({ART})**.
- Autres articles et laboratoires : **[CoinBack Edu]({SERIES})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Toutes les données sont simulées avec un générateur de nombres aléatoires à graine fixe ; rien dans ce notebook n'est une donnée de marché ni un conseil d'investissement.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "fr"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
