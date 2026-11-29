"""Shared machinery for the 'dopamine and day trading' lab notebooks (all five languages).

The code cells are identical in every language (so the numbers are identical too); only comments, docstrings,
print labels and markdown change. Each builder (build_dopamine*.py) provides a dictionary of strings L and calls
build(L, out_path). The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the
.ipynb, and checks that every number quoted in the markdown (L["check"]) appears in the executed outputs.
"""
import base64
import contextlib
import io
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-dopamine"
COLAB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


# --------------------------------------------------------------------------------------------------
# Code templates. @@key@@ is replaced with the localised string L[key] (comments, labels, docstrings).
# --------------------------------------------------------------------------------------------------
CODE_SETUP = '''
import numpy as np
import matplotlib.pyplot as plt

SEED = 2026  # @@c_seed@@
'''

CODE_PE = '''
def prediction_error(reward, expectation):
    """@@d_pe@@"""
    return reward - expectation  # @@c_pe@@


def learn_expectation(rewards, alpha, start=0.0):
    """@@d_learn@@"""
    expectation = start  # @@c_start@@
    history = []  # @@c_history@@
    for reward in rewards:
        error = prediction_error(reward, expectation)  # @@c_err@@
        history.append((expectation, error))
        expectation = expectation + alpha * error  # @@c_update@@
    return history


DROP = 1.0  # @@c_drop@@
ALPHA = 0.3  # @@c_alpha@@
N_TRIALS = 10  # @@c_ntrials@@

history = learn_expectation([DROP] * N_TRIALS, ALPHA)  # @@c_list_mult@@
print("@@l_hdr_learn@@")
for number, (expectation, error) in enumerate(history, start=1):  # @@c_enumerate@@
    print(f"{number:>5}  {expectation:>11.3f}  {error:>6.3f}")
'''

CODE_PE2 = '''
# @@c_after@@
last_expectation, last_error = history[-1]
final_expectation = last_expectation + ALPHA * last_error  # @@c_final@@
print(f"@@l_final@@ {final_expectation:.3f}")
print()
for label, reward in [("@@l_same@@", DROP), ("@@l_none@@", 0.0), ("@@l_double@@", 2 * DROP)]:
    print(f"{label:<32} {prediction_error(reward, final_expectation):+.3f}")
'''

CODE_ALPHA = '''
ALPHAS = (0.1, 0.3, 0.6)  # @@c_alphas@@
QUIET = 0.05  # @@c_quiet@@
N_SHOWN = 15  # @@c_nshown@@


def trials_until_quiet(alpha):
    """@@d_quiet@@"""
    expectation = 0.0
    count = 0
    while abs(prediction_error(DROP, expectation)) >= QUIET:  # @@c_while@@
        expectation = expectation + alpha * prediction_error(DROP, expectation)
        count += 1
    return count


fig, ax = plt.subplots(figsize=(7, 3.6))
for alpha in ALPHAS:
    errors = [error for _, error in learn_expectation([DROP] * N_SHOWN, alpha)]  # @@c_errors_only@@
    ax.plot(range(1, N_SHOWN + 1), errors, marker="o", label=f"alpha = {alpha}")
    print(f"alpha = {alpha}: @@l_quiet_after@@ {trials_until_quiet(alpha)} @@l_trials@@")
ax.set_xlabel("@@l_x_trial@@")
ax.set_ylabel("@@l_y_error@@")
ax.set_title("@@l_t_alpha@@")
ax.legend()
plt.tight_layout()
plt.show()
'''

CODE_TD = '''
N_STEPS = 12  # @@c_nsteps@@
CUE_STEP = 3  # @@c_cue@@
REWARD_STEP = 8  # @@c_reward_step@@
GAMMA = 1.0  # @@c_gamma@@
ALPHA_TD = 0.3  # @@c_alpha_td@@
N_TRIALS_TD = 60  # @@c_ntd@@
TRIALS_SHOWN = (1, 5, 10, 20, 40, 60)  # @@c_trials_shown@@


def run_trial(values, reward_size, alpha):
    """@@d_trial@@"""
    errors = np.zeros(N_STEPS)  # @@c_zeros@@
    for step in range(1, N_STEPS):
        reward = reward_size if step == REWARD_STEP else 0.0  # @@c_reward_at@@
        # @@c_td_error@@
        errors[step] = reward + GAMMA * values[step] - values[step - 1]
        if step - 1 >= CUE_STEP:  # @@c_only_after_cue@@
            values[step - 1] += alpha * errors[step]
    return errors


values = np.zeros(N_STEPS)  # @@c_values@@
print("@@l_hdr_td@@")
for trial in range(1, N_TRIALS_TD + 1):
    errors = run_trial(values, DROP, ALPHA_TD)
    if trial == 1:
        first_errors = errors.copy()  # @@c_copy@@
    if trial in TRIALS_SHOWN:
        print(f"{trial:>5}  {errors[CUE_STEP]:>11.3f}  {errors[REWARD_STEP]:>14.3f}")
learned_errors = errors.copy()

omission_errors = run_trial(values.copy(), 0.0, ALPHA_TD)  # @@c_omission@@
print()
print(f"@@l_omission@@ {omission_errors[REWARD_STEP]:+.3f}")

fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
panels = [(first_errors, "@@l_p_first@@"), (learned_errors, "@@l_p_learned@@"), (omission_errors, "@@l_p_omission@@")]
for ax, (panel_errors, title) in zip(axes, panels):  # @@c_zip@@
    ax.bar(range(N_STEPS), panel_errors, color=["tab:green" if e >= 0 else "tab:red" for e in panel_errors])
    ax.axvline(CUE_STEP - 0.5, color="gray", linestyle=":")
    ax.axvline(REWARD_STEP - 0.5, color="gray", linestyle="--")
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("@@l_x_step@@")
axes[0].set_ylabel("@@l_y_error@@")
axes[0].text(CUE_STEP - 0.6, 0.82, "@@l_cue@@", fontsize=8, color="gray", ha="right")
axes[0].text(REWARD_STEP - 0.6, 0.82, "@@l_juice@@", fontsize=8, color="gray", ha="right")
plt.tight_layout()
plt.show()
'''

CODE_VAR = '''
def variance(p):
    """@@d_var@@"""
    return p * (1 - p)  # @@c_var@@


probabilities = np.linspace(0, 1, 11)  # @@c_linspace@@
print("@@l_hdr_var@@")
for p in probabilities:
    print(f"{p:>13.1f}  {variance(p):>11.3f}")
'''

CODE_SIM = '''
N_COINS = 4000  # @@c_ncoins@@
ALPHA_COIN = 0.05  # @@c_alpha_coin@@


def mean_absolute_error(p, rng):
    """@@d_mae@@"""
    rewards = (rng.random(N_COINS) < p).astype(float)  # @@c_bernoulli@@
    history = learn_expectation(rewards, ALPHA_COIN)
    second_half = history[N_COINS // 2:]  # @@c_half@@
    return sum(abs(error) for _, error in second_half) / len(second_half)


rng = np.random.default_rng(SEED)  # @@c_rng@@
measured = [mean_absolute_error(p, rng) for p in probabilities]  # @@c_listcomp@@
print("@@l_hdr_sim@@")
for p, value in zip(probabilities, measured):
    print(f"{p:>13.1f}  {value:>14.3f}")

fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.4))
left.bar(probabilities, variance(probabilities), width=0.07, color="tab:blue")  # @@c_vector@@
left.set_title("@@l_t_var@@", fontsize=10)
right.bar(probabilities, measured, width=0.07, color="tab:orange")
right.set_title("@@l_t_sim@@", fontsize=10)
for ax in (left, right):
    ax.set_xlabel("@@l_x_p@@")
plt.tight_layout()
plt.show()
'''

CODE_WALK = '''
N_DAYS = 250  # @@c_ndays@@
START_PRICE = 100.0  # @@c_start_price@@
ALPHA_PRICE = 0.2  # @@c_alpha_price@@
THRESHOLD = 0.5  # @@c_threshold@@


def random_changes(seed):
    """@@d_random@@"""
    return np.random.default_rng(seed).normal(0.0, 1.0, N_DAYS)  # @@c_normal@@


def count_surprises(changes):
    """@@d_count@@"""
    errors = [error for _, error in learn_expectation(changes, ALPHA_PRICE)]
    positive = sum(1 for e in errors if e > THRESHOLD)  # @@c_sum_if@@
    negative = sum(1 for e in errors if e < -THRESHOLD)
    return positive, negative, errors


random_walk = random_changes(SEED)
steady = np.full(N_DAYS, 0.8)  # @@c_full@@

for name, changes in [("@@l_random@@", random_walk), ("@@l_steady@@", steady)]:
    positive, negative, _ = count_surprises(changes)
    print(f"{name:<22} @@l_pos@@ {positive:>3}   @@l_neg@@ {negative:>3}")

green_days = int((random_walk > 0).sum())  # @@c_green@@
print()
print(f"@@l_green@@ {green_days} @@l_of@@ {N_DAYS}")
correlation = np.corrcoef(random_walk[:-1], random_walk[1:])[0, 1]  # @@c_corr@@
print(f"@@l_corr@@ {correlation:+.2f}")
'''

CODE_SEEDS = '''
for seed in range(1, 6):  # @@c_seeds@@
    positive, negative, _ = count_surprises(random_changes(seed))
    print(f"seed {seed}: @@l_pos@@ {positive:>3}   @@l_neg@@ {negative:>3}")
'''

CODE_WALK_PLOT = '''
fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharex=True)
for column, (name, changes) in enumerate([("@@l_random@@", random_walk), ("@@l_steady@@", steady)]):
    prices = START_PRICE + np.cumsum(changes)  # @@c_cumsum@@
    _, _, errors = count_surprises(changes)
    axes[0, column].plot(prices, color="tab:blue")
    axes[0, column].set_title(name + " (@@l_invented@@)", fontsize=10)
    axes[1, column].bar(range(N_DAYS), errors, color=["tab:green" if e >= 0 else "tab:red" for e in errors])
    axes[1, column].set_xlabel("@@l_x_day@@")
    axes[1, column].set_ylim(-3, 3)  # @@c_ylim@@
axes[0, 0].set_ylabel("@@l_y_price@@")
axes[1, 0].set_ylabel("@@l_y_error@@")
plt.tight_layout()
plt.show()
'''


def fill(template, L):
    """Replace every @@key@@ with L[key]; fail loudly if a key is missing."""
    def sub(m):
        return L[m.group(1)]
    return re.sub(r"@@([A-Za-z0-9_]+)@@", sub, template)


def run_cells(nb):
    """Execute every code cell in one shared namespace and store stdout and figures as outputs."""
    ns = {"__name__": "__main__"}
    count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        count += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout",
                         "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"], cell["execution_count"] = outs, count
        print(f"--- cell {count}")
        print(buf.getvalue())


def build(L, out_path):
    """Assemble the notebook from the localised strings L, execute it, write it to out_path."""
    def M(key):
        return md(fill(L[key], L))

    def C(template):
        return code(fill(template, L))

    cells = [
        M("md_intro"), M("md_s0"), C(CODE_SETUP),
        M("md_s1"), C(CODE_PE), M("md_s1b"), C(CODE_PE2), M("md_s1c"), C(CODE_ALPHA), M("md_s1d"),
        M("md_s2"), C(CODE_TD), M("md_s2b"),
        M("md_s3"), C(CODE_VAR), M("md_s3b"), C(CODE_SIM), M("md_s3c"),
        M("md_s4"), C(CODE_WALK), M("md_s4b"), C(CODE_SEEDS), C(CODE_WALK_PLOT), M("md_s4c"),
        M("md_end"),
    ]
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    nb = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": L["lang"],
        },
        "cells": cells,
    }
    run_cells(nb)
    printed = "".join("".join(o.get("text", [])) for c in cells if c["cell_type"] == "code" for o in c["outputs"])
    for needle in L["check"]:
        assert needle in printed, f"quoted value not in outputs: {needle}"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out_path)
