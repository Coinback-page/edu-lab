"""Build and execute the English notebook for the Edu article 'Dopamine and day trading' (prediction error, uncertainty, random walk).

Usage: python tools/build_dopamine_en.py [repo-root]
The code cells are shared with the other languages (tools/dopamine_core.py); this file holds the English text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dopamine_core
from dopamine_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/neuroscience/01-dopamine-prediction-error-python.ipynb"
ART = f"https://coinback.page/intl/blog/edu/dopamine-day-trading/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

L = {
    "lang": "en",
    "check": ["0.960", "0.040", "0.972", "+0.028", "-0.972", "+1.028", "29 trials", "9 trials", "4 trials", "0.099", "0.718",
              "-1.000", "0.250", "0.497", "0.175", "surprises   3", "74", "80", "132 of 250", "+0.10",
              "seed 5: positive surprises  73   negative  82"],

    "md_intro": f"""
# Dopamine: prediction error, uncertainty and a made-up price chart (a Python lab)

This is the lab for the article **["Dopamine and day trading: why a green candle feels so good"]({ART})** from CoinBack Edu.
The article tells the story of the monkey and the juice, the signal that is strongest at 50/50 and the two puzzles to solve by hand.
We do not repeat the explanations here: **we try them out with small simulations**, with new numbers, and the computer does the work.

A short map of the terms (each one is explained as we go):

- **expectation**: how much reward we expect, as a number;
- **prediction error** (δ, the Greek letter "delta"): the reward we got minus the expectation. It is the article's "surprise", written as a calculation;
- **learning rate** (α, "alpha"): a number between 0 and 1 that says how much of the error we take on board each time;
- **uncertainty**: how much the outcome can change from one time to the next.

We will run three experiments:

1. learn an expectation step by step and watch the error die away;
2. redo the monkey: the surprise moves from the juice to the light and, when the juice fails to come, the error turns negative;
3. look at uncertainty (why 50/50 is the most uncertain case) and at a **made-up** price chart, to see why randomness keeps the surprise alive.

This lab is about how the signal works, not about how to make money: it contains no trading advice and no medical advice. All the data are simulated.

To run a cell: click on it and press **Shift + Enter**. You can change any number, you cannot break anything.
""",
    "md_s0": """
## 0. Setup

We import two libraries: **numpy** (calculations on series of numbers) and **matplotlib** (charts). The **seed** makes the "random" numbers always the same: anyone who reruns the notebook sees the same results.
""",
    "md_s1": """
## 1. Prediction error and how an expectation is learned

The article's idea in one line: **δ = reward − expectation**. If more arrives than we expected, δ is positive; if less arrives, it is negative; if exactly what we expected arrives, it is zero.

But where does the expectation come from? It is learned. The simplest rule (called the Rescorla–Wagner rule, 1972) is: **new expectation = old expectation + α × δ**. With α = 0.3, for example, at each trial the expectation moves 30% of the way towards the result.

We simulate a monkey that gets the same drop of juice ten times. We measure the drop in "units": one drop is worth 1. The expectation starts at 0, because at the beginning the monkey knows nothing.
""",
    "md_s1b": """
The first time the error is 1: the whole drop is a surprise. At each trial the error shrinks by 30%: 1, then 0.7, then 0.49... After ten trials the expectation is almost 1 and the error is 0.040: the juice is no longer news.

Now we test the learned expectation with three different outcomes.
""",
    "md_s1c": """
The expected juice gives an almost zero error (+0.028). Missing juice gives an error almost as big as a whole drop but **negative** (−0.972); a double drop gives an error just above 1.

One warning: this calculation is symmetric, a real neuron is not. In the article we noted that dopamine neurons fire slowly even at rest, so they have little room to go down: for them the "minus" is a silence, not a large negative number.

And what about the rate α? Let us try three values and count how many trials it takes for the error to fall below 0.05.
""",
    "md_s1d": """
With α = 0.1 it takes 29 trials, with α = 0.3 only 9, with α = 0.6 just 4. A high α learns quickly, but at a price: it follows every single result, including the ones that are just luck. With a small α the expectation takes a kind of average over many trials. In section 3 we use a small α (0.05) for exactly this reason.
""",
    "md_s2": """
## 2. The monkey and the juice, step by step

In the article the dopamine signal "moves": first it fires at the juice, then at the light. A simple model can reproduce this shift. It is called **temporal difference** (TD) learning, and Schultz, Dayan and Montague linked it to neurons in 1997.

We split each trial into 12 time **steps** (0 to 11). The light comes on at step 3 and the juice arrives at step 8. At every step we keep a **value**: how much juice we expect from there on. The error at a step is:

**δ = reward that just arrived + value of this step − value of the previous step**

(the "weight" GAMMA = 1 says that juice arriving later counts as much as juice arriving now). The values before the light stay at 0: the monkey cannot know when the light will come on. After each step the value of the previous step is updated, always with the rule from section 1.

The table shows the error at the light step and at the juice step, in some of the trials.
""",
    "md_s2b": """
The first time the whole error is on the juice (1.000) and the light does nothing. Then the surprise **moves backwards**: at trial 10 the juice hardly surprises any more (0.040) while the error at the light is still growing (0.099); at trial 20 the light is at 0.718 and at trial 60 at 1.000, while the juice is at 0.000.

If, after learning, the light comes on and the juice **does not arrive**, the error at the juice step is −1.000: the red bar in the third chart is the article's "broken promise".

Do not overdo it: this is a textbook model that reproduces the pattern, not a table that neurons keep. It helps to understand the idea, not to describe every detail of the brain.
""",
    "md_s3": """
## 3. Uncertainty: why 50/50 is the hardest case

In the article a second, slower signal is strongest when the probability of juice is one in two. Let us see where the shape of that curve comes from.

A reward that arrives with **probability p** is worth 1 (the drop) or 0 (nothing). How much does it change from one time to the next? The classic measure is the **variance**, which for a yes/no outcome has a very short formula: **p × (1 − p)**. Let us try eleven probabilities, from 0 to 1.
""",
    "md_s3b": """
The variance is 0 when the outcome is certain (p = 0 or p = 1), grows towards the middle and peaks at 0.250 when p = 0.5. It is symmetric: 0.1 and 0.9 give the same value (0.090).

But that is only the formula. Let us see what happens to a learner: for each p we simulate 4000 trials, let the expectation settle (α = 0.05) and measure, over the second half, the **average size of the error** (ignoring the sign).
""",
    "md_s3c": """
Here too the peak is at p = 0.5 (0.497) and the error vanishes at the extremes, where the outcome is certain. At p = 0.1 it is 0.175. Even the best learner, facing a fair coin, cannot bring the surprise to zero: it can only guess the average, and every toss remains a surprise of about half a drop.

An honest warning: we are not simulating neurons. We draw the formula p × (1 − p) and the average error of a learner, and the shape resembles the illustrative curve in the article. The slow signal that Fiorillo, Tobler and Schultz measured in monkeys is another matter.
""",
    "md_s4": """
## 4. A made-up price chart: randomness keeps the surprise alive

Last experiment. A **randomly moving price** (a *random walk*) changes every day by an amount drawn at random, with no link to the previous days. There is no real market here: the prices are **made up** and start at 100.

Our learner expects, for the next day, the change it has learned from the past days (same rule as in section 1, with α = 0.2). A **surprise** is a day on which its error is larger than 0.5 in absolute value: positive if the price rose more than expected, negative if it rose less (or fell). We compare two series of 250 days: the random walk and a **predictable** series that rises by 0.8 every day.
""",
    "md_s4b": """
In the predictable series there are only 3 surprises, at the start, and then the learner has got the hang of it. In the random walk there are 154 out of 250 days: 74 pleasant and 80 unpleasant. The green days are 132 out of 250, and the correlation between one change and the next is small (+0.10): yesterday says almost nothing about today.

Let us change the seed to see whether we were just lucky.
""",
    "md_s4c": """
With every seed the positive surprises are between 73 and 80 and the negative ones between 71 and 83: the result does not depend on the seed.

In the charts the error of the predictable series dies out within a few days. The error of the random walk never dies out: every day is a small bet on a number that no expectation can guess, and about half the time the surprise is a pleasant one.

This is the point, and it must be read the right way. **It explains why a chart that moves at random keeps the signal switched on and makes you "feel" something at every candle. It says nothing about how to make money**: in the random walk nobody has any skill to show, and yet the pleasant surprises arrive all the same. The pleasure of a green candle, on its own, is no proof of having understood the market.
""",
    "md_end": f"""
## Going further

- The full story (Trieste, Schultz's monkey, day trading seen through the data, the two puzzles) is in the **[article]({ART})**.
- All the Edu instalments: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. All the data in this notebook are simulated, with fixed seeds: no real prices, no financial or medical advice. Further reading: R. A. Rescorla and A. R. Wagner (1972), "A theory of Pavlovian conditioning", in Black and Prokasy (eds.), Classical Conditioning II; R. S. Sutton (1988), "Learning to predict by the methods of temporal differences", Machine Learning 3, 9-44; W. Schultz, P. Dayan and P. R. Montague (1997), "A neural substrate of prediction and reward", Science 275, 1593-1599; C. D. Fiorillo, P. N. Tobler and W. Schultz (2003), "Discrete coding of reward probability and uncertainty by dopamine neurons", Science 299, 1898-1902.*
""",

    "c_seed": "seed: the same \"random\" numbers on every run",
    "d_pe": "Reward received and expectation -> prediction error (δ).",
    "c_pe": "positive if more than expected arrives, negative if less, zero if it is exactly as expected",
    "d_learn": "List of rewards, rate α and starting expectation -> list of (expectation before the trial, error).",
    "c_start": "the starting expectation: at the beginning we know nothing",
    "c_history": "here we save, for each trial, the pair (expectation, error)",
    "c_err": "the surprise of this trial",
    "c_update": "Rescorla-Wagner rule: we move a fraction α of the error towards the result",
    "c_drop": "one drop of juice is worth 1 \"unit\"",
    "c_alpha": "learning rate: each time we learn 30% of the error",
    "c_ntrials": "how many times the monkey gets the drop",
    "c_list_mult": "[DROP] * 10 is a list with the same value ten times",
    "l_hdr_learn": "trial  expectation  error",
    "c_enumerate": "enumerate numbers the trials: 1, 2, 3... (start=1 to begin at 1)",
    "c_after": "the expectation after the last trial (updated one more time)",
    "c_final": "same rule as before, applied to the result of the last trial",
    "l_final": "Final expectation:",
    "l_same": "Exactly one drop:", "l_none": "No juice:", "l_double": "Two drops:",
    "c_alphas": "three learning rates to compare",
    "c_quiet": "below this threshold we consider the error \"switched off\"",
    "c_nshown": "how many trials we draw in the chart",
    "d_quiet": "Rate α -> number of trials after which the error falls below the QUIET threshold.",
    "c_while": "repeat as long as the error is still big enough",
    "c_errors_only": "from the pairs (expectation, error) we keep only the error; the underscore _ ignores the first value",
    "l_quiet_after": "error below 0.05 after", "l_trials": "trials",
    "l_x_trial": "trial", "l_y_error": "prediction error", "l_t_alpha": "How fast the error dies away",
    "c_nsteps": "time steps in each trial (0 to 11)",
    "c_cue": "the light comes on at this step",
    "c_reward_step": "the juice arrives at this step",
    "c_gamma": "weight of the future: 1 = juice arriving later counts as much as juice arriving now",
    "c_alpha_td": "learning rate of the step-by-step model",
    "c_ntd": "how many trials we simulate",
    "c_trials_shown": "the trials whose error we print",
    "d_trial": "Values (to be updated), reward size and α -> error at each step of the trial.",
    "c_zeros": "one error per step, all 0 at the start",
    "c_reward_at": "the juice arrives only at step REWARD_STEP",
    "c_td_error": "error = reward that just arrived + value of this step - value of the previous step",
    "c_only_after_cue": "before the light the monkey does not know anything is about to begin: those values stay 0",
    "c_values": "value of each step (juice expected from there on), 0 at the start",
    "l_hdr_td": "trial  error at light  error at juice",
    "c_copy": "copy() saves a copy: errors will be overwritten in the next trial",
    "c_omission": "control trial without juice, on a copy of the values: so what we learned does not change",
    "l_omission": "Error at the juice step when the juice is missing:",
    "l_p_first": "First trial", "l_p_learned": "After learning", "l_p_omission": "Light, but no juice",
    "c_zip": "zip pairs each chart with its data and its title",
    "l_x_step": "step", "l_cue": "light", "l_juice": "juice",
    "d_var": "Probability p of getting the drop -> variance of the outcome (0 or 1).",
    "c_var": "p × (1 - p): largest when p = 0.5 and zero when p = 0 or p = 1",
    "c_linspace": "np.linspace(0, 1, 11) gives 11 evenly spaced numbers from 0 to 1: 0, 0.1, 0.2... 1",
    "l_hdr_var": "probability  variance",
    "c_ncoins": "simulated trials for each probability",
    "c_alpha_coin": "small α: the expectation averages over many trials",
    "d_mae": "Probability p and random number generator -> average size of the error once settled.",
    "c_bernoulli": "rng.random(n) < p is \"true\" with probability p: we turn it into 1.0 (juice) or 0.0 (nothing)",
    "c_half": "we discard the first half, while the expectation is still settling",
    "c_rng": "random number generator with a fixed seed",
    "c_listcomp": "one measurement per probability (the \"list comprehension\" is a loop written on one line)",
    "l_hdr_sim": "probability  average error (unsigned)",
    "c_vector": "variance also works on the whole series at once, because numpy calculates element by element",
    "l_t_var": "Formula p × (1 - p)", "l_t_sim": "Average error of a learner",
    "l_x_p": "probability of the juice",
    "c_ndays": "simulated days",
    "c_start_price": "made-up starting price",
    "c_alpha_price": "learning rate of the learner",
    "c_threshold": "a change of more than half a point from the expected one is a \"surprise\"",
    "d_random": "Seed -> 250 random daily changes (mean 0, typical spread 1).",
    "c_normal": "normal(0, 1, n): n random numbers in a bell shape, centred on 0; the days do not depend on each other",
    "d_count": "Daily changes -> (positive surprises, negative surprises, list of errors).",
    "c_sum_if": "adds 1 for every error that exceeds the threshold",
    "c_full": "np.full: the same number 250 times, a regular and predictable rise",
    "l_random": "Random walk", "l_steady": "Steady rise",
    "l_pos": "positive surprises", "l_neg": "negative",
    "c_green": "(random_walk > 0) is a series of true/false; sum() counts the \"true\" ones",
    "l_green": "Days with a positive change:", "l_of": "of",
    "c_corr": "correlation between one day's change and the next day's (close to 0 = no link)",
    "l_corr": "Correlation between consecutive days:",
    "c_seeds": "five different seeds: does the result change much?",
    "c_cumsum": "cumsum adds the changes one after the other: it is the price day by day",
    "l_invented": "made-up prices", "l_x_day": "day", "l_y_price": "price",
    "c_ylim": "same vertical range for all the errors",
}

if __name__ == "__main__":
    dopamine_core.build(L, OUT)
