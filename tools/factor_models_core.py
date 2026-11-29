"""Shared structure for the 'dynamic factor models' lab notebooks (all languages).

The code cells are identical in every language; only comments, docstrings, printed
words and plot labels come from a per-language dict T (see build_factor_models*.py).
"""
import json
import re


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src, T):
    """Fill the @@key@@ markers of a code template with the language strings."""
    def sub(m):
        return T[m.group(1)]
    src = re.sub(r"@@(\w+)@@", sub, src)
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells, lang):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                         "language_info": {"name": "python"}, "colab": {"provenance": []}, "language": lang},
            "cells": cells}


# ---- code templates -------------------------------------------------------------------------

SETUP = '''
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

SEED = 2026        # @@c_seed@@
N_DAYS = 500       # @@c_days@@
N_COINS = 12       # @@c_coins@@
BURN_IN = 100      # @@c_burn@@
SIGMA_SPEC = 1.0   # @@c_spec@@
PHI = 0.7          # @@c_phi@@
LOAD_MIN = 0.4     # @@c_load_min@@
LOAD_MAX = 1.6     # @@c_load_max@@

def simulate_factor(phi, n_days, rng):
    """@@d_factor@@"""
    # @@k_shock@@
    shocks = rng.normal(0, np.sqrt(1 - phi ** 2), n_days + BURN_IN)
    m = np.zeros(n_days + BURN_IN)
    for t in range(1, len(m)):
        m[t] = phi * m[t - 1] + shocks[t]    # @@k_ar@@
    return m[BURN_IN:]                       # @@k_burn@@

def simulate_coins(m, loads, rng):
    """@@d_coins@@"""
    specific = rng.normal(0, SIGMA_SPEC, size=(len(m), len(loads)))   # @@k_specific@@
    # @@k_outer@@
    return np.outer(m, loads) + specific

rng = np.random.default_rng(SEED)                    # @@k_rng@@
true_loads = rng.uniform(LOAD_MIN, LOAD_MAX, N_COINS)  # @@k_loads@@
m = simulate_factor(PHI, N_DAYS, rng)
names = [f"sim{i + 1:02d}" for i in range(N_COINS)]  # @@k_names@@
returns = pd.DataFrame(simulate_coins(m, true_loads, rng), columns=names)

pd.set_option("display.max_columns", N_COINS)   # @@k_display@@
pd.set_option("display.width", 120)
print("@@p_simulated@@")
print(returns.shape, "@@p_shape@@")
print(returns.head(5).round(2))
'''

PLOT1 = '''
fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
days = np.arange(N_DAYS)
top.plot(days, m, color="tab:orange")
top.set_title("@@t_factor@@")
top.axhline(0, color="grey", linewidth=0.5)

# @@k_pick@@
strong, weak = np.argmax(true_loads), np.argmin(true_loads)
bottom.plot(days, returns[names[strong]], label=f"{names[strong]} (@@l_load@@ {true_loads[strong]:.2f})", alpha=0.8)
bottom.plot(days, returns[names[weak]], label=f"{names[weak]} (@@l_load@@ {true_loads[weak]:.2f})", alpha=0.8)
bottom.set_title("@@t_two_coins@@")
bottom.set_xlabel("@@x_day@@")
bottom.legend(loc="upper right")
plt.tight_layout()
plt.show()
'''

MEMORY = '''
def lag1_autocorr(x):
    """@@d_lag1@@"""
    # @@k_lag1@@
    return np.corrcoef(x[:-1], x[1:])[0, 1]

for phi in (0.0, 0.5, 0.9):
    factor = simulate_factor(phi, N_DAYS, np.random.default_rng(SEED))   # @@k_sameseed@@
    print(f"phi = {phi}:  @@p_memory@@ = {lag1_autocorr(factor):.2f}")

fig, axes = plt.subplots(1, 2, figsize=(9, 3), sharey=True)
for ax, phi in zip(axes, (0.0, 0.9)):               # @@k_zip@@
    ax.plot(simulate_factor(phi, 150, np.random.default_rng(SEED)), color="tab:orange")
    ax.set_title(f"phi = {phi}")
    ax.set_xlabel("@@x_day@@")
plt.tight_layout()
plt.show()
'''

CORR = '''
corr = returns.corr()    # @@k_corr@@
# @@k_offdiag@@
off_diagonal = corr.values[~np.eye(N_COINS, dtype=bool)]
print(f"@@p_mean_corr@@@@colon@@ {off_diagonal.mean():.2f}")

# @@k_nofactor@@
independent = pd.DataFrame(simulate_coins(np.zeros(N_DAYS), true_loads, np.random.default_rng(SEED)), columns=names)
independent_corr = independent.corr().values[~np.eye(N_COINS, dtype=bool)]
print(f"@@p_mean_corr_nofactor@@@@colon@@ {independent_corr.mean():.2f}")

fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
for ax, matrix, title in zip(axes, (corr.values, independent.corr().values), ("@@t_with@@", "@@t_without@@")):
    image = ax.imshow(matrix, vmin=-1, vmax=1, cmap="coolwarm")    # @@k_vminmax@@
    ax.set_title(title)
    ax.set_xticks([])
    ax.set_yticks([])
fig.colorbar(image, ax=axes, shrink=0.8, label="@@l_corr@@")
plt.show()
'''

PCA = '''
def principal_components(data):
    """@@d_pca@@"""
    z = (data - data.mean()) / data.std()           # @@k_standardise@@
    cov = np.cov(z.values, rowvar=False)            # @@k_cov@@
    values, vectors = np.linalg.eigh(cov)           # @@k_eigh@@
    order = np.argsort(values)[::-1]                # @@k_order@@
    values, vectors = values[order], vectors[:, order]
    scores = z.values @ vectors                     # @@k_scores@@
    return values / values.sum(), vectors, scores

shares, vectors, scores = principal_components(returns)
print("@@p_shares@@@@colon@@")
for i in range(3):
    print(f"  @@p_component@@ {i + 1}: {shares[i] * 100:.1f}%")

# @@k_sign@@
estimated = scores[:, 0] * np.sign(np.corrcoef(scores[:, 0], m)[0, 1])
print(f"@@p_recovered@@@@colon@@ {np.corrcoef(estimated, m)[0, 1]:.3f}")

fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.6))
left.bar(range(1, N_COINS + 1), shares * 100, color="tab:blue")
left.set_title("@@t_scree@@")
left.set_xlabel("@@x_component@@")
left.set_ylabel("@@y_share@@")
standard = lambda x: (x - x.mean()) / x.std()       # @@k_lambda@@
right.plot(standard(m), label="@@l_true@@", color="tab:orange")
right.plot(standard(estimated), label="@@l_estimated@@", color="tab:blue", linestyle="--")
right.set_xlim(0, 120)
right.set_title("@@t_compare@@")
right.set_xlabel("@@x_day@@")
right.legend()
plt.tight_layout()
plt.show()
'''

LOADS = '''
def estimate_loads(data, factor):
    """@@d_loads@@"""
    z = (factor - factor.mean()) / factor.std()    # @@k_unit@@
    # @@k_slope@@
    return np.array([np.cov(data[c], z)[0, 1] / z.var(ddof=1) for c in data.columns])

estimated_loads = estimate_loads(returns, estimated)
# @@k_scale@@
true_scaled = true_loads * m.std()
table = pd.DataFrame({"@@h_true@@": true_scaled, "@@h_estimated@@": estimated_loads}, index=names).round(2)
print(table)
print(f"@@p_corr_loads@@@@colon@@ {np.corrcoef(true_scaled, estimated_loads)[0, 1]:.3f}")

# @@k_share@@
common_share = (true_scaled ** 2) / (true_scaled ** 2 + SIGMA_SPEC ** 2)
print("@@p_most@@@@colon@@", names[int(np.argmax(common_share))], f"({common_share.max() * 100:.0f}%)")
print("@@p_least@@@@colon@@", names[int(np.argmin(common_share))], f"({common_share.min() * 100:.0f}%)")

plt.figure(figsize=(4.5, 4.5))
plt.scatter(true_scaled, estimated_loads)
limit = [0, max(true_scaled.max(), estimated_loads.max()) * 1.1]
plt.plot(limit, limit, color="grey", linestyle="--")    # @@k_diagonal@@
plt.xlabel("@@h_true@@")
plt.ylabel("@@h_estimated@@")
plt.title("@@t_loads@@")
plt.tight_layout()
plt.show()
'''

REGIMES = '''
def run_scenario(phi, load_scale, seed=SEED):
    """@@d_scenario@@"""
    rng_s = np.random.default_rng(seed)             # @@k_scen_seed@@
    loads_s = rng_s.uniform(LOAD_MIN, LOAD_MAX, N_COINS) * load_scale
    m_s = simulate_factor(phi, N_DAYS, rng_s)
    data = pd.DataFrame(simulate_coins(m_s, loads_s, rng_s), columns=names)
    corr_s = data.corr()
    shares_s, _, _ = principal_components(data)
    mean_corr = corr_s.values[~np.eye(N_COINS, dtype=bool)].mean()   # @@k_scen_mean@@
    # @@k_scen_mem@@
    return corr_s, mean_corr, shares_s[0], np.mean([lag1_autocorr(data[c].values) for c in names])

SCENARIOS = {                                   # @@k_scen@@
    "@@s_calm@@": dict(phi=0.3, load_scale=0.5),
    "@@s_stress@@": dict(phi=0.9, load_scale=1.5),
    "@@s_stress_phi@@": dict(phi=0.9, load_scale=0.5),
}
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
for ax, (label, params) in zip(axes, SCENARIOS.items()):
    corr_s, mean_corr, first_share, own_memory = run_scenario(**params)
    print(f"{label:<22} phi={params['phi']}  @@p_scale@@={params['load_scale']}  ->  "
          f"@@p_corr@@ {mean_corr:.2f} | @@p_pc1@@ {first_share * 100:.0f}% | @@p_ac@@ {own_memory:.2f}")
    image = ax.imshow(corr_s.values, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_title(label, fontsize=9)
    ax.set_xticks([])
    ax.set_yticks([])
fig.colorbar(image, ax=axes, shrink=0.8, label="@@l_corr@@")
plt.show()
'''

LAG = '''
DELAY = 2        # @@c_delay@@
PHI_LAG = 0.3    # @@c_phi_lag@@
LAG_LOAD = 1.2   # @@c_lag_load@@
MAX_LAG = 5      # @@c_max_lag@@
rng_l = np.random.default_rng(SEED + 1)         # @@k_newseed@@
m_l = simulate_factor(PHI_LAG, N_DAYS + DELAY, rng_l)
# @@k_delayed@@
late_coin = LAG_LOAD * m_l[:N_DAYS] + rng_l.normal(0, SIGMA_SPEC, N_DAYS)
factor_today = m_l[DELAY:]                      # @@k_today@@

def cross_corr(x, y, lag):
    """@@d_cross@@"""
    # @@k_shift@@
    if lag > 0:
        return np.corrcoef(x[:-lag], y[lag:])[0, 1]
    if lag < 0:
        return np.corrcoef(x[-lag:], y[:lag])[0, 1]
    return np.corrcoef(x, y)[0, 1]

lags = list(range(-MAX_LAG, MAX_LAG + 1))
values = [cross_corr(factor_today, late_coin, lag) for lag in lags]
for lag, value in zip(lags, values):
    print(f"@@p_lag@@ {lag:+d}@@colon@@ {value:+.2f}")
best = max(lags, key=lambda lag: values[lag + MAX_LAG])      # @@k_best@@
print(f"@@p_best@@@@colon@@ {best:+d}")

plt.figure(figsize=(7, 3.2))
plt.bar(lags, values, color="tab:green")
plt.axhline(0, color="grey", linewidth=0.5)
plt.xlabel("@@x_lag@@")
plt.ylabel("@@l_corr@@")
plt.title("@@t_cross@@")
plt.tight_layout()
plt.show()
'''
