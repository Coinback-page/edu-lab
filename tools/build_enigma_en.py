"""Build the English notebook for 'Cryptography, part 7' (the Enigma machine) for the edu-lab repo.

Usage: python tools/build_enigma_en.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to
check that every cell and every assert runs; with --keep-outputs the executed copy replaces the clean file.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/07-enigma-machine-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-7/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

# Exercise 2 (filled in from the verified search; the notebook asserts it again when it runs)
ES2_CIPHER = "ETYDEERZVPRESSHDMMJNEKBITTGJJGEHBWA"
ES2_CRIB = "NOENEMYSIGHTED"
ES2_ROTORS = ("III", "I", "V")
ES2_RINGS = "UYX"
ES2_POS = "PGR"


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


def groups_of_five(text):
    return " ".join(text[i:i + 5] for i in range(0, len(text), 5))


cells = [
    md(f"""
# The Enigma machine in Python: turning the rotors and exploiting its flaw

This is the lab for **[part 7 of the cryptography series]({ART})** of CoinBack Edu.
The article has the history of rotor machines, of Enigma and of the codebreakers who read it, and the puzzle to solve by hand:
**solve it there first**, its solution is not here. In this notebook you will find new exercises instead, with other messages and other keys.

The idea of Enigma is that the substitution alphabet **changes with every letter**, so the letter frequencies flatten out (parts 3 and 4 showed how to break a cipher that keeps them). But the machine has a built-in flaw: **a letter is never enciphered as itself**. The codebreakers' work was based on this.

We will do four things:

1. build a small Enigma I (rotors, reflector, rings, plugs, rotor stepping) and check it against known results;
2. run experiments: one key pressed many times, enciphering and deciphering with the same machine, counting letters;
3. write the search for the **probable word** (also called a *crib*) and use it on a new message;
4. (optional) try all 17,576 starting positions of the rotors and see how long a computer takes.

To run a cell: click it and press **Shift + Enter**. You can change any line, you will not break anything.
"""),
    md("""
## 1. The parts of the machine

Enigma I (the version used by the German army) has:

- a **keyboard** and a **plugboard** (*Steckerbrett*), which swaps some letters in pairs before and after the rotors;
- **three rotors** chosen from five (I, II, III, IV, V). Each rotor is a disc with 26 contacts on the front and 26 on the back, joined by wires in a scrambled order: it is a fixed substitution of the 26 letters;
- a **reflector** (here model B), which sends the current back through the same three rotors, by a different route. It joins the letters **in pairs**;
- the **ring** of each rotor, which shifts the wiring relative to the printed letters, and the **starting position** seen in the three small windows.

Each rotor has a **notch**: when it passes the notch letter it moves the rotor on its left forward by one. The wirings are the historical ones, and they are public: security lay in the key of the day (order of the rotors, rings, positions, plugs), not in the secrecy of the machine.

Let us start with the data. To avoid "magic" numbers in the code we give names to the constants: `ORD_A` is the numeric code of the letter A, `N_LETTERS` the number of letters in the alphabet.
"""),
    code('''
import unicodedata

ORD_A = ord("A")      # numeric code of "A": subtracting it turns A into 0, B into 1, ... Z into 25
N_LETTERS = 26        # letters of the alphabet used by Enigma (no accents, no spaces)
N_ROTORS = 3          # rotors in the machine: left, middle, right
LEFT, MIDDLE, RIGHT = 0, 1, 2   # indexes of the three rotors in the lists

# Historical wirings of rotors I-V of Enigma I: the letter at position k is where the k-th letter ends up
WIRINGS = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Window letter at which the rotor makes the one on its left step
NOTCHES = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Reflector B: 13 pairs of letters, a letter is always joined to a different one
REFLECTOR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# For the way back of the current we need the wiring in reverse: at which position a given letter sits
INVERSE_WIRINGS = {
    name: [wiring.index(chr(ORD_A + k)) for k in range(N_LETTERS)]
    for name, wiring in WIRINGS.items()
}

def normalize(text):
    """Only capital letters A-Z: no accents, spaces or punctuation (as was done in reality)."""
    # NFD splits a letter from its accent ("é" becomes "e" + accent)...
    decomposed = unicodedata.normalize("NFD", text)
    # ...so keeping only the letters between A and Z drops the accent along with spaces and punctuation
    return "".join(c for c in decomposed.upper() if "A" <= c <= "Z")

def in_groups(text, size=5):
    """Write the text in groups of five letters, as in radio messages."""
    # range with step `size` jumps five by five: each jump is the start of a group
    return " ".join(text[i:i + size] for i in range(0, len(text), size))

print("Available rotors:", ", ".join(WIRINGS))
print("Reflector B joins A with", REFLECTOR_B[0], "and", REFLECTOR_B[0], "with", REFLECTOR_B[ord(REFLECTOR_B[0]) - ORD_A])
'''),
    md("""
## 2. The stepping of the rotors

Before enciphering **every** letter the rotors move. The rule is like a car's odometer, with a quirk:

- the **right** rotor always moves;
- the **middle** one moves if the right one is leaving its notch, **or** if it is itself on its own notch;
- the **left** one moves only if the middle one is on its own notch.

The last condition leads to **double stepping**: when the middle rotor reaches the notch, at the next key it drags the left one along and **moves together with it**, so the middle rotor moves on two consecutive keys. It is a mechanical flaw, but the historical machine had it, and if we do not reproduce it we do not get the same ciphertexts.
"""),
    code('''
def step(positions, rotors):
    """Advance the rotors by one step and return the new positions (lists of three numbers 0-25)."""
    left, middle, right = positions
    # numbers of the notches of the middle and right rotors (A = 0, ..., Z = 25)
    middle_notch = ord(NOTCHES[rotors[MIDDLE]]) - ORD_A
    right_notch = ord(NOTCHES[rotors[RIGHT]]) - ORD_A
    middle_on_notch = (middle == middle_notch)
    # the middle rotor moves if the right one drags it or if it is itself on the notch (double stepping)
    middle_moves = (right == right_notch) or middle_on_notch
    # the left rotor is dragged only by a middle rotor that sits on the notch
    left_moves = middle_on_notch
    return [
        (left + left_moves) % N_LETTERS,
        (middle + middle_moves) % N_LETTERS,
        (right + 1) % N_LETTERS,              # the right rotor always moves
    ]

def windows(positions):
    """Turn [0, 3, 14] into the text of the three small windows: 'ADO'."""
    return "".join(chr(ORD_A + p) for p in positions)

def numbers(letters):
    """Turn 'ADO' into the list [0, 3, 14]."""
    return [ord(c) - ORD_A for c in letters]
'''),
    md("""
## 3. The signal path and the `enigma` function

For each letter:

1. the rotors step;
2. the letter goes through the plugboard (if it is connected, it is swapped);
3. it crosses the three rotors from right to left;
4. it enters the reflector, which changes it into another one;
5. it goes back through the three rotors from left to right, by the reverse route;
6. it goes through the plugboard again and the lamp lights up.

The ring shifts the wiring relative to the letter shown in the window: if a rotor is at position `p` with ring `a`, the wiring is rotated by `p - a`. You can see it in the `through_rotor` function.
"""),
    code('''
def through_rotor(letter, rotor, position, ring, forward):
    """Send a number 0-25 through a rotor, on the way out (towards the reflector) or on the way back."""
    shift = position - ring     # by how much the wiring is rotated relative to the fixed entry
    # we enter the wiring with the shifted letter...
    entry = (letter + shift) % N_LETTERS
    if forward:
        exit_ = ord(WIRINGS[rotor][entry]) - ORD_A       # on the way out we read the wiring
    else:
        exit_ = INVERSE_WIRINGS[rotor][entry]            # on the way back we read the wiring in reverse
    # ...and we remove the shift at the exit
    return (exit_ - shift) % N_LETTERS

def plug_table(plugs):
    """From 'OZ XA PU' to a dictionary of swaps {'O':'Z', 'Z':'O', ...}; unconnected letters stay themselves."""
    swaps = {}
    for pair in plugs.split():       # split() separates the pairs written with spaces
        a, b = pair
        swaps[a], swaps[b] = b, a    # the swap works in both directions
    return swaps

def enigma(text, rotors, rings, positions, plugs=""):
    """Encipher (or decipher: it is the same operation) a text with an Enigma I.

    rotors:    order from left to right, for example ("I", "II", "III")
    rings:     ring letters from left to right, for example "AAA"
    positions: starting letters of the windows, for example "AAA"
    plugs:     pairs of swapped letters, for example "AB CD EF"
    """
    swaps = plug_table(plugs)
    ring_numbers = numbers(rings)         # the rings as numbers 0-25
    pos = numbers(positions)              # the current positions as numbers 0-25
    result = []
    for letter in normalize(text):
        pos = step(pos, rotors)                          # 1. first the rotors step, then the current flows
        letter = swaps.get(letter, letter)               # 2. plugboard (on the way out)
        n = ord(letter) - ORD_A
        for i in (RIGHT, MIDDLE, LEFT):                  # 3. way out: from right to left
            n = through_rotor(n, rotors[i], pos[i], ring_numbers[i], forward=True)
        n = ord(REFLECTOR_B[n]) - ORD_A                  # 4. reflector
        for i in (LEFT, MIDDLE, RIGHT):                  # 5. way back: from left to right
            n = through_rotor(n, rotors[i], pos[i], ring_numbers[i], forward=False)
        letter = chr(ORD_A + n)
        result.append(swaps.get(letter, letter))         # 6. plugboard (on the way back)
    return "".join(result)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Let us check that it really is Enigma

It is not enough that it "works": a machine wrong by a single wire gives texts different from the original. We compare with published results, treated as **tests**: if even one does not match, `assert` stops the cell with an error.

- with rotors I-II-III, rings `AAA`, position `AAA`, five presses of the key A give `BDZGO`;
- with rings `BBB` they give `EWTYX`;
- the sequence of the windows (rotors III-II-I, starting from `ADO`) shows the double stepping: `ADP ADQ AER BFS BFT BFU`. Note the jump from `ADQ` to `AER`, and then from `AER` to `BFS`, where the middle rotor moves twice in a row.
"""),
    code('''
# Tests 1 and 2: the two known results, with rings AAA and BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Test 3: the sequence of the windows with double stepping
test_rotors = ("III", "II", "I")             # left III, middle II, right I
pos = numbers("ADO")                          # we start from ADO and press six keys
sequence = []
for _ in range(6):
    pos = step(pos, test_rotors)              # one key = one step
    sequence.append(windows(pos))
print("Windows:", " ".join(sequence))
assert sequence == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("All tests passed.")
'''),
    md("""
## 4. Experiments

### 4.1 The same key pressed many times

In a simple substitution (Caesar, part 1) the same letter always gives the same letter. Here it does not: at every press the alphabet changes. Let us press the key `A` 10,000 times and count what lights up.
"""),
    code('''
from collections import Counter

PRESSES = 10_000                  # how many times we press the same key
key = dict(rotors=("II", "I", "V"), rings="FQM", positions="DKT", plugs="AB CD")

# same key "A" repeated: "A" * PRESSES is a string of PRESSES letters A
outputs = enigma("A" * PRESSES, **key)
count = Counter(outputs)          # how many times each letter came out

print("Different letters that came out:", len(count))
print("How many times A came out:", count["A"])
print("Least frequent / most frequent:", min(count.values()), "/", max(count.values()))
print("If they were all equal there would be about", PRESSES // (N_LETTERS - 1), "each (the other 25 letters)")
assert count["A"] == 0            # A never comes out: a letter is not enciphered as itself
'''),
    code('''
import matplotlib.pyplot as plt

# a histogram with the 26 letters: the bar of A has height zero, the others are almost all at the same height
letters = [chr(ORD_A + k) for k in range(N_LETTERS)]
plt.figure(figsize=(9, 3))
plt.bar(letters, [count[c] for c in letters], color="#888")
plt.title(f"What lights up when the key A is pressed {PRESSES} times")
plt.ylabel("times")
plt.show()
'''),
    md("""
The other 25 letters come out with almost equal frequencies: **the frequencies are flattened**, and frequency analysis (parts 1, 3 and 4) is no use here. But one bar is at zero: the `A`.

### 4.2 Enciphering and deciphering: the same machine

The reflector makes the machine **reciprocal**: if with a given setting the letter `X` becomes `Y`, with the same setting `Y` becomes `X`. So to decipher it is enough to put the same settings back and type the ciphertext.
"""),
    code('''
message = "Morning report: all quiet, no movement seen"
key = dict(rotors=("V", "III", "II"), rings="KAW", positions="MEZ", plugs="AF BG CS DX EK")

ciphertext = enigma(message, **key)
deciphered = enigma(ciphertext, **key)           # same machine, same key, we type the ciphertext

print("Message:   ", in_groups(normalize(message)))
print("Ciphertext:", in_groups(ciphertext))
print("Deciphered:", in_groups(deciphered))
assert deciphered == normalize(message)          # we get the message back
'''),
    md("""
### 4.3 Never itself, on 10,000 random letters

To be sure it is not a coincidence of that key: we pick **random keys** (order of the rotors, rings, positions and 10 plugs) and random letters, and count how many times the enciphered letter coincides with the starting one. The generator has a fixed seed, so the result is always the same.
"""),
    code('''
import random

generator = random.Random(2026)     # fixed seed: same random numbers at every run
N_PLUGS = 10                        # the German instructions provided for 10 cables

def random_key():
    """A random Enigma I key: rotors, rings, positions and 10 plugs."""
    alphabet = [chr(ORD_A + k) for k in range(N_LETTERS)]
    shuffled = alphabet[:]
    generator.shuffle(shuffled)     # alphabet in random order: we will use it to form the pairs
    # we take the first 20 letters (10 pairs) of the shuffled deck
    pairs = [shuffled[2 * k] + shuffled[2 * k + 1] for k in range(N_PLUGS)]
    return dict(
        rotors=tuple(generator.sample(list(WIRINGS), N_ROTORS)),       # 3 rotors out of 5, in order
        rings="".join(generator.choice(alphabet) for _ in range(N_ROTORS)),
        positions="".join(generator.choice(alphabet) for _ in range(N_ROTORS)),
        plugs=" ".join(pairs),
    )

TOTAL_LETTERS = 10_000
PIECES = 100                        # 100 different keys with 100 letters each
coincidences = 0
for _ in range(PIECES):
    key = random_key()
    # text of 100 random letters (join glues together the letters picked one by one)
    text = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(TOTAL_LETTERS // PIECES))
    ciphertext = enigma(text, **key)
    # zip puts plain letter and enciphered letter side by side: we count the cases where they are equal
    coincidences += sum(1 for plain, enciphered in zip(text, ciphertext) if plain == enciphered)

print(f"Letters enciphered: {TOTAL_LETTERS}; letters enciphered as themselves: {coincidences}")
print(f"With a random cipher about {TOTAL_LETTERS // N_LETTERS} would have come out")
assert coincidences == 0
'''),
    md("""
Zero out of 10,000, against the roughly 385 we would expect if the machine chose at random. It is not luck: in the reflector and in the plugboard the letters are joined **in pairs** (A with Y, B with R...), and a letter cannot be joined to itself. At every key, the whole machine is a set of 13 swaps between different letters.

### Exercise 1: the plugs do not change the rule

The result above was with plugs. Does it also work **without** them (like the Italian navy's machine, which had no plugboard) and with **13** plugs (the maximum: they join all 26 letters)? Write two tests in which you change `plugs` and count the coincidences.
"""),
    md("""
<details>
<summary>Hint</summary>

Copy the previous cell and replace `key["plugs"]` after generating it: for "no plugs" use the empty string `""`; for 13 pairs, shuffle the alphabet and take the pairs with `range(13)`. The result must stay zero.
</details>
"""),
    code('''
# Exercise 1: try here, for example with empty plugs
key = random_key()
key["plugs"] = ""                   # change this line to try other plugboards
text = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(1000))
ciphertext = enigma(text, **key)
print("Coincidences:", sum(1 for plain, enciphered in zip(text, ciphertext) if plain == enciphered))
'''),
    md("""
## 5. The probable word (*crib*) and the flaw of Enigma

A military message often has a predictable beginning or formula ("nothing to report", a weather report, a signature). If we imagine that a **probable word** sits somewhere in the message, we can try putting it under the ciphertext in every possible position:

```
C: ...  S K P N A R O T U D ...              ciphertext
K:          S T O R M ...                    probable word, slid one letter at a time
```

If in a column the letter of the word is **equal** to the enciphered letter above it, that position is **impossible**: Enigma never enciphers a letter as itself. Let us call that case a **clash**. The work is to discard the positions with at least one clash; those that remain are the candidates. The position is the number of the ciphertext letter under which the word starts, counting from 1.
"""),
    code('''
def clashes(ciphertext, word, position):
    """How many columns have the same letter above and below, if the word starts at `position` (from 1)."""
    start = position - 1                                 # in Python we count from 0
    segment = ciphertext[start:start + len(word)]        # the ciphertext letters that sit above the word
    # zip puts ciphertext letter and word letter side by side: we count the columns with the same letter
    return sum(1 for above, below in zip(segment, word) if above == below)

def positions_without_clashes(ciphertext, word):
    """All the positions (from 1) in which the probable word has no clash."""
    last = len(ciphertext) - len(word) + 1               # beyond this position the word would stick out of the message
    return [p for p in range(1, last + 1) if clashes(ciphertext, word, p) == 0]

def show_sliding(ciphertext, word):
    """Print, for each position, the number of clashes."""
    last = len(ciphertext) - len(word) + 1
    for p in range(1, last + 1):
        n = clashes(ciphertext, word, p)
        print(f"position {p:2d}: {n} clashes" + ("   <-- possible" if n == 0 else ""))
'''),
    md("""
Let us try on an example **built here**, with a randomly chosen key: we encipher a report, and suppose we guess the word `RADIOFAULT`. The function discards some of the wrong positions, but **never** the true one (in the true one the word is really enciphered, and so has no clashes).
"""),
    code('''
report = "WEST ZONE RADIO FAULT REPAIRS UNDER WAY NO CONTACT"
word = "RADIOFAULT"
key = random_key()
example_cipher = enigma(report, **key)

true_position = normalize(report).index(word) + 1    # index says where it starts, from 0: we add 1
print("Ciphertext:", in_groups(example_cipher))
print("The word really is at position", true_position)
show_sliding(example_cipher, word)
assert true_position in positions_without_clashes(example_cipher, word)   # the true position never has clashes
'''),
    md(f"""
Note: **the true position can never be discarded**, but a wrong position can survive by luck. The test eliminates, it does not find: we will see it later with numbers.

### Exercise 2: where is the probable word?

A new message, enciphered with a key that we do **not** tell you here, and a probable word that we know is in the text (like a "no enemy sighted" at the end of a report): `{ES2_CRIB}`.
The ciphertext is this ({len(ES2_CIPHER)} letters):

```
{groups_of_five(ES2_CIPHER)}
```

Use the functions above to find where the word sits. Then enter the number in `my_position` and run the cell: it only tells you whether you are right.
"""),
    md("""
<details>
<summary>Hint</summary>

Call `show_sliding(CIPHER_EX2, CRIB_EX2)` and look at which positions have zero clashes. If only one is left, that is it; if two or more are left, check that you have not missed anything (**one** clash is enough to discard a position).
</details>
"""),
    code(f'''
CIPHER_EX2 = normalize("{groups_of_five(ES2_CIPHER)}")
CRIB_EX2 = "{ES2_CRIB}"

# Try here: for example show_sliding(CIPHER_EX2, CRIB_EX2)

my_position = None                  # write here the number of the position (from 1)

def check(position):
    """Only says whether the position is the right one, without revealing anything else."""
    right = positions_without_clashes(CIPHER_EX2, CRIB_EX2)
    if position is None:
        print("Write in my_position the number you found.")
    elif position in right and len(right) == 1:
        print("Right: it is the only position without clashes.")
    else:
        print("Not this one: look at the clashes again.")

check(my_position)
'''),
    md("""
If you want to go further: the key of the message of exercise 2 and its decipherment are in the final cell, at the bottom of the notebook, after the statistics and the bonus.

### How strong is the test? A statistic

The clash test is useful, but it is not magic. With a probable word of `L` letters, a **wrong** position at random survives when in all `L` columns the two letters are different. If the letters were random, each one is different with probability 25/26, so it survives with probability `(25/26)^L`.

For `L = 16` this is about 0.53: **more than half of the wrong positions survive**. Let us measure it with the machine: we encipher many random texts of 40 letters with a random key, put a probable word (taken from the text itself) in a random position, and see how many of the **wrong** positions pass the test.
"""),
    code('''
MESSAGE_LENGTH = 40                 # letters per message
TRIALS = 1000                        # how many messages we simulate for each word length
WORD_LENGTHS = [4, 8, 12, 16, 20]

def surviving_fraction(word_length):
    """Among the wrong positions, what fraction has no clash? (random word and text)"""
    survivors = total = 0
    for _ in range(TRIALS):
        key = random_key()
        # random plaintext: letters picked one by one
        plain = "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(MESSAGE_LENGTH))
        last = MESSAGE_LENGTH - word_length + 1                   # possible positions, from 1 to `last`
        true = generator.randint(1, last)                         # where we "hide" the probable word
        word = plain[true - 1:true - 1 + word_length]
        ciphertext = enigma(plain, **key)
        assert true in positions_without_clashes(ciphertext, word)   # the true position is never discarded
        # among the other positions we count how many are left without clashes
        wrong = [p for p in range(1, last + 1) if p != true]
        total += len(wrong)
        survivors += sum(1 for p in wrong if clashes(ciphertext, word, p) == 0)
    return survivors / total

print("word length | wrong ones that survive | prediction (25/26)^L")
for L in WORD_LENGTHS:
    measured = surviving_fraction(L)
    prediction = (N_LETTERS - 1) / N_LETTERS
    print(f"{L:11d} | {measured:23.1%} | {prediction ** L:.1%}")
'''),
    md("""
The measurement follows the prediction. So the test **reduces** the number of possible positions but, with a word of 16 letters, it is not enough to leave just one: in the puzzle of exercise 2 the message was chosen on purpose so that only one position remains. In reality many often remained, and checking each of them against all the possible keys was a job for a machine. Turing's **bombe** (the machine of Bletchley Park) was built to automate exactly this step: for each candidate position, discard the settings of the machine that lead to a contradiction.

### Exercise 3: short words and long words

With the table above, answer: how long would a probable word have to be for fewer than one wrong position in ten to survive? (On random texts the answer is surprising.) Change `WORD_LENGTHS` (and also try reducing `TRIALS` if it is slow).
"""),
    md("""
<details>
<summary>Hint</summary>

Look for the `L` for which `(25/26)^L` drops below 0.10: solve with a logarithm, `L > log(0.10) / log(25/26)`. Then check it with the function.
</details>
"""),
    code('''
# Exercise 3: try here
import math

# minimum length L for which (25/26)^L is below the threshold: solve the inequality with logarithms
THRESHOLD = 0.10
print("The formula suggests L >=", math.ceil(math.log(THRESHOLD) / math.log((N_LETTERS - 1) / N_LETTERS)))
'''),
    md("""
## 6. Bonus: trying all the starting positions

Suppose we know the order of the rotors and the rings, **do not have** the plugboard (like the Italian navy's machine), and know where a probable word sits. What remains to be found is the **starting position**: 26 × 26 × 26 = 17,576 possibilities. A computer tries them all: it deciphers the message with each one and checks whether the word appears in the right place.

Let us build a new example and see how long it takes.
"""),
    code('''
import itertools
import time

# A new message, with a key chosen here (the researcher does not know it, except rotors and rings)
BONUS_ROTORS = ("IV", "I", "III")
BONUS_RINGS = "DKM"
SECRET_POSITION = "QXB"
BONUS_MESSAGE = "Afternoon report nothing new on the northern front"
BONUS_WORD = "NOTHINGNEW"

plain = normalize(BONUS_MESSAGE)
bonus_cipher = enigma(plain, BONUS_ROTORS, BONUS_RINGS, SECRET_POSITION)   # no plugs
word_start = plain.index(BONUS_WORD)                                       # where the word sits (from 0)
print("Ciphertext:", in_groups(bonus_cipher))

def try_all_positions(ciphertext, word, start, rotors, rings):
    """Try the 26^3 starting positions and return those that make the word appear in the right place."""
    end = start + len(word)
    found = []
    # product tries all the triples of letters AAA, AAB, ..., ZZZ
    for triple in itertools.product("ABCDEFGHIJKLMNOPQRSTUVWXYZ", repeat=3):
        positions = "".join(triple)
        # it is enough to decipher up to the end of the word: the letters after it are not needed
        if enigma(ciphertext[:end], rotors, rings, positions)[start:] == word:
            found.append(positions)
    return found

stopwatch_start = time.perf_counter()
found = try_all_positions(bonus_cipher, BONUS_WORD, word_start, BONUS_ROTORS, BONUS_RINGS)
seconds = time.perf_counter() - stopwatch_start

print(f"Positions tried: {N_LETTERS ** N_ROTORS}; time: {seconds:.1f} seconds")
print("Starting positions that make the word appear:", found)
assert SECRET_POSITION in found
'''),
    md("""
A few seconds (on Colab it depends on the machine). But **this is the easy case**: known order of the rotors and rings, no plugs.

What happens if we remove the simplifications? Multiplying by what we do not know:

- unknown rings: ×17,576 (but the left ring matters little: the real number is lower);
- unknown order of the rotors: ×60;
- with 10 plugs: about ×150 trillion (150,738,274,937,250).

The same program would take unrealistic times.
"""),
    code('''
PLUGS_10_CABLES = 150_738_274_937_250     # ways to connect 10 pairs of letters (theoretical value)
ROTOR_ORDERS = 60                          # 5 x 4 x 3: three rotors chosen from five, in order
RING_COMBINATIONS = N_LETTERS ** (N_ROTORS - 1)   # the left ring changes nothing: 26 x 26 = 676

tries_per_second = N_LETTERS ** N_ROTORS / seconds        # speed measured here
everything = (N_LETTERS ** N_ROTORS) * RING_COMBINATIONS * ROTOR_ORDERS * PLUGS_10_CABLES
SECONDS_PER_YEAR = 365 * 24 * 3600
print(f"Total keys to try: {everything:.2e}")
print(f"At this speed ({tries_per_second:,.0f} per second) it would take {everything / tries_per_second / SECONDS_PER_YEAR:.1e} years")
'''),
    md("""
That is why brute force was not enough, not even with today's computers. What was needed was the "never itself" flaw, the probable word and machines like the bombe that worked on **constraints**, without trying the keys one by one.

## 7. Solution of exercise 2

If you have solved it, or if you want to check, open this. **Spoiler for exercise 2.**

<details>
<summary>Solution (open only at the end)</summary>

The message of exercise 2 was enciphered with rotors III, I, V (from left to right), rings `UYX`, starting position `PGR`, no plugs. The cell below deciphers it with that key and shows that the probable word starts at the position you found.
</details>
"""),
    code(f'''
# Solution of exercise 2: same machine, same key, we type the ciphertext
key_ex2 = dict(rotors={ES2_ROTORS!r}, rings="{ES2_RINGS}", positions="{ES2_POS}")
deciphered = enigma(CIPHER_EX2, **key_ex2)
print("Deciphered:", deciphered)
print("Positions without clashes:", positions_without_clashes(CIPHER_EX2, CRIB_EX2))
print("The word starts at position", deciphered.index(CRIB_EX2) + 1)
'''),
    md(f"""
## Going further

- The history of Enigma, of the other rotor machines and the puzzle to solve by hand are in the **[article of part 7]({ART})**.
- To review, in the same series: part 6 (codes and ciphers, columnar transposition) and part 3 (Vigenère, a cipher that changes alphabet at every letter like Enigma, but with a much simpler rule).
- All the episodes of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. Wirings of the rotors and of the reflector: the historical ones of Enigma I (source: Crypto Museum). The messages in this notebook are invented.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib",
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
