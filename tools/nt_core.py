"""Shared machinery for the 'time in crypto networks' lab notebooks (all five languages).

The code cells are identical in every language (so the numbers are identical too); only the comments,
docstrings, print labels and markdown change. Each builder (build_network_time*.py) provides a dictionary
of strings L and calls build(L, out_path). The builder runs every code cell itself (no Jupyter needed)
and stores the outputs in the .ipynb.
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

UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-network-time"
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
SECONDS_PER_HOUR = 3600  # @@c_sph@@
SECONDS_PER_DAY = 24 * SECONDS_PER_HOUR  # 86400
PPM = 1e-6  # @@c_ppm@@
'''

CODE_DRIFT = '''
N_CLOCKS = 5  # @@c_nclocks@@

def clock_reading(true_time, offset, drift_ppm):
    """@@d_clock_reading@@"""
    # @@c_clock_reading@@
    return true_time * (1 + drift_ppm * PPM) + offset

rng = np.random.default_rng(SEED + 1)  # @@c_rng@@
offsets = rng.uniform(-0.5, 0.5, N_CLOCKS)      # @@c_offsets@@
drifts_ppm = rng.uniform(-50, 50, N_CLOCKS)     # @@c_drifts@@

# @@c_time_axis@@
STEPS_PER_HOUR = 4
true_time = np.linspace(0, SECONDS_PER_DAY, 24 * STEPS_PER_HOUR + 1)

# @@c_errors@@
errors = np.array([clock_reading(true_time, o, d) - true_time for o, d in zip(offsets, drifts_ppm)])
# @@c_spread@@
spread = errors.max(axis=0) - errors.min(axis=0)

for i in range(N_CLOCKS):
    print(f"@@l_clock@@ {i + 1}: @@l_offset@@ {offsets[i]:+.3f} s, @@l_drift@@ {drifts_ppm[i]:+.1f} ppm")
print()
for hour in (0, 6, 12, 18, 24):
    print(f"@@l_after@@ {hour:2d} @@l_hours@@: @@l_spread@@ {spread[hour * STEPS_PER_HOUR]:.2f} s")

fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
for i in range(N_CLOCKS):
    left.plot(true_time / SECONDS_PER_HOUR, errors[i], label=f"@@l_clock@@ {i + 1}")
left.set_xlabel("@@l_x_hours@@")
left.set_ylabel("@@l_y_error@@")
left.set_title("@@l_t_errors@@")
left.legend(fontsize=8)
right.plot(true_time / SECONDS_PER_HOUR, spread, color="black")
right.set_xlabel("@@l_x_hours@@")
right.set_ylabel("@@l_y_spread@@")
right.set_title("@@l_t_spread@@")
plt.tight_layout()
plt.show()
'''

CODE_DRIFT2 = '''
# @@c_perday@@
for ppm in (1, 50):
    print(f"{ppm:2d} ppm -> {ppm * PPM * SECONDS_PER_DAY:.4f} @@l_s_per_day@@")

THRESHOLD = 3.0  # @@c_threshold@@
over = spread > THRESHOLD  # @@c_over@@
if over.any():
    first = int(np.argmax(over))  # @@c_argmax@@
    print(f"@@l_over_1@@ {THRESHOLD:.0f} s @@l_over_2@@ {true_time[first] / SECONDS_PER_HOUR:.2f} @@l_hours@@.")
else:
    print(f"@@l_never@@ {THRESHOLD:.0f} s.")
'''

CODE_NTP = '''
TRUE_OFFSET = 0.250        # @@c_true_offset@@
MIN_DELAY, MAX_DELAY = 0.010, 0.150  # @@c_delays@@
SERVER_PROCESSING = 0.002  # @@c_processing@@
CLIENT_START = 1000.0      # @@c_start@@

def exchange(rng, true_offset, extra_back_delay=0.0):
    """@@d_exchange@@"""
    out_delay = rng.uniform(MIN_DELAY, MAX_DELAY)    # @@c_out@@
    back_delay = rng.uniform(MIN_DELAY, MAX_DELAY) + extra_back_delay   # @@c_back@@
    t1 = CLIENT_START                                # @@c_t1@@
    t2 = t1 + out_delay + true_offset                # @@c_t2@@
    t3 = t2 + SERVER_PROCESSING                      # @@c_t3@@
    t4 = t1 + out_delay + SERVER_PROCESSING + back_delay  # @@c_t4@@
    return t1, t2, t3, t4

def estimate(t1, t2, t3, t4):
    """@@d_estimate@@"""
    offset = ((t2 - t1) + (t3 - t4)) / 2   # @@c_offset_formula@@
    delay = (t4 - t1) - (t3 - t2)          # @@c_delay_formula@@
    return offset, delay

rng = np.random.default_rng(SEED + 2)
N_EXCHANGES = 200  # @@c_nex@@
ROWS_SHOWN = 5     # @@c_rows@@
results = []  # @@c_results@@
for _ in range(N_EXCHANGES):
    est_offset, est_delay = estimate(*exchange(rng, TRUE_OFFSET))
    results.append((est_offset, est_delay))
estimates = np.array([r[0] for r in results])  # @@c_estimates@@
delays = np.array([r[1] for r in results])
error = estimates - TRUE_OFFSET                # @@c_error@@

print("@@l_header_ntp@@")
for i in range(ROWS_SHOWN):
    print(f"{i + 1:2d}   {estimates[i]:+.3f}    {delays[i]:.3f}     {error[i] * 1000:+7.1f}")
print()
# @@c_bound@@
print("@@l_bound@@", bool(np.all(np.abs(error) <= delays / 2 + 1e-12)))  # @@c_tol@@
best = int(np.argmin(delays))  # @@c_argmin@@
print(f"@@l_mean@@ {abs(error.mean()) * 1000:.1f} ms")
print(f"@@l_single@@ {abs(error[0]) * 1000:.1f} ms")
print(f"@@l_best@@ {delays[best] * 1000:.0f} ms): {abs(error[best]) * 1000:.1f} ms")
print(f"@@l_worst@@ {abs(error).max() * 1000:.1f} ms")

plt.figure(figsize=(6.5, 4.2))
plt.scatter(delays * 1000, error * 1000, s=12)
grid = np.linspace(delays.min(), delays.max(), 50)  # @@c_grid@@
plt.plot(grid * 1000, grid * 500, color="red", label="± delay / 2")  # @@c_envelope@@
plt.plot(grid * 1000, -grid * 500, color="red")
plt.xlabel("@@l_x_delay@@")
plt.ylabel("@@l_y_error_ms@@")
plt.title("@@l_t_ntp@@")
plt.legend()
plt.tight_layout()
plt.show()
'''

CODE_NTP2 = '''
EXTRA_BACK_DELAY = 0.080  # @@c_extra@@
rng = np.random.default_rng(SEED + 5)
biased = [estimate(*exchange(rng, TRUE_OFFSET, EXTRA_BACK_DELAY)) for _ in range(N_EXCHANGES)]  # @@c_biased@@
biased_error = np.array([b[0] for b in biased]) - TRUE_OFFSET
biased_delays = np.array([b[1] for b in biased])
best = int(np.argmin(biased_delays))
print(f"@@l_b_expected@@ {-EXTRA_BACK_DELAY / 2 * 1000:+.1f} ms")  # @@c_expected@@
print(f"@@l_b_mean@@ {biased_error.mean() * 1000:+.1f} ms")
print(f"@@l_b_best@@ {biased_error[best] * 1000:+.1f} ms")
'''

CODE_MEDIAN = '''
N_NODES = 7              # @@c_nnodes@@
TRUE_EVENT_TIME = 1000.0 # @@c_event_time@@
NOISE = 0.050            # @@c_noise@@
LIE = 3600.0             # @@c_lie@@

rng = np.random.default_rng(SEED + 3)
honest_noise = rng.normal(0, NOISE, N_NODES)  # @@c_honest_noise@@

print("@@l_header_median@@")
mean_errors, median_errors = [], []
for faulty in range(N_NODES):  # @@c_faultrange@@
    reported = TRUE_EVENT_TIME + honest_noise   # @@c_reported@@
    reported[:faulty] += LIE                    # @@c_faulty@@
    mean_err = reported.mean() - TRUE_EVENT_TIME
    median_err = np.median(reported) - TRUE_EVENT_TIME  # @@c_median@@
    mean_errors.append(mean_err)
    median_errors.append(median_err)
    print(f"   {faulty}         {mean_err:10.3f}      {median_err:10.3f}")

plt.figure(figsize=(6.5, 4.2))
plt.semilogy(range(N_NODES), np.abs(mean_errors), "o-", label="@@l_mean_name@@")  # @@c_semilogy@@
plt.semilogy(range(N_NODES), np.abs(median_errors), "s-", label="@@l_median_name@@")
plt.axvline(N_NODES / 2, color="grey", linestyle="--")  # @@c_half@@
plt.xlabel("@@l_x_faulty@@")
plt.ylabel("@@l_y_abs_error@@")
plt.title("@@l_t_median@@")
plt.legend()
plt.tight_layout()
plt.show()
'''

CODE_MTP = '''
BLOCK_INTERVAL = 600     # @@c_interval@@
MTP_WINDOW = 11          # @@c_window@@
N_BLOCKS = 30            # @@c_nblocks@@
TWO_HOURS = 7200         # @@c_two_hours@@
BLOCK_NOISE = 120        # @@c_noise_block@@
MAX_BAD = 6              # @@c_maxbad@@

def median_time_past(timestamps):
    """@@d_mtp@@"""
    return float(np.median(timestamps[-MTP_WINDOW:]))  # @@c_mtp@@

rng = np.random.default_rng(SEED + 4)
# @@c_chain@@
clean = [i * BLOCK_INTERVAL + int(rng.integers(-BLOCK_NOISE, BLOCK_NOISE + 1)) for i in range(N_BLOCKS)]
clean_mtp = median_time_past(clean)
print(f"@@l_clean_mtp@@ {clean_mtp:.0f}")
print()

print("@@l_header_mtp@@")
window_start = N_BLOCKS - MTP_WINDOW  # @@c_wstart@@
honest_window = clean[window_start:]
for bad in range(MAX_BAD + 1):
    chain = list(clean)  # @@c_copy@@
    for j in range(bad):
        chain[window_start + j] += TWO_HOURS  # @@c_bad@@
    mtp = median_time_past(chain)
    # @@c_inside@@
    inside = min(honest_window) <= mtp <= max(honest_window)
    print(f"   {bad}      {mtp:7.0f}     {mtp - clean_mtp:+7.0f}        {inside}")

print()
for candidate in (clean_mtp - 1, clean_mtp, clean_mtp + 1):
    print(f"@@l_candidate@@ {candidate:.0f}: {candidate > clean_mtp}")  # @@c_strict@@
'''

CODE_LAMPORT = '''
PROCESSES = [@@l_procs@@]  # @@c_procs@@

# @@c_events@@
EVENTS = [
    ("a", 0, "local", None), ("b", 0, "send", "m1"), ("c", 1, "local", None),
    ("d", 1, "receive", "m1"), ("e", 2, "local", None), ("f", 2, "local", None),
    ("g", 1, "send", "m2"), ("h", 2, "receive", "m2"), ("i", 0, "local", None),
    ("j", 2, "send", "m3"), ("k", 0, "receive", "m3"),
]

def lamport_clocks(events, n_processes):
    """@@d_lamport@@"""
    counters = [0] * n_processes  # @@c_counters@@
    sent = {}                     # @@c_sent@@
    stamps = {}
    for label, p, kind, message in events:
        if kind == "receive":
            # @@c_rule_receive@@
            counters[p] = max(counters[p], sent[message]) + 1
        else:
            counters[p] += 1      # @@c_rule_local@@
        if kind == "send":
            sent[message] = counters[p]  # @@c_attach@@
        stamps[label] = counters[p]
    return stamps

lamport = lamport_clocks(EVENTS, len(PROCESSES))

def causal_past(events):
    """@@d_past@@"""
    past = {}       # @@c_past@@
    last_on = {}    # @@c_last_on@@
    send_of = {}    # @@c_send_of@@
    for label, p, kind, message in events:
        before = set()
        if p in last_on:  # @@c_prev@@
            before |= past[last_on[p]] | {last_on[p]}
        if kind == "receive":  # @@c_recv_link@@
            before |= past[send_of[message]] | {send_of[message]}
        if kind == "send":
            send_of[message] = label
        past[label] = before
        last_on[p] = label
    return past

past = causal_past(EVENTS)
labels = [e[0] for e in EVENTS]
causal_pairs = [(x, y) for y in labels for x in past[y]]  # @@c_causal_pairs@@
# @@c_concurrent@@
concurrent = [(x, y) for i, x in enumerate(labels) for y in labels[i + 1:] if x not in past[y] and y not in past[x]]

print("@@l_header_lamport@@")
for label, p, kind, message in EVENTS:
    print(f"   {label}      {PROCESSES[p]:6s}  {kind:8s}   {lamport[label]}")
print()
print("@@l_causal_ok@@", all(lamport[x] < lamport[y] for x, y in causal_pairs))  # @@c_all@@
print(f"@@l_n_concurrent@@ {len(concurrent)} @@l_of@@ {len(labels) * (len(labels) - 1) // 2}")
# @@c_example_conc@@
example = next((x, y) for x, y in concurrent if lamport[x] < lamport[y])
print(f"@@l_example_1@@ {example[0]} @@l_example_2@@ {example[1]} @@l_example_3@@ ({lamport[example[0]]} < {lamport[example[1]]}).")
'''

CODE_WALL = '''
WALL_OFFSETS = [0.0, -5.0, 2.0]  # @@c_wall_offsets@@
# @@c_true_time@@
true_time_of = {label: i + 1 for i, label in enumerate(labels)}
wall = {label: true_time_of[label] + WALL_OFFSETS[p] for label, p, kind, message in EVENTS}

# @@c_pairs@@
messages = [("m1", "b", "d"), ("m2", "g", "h"), ("m3", "j", "k")]
print("@@l_header_wall@@")
for name, send, receive in messages:
    flag = wall[receive] < wall[send]  # @@c_flag@@
    print(f"  {name}     {wall[send]:+6.1f}   {wall[receive]:+6.1f}     {flag!s:5}      {lamport[send]} -> {lamport[receive]}")

# @@c_total_order@@
agreed_order = sorted(labels, key=lambda e: (lamport[e], [ev[1] for ev in EVENTS if ev[0] == e][0]))
print()
print("@@l_order@@", " ".join(f"{e}({lamport[e]})" for e in agreed_order))
'''

CODE_DIAGRAM = '''
fig, ax = plt.subplots(figsize=(10, 3.4))
position = {}  # @@c_position@@
for label, p, kind, message in EVENTS:
    position[label] = (true_time_of[label], -p)
for p, name in enumerate(PROCESSES):
    ax.hlines(-p, 0.3, 11.7, color="lightgrey", zorder=0)   # @@c_lines@@
    ax.text(0.1, -p, name, ha="right", va="center")
for name, send, receive in messages:
    # @@c_arrows@@
    ax.annotate("", xy=position[receive], xytext=position[send],
                arrowprops=dict(arrowstyle="->", color="tab:red"))
for label, (x, y) in position.items():
    ax.plot(x, y, "o", color="tab:blue")
    ax.text(x, y + 0.18, f"{label}: {lamport[label]}", ha="center", fontsize=9)  # @@c_label@@
ax.set_ylim(-2.6, 0.7)
ax.set_xlabel("@@l_x_true@@")
ax.set_yticks([])
ax.set_title("@@l_t_lamport@@")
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
        M("md_s1"), C(CODE_DRIFT), M("md_s1b"), C(CODE_DRIFT2), M("md_s1c"),
        M("md_s2"), C(CODE_NTP), M("md_s2b"), C(CODE_NTP2), M("md_s2c"),
        M("md_s3"), C(CODE_MEDIAN), M("md_s3b"), C(CODE_MTP), M("md_s3c"),
        M("md_s4"), C(CODE_LAMPORT), M("md_s4b"), C(CODE_WALL), M("md_s4c"), C(CODE_DIAGRAM), M("md_s4d"),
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
    # every number quoted in the markdown is listed in L["check"]: it must appear in the executed outputs
    printed = "".join("".join(o.get("text", [])) for c in cells if c["cell_type"] == "code" for o in c["outputs"])
    for needle in L["check"]:
        assert needle in printed, f"quoted value not in outputs: {needle}"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out_path)
