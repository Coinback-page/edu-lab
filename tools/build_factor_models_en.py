"""Builds the English notebook for 'Dynamic factor models' (Markets series) in the edu-lab repo.

Usage: python tools/build_factor_models_en.py [repo-root]
Then run: uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py en/markets/01-dynamic-factor-models-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/markets/01-dynamic-factor-models-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/intl/blog/edu/dynamic-factor-models-crypto/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="the same seed for the three markets: they differ only in their parameters",
    k_scen_mean="average correlation over pairs, diagonal left out (as in section 2)",
    k_scen_mem="last value: each coin's one-day memory, then the average",
    colon=":",
    c_seed="fixed seed: every run gives the same numbers",
    c_days="number of simulated days",
    c_coins="number of simulated coins",
    c_burn="first days thrown away: the factor starts at zero and needs time to settle into its normal behaviour",
    c_spec="size of each coin's own news (its specific part)",
    c_phi="memory of the factor: how much today's factor depends on yesterday's (between 0 and 1)",
    d_factor="Generate the market factor day by day: today's m = phi x yesterday's m + a random shock.",
    k_shock="the shock has size sqrt(1 - phi^2), so the factor always has variance 1, whatever phi is",
    k_ar="the 'dynamic' part: today's value remembers yesterday's",
    k_burn="drop the warm-up days",
    d_coins="Return of each coin = loading x factor + specific part. Gives a table of days x coins.",
    k_specific="an independent shock for every coin and every day: the coin's 'own story'",
    k_outer="np.outer multiplies every factor value by every loading, giving a days x coins table",
    k_rng="the random number generator, started with the seed: same seed, same numbers",
    k_loads="one loading per coin, between 0.4 (barely sensitive) and 1.6 (very sensitive)",
    k_names="made-up names: sim01, sim02... (these are simulated coins, they do not exist)",
    k_display="show every column of the table, without '...' in the middle",
    p_simulated="SIMULATED DATA: no real coin, no market data.",
    p_shape="(days, coins)",
    t_factor="The hidden market factor (simulated)",
    l_load="loading",
    t_two_coins="Two simulated coins: the most and the least sensitive to the factor",
    x_day="day",
    k_pick="argmax/argmin: the position of the highest and of the lowest loading",
    d_lag1="Correlation between the series today and the series yesterday (one-day memory).",
    k_lag1="x[:-1] holds days 0 to n-2 and x[1:] days 1 to n-1: every value next to its successor",
    k_sameseed="same seed every time: only phi changes, so the comparison is fair",
    p_memory="correlation between today and yesterday",
    k_zip="zip pairs each plot (ax) with its own value of phi",
    k_corr="the table of correlations between every pair of coins (from -1 to +1)",
    k_offdiag="the diagonal is each coin's correlation with itself (always 1): ~np.eye removes it",
    k_nofactor="the same experiment with the factor switched off (all zeros): only the own stories remain",
    p_mean_corr="Average correlation between two coins, with the factor",
    p_mean_corr_nofactor="Average correlation between two coins, without the factor",
    t_with="With the common factor",
    t_without="Without factor (own stories only)",
    k_vminmax="the colour scale always runs from -1 to +1, so the two plots can be compared",
    l_corr="correlation",
    d_pca="Recover, from the returns alone, the directions of common movement (principal components).",
    k_standardise="every coin is brought to mean 0 and spread 1, so none counts more just because it swings more",
    k_cov="covariance matrix: how the coins vary together (after standardising it equals the correlations)",
    k_eigh="eigenvalues and eigenvectors: the eigenvectors are the directions, the eigenvalues say how much variation each explains",
    k_order="np.argsort sorts from smallest; [::-1] reverses it: most important component first",
    k_scores="projecting the data onto a direction gives a time series: the estimated factor",
    p_shares="Share of variation explained by the first components",
    p_component="component",
    k_sign="the sign of a component is arbitrary (+ or - is the same direction): we align it with the true factor, only for the comparison",
    p_recovered="Correlation between estimated and true factor",
    t_scree="How much variation each component explains",
    x_component="component",
    y_share="% of variation",
    k_lambda="a mini-function: brings a series to mean 0 and spread 1",
    l_true="true",
    l_estimated="estimated",
    t_compare="True and estimated factor (first 120 days)",
    d_loads="Estimate each coin's loading: how much it moves, on average, when the factor moves by 1.",
    k_unit="the estimated factor has an arbitrary scale: we bring it to spread 1",
    k_slope="slope of the regression line = covariance(coin, factor) / variance(factor)",
    k_scale="the estimated loadings are in the scale of the estimated factor (spread 1): to compare, we multiply the true ones by the spread of the true factor",
    h_true="true loading",
    h_estimated="estimated loading",
    p_corr_loads="Correlation between true and estimated loadings",
    k_share="share of each coin's variation due to the factor: loading^2 / (loading^2 + specific^2)",
    p_most="Most 'market-driven' coin",
    p_least="Most 'on its own' coin",
    k_diagonal="the diagonal: with a perfect estimate every point would sit on this line",
    t_loads="Estimated vs true loadings",
    d_scenario="Simulate a market with memory phi and loadings multiplied by load_scale; returns four measures.",
    k_scen="three simulated markets: calm, stressed (more memory and higher loadings), and more memory only",
    s_calm="calm",
    s_stress="stress",
    s_stress_phi="more memory only",
    p_scale="loading scale",
    p_corr="mean correlation",
    p_pc1="comp. 1",
    p_ac="mean memory",
    c_phi_lag="low memory of the factor: it makes the peak at the right delay easy to see",
    c_load_min="lowest possible loading (barely sensitive)",
    c_load_max="highest possible loading (very sensitive)",
    c_lag_load="loading with which the delayed coin follows the factor",
    c_max_lag="lags tried: from -MAX_LAG to +MAX_LAG days",
    c_delay="days of delay with which the coin reacts to the factor",
    k_newseed="a different seed, so we do not reuse the numbers from before",
    k_delayed="today's coin reacts to the factor of DELAY days ago (we drop the last DELAY days of the factor)",
    k_today="the factor, lined up with the coin's days",
    d_cross="Correlation between x and y when y is shifted by 'lag' days (positive lag: y comes after x).",
    k_shift="shorten both series so that the days being compared are the right ones",
    p_lag="lag",
    k_best="max with key: the lag that gives the highest correlation",
    p_best="Lag with the highest correlation",
    x_lag="lag (days)",
    t_cross="Correlation between factor and coin at each lag",
)

cells = [
    md(f"""
# Dynamic factor models in Python: making the hidden factor appear

This is the lab for the **[article on dynamic factor models]({ART})** by CoinBack Edu. The article has the idea (a few hidden factors moving many series), its history, a worked example and two puzzles to solve with pen and paper: **read it first, its numbers and solutions are not repeated here**. In this notebook we run new experiments.

**All data in this notebook is simulated**, generated by the computer with a fixed seed: there is no real coin and no market data, and nothing you see says anything about what a price will do. It only lets you watch a mechanism from the inside: in a simulated experiment **we know the truth** (the factor and the loadings) and can check whether the methods find it again.

We will do five things:

1. simulate a market factor with memory and twelve coins that follow it;
2. look at the correlation table and see why "they all move together";
3. recover the hidden factor using **only** the coins' returns;
4. estimate how sensitive each coin is to the factor and compare with the true loadings;
5. change the conditions (calm market, stressed market, delayed reactions) and see what changes.

To run a cell: click it and press **Shift + Enter**. You can change any number, you will not break anything.

*This lab is educational: it describes a statistical method and gives neither financial advice nor price predictions.*
"""),
    md("""
## 1. A factor with memory and twelve simulated coins

Let us restart from the idea: a coin's return on a given day is

**return = loading × factor + specific part**

The **factor** *m* is the state of the market, which we do not observe. The **loading** says how strongly the coin feels it. The **specific part** is the coin's own story, independent of the others.

This is where "dynamic" comes in: the factor is not an independent dice roll every day, it has **memory**. We use the simplest rule:

**today's m = φ × yesterday's m + a random shock**

with φ (the Greek letter *phi*) between 0 and 1. With φ near 0 the factor forgets yesterday; with φ near 1 it drifts along for a long time. In the code the coins are called `sim01`, `sim02`... and are made up.
"""),
    code(SETUP, T),
    md("""
Each row of the table is a day and each column a simulated coin: numbers like the "daily returns in %" of the article, but generated by the program. We plot the factor (which in real life we would not see) and two coins: the one with the highest loading and the one with the lowest.
"""),
    code(PLOT1, T),
    md("""
The high-loading coin follows the shape of the factor, with a lot of "noise" on top: that is its specific part. The low-loading coin follows it much less. Neither is identical to the factor.

### Memory, measured

The value of φ shows up in a simple measure: the **correlation between today and yesterday** of the series (the one-day *autocorrelation*). If it is near 0, yesterday says nothing about today; if it is near 1, today is almost the same as yesterday. We try three values of φ, everything else equal.
"""),
    code(MEMORY, T),
    md("""
With this rule the correlation between today and yesterday is close to φ (not identical: we only have 500 days, and a finite sample wobbles). With φ = 0 the plot is a cloud of unconnected points, with φ = 0.9 it has long, slow waves. **The factor is the same kind of object; only how much it remembers changes.**

## 2. Why they move together: the correlation table

The **correlation** between two series runs from -1 (they move in opposite directions) to +1 (always the same direction). With 12 coins there are 66 pairs: we put them in a table and colour it (red = positive correlation, blue = negative). Next to it, the same experiment with the factor switched off.
"""),
    code(CORR, T),
    md("""
The coins are built with **independent** specific parts: there is no direct link between them. Yet, with the factor on, almost every pair is positively correlated: the only thing they share is the factor. With the factor off the table is almost empty: the small values left are pure chance from a finite sample.

That is the answer to the article's opening question: **to see "everything red together" you do not need 12 causes, one hidden one is enough.**

## 3. Recovering the factor from the returns alone

In real life we do not have the factor: we only have the table of returns. Can we work our way back to the factor? The article mentions the **principal components** method (Stock and Watson). The idea: look for the combination of the series that varies the most; if there is a common factor, that combination resembles it.

The calculation, in short: standardise each series, compute the covariance matrix and look for its main directions with `np.linalg.eigh`. You do not need to follow the algebra: you need to see that it works.
"""),
    code(PCA, T),
    md("""
Two things to notice. First: the first component alone explains a much larger share than the others, which are all close to each other (that is the "noise" of the own stories). Second: the estimated factor is very close to the true factor, **even though the method never saw it**. The sign is the only thing we had to align by hand, because +factor and −factor describe the same direction.

With real data the truth is not there: that is why, before trusting a factor, people look at bar charts like this one ("how many factors are there?") and compare different methods, as the article says in its limits.

## 4. Estimating the loadings: how "market-driven" is each coin

Now that we have an estimated factor, for each coin we can run a **regression**: look for the line that links its return to the factor. The slope of the line is the estimate of its loading. Here we compare with the true loadings, which in the simulated world we know.
"""),
    code(LOADS, T),
    md("""
The estimated loadings are close to the true ones (the points sit near the diagonal). Note the word "scale": a hidden factor can be multiplied by 2 and the loadings divided by 2 without changing anything observable, so **its scale is a convention**: we fixed it at spread 1.

The last table is the article's separation, in statistical form: for each coin, how much of its variation comes from the market and how much is its own. A high-loading coin is "more market-driven"; a low-loading one goes more its own way. **It describes the past of this sample, it does not say what will happen.**

## 5. What changes when conditions change

Two knobs, two different effects:

- the **loadings** (how strongly the coins feel the factor) decide how correlated they are with each other;
- the **memory** φ decides how much each series resembles itself the day before.

We simulate three fictional markets: a "calm" one (low memory, low loadings), a "stressed" one (high memory and high loadings: the coins all react strongly to the factor) and one with more memory but the same low loadings as the first. The article says, in its limits, that under stress correlations often rise: here we build it by hand.
"""),
    code(REGIMES, T),
    md("""
Compare the three rows. Between "calm" and "more memory only" the average correlation between coins **hardly changes** (only the average memory of each series does). What raises the correlation and the share of the first component are the **loadings**: when all coins feel the factor more, the table turns almost entirely red. It is the simulated version of "under stress they all move together".

## 6. The truly "dynamic" side: delayed reactions

So far every coin reacted to the factor on the same day. The dynamic model in the article also allows delayed reactions. We build a coin that reacts to the factor **with a two-day delay**, using a factor with little memory to make the effect stand out, and we measure the correlation between factor and coin by sliding one series against the other (the **cross-correlation**).
"""),
    code(LAG, T),
    md("""
Looking only at the "same day" (lag 0) the correlation is low: a naive observer would say the coin has nothing to do with the factor. It appears very clearly at the right lag instead. **If you do not look for the delay, you do not see the link**: that is what "dynamic" means in the article.

One caution: here we built the delay ourselves and know it exactly. In real data delays are not fixed, they change over time, and none of this says what a price will do next: it is a way to describe a link that has already happened, not a signal to act on.

## Try it yourself

- Change `PHI` to 0.1 and then to 0.95 in the first cell and re-run everything: what changes in the factor plot? And in the correlations between the coins?
- Set `N_COINS` to 3 and then to 100: does the estimated factor get more or less accurate? (With more series the noise of the own stories averages out.)
- In section 6 change `DELAY` to 0 and to 4: where is the peak?
- Set `SIGMA_SPEC` to 3: the own stories become much stronger. What happens to the share of the first component?
"""),
    md(f"""
## Going further

- The idea, the history (from psychology to *nowcasting*), the worked example and the two puzzles are in the **[article]({ART})**.
- More articles and labs: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. All data is simulated with a fixed-seed random number generator; nothing in this notebook is market data or investment advice.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "en"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
