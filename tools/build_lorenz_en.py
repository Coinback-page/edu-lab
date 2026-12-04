"""Build the English notebook for 'Cryptography, part 8' (the Lorenz machine and Colossus) for the edu-lab repo.

Usage: python tools/build_lorenz_en.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy replaces the clean file.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/08-lorenz-machine-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-8/?{UTM}"
ART5 = f"https://coinback.page/intl/blog/edu/cryptography-part-5/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Data for the exercises, computed here with fixed seeds (the notebook shows only the results).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 as in Tutte (impulse 1 on the left, x = cross = 1)
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


# Exercise 1: a short English word, a key of six letters, the cipher the reader must decrypt
EX1_PLAIN = "LONDON"
EX1_KEY = "KBJTZG"
EX1_CIPHER_SIGNS = [
    "".join("x" if (a ^ b) else "." for a, b in zip(to_bits(p), to_bits(k))) for p, k in zip(EX1_PLAIN, EX1_KEY)
]
EX1_CIPHER_LETTERS = "".join(INV.get(s, "?") for s in EX1_CIPHER_SIGNS)
assert "?" not in EX1_CIPHER_LETTERS, EX1_CIPHER_SIGNS

# Exercise 2: a toy tape. One "chi" wheel of EX2_P pins + noise from a slower wheel that steps only now and then
EX2_P = 17
EX2_ROWS = 14
rng = random.Random(8128)
ex2_chi = [rng.randint(0, 1) for _ in range(EX2_P)]
ex2_noise_wheel = [1 if rng.random() < 0.3 else 0 for _ in range(19)]   # 19 pins, 30% crosses
ex2_motor = [rng.randint(0, 1) for _ in range(11)]
ex2_bits, c, n, m = [], 0, 0, 0
for _ in range(EX2_P * EX2_ROWS):
    ex2_bits.append(ex2_chi[c] ^ ex2_noise_wheel[n])
    if ex2_motor[m]:
        n = (n + 1) % 19
    m = (m + 1) % 11
    c = (c + 1) % EX2_P
EX2_BITS = "".join("x" if b else "." for b in ex2_bits)
EX2_PATTERN = "".join("x" if b else "." for b in ex2_chi)


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": "en",
        },
        "cells": cells,
    }


cells = [
    md(f"""
# The Lorenz machine in Python: a Vernam cipher with wheels, and Tutte's row method

This is the lab for **[part 8 of the cryptography series]({ART})** of CoinBack Edu.
The article tells the story of the Lorenz machine (the British called it *Tunny*), of William Tutte and of Colossus, and has a puzzle to solve by hand:
**solve it there first**, its solution is not here. In this notebook you will find new exercises, with other data.

The Lorenz is the Vernam cipher of [part 5]({ART5}) with a single difference: the key is not a random tape, it is **produced by a machine** with twelve wheels. A key produced by a machine repeats, even if only after a long time, and has a structure. Tutte found it by looking at a single row of dots and crosses.

We will do six things:

1. the teleprinter's **5-bit code** and the **XOR**;
2. a small **Lorenz machine** with twelve wheels of the real sizes (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37);
3. **depth**: two almost identical messages with the same key;
4. the **row method**: finding the period of a wheel by writing the key in rows of different widths;
5. the **"1+2" count**, to see why a machine (Colossus) was needed;
6. exercises with new data.

To run a cell: click on it and press **Shift + Enter**. You can change any line, you will not break anything.
"""),
    md("""
## 1. Five bits per letter, and the XOR

A teleprinter does not send letters but **five signals**, on or off, because 5 bits make 2⁵ = 32 combinations: 26 letters and 6 special signs (space, carriage return...). On a paper tape each signal is a hole (**cross**, `x`, worth 1) or nothing (**dot**, `.`, worth 0). The five signals are called **impulses** and are numbered 1 to 5 **from the left**, as Tutte did: impulse 1 is the one on the left.

Note: modern tables of this code (ITA2) write the bits in the opposite order. Here we use Tutte's order.

Addition between signals is the **XOR**: cross with cross gives dot, dot with dot gives dot, cross with dot (or dot with cross) gives cross. It is an addition "without carry": `1 + 1 = 0`. The ciphertext is the plaintext plus the key, signal by signal. Since `(M + K) + K = M`, the **same** operation enciphers and deciphers.
"""),
    code('''
import random

N_IMPULSES = 5            # signals (impulses) for each teleprinter letter
DOT, CROSS = ".", "x"     # tape without a hole (0) and with a hole (1), as on the Bletchley sheets

# The 5-bit code (ITA2) in Tutte's order: impulse 1 on the left. The space between words is written "9".
TABLE = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# The other five 5-bit signs (carriage return, line feed, figures/letters shift, all dots) are service signs.
# Here we give them convenient names so that we can print any enciphered key.
SERVICE_SIGNS = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
SIGN_TO_LETTER = {sign: letter for letter, sign in TABLE.items()}
SIGN_TO_LETTER.update(SERVICE_SIGNS)
assert len(SIGN_TO_LETTER) == 2 ** N_IMPULSES      # all 32 combinations have a name
LETTER_TO_SIGN = {letter: sign for sign, letter in SIGN_TO_LETTER.items()}   # the opposite direction

def to_bits(text):
    """Turn a text (capital letters and 9 for the space) into a list of groups of 5 bits."""
    return [[1 if c == CROSS else 0 for c in LETTER_TO_SIGN[letter]] for letter in text]

def to_text(groups):
    """The opposite of to_bits: from groups of 5 bits to letters (service signs appear as 3 4 + 8 /)."""
    return "".join(SIGN_TO_LETTER["".join(CROSS if b else DOT for b in g)] for g in groups)

def xor_texts(a, b):
    """Signal-by-signal sum (XOR) of two lists of groups of 5 bits of the same length."""
    # zip pairs each group of a with the matching group of b; ^ is the XOR of two bits
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def signs(groups):
    """Write the groups of 5 bits as dots and crosses, separated by spaces (easier to read)."""
    return " ".join("".join(CROSS if b else DOT for b in g) for g in groups)

# An example with an invented word and key: each plaintext letter is added to a key letter
plaintext = "BOSTON"
key = "KMQAWZ"
ciphertext = xor_texts(to_bits(plaintext), to_bits(key))
print("plaintext :", signs(to_bits(plaintext)), "  ", plaintext)
print("key       :", signs(to_bits(key)), "  ", key)
print("ciphertext:", signs(ciphertext), "  ", to_text(ciphertext))

# Adding the same key twice gives back the plaintext
back = xor_texts(ciphertext, to_bits(key))
print("with the key again:", to_text(back))
assert to_text(back) == plaintext
'''),
    md("""
Note that the ciphertext can land on a service sign (`3`, `4`, `+`, `8`, `/`): teleprinters sent it like any other. That is why those symbols also appear in messages enciphered by the Lorenz.

If the key were random and used only once, we would be in the Vernam cipher of part 5, which cannot be broken. The Lorenz, however, derives the key from **twelve wheels** that turn: let us see how.

## 2. A small Lorenz

The machine has twelve wheels, each with a certain number of **pins** that can be raised (cross) or lowered (dot). They are all of different lengths, **coprime** (no two have a common divisor, so the full turn is very long):

- five **chi** wheels (periods 41, 31, 29, 26, 23), one per impulse, which advance one step **with every letter**;
- five **psi** wheels (periods 43, 47, 51, 53, 59), one per impulse, which advance **only sometimes**;
- two **motor** wheels (61 and 37) that decide when: the wheel of 61 advances with every letter; the wheel of 37 advances when the 61 shows a cross; the five psi wheels advance when the 37 shows a cross.

For each impulse the key bit is the **chi plus the psi** (XOR). Five key bits make one key letter, which is added to the message letter. In this notebook we choose the pins at random (with a fixed seed, to always get the same results): in the real machine they changed every day. One detail we will need: we make the psi pins with **few crosses** (15%), because Tutte noticed that the Germans set them with too many runs of three or more equal signs in a row: it is an imbalance that our model exaggerates, to make the effect visible.
"""),
    code('''
CHI_PERIODS = (41, 31, 29, 26, 23)     # pins of the five chi wheels (impulses 1..5)
PSI_PERIODS = (43, 47, 51, 53, 59)     # pins of the five psi wheels (impulses 1..5)
MOTOR_A_PERIOD = 61                    # motor wheel that turns with every letter
MOTOR_B_PERIOD = 37                    # motor wheel that commands the psi wheels
P_CROSS_CHI = 0.5                      # chi wheels have crosses and dots in equal parts
P_CROSS_PSI = 0.15                     # psi wheels have few crosses (see above)
P_CROSS_MOTOR = 0.5                    # motors too: half crosses, half dots

# The twelve wheels have pairwise coprime periods: we check it with the greatest common divisor
from math import gcd
ALL_PERIODS = CHI_PERIODS + PSI_PERIODS + (MOTOR_A_PERIOD, MOTOR_B_PERIOD)
assert len(ALL_PERIODS) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(ALL_PERIODS) for b in ALL_PERIODS[i + 1:])

def random_pins(generator, length, p_cross):
    """One wheel: list of pins, 1 (cross) with probability p_cross, 0 (dot) otherwise."""
    return [1 if generator.random() < p_cross else 0 for _ in range(length)]

def build_wheels(seed, p_cross_psi=P_CROSS_PSI):
    """Choose at random (with the given seed) the pins of all twelve wheels."""
    g = random.Random(seed)             # seeded generator: same numbers at every run
    return {
        "chi": [random_pins(g, p, P_CROSS_CHI) for p in CHI_PERIODS],
        "psi": [random_pins(g, p, p_cross_psi) for p in PSI_PERIODS],
        "motor_a": random_pins(g, MOTOR_A_PERIOD, P_CROSS_MOTOR),
        "motor_b": random_pins(g, MOTOR_B_PERIOD, P_CROSS_MOTOR),
    }

def start_positions(seed):
    """The starting positions of the twelve wheels (in the real machine they were the 'secret' part of each message)."""
    g = random.Random(seed)
    return {
        "chi": [g.randrange(p) for p in CHI_PERIODS],
        "psi": [g.randrange(p) for p in PSI_PERIODS],
        "motor_a": g.randrange(MOTOR_A_PERIOD),
        "motor_b": g.randrange(MOTOR_B_PERIOD),
    }

def key_stream(wheels, length, start=None, psi_always=False):
    """Generate `length` key letters (groups of 5 bits). With psi_always=True the psi wheels advance with every letter."""
    chi = list(start["chi"]) if start else [0] * N_IMPULSES       # position of each chi wheel
    psi = list(start["psi"]) if start else [0] * N_IMPULSES       # position of each psi wheel
    a = start["motor_a"] if start else 0                          # position of the motor of 61
    b = start["motor_b"] if start else 0                          # position of the motor of 37
    key_letters = []
    for _ in range(length):
        # the bit of each impulse is chi XOR psi, read at the current positions
        key_letters.append([wheels["chi"][i][chi[i]] ^ wheels["psi"][i][psi[i]] for i in range(N_IMPULSES)])
        # the psi wheels advance if the motor wheel of 37 shows a cross
        if psi_always or wheels["motor_b"][b]:
            psi = [(psi[i] + 1) % PSI_PERIODS[i] for i in range(N_IMPULSES)]
        # the wheel of 37 advances when the wheel of 61 shows a cross
        if wheels["motor_a"][a]:
            b = (b + 1) % MOTOR_B_PERIOD
        a = (a + 1) % MOTOR_A_PERIOD                                # the wheel of 61 always advances
        chi = [(chi[i] + 1) % CHI_PERIODS[i] for i in range(N_IMPULSES)]   # the chi wheels always advance
    return key_letters

WHEELS = build_wheels(seed=42)
START = start_positions(seed=7)
MESSAGE = "ATTACK9AT9DAWN9FROM9THE9NORTH9OF9THE9HARBOUR"
key = key_stream(WHEELS, len(MESSAGE), START)
ciphertext = to_text(xor_texts(to_bits(MESSAGE), key))
deciphered = to_text(xor_texts(to_bits(ciphertext), key_stream(WHEELS, len(MESSAGE), START)))

print("Message   :", MESSAGE)
print("Ciphertext:", ciphertext)
print("Deciphered:", deciphered)
assert deciphered == MESSAGE
'''),
    md("""
The recipient has an identical machine, with the same pins and the same starting positions: it regenerates the same key and adds it again. Whoever does not have the settings sees only meaningless letters (and a few service signs).

How many turns does it take for the key to **repeat**? For the chi wheels alone (which always advance) it is the product of the periods, and Python does the sum:
"""),
    code('''
from math import prod

CHI_CYCLE = prod(CHI_PERIODS)           # after this many letters the five chi wheels are all back at the start
PSI_CYCLE = prod(PSI_PERIODS)           # the same for the five psi wheels, if they moved with every letter
print(f"Chi: {CHI_CYCLE:,} letters before repeating")
print(f"Psi (if they always advanced): {PSI_CYCLE:,} letters")
assert CHI_CYCLE == 41 * 31 * 29 * 26 * 23
'''),
    md("""
More than 22 million letters for the chi wheels alone: for that time, and for those messages, practically a key that never repeats. Yet it was broken. The reason is in the next part.

## 3. Depth: two messages, same key

If two messages are enciphered with **the same key** (same wheel setting), they are said to be "in depth". It is the tape-reuse mistake we saw in [part 5]({ART5}): adding the two ciphertexts **makes the key disappear**, because `(M1 + K) + (M2 + K) = M1 + M2`.

Here we see it with two almost identical versions of the same report: in the second, two words change. Where the two texts are equal the sum gives "all dots" (the sign `/`).
"""),
    code('''
M1 = "FLEET9SAILS9FROM9PLYMOUTH9AT9FOUR9COURSE9SOUTH9NO9CONTACT9WITH9ENEMY"
M2 = "FLEET9SAILS9FROM9PLYMOUTH9AT9FOUR9COURSE9NORTH9NO9CONTACT9WITH9SHIPS"
assert len(M1) == len(M2)

# The same wheel setting (same key) for both: here is the mistake
depth_key = key_stream(WHEELS, len(M1), START)
C1 = xor_texts(to_bits(M1), depth_key)
C2 = xor_texts(to_bits(M2), depth_key)

total = xor_texts(C1, C2)               # = M1 + M2: the key has disappeared
print("C1 + C2 :", to_text(total))
assert total == xor_texts(to_bits(M1), to_bits(M2))
'''),
    md("""
The `/` signs are the places where the two messages coincide; the other signs reveal **where** they differ. A codebreaker now guesses a word in the first message, here `SOUTH`, and the sum gives back the corresponding word in the second. From `C1` and the word he also gets the pieces of key: it is the trick of part 5.
"""),
    code('''
POSITION = M1.index("SOUTH")            # where the word starts (he would find it by trying all positions)
GUESS = "SOUTH"
sum_piece = total[POSITION:POSITION + len(GUESS)]
# M2 = (C1 + C2) + M1: we add the guessed word to the sum
M2_piece = to_text(xor_texts(sum_piece, to_bits(GUESS)))
# the key at that point = ciphertext 1 + guessed word
key_piece = xor_texts(C1[POSITION:POSITION + len(GUESS)], to_bits(GUESS))
print("If the word in the first is", GUESS, "then in the second there is", M2_piece)
print("Piece of key recovered:", signs(key_piece))
assert M2_piece == "NORTH"
assert key_piece == depth_key[POSITION:POSITION + len(GUESS)]
'''),
    md("""
With a few pieces of key in hand one can look for the structure of the machine. In August 1941 the British had exactly this: a German operator had sent almost the same message twice, with the same setting, and from the comparison about 4,000 letters of key were obtained. The next step, Tutte's, is in the next part.

## 4. The row method: the key has a hidden period

Let us take **only impulse 1** of a long key: it is a single row of dots and crosses, `chi1 + psi1`. The bit `chi1` repeats every 41 letters (the wheel has 41 pins). The bit `psi1` moves only now and then and has few crosses. We write the row **in rows of width `w`**, one under the other: if `w` is 41 (or a multiple of it) every column always sees the same chi pin, and the columns become almost equal from top to bottom. With the wrong widths the columns are a mixture.

To measure it we count, for each width `w`, two things:

- the **agreement at distance** `w`: the fraction of positions `i` where bit `i` and bit `i + w` are equal (with a random key: 50%);
- the **majority share**: in each column we take the most frequent sign and count how many bits share it (with random columns it is about 50%, and a little more when there are few rows).
"""),
    code('''
import time

KEY_LENGTH = 4000                       # known key letters (Tutte had about 4,000)
WIDTHS = range(2, 61)                   # row widths to try
STREAM_SEED = 1                         # seed of the pins of this experiment

stream_wheels = build_wheels(STREAM_SEED)
long_key = key_stream(stream_wheels, KEY_LENGTH)
# impulse 1 = first position of each group of 5 bits: a single row of 4000 bits
impulse1 = [group[0] for group in long_key]

def agreement_at_distance(bits, d):
    """Fraction of positions i where bits[i] equals bits[i + d] (autocorrelation at offset d)."""
    equal = sum(1 for i in range(len(bits) - d) if bits[i] == bits[i + d])
    return equal / (len(bits) - d)

def majority_share(bits, w):
    """Write the bits in rows of width w; for each column count the bits equal to the most frequent sign."""
    full_rows = len(bits) // w                      # we drop the last row if incomplete
    columns = [bits[c:full_rows * w:w] for c in range(w)]    # column c: bits c, c+w, c+2w...
    # for each column, the winning sign has max(crosses, dots) bits
    equal = sum(max(sum(col), len(col) - sum(col)) for col in columns)
    return equal / (full_rows * w)

agreements = {w: agreement_at_distance(impulse1, w) for w in WIDTHS}
shares = {w: majority_share(impulse1, w) for w in WIDTHS}
best = sorted(WIDTHS, key=agreements.get, reverse=True)[:5]
print("Widths with most agreement (w, agreement, majority share):")
for w in best:
    print(f"  w={w:2d}  agreement {agreements[w]:.3f}  share {shares[w]:.3f}")
others = [agreements[w] for w in WIDTHS if w != 41]
print(f"Mean agreement over the other widths: {sum(others) / len(others):.3f}   (maximum: {max(others):.3f})")
assert best[0] == 41                    # 41 is the period of the chi wheel of impulse 1
assert agreements[41] > max(others) + 0.1   # and it stands out clearly from all the others
'''),
    code('''
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, data, title in ((axes[0], agreements, "Agreement at distance w"), (axes[1], shares, "Majority share")):
    ax.bar(list(data), list(data.values()), color=["#c8a24a" if w == 41 else "#888888" for w in data])
    ax.axhline(0.5, color="black", linewidth=0.6)
    ax.set_xlabel("row width w")
    ax.set_title(title)
    ax.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
The peak is at 41, **the** periodicity of the chi wheel of impulse 1. The key does not repeat exactly (the psi disturbs it) but "more often than chance", and that was enough for Tutte.

Let us also look at the rows, as he would have seen them: the first 8 turns of 41 signs. The columns of the chi pins, cross or dot, stay aligned:
"""),
    code('''
TUTTE_WIDTH = 41
for number in range(8):
    row = impulse1[number * TUTTE_WIDTH:(number + 1) * TUTTE_WIDTH]
    print("".join(CROSS if b else DOT for b in row))
'''),
    md("""
In Tutte's account, however, the first attempt was with rows of **575** signs (23 × 25), which showed repetitions *on the diagonal*; the diagonal suggested 574, and 574 = 2 × 7 × 41. Our program confirms it: the offset 574 is a multiple of 41 and the agreement is high, while 575 and 573 (which shift by one position at every row) are back near chance:
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    note = "multiple of 41" if d % 41 == 0 else "not a multiple of 41"
    print(f"offset {d:3d}: agreement {agreement_at_distance(impulse1, d):.3f}   ({note})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert agreement_at_distance(impulse1, 574) > agreement_at_distance(impulse1, 575) + 0.1
'''),
    md("""
So **the multiples of the period** (82, 123, 574...) work as well as the period itself, and the true period is **the smallest** that works.

A word of honesty. Our experiment works well because we chose the psi pins with few crosses (in the real machine, Tutte wrote, there were too many runs of equal pins: an imbalance that shows in the data). In exercise 3 you will see what happens with balanced psi pins.

## 5. The "1+2" count and why Colossus was needed

The row method requires a key that is **already known**. With a new message you have only the ciphertext `Z = M + chi + psi`. To remove the chi wheels you have to try all their starting positions. Tutte found a way to do it even for impulses 1 and 2 alone:

1. for the sequence of each impulse you take the **difference between neighbouring letters** (`Δ`: bit `i` plus bit `i + 1`); the differences of the psi wheels are almost always dots, because the wheel often stands still;
2. you add `Δ` of impulse 1 to `Δ` of impulse 2: ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂);
3. you try every starting position of chi wheel 1 (41) and of chi 2 (31): **41 × 31 = 1271 combinations**. For each you compute Δχ₁ + Δχ₂ and count in how many letters it coincides with ΔZ₁ + ΔZ₂. The right combination coincides a little **more** than half of the time, the others about half.

The "little" depends on text and psi. In real traffic the plaintext had many repeated signs (spaces, carriage returns, figures), so ΔM₁ + ΔM₂ is mostly dots. We reproduce this with a text **with doubled letters** (`RRAADDIIOO`, like telegrams with repeated signs for safety): it is a choice of our model, it serves to make the signal visible. Then we will try a normal text.
"""),
    code('''
import numpy as np

COUNT_LETTERS = 3000                    # length of the message to analyse
WORDS = "THE FLEET SAILS FROM PLYMOUTH WITH GOOD WEATHER AND NO ENEMY CONTACT MORNING REPORT SHIP HARBOUR WEST".split()

def random_text(seed, length, doubled):
    """An English text made of random words, `length` signs long; with doubled=True every sign is repeated."""
    g = random.Random(seed)
    text_signs = []
    while len(text_signs) < length:
        word = g.choice(WORDS) + "9"
        # in doubled mode each sign is written twice (RADIO becomes RRAADDIIOO)
        text_signs += [c for s in word for c in (s, s)] if doubled else list(word)
    return "".join(text_signs[:length])

def delta_sum(bits1, bits2):
    """ΔZ1 + ΔZ2: for each pair of neighbouring letters, (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bits1[:-1] ^ bits1[1:]) ^ (bits2[:-1] ^ bits2[1:])

def count_1_plus_2(text):
    """Encipher the text with our wheels and try all 41 x 31 positions of chi wheels 1 and 2."""
    text_key = key_stream(WHEELS, len(text))                  # the wheels start from zero in this experiment
    cipher_bits = np.array(xor_texts(to_bits(text), text_key))
    dz = delta_sum(cipher_bits[:, 0], cipher_bits[:, 1])      # ΔZ1 + ΔZ2 of the ciphertext
    chi1, chi2 = np.array(WHEELS["chi"][0]), np.array(WHEELS["chi"][1])
    positions = np.arange(len(text))
    scores = {}
    for a in range(CHI_PERIODS[0]):                           # all starting positions of chi 1
        x1 = chi1[(a + positions) % CHI_PERIODS[0]]
        for b in range(CHI_PERIODS[1]):                       # and of chi 2
            x2 = chi2[(b + positions) % CHI_PERIODS[1]]
            scores[(a, b)] = float((delta_sum(x1, x2) == dz).mean())   # fraction of coincidences
    return scores

count_start = time.perf_counter()
scores = count_1_plus_2(random_text(3, COUNT_LETTERS, doubled=True))
seconds = time.perf_counter() - count_start

COMBINATIONS = CHI_PERIODS[0] * CHI_PERIODS[1]
assert len(scores) == COMBINATIONS == 1271
ranking = sorted(scores, key=scores.get, reverse=True)
mean_score = sum(scores.values()) / COMBINATIONS
print(f"Combinations tried: {COMBINATIONS} (= 41 x 31), over {COUNT_LETTERS} letters, in {seconds:.2f} seconds")
print("Top three:", [(k, round(scores[k], 3)) for k in ranking[:3]], f"  mean: {mean_score:.3f}")
assert ranking[0] == (0, 0)             # the true position (the wheels start from zero)
assert scores[ranking[0]] > scores[ranking[1]] + 0.05
'''),
    md("""
The right position `(0, 0)` emerges among 1271. With a normal text, without doubled letters, the advantage almost vanishes (the difference on the sum of the two text Δ is about 50%), which is why the strength of the attack depended on how messages were written:
"""),
    code('''
normal_scores = count_1_plus_2(random_text(3, COUNT_LETTERS, doubled=False))
normal_ranking = sorted(normal_scores, key=normal_scores.get, reverse=True)
print("Normal text: score of the true position", round(normal_scores[(0, 0)], 3),
      "- best score", round(normal_scores[normal_ranking[0]], 3),
      "- rank of the true one:", normal_ranking.index((0, 0)) + 1)
'''),
    md("""
**Why Colossus.** We tried only the 1271 cases of the first two impulses, on a message of 3000 letters, and the computer took a fraction of a second. But with **all ten** chi and psi wheels, and the two motors, and for messages whose setting changed every day, the cases become millions, each to be counted over thousands of letters. Done by hand or with relays it was too slow: Colossus did it with **electronic tubes**, reading the ciphertext tape at 5,000 characters per second, and printed only the best scores. It was not cleverer: it was **very fast at counting**.

To give an idea of the work by hand: counting a single case over 3000 letters at one letter per second would take about 50 minutes. For 1271 cases it would be more than 44 days (calculation below).
"""),
    code('''
SECONDS_PER_LETTER_BY_HAND = 1          # assumption: one letter per second (generous)
seconds_by_hand = COMBINATIONS * COUNT_LETTERS * SECONDS_PER_LETTER_BY_HAND
print(f"By hand: {seconds_by_hand / 3600:.0f} hours, that is {seconds_by_hand / 86400:.1f} days of work without breaks")
print(f"Our program: {seconds:.2f} seconds ({seconds_by_hand / seconds:,.0f} times faster)")
assert COMBINATIONS * COUNT_LETTERS == 3_813_000
'''),
    md(f"""
## 6. Exercises

The data below are **new**: they are not those of the puzzle in the [article]({ART}).

### Exercise 1: decipher with the XOR

The enciphered message (six letters) is `{EX1_CIPHER_LETTERS}`. The key, six letters in the same code, is `{EX1_KEY}`. It is the capital of a European country. Use the functions of section 1.
"""),
    code(f'''
CIPHER_EX1 = "{EX1_CIPHER_LETTERS}"
KEY_EX1 = "{EX1_KEY}"

# Write the deciphering here (hint: xor_texts, to_bits, to_text)
my_answer = ""

print("Correct!" if my_answer == to_text(xor_texts(to_bits(CIPHER_EX1), to_bits(KEY_EX1))) else "Not yet: try again.")
'''),
    md(f"""
### Exercise 2: find the period and read the pins

A tape of **{len(EX2_BITS)} signs** produced by a toy: **one** chi wheel with a certain number of pins, plus a disturbance from a second wheel that advances only now and then, like the psi. So the columns match **almost** always, not always. With the functions of section 4 find:

a) the period (the **smallest** width at which the columns line up);
b) the pattern of the wheel's pins: for each column, the winning sign.
"""),
    code(f'''
TAPE_EX2 = "{EX2_BITS}"
bits_ex2 = [1 if c == CROSS else 0 for c in TAPE_EX2]

# Hint: compute majority_share(bits_ex2, w) and agreement_at_distance(bits_ex2, w) for w from 2 to 40
# and look at the chart, or print the rows as in section 4.
my_period = None                         # write here the width you found
my_pattern = ""                          # the pins of the wheel, for example "x...x." (x = cross, . = dot)

print("Right period!" if my_period == {EX2_P} else "Period: not yet.")
print("Right pins!" if my_pattern == "{EX2_PATTERN}" else "Pins: not yet.")
'''),
    md("""
### Exercise 3: what if the psi pins were balanced?

Repeat the experiment of section 4 with `p_cross_psi=0.5` (as many crosses as dots) and see whether the peak at 41 stays. Try several values of `STREAM_SEED` (1, 2, 3...). What do you conclude about the German mistake that Tutte exploited?
"""),
    code('''
# Exercise 3: balanced psi pins
PSI_TRIAL_P = 0.5                       # change this value (for example 0.15 or 0.5) and run again
for seed in (1, 2, 3):
    trial_wheels = build_wheels(seed, p_cross_psi=PSI_TRIAL_P)
    trial_bits = [g[0] for g in key_stream(trial_wheels, KEY_LENGTH)]
    agree = {w: agreement_at_distance(trial_bits, w) for w in WIDTHS}
    top = max(agree, key=agree.get)
    print(f"seed {seed}: width with most agreement {top}, agreement at 41 = {agree[41]:.3f}, at {top} = {agree[top]:.3f}")
'''),
    md("""
## 7. Solutions to exercises 2 and 3

**Spoiler.** Open only at the end.

<details>
<summary>Solutions (open only at the end)</summary>

Exercise 1: the city is London; with the key `KBJTZG` the deciphering is the sum, letter by letter. The cell below computes it.
Exercise 2: the cell computes period and pins from the tape and compares them with the true ones.
Exercise 3: with balanced psi pins the peak at 41 usually **disappears** or stays weak (depending on the seed). If the psi is balanced, its disturbance is as strong as the signal of the chi and at distance 41 the agreement stays close to 0.5; it is the imbalance of the psi pins (too many runs of equal signs) that leaves a residue. Tutte pointed to it as one of the two German mistakes, the other being the depth of two messages.
</details>
"""),
    code(f'''
# Solution 1
print("Exercise 1:", to_text(xor_texts(to_bits(CIPHER_EX1), to_bits(KEY_EX1))))
assert to_text(xor_texts(to_bits(CIPHER_EX1), to_bits(KEY_EX1))) == "{EX1_PLAIN}"

# Solution 2: the (smallest) width with the highest majority share, then the winning sign per column
shares_ex2 = {{w: majority_share(bits_ex2, w) for w in range(2, 41)}}
top_share = max(shares_ex2.values())
# the period is the smallest width that comes close to the maximum (multiples reach it equally)
period_ex2 = min(w for w, q in shares_ex2.items() if q >= top_share - 0.02)
columns_ex2 = [bits_ex2[c::period_ex2] for c in range(period_ex2)]
pattern_ex2 = "".join(CROSS if 2 * sum(col) > len(col) else DOT for col in columns_ex2)
print("Exercise 2: period", period_ex2, "pins", pattern_ex2)
assert period_ex2 == {EX2_P}
assert pattern_ex2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Going further

- The story of the Lorenz, of Tutte and of Colossus, and the puzzle to solve by hand are in the **[article of part 8]({ART})**.
- To review: **[part 5]({ART5})** (the Vernam cipher and the reuse of the key).
- All the episodes of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. The periods of the twelve wheels and the movement rules are those of the Lorenz SZ42 described by Tutte; the pins and the messages of this notebook are invented and chosen to make the effects visible.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=600", str(copy)]
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print("execution OK")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
