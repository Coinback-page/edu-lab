"""Shared machinery for the 'Crittografia, parte 4' notebooks (Kasiski, index of coincidence, chi-square columns).

The five builders (build_kasiski.py and build_kasiski_<lang>.py) import this module. It holds:
  * the notebook plumbing (markdown/code cells, running every cell without Jupyter, writing the .ipynb);
  * the language-neutral code of the lab, as templates with <<placeholders>> that each builder fills with
    identifiers, docstrings, comments and printed words written natively in its own language.
"""
import base64
import contextlib
import io
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells, lang):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": lang,
        },
        "cells": cells,
    }


def render(template, values):
    """Fill every <<name>> of a template; a missing name is an error (so no placeholder reaches a notebook)."""
    def sub(match):
        return values[match.group(1)]
    out = re.sub(r"<<([A-Za-z0-9_]+)>>", sub, template)
    return out


def run_cells(nb, quiet=False):
    """Execute every code cell in one namespace, store stdout and figures as outputs; return the full text output."""
    ns = {"__name__": "__main__"}
    count = 0
    everything = []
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
        everything.append(buf.getvalue())
        if not quiet:
            print(f"--- cell {count}")
            print(buf.getvalue())
    return "\n".join(everything)


def finish(nb, out_path, checks):
    """Run the notebook, verify that every string quoted in the prose really appears in the outputs, write it."""
    text = run_cells(nb)
    missing = [c for c in checks if c not in text]
    if missing:
        print("MISSING IN OUTPUT:", missing)
        sys.exit(1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out_path)


def freq_literal(freq, name):
    """A Python dict literal (as source text) for a letter-frequency table."""
    items = [f'"{l}": {freq[l]:.2f}' for l in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    rows = [", ".join(items[i:i + 7]) for i in range(0, 26, 7)]
    return f"{name} = {{\n    " + ",\n    ".join(rows) + ",\n}"


# ----------------------------------------------------------------------------------------------------------------
# Code templates. <<name>> = identifier / docstring / comment / printed word supplied by the builder.
# ----------------------------------------------------------------------------------------------------------------

TOOLS = '''
import unicodedata
from collections import Counter, defaultdict

ORD_A = ord("A")  # <<c_ord_a>>
N_LETTERS = 26    # <<c_n_letters>>
GROUP = 5         # <<c_group>>

def <<f_normalize>>(<<a_text>>):
    """<<d_normalize>>"""
<<normalize_body>>

def <<f_to_num>>(<<a_letter>>):
    """<<d_to_num>>"""
    return ord(<<a_letter>>) - ORD_A

def <<f_to_letter>>(<<a_number>>):
    """<<d_to_letter>>"""
    return chr(<<a_number>> % N_LETTERS + ORD_A)  # <<c_mod>>

def <<f_encrypt>>(<<a_text>>, <<a_key>>):
    """<<d_encrypt>>"""
    result = []
    for i, <<a_letter>> in enumerate(<<a_text>>):  # <<c_enumerate>>
        <<a_shift>> = <<f_to_num>>(<<a_key>>[i % len(<<a_key>>)])  # <<c_key_cycle>>
        result.append(<<f_to_letter>>(<<f_to_num>>(<<a_letter>>) + <<a_shift>>))
    return "".join(result)

def <<f_decrypt>>(<<a_text>>, <<a_key>>):
    """<<d_decrypt>>"""
    result = []
    for i, <<a_letter>> in enumerate(<<a_text>>):
        <<a_shift>> = <<f_to_num>>(<<a_key>>[i % len(<<a_key>>)])
        result.append(<<f_to_letter>>(<<f_to_num>>(<<a_letter>>) - <<a_shift>>))  # <<c_minus>>
    return "".join(result)

def <<f_groups>>(<<a_text>>):
    """<<d_groups>>"""
    # <<c_groups>>
    return " ".join(<<a_text>>[i:i + GROUP] for i in range(0, len(<<a_text>>), GROUP))

print(<<f_encrypt>>("ABC", "BCD"), <<f_decrypt>>("BDF", "BCD"))  # <<c_smoke>>
'''

EXTREMES = '''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = <<f_to_num>>(x) + <<f_to_num>>(y)
    print(f"{x} + {y}:  {<<f_to_num>>(x)} + {<<f_to_num>>(y)} = {n},  {n} % 26 = {n % 26}  ->  {<<f_to_letter>>(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = <<f_to_num>>(x) - <<f_to_num>>(y)
    print(f"{x} - {y}:  {<<f_to_num>>(x)} - {<<f_to_num>>(y)} = {n},  {n} % 26 = {n % 26}  ->  {<<f_to_letter>>(n)}")
'''

MESSAGE = '''
<<c_source>>
<<v_text>> = """<<text>>"""

<<v_plain>> = <<f_normalize>>(<<v_text>>)
KEY = "<<key>>"                      # <<c_key>>
<<v_cipher>> = <<f_encrypt>>(<<v_plain>>, KEY)

print(len(<<v_cipher>>), "<<w_letters>>")
print(<<f_groups>>(<<v_cipher>>)[:<<preview>>], "...")
assert <<f_decrypt>>(<<v_cipher>>, KEY) == <<v_plain>>  # <<c_roundtrip>>
'''

KASISKI = '''
MIN_SEQ = 3        # <<c_min_seq>>
MAX_KEY = 12       # <<c_max_key>>
LONG_SEQ = <<long_seq>>       # <<c_long_seq>>
SHOWN = 5          # <<c_shown>>

def <<f_repeated>>(<<a_text>>, length=MIN_SEQ):
    """<<d_repeated>>"""
    positions = defaultdict(list)  # <<c_defaultdict>>
    for i in range(len(<<a_text>>) - length + 1):  # <<c_window>>
        positions[<<a_text>>[i:i + length]].append(i + 1)  # <<c_pos1>>
    return {seq: pos for seq, pos in positions.items() if len(pos) > 1}  # <<c_keep2>>

def <<f_distances>>(<<a_repeated>>):
    """<<d_distances>>"""
    result = []
    for seq, pos in <<a_repeated>>.items():
        for a in range(len(pos)):
            for b in range(a + 1, len(pos)):  # <<c_pairs>>
                result.append(pos[b] - pos[a])
    return result

def <<f_multiples>>(<<a_dists>>, longest=MAX_KEY):
    """<<d_multiples>>"""
    # <<c_multiples>>
    return {L: sum(1 for d in <<a_dists>> if d % L == 0) for L in range(2, longest + 1)}

def <<f_estimate>>(<<a_dists>>):
    """<<d_estimate>>"""
    # <<c_excess>>
    excess = {L: c - len(<<a_dists>>) / L for L, c in <<f_multiples>>(<<a_dists>>).items()}
    return max(excess, key=excess.get)  # <<c_max_key_fn>>

<<v_repeated>> = <<f_repeated>>(<<v_cipher>>)
<<v_dists>> = <<f_distances>>(<<v_repeated>>)
print(len(<<v_repeated>>), "<<w_seq3>>;", len(<<v_dists>>), "<<w_dists>>")

# <<c_long_repeats>>
<<v_long>> = <<f_repeated>>(<<v_cipher>>, LONG_SEQ)
print(len(<<v_long>>), "<<w_long_found>>")
for seq, pos in list(<<v_long>>.items())[:SHOWN]:  # <<c_list_slice>>
    print(f"{seq}: <<w_positions>> {pos}, <<w_distances>> {<<f_distances>>({seq: pos})}")  # <<c_one_seq>>
'''

KASISKI_RANK = '''
<<v_counts>> = <<f_multiples>>(<<v_dists>>)
print("<<w_header>>")
for L, c in <<v_counts>>.items():
    chance = len(<<v_dists>>) / L  # <<c_chance>>
    excess = c - chance
    print(f"{L:>2}  {c:>4}  {chance:>7.1f}  {excess:>7.1f}  " + "#" * max(0, round(excess)))  # <<c_bar>>

<<v_estimate>> = <<f_estimate>>(<<v_dists>>)
print("<<w_estimate>>", <<v_estimate>>)
'''

IC = '''
import matplotlib.pyplot as plt

def <<f_ic>>(<<a_text>>):
    """<<d_ic>>"""
    n = len(<<a_text>>)
    counts = Counter(<<a_text>>)  # <<c_counter>>
    # <<c_ic_formula>>
    return sum(c * (c - 1) for c in counts.values()) / (n * (n - 1))

def <<f_mean_ic>>(<<a_text>>, L):
    """<<d_mean_ic>>"""
    columns = [<<a_text>>[i::L] for i in range(L)]  # <<c_columns>>
    return sum(<<f_ic>>(col) for col in columns) / L

<<freq_table>>

total_freq = sum(<<v_freq>>.values())  # <<c_total_freq>>
LANG_IC = sum((f / total_freq) ** 2 for f in <<v_freq>>.values())  # <<c_lang_ic>>
RANDOM_IC = 1 / N_LETTERS  # <<c_random_ic>>
print(f"<<w_lang_ic>> {LANG_IC:.3f};  <<w_random_ic>> {RANDOM_IC:.3f}")

BAR_SCALE = 400  # <<c_bar_scale>>
lengths = list(range(1, MAX_KEY + 1))
means = [<<f_mean_ic>>(<<v_cipher>>, L) for L in lengths]
for L, m in zip(lengths, means):  # <<c_zip>>
    print(f"{L:>2}  {m:.3f}  " + "#" * round(m * BAR_SCALE))  # <<c_bar_ic>>

fig, ax = plt.subplots(figsize=(8, 3.2))
ax.bar(lengths, means, color="#444")
ax.axhline(LANG_IC, color="#c9a227", linestyle="--", label="<<w_lang_line>>")  # <<c_line>>
ax.axhline(RANDOM_IC, color="#999", linestyle=":", label="<<w_random_line>>")
ax.set_xticks(lengths)
ax.set_xlabel("<<w_x_label>>")
ax.set_ylabel("<<w_y_label>>")
ax.legend()
plt.show()

CLOSE = 0.9  # <<c_close>>
highest = max(means)  # <<c_highest>>
first_high = next(L for L, m in zip(lengths, means) if m >= CLOSE * highest)  # <<c_next>>
print("<<w_first_high>>", first_high)
'''

CHI = '''
def <<f_chi>>(<<a_column>>, <<a_shift>>):
    """<<d_chi>>"""
    n = len(<<a_column>>)
    counts = Counter(<<a_column>>)
    total = 0
    for k in range(N_LETTERS):
        plain_letter = <<f_to_letter>>(k)
        observed = counts[<<f_to_letter>>(k + <<a_shift>>)]  # <<c_observed>>
        expected = <<v_freq>>[plain_letter] / total_freq * n  # <<c_expected>>
        total += (observed - expected) ** 2 / expected  # <<c_chi_term>>
    return total

def <<f_best_shift>>(<<a_column>>):
    """<<d_best_shift>>"""
    scores = [<<f_chi>>(<<a_column>>, s) for s in range(N_LETTERS)]  # <<c_all_shifts>>
    return scores.index(min(scores)), sorted(scores)[:2]  # <<c_index_min>>

def <<f_find_key>>(<<a_text>>, L):
    """<<d_find_key>>"""
    letters = []
    for i in range(L):
        column = <<a_text>>[i::L]  # <<c_column_i>>
        shift, _ = <<f_best_shift>>(column)
        letters.append(<<f_to_letter>>(shift))
    return "".join(letters)

for i in range(<<v_estimate>>):
    column = <<v_cipher>>[i::<<v_estimate>>]
    shift, (first, second) = <<f_best_shift>>(column)
    print(f"<<w_column>> {i + 1}: {len(column)} <<w_letters>>, <<w_letter_key>> {<<f_to_letter>>(shift)}, <<w_distance_best>> {first:.1f}, <<w_distance_second>> {second:.1f}")

<<v_found>> = <<f_find_key>>(<<v_cipher>>, <<v_estimate>>)
print("<<w_found_key>>", <<v_found>>, "|", "<<w_real_key>>", KEY)
print(<<f_decrypt>>(<<v_cipher>>, <<v_found>>)[:<<read_len>>])
print("<<w_all_good>>", <<f_decrypt>>(<<v_cipher>>, <<v_found>>) == <<v_plain>>)
'''

FAIL_SHORT = '''
SHORT_LEN = 36  # <<c_short_len>>
short = <<v_cipher>>[:SHORT_LEN]
print(len(short), "<<w_letters>>:", <<f_groups>>(short))
print("<<w_rep_short>>", len(<<f_repeated>>(short)))  # <<c_rep_short>>

# <<c_tell_length>>
guess = <<f_find_key>>(short, len(KEY))
print("<<w_found_key>>", guess, "|", "<<w_real_key>>", KEY)
print("<<w_right_letters>>", sum(1 for a, b in zip(guess, KEY) if a == b), "/", len(KEY))  # <<c_right_short>>
print(<<f_decrypt>>(short, guess))
'''

FAIL_LONG = '''
<<c_long_key>>
LONG_KEY = "<<long_key>>"
print(len(LONG_KEY), "<<w_letters_key>>")

MAX_TRIED = 40  # <<c_max_tried>>

def <<f_best_ic_length>>(<<a_text>>, longest=MAX_TRIED):
    """<<d_best_ic>>"""
    # <<c_best_ic>>
    return max(range(2, longest + 1), key=lambda L: <<f_mean_ic>>(<<a_text>>, L))

for n in (150, 300, 450, len(<<v_plain>>)):  # <<c_sizes>>
    c = <<f_encrypt>>(<<v_plain>>[:n], LONG_KEY)
    dists = <<f_distances>>(<<f_repeated>>(c))
    kasiski = <<f_estimate>>(dists) if dists else "--"  # <<c_kasiski_best>>
    L = <<f_best_ic_length>>(c)
    letters = <<f_find_key>>(c, L)
    right = sum(1 for a, b in zip(letters, LONG_KEY) if a == b)  # <<c_right>>
    print(f"{n:>4} <<w_letters>> | <<w_kasiski_says>> {kasiski:>2} | <<w_ic_says>> {L:>2} | <<w_key_letters_ok>> {right}/{len(LONG_KEY)}")
'''

FAIL_LONG_SHOW = '''
c = <<f_encrypt>>(<<v_plain>>[:300], LONG_KEY)
guess = <<f_find_key>>(c, len(LONG_KEY))  # <<c_given_length>>
print(<<f_decrypt>>(c, guess)[:<<read_len>>])
print(<<v_plain>>[:<<read_len>>])
'''
