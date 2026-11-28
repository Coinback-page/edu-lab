"""Build the English notebook for 'Cryptography, part 6' (columnar transposition, code vs cipher) for the edu-lab repo.

Usage: python tools/build_trasposizione_en.py [repo-root] [--execute]
--execute runs every code cell (plain Python, no Jupyter needed) and stores the outputs in the notebook.
"""
import base64, contextlib, io, json, sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = Path(args[0]) if args else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/06-columnar-transposition-python.ipynb"
BIG = json.loads((ROOT / "tools/english_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-6/?{UTM}"
ART1 = f"https://coinback.page/intl/blog/edu/cryptography-part-1/?{UTM}"
ART5 = f"https://coinback.page/intl/blog/edu/cryptography-part-5/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/en/cryptography/01-caesar-cipher-python.ipynb"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                         "language_info": {"name": "python"}, "colab": {"provenance": []}, "language": "en"},
            "cells": cells}


# Bigram counts (from Pride and Prejudice) embedded in the notebook, so it runs standalone on Colab.
BIGRAM_LITERAL = json.dumps(BIG["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIG["bigrams_total"]
LETTERS = BIG["letters"]

cells = [
    md(f"""
# Columnar transposition in Python: encrypt it, recognise it, break it

This is the lab for **[part 6 of the cryptography series]({ART})** on CoinBack Edu.
The article tells the story of the Zimmermann telegram (January 1917), explains the difference between a *code* and a *cipher*, and ends with a puzzle to solve by hand:
**solve it there first**, the answer is not here. In this notebook you get new exercises, with other messages and other keys.

The Zimmermann telegram travelled in a **code**: whole words replaced by groups of digits. The series also looks at the other family of techniques, the one that **does not change the letters but shuffles them**: transposition.

We will do four things:

1. write columnar transposition in a few functions;
2. tell from the letter frequencies whether a ciphertext is a transposition;
3. break one by trying every order of the columns, and then see why brute force stops being enough;
4. build a small codebook and see how the meaning of its groups can be guessed.

To run a cell, click on it and press **Shift + Enter**. You can change any line, you cannot break anything.
"""),
    md("""
## 1. Columnar transposition

Pick a **keyword** (for example `TEXT`). Write the message in rows under the letters of the key, one column per letter.
Then read the columns **in the alphabetical order of the key letters**: first the column under the letter nearest the start of the alphabet, then the next, and so on.
If a letter appears twice (the two `T` of `TEXT`), read the left one first.

If the last row is incomplete, the columns on the left are the longer ones.

The letters stay the same, only their **order** changes. Let us start with the functions: `normalize` removes accents, spaces and punctuation and turns everything into capitals.
"""),
    code('''
import unicodedata

def normalize(text):
    """Only the capital letters A-Z: no accents, spaces or punctuation."""
    # NFD splits a letter from its accent ("é" becomes "e" + accent)...
    decomposed = unicodedata.normalize("NFD", text)
    # ...so by keeping only the letters between A and Z the accent disappears, together with spaces and punctuation
    return "".join(c for c in decomposed.upper() if "A" <= c <= "Z")

def key_order(key):
    """Numbers of the columns in the order in which they are read.
    Equal letters: the one further left comes first."""
    key = normalize(key)
    # sort the column numbers by (key letter, position): equal letters are told apart by the position, left first
    return sorted(range(len(key)), key=lambda i: (key[i], i))

def encrypt(text, key):
    """Write the text in rows under the key and read the columns in the order of the key."""
    text = normalize(text)
    n = len(normalize(key))
    # text[column::n] takes every n-th letter starting from `column`: exactly one column of the grid
    return "".join(text[column::n] for column in key_order(key))

def decrypt_with_order(ciphertext, order):
    """Put the columns back, given the order in which they were read."""
    n = len(order)
    # divmod gives quotient and remainder: complete rows, and how many letters are left over in the last row
    full_rows, extra = divmod(len(ciphertext), n)
    columns, start = {}, 0
    for column in order:                         # the ciphertext holds the columns in reading order: cut it back into pieces
        length = full_rows + (1 if column < extra else 0)  # the first columns are longer
        columns[column] = ciphertext[start:start + length]
        start += length
    # read the grid row by row; the `if` skips the missing cells of the last, incomplete row
    return "".join(columns[c][r] for r in range(full_rows + 1) for c in range(n) if r < len(columns[c]))

def decrypt(ciphertext, key):
    """Decrypt with the keyword: work out the reading order from the key, then put the columns back."""
    return decrypt_with_order(ciphertext, key_order(key))

ciphertext = encrypt("The telegram leaves at eight", "TEXT")
print(ciphertext)
print(decrypt(ciphertext, "TEXT"))
'''),
    md("""
The result `HLAAAGTERESITGLEETEEMVTH` is the worked example from the article. To see what happens, let us print the grid: the text in rows, the columns numbered in reading order.
"""),
    code('''
def show_grid(text, key):
    """Print the grid: key, reading number of each column, then the text in rows."""
    text, key = normalize(text), normalize(key)
    n = len(key)
    # column number -> its place in the reading order (starting from 1)
    numbers = {col: pos + 1 for pos, col in enumerate(key_order(key))}
    print("  ".join(key))
    print("  ".join(str(numbers[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(text), n):          # one row every n letters
        print("  ".join(text[r:r + n]))

show_grid("The telegram leaves at eight", "TEXT")
'''),
    md("""
Your turn: change the message and the key. What happens if the key is as long as the message? And if it is a single letter?
"""),
    code('''
message = "The general will arrive tomorrow with reinforcements"
key = "RADIO"

secret = encrypt(message, key)
print("Encrypted:", secret)
print("Decrypted:", decrypt(secret, key))
'''),
    md("""
## 2. Is it a transposition? The frequencies tell

In part 1 we broke Caesar by counting letters: every letter was replaced, so the shape of the frequencies moved.
Transposition does the opposite: **the letters are the ones we started with**, so the frequencies stay exactly those of English.
This is a precious clue: if a cryptogram has the frequencies of an English text but is unreadable, the letters were probably only shuffled.

Let us compare three texts: the original, the same text transposed, and the same text encrypted with Caesar. As a measure we use the chi-squared statistic from part 1: the lower it is, the closer the text is to English frequencies.

For Caesar we turn letters into numbers (**A = 0 ... Z = 25**, using Python's Unicode codes: `ord("A")` is 65, `ord("B")` is 66 and so on) and shift them; `% 26` makes Z + 1 start again from A, as the last line of the next cell shows.
"""),
    code('''
from collections import Counter

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ENGLISH = {
    "A": 8.17, "B": 1.29, "C": 2.78, "D": 4.25, "E": 12.70, "F": 2.23, "G": 2.02,
    "H": 6.09, "I": 6.97, "J": 0.15, "K": 0.77, "L": 4.03, "M": 2.41, "N": 6.75,
    "O": 7.51, "P": 1.93, "Q": 0.10, "R": 5.99, "S": 6.33, "T": 9.06, "U": 2.76,
    "V": 0.98, "W": 2.36, "X": 0.15, "Y": 1.97, "Z": 0.07,
}

def frequencies(text):
    """Percentage of each letter A-Z in the text, as a list of 26 numbers."""
    letters = normalize(text)
    count = Counter(letters)        # Counter counts how many times each letter appears
    return [100 * count[l] / len(letters) for l in ALPHABET]

def chi_squared(text):
    """Distance between the frequencies of the text and those of English: the lower, the closer."""
    # for every letter: (observed - expected)^2 / expected, all added up; zip pairs the two lists letter by letter
    return sum((o - ENGLISH[l]) ** 2 / ENGLISH[l] for o, l in zip(frequencies(text), ALPHABET))

def vowel_share(text):
    """Percentage of the letters that are vowels."""
    letters = normalize(text)
    # c in "AEIOU" is True (1) or False (0): summing counts the vowels
    return 100 * sum(c in "AEIOU" for c in letters) / len(letters)

ORD_A = ord("A")   # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def number(letter):
    """Letter -> number: A = 0, B = 1, ... Z = 25."""
    return ord(letter) - ORD_A

def letter(n):
    """Number -> letter. `% 26`: after Z we start again from A."""
    return chr(n % 26 + ORD_A)

def caesar(text, key):
    """Shift every letter by `key` places (Z + 1 gives A again)."""
    return "".join(letter(number(c) + key) for c in normalize(text))

print("Z shifted by 1:", number("Z"), "+ 1 =", number("Z") + 1, "->", letter(number("Z") + 1))

original = ("Commander, last night we picked up a long message from the enemy radio station. "
            "The text speaks of ships that leave the harbour at dawn and of troops marching toward the border. "
            "We ask for instructions before the enemy changes frequency.")

samples = {
    "plain text": normalize(original),
    "transposed (key STEAMSHIP)": encrypt(original, "STEAMSHIP"),
    "Caesar (key 3)": caesar(original, 3),
}

print(f"{'text':32} {'chi-squared':>11} {'vowels %':>9}")
for name, text in samples.items():
    print(f"{name:32} {chi_squared(text):11.1f} {vowel_share(text):9.1f}")
'''),
    md("""
The transposed text has **exactly** the frequencies of the original (same letters, same counts), while the Caesar text does not: its chi-squared is much higher.
The **share of vowels** confirms it: in English it is a little over a third (about 36% in this text), and transposition does not touch it, while Caesar moves it (the vowels turn into other letters).
It is a classic test of the cryptanalysts: count how many letters are vowels to tell what kind of cipher you are facing.

Be careful, though: it is a clue, not a proof. With very little text the frequencies wobble a lot, and a cipher that combines transposition and substitution hides both traces.
"""),
    code('''
import matplotlib.pyplot as plt

fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
for axis, (name, text), color in zip(axes, samples.items(), ["#c9a227", "#444", "#888"]):
    axis.bar(list(ALPHABET), frequencies(text), color=color)
    axis.set_title(name + " (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
## 3. Brute force: trying every order of the columns

If we know (or guess) how many columns there are, all that is left is to try **every possible order**. With *n* columns there are *n!* of them (factorial: 1·2·3·…·*n*).
To recognise the right order we need an automatic judge. We use **bigrams**, that is, pairs of consecutive letters: in English `TH`, `HE`, `ER`, `IN` are very frequent, while `QX` or `ZK` hardly ever occur.
We counted the bigrams of *Pride and Prejudice* by Jane Austen (1813, public domain, from Project Gutenberg, about 560,000 letters). Each candidate gets a score: the sum of the logarithm of the probability of each pair (with a +1 on every pair, so that pairs never seen do not wipe everything out). The higher the score, the more the text "sounds" English.
"""),
    code(f'''
import math

# Counts of letter pairs inside words in Pride and Prejudice (J. Austen, 1813, Project Gutenberg #1342),
# about {LETTERS:,} letters and {BIGRAM_TOTAL:,} pairs.
BIGRAMS = {BIGRAM_LITERAL}
TOTAL = {BIGRAM_TOTAL}

def score(text):
    """How much the text looks like English: the higher (less negative) the number, the more it does."""
    # for every pair of neighbouring letters: probability = (times seen + 1) / (total + 676).
    # The +1 avoids zero probabilities for pairs never seen. The logarithm turns the product of many
    # probabilities into a sum, which the computer handles without rounding to zero
    return sum(math.log((BIGRAMS.get(text[i:i + 2], 0) + 1) / (TOTAL + 676))
               for i in range(len(text) - 1))

for trial in ["THERADIOSTATION", "HTERDAOISATTNOI", "QXZKWJVBNMPLTRS"]:
    print(f"{{trial:20}} {{score(trial):8.1f}}")
'''),
    md("""
Now an intercepted message that is **not** the one in the article: it is ours, the key has six letters, so there are 6! = 720 possible orders. We try them all and keep the five best.
"""),
    code('''
from itertools import permutations

intercepted = encrypt("The radio station repeats the message every night before dawn", "SIGNAL")
print(intercepted, len(intercepted), "letters")

candidates = []
# permutations(range(6)) generates every possible order of the 6 columns (720 of them)
for order in permutations(range(6)):
    text = decrypt_with_order(intercepted, list(order))
    candidates.append((score(text), order, text))
candidates.sort(reverse=True)     # tuples sort by their first element (the score); reverse=True puts the highest on top

print(len(candidates), "orders tried")
for s, order, text in candidates[:5]:
    print(f"{s:8.1f}  {order}  {text}")
'''),
    md("""
The first one in the ranking is the right message, and it reads at once. The other candidates are almost-English: all the letters are there, but the syllables are broken.

It works with 6 columns. What about 8, 10, 15?
"""),
    code('''
from math import factorial

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} columns: {factorial(n):>27,} orders")

# How long would this computer take? Let us measure the speed on the 720 orders from before.
import time
start = time.perf_counter()       # perf_counter is a stopwatch with high resolution
for order in permutations(range(6)):
    score(decrypt_with_order(intercepted, list(order)))
per_second = 720 / (time.perf_counter() - start)
print(f"\\nAbout {per_second:,.0f} candidates per second.")
print(f"15 columns: about {factorial(15) / per_second / 3600 / 24 / 365:,.0f} years of computing.")
'''),
    md("""
With 10 columns there are already 3.6 million orders, with 15 more than a thousand billion. Brute force stops.

There is another way, the one the cryptanalysts used by hand with paper and scissors: **arrange the columns a piece at a time**, keeping every move that improves the text.
The program does the same: it starts from a random order, swaps two columns, **keeps the swap only if the score goes up**, and repeats until no swap improves anything (this is called *hill climbing*).
It can get stuck on an order that is "almost right", so we start it again from random starting points (*restarts*). The fixed seed of the random generator makes the result repeatable.

The message below has about 200 letters and a key of 9: 9! = 362,880 orders, but we will try only a few tens of thousands.
"""),
    code('''
import random

long_text = encrypt(original, "STEAMSHIP")
n = 9

def climb(ciphertext, n, rnd):
    """One climb: swap two columns, keep the swap if the score improves."""
    order = list(range(n))
    rnd.shuffle(order)                           # random starting order: each restart begins from a different place
    best = score(decrypt_with_order(ciphertext, order))
    improved = True
    while improved:                              # go on until a whole round of swaps brings no improvement
        improved = False
        for i in range(n):
            for j in range(i + 1, n):            # every pair of columns (i, j), each pair once
                order[i], order[j] = order[j], order[i]
                s = score(decrypt_with_order(ciphertext, order))
                if s > best:
                    best, improved = s, True
                else:
                    order[i], order[j] = order[j], order[i]  # undo the swap
    return best, order

rnd = random.Random(42)  # fixed seed: same result at every run
overall_best = (float("-inf"), None)      # minus infinity: any real score is better, so the first climb always wins
for restart in range(1, 61):              # 60 climbs from 60 different random orders
    s, order = climb(long_text, n, rnd)
    if s > overall_best[0]:
        overall_best = (s, order)
        print(f"restart {restart:2}: score {s:8.1f}  {decrypt_with_order(long_text, order)[:60]}...")

s, order = overall_best
print()
print(decrypt_with_order(long_text, order))
print("Right order?", order == key_order("STEAMSHIP"))
'''),
    md("""
Some climbs end on an order that makes sense only halfway (the text is right but "rotated", with the columns in the wrong places); others reach the top. That is why restarts are needed: among many cheap attempts, one gets there.

The method does not know English: it only knows pairs of letters. That is enough if the message is long enough. With short messages the judge gets confused, and with a **double transposition** (transposing twice, with two keys) the problem becomes much harder.
"""),
    md("""
## 4. Code or cipher?

So far we worked on **letters**. The Zimmermann telegram was not like that: it was written in a **code**, a book in which every word (or phrase) corresponds to a group of digits.
The writer looked the word up in the book and copied the number; the reader did the opposite. If the book is secret, the numbers look meaningless.

Let us build a small **invented** codebook (no link with the real books of the time): one list for encoding, one for decoding.
"""),
    code('''
import random

WORDS = ["STOP", "ARRIVING", "LEAVING", "SOLDIERS", "SHIPS", "SUPPLIES", "RAILWAY", "BRIDGE",
         "NORTH", "SOUTH", "TOMORROW", "TONIGHT", "HARBOUR", "CITY", "ATTACK", "WAIT",
         "CONFIRM", "ORDER", "URGENT", "SECRET", "SQUADRON", "MESSAGE"]

rnd = random.Random(1917)
groups = rnd.sample(range(1000, 10000), len(WORDS))       # sample draws without repeats: a 4-digit group for each word
CODEBOOK = dict(zip(WORDS, groups))                        # word -> group (to encode)
REVERSE_BOOK = {g: w for w, g in CODEBOOK.items()}         # group -> word (to decode)

def encode(sentence):
    """Sentence -> groups of digits, looking every word up in the codebook."""
    return " ".join(str(CODEBOOK[word]) for word in sentence.split())

def decode(text):
    """Groups of digits -> sentence, looking every group up in the reversed book."""
    return " ".join(REVERSE_BOOK[int(g)] for g in text.split())

signal = encode("SHIPS ARRIVING HARBOUR TOMORROW STOP")
print(signal)
print(decode(signal))
'''),
    md("""
A code has a big advantage: it is short and quick to use. But it has two weak points:

- **it never changes**: the same word is always the same group, so the more messages you intercept, the more you learn;
- **it does not contain every word**: a missing name must be spelled out in pieces, letter by letter (or syllable by syllable), with special groups.

The second point is exactly what happened in the telegram: the codebook used for the leg to Mexico had no entry for the word *Arizona*, so it was written with four groups, one for each piece of the name (*Texas* needed two).
Let us do it too, with an invented table of letter pairs.
"""),
    code('''
PIECES = {}
rnd = random.Random(7)
for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    PIECES[a] = rnd.randrange(100, 1000)                    # a single letter
    for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        PIECES[a + b] = rnd.randrange(10000, 100000)        # a pair of letters
REVERSE_PIECES = {g: s for s, g in PIECES.items()}         # reversed dictionary: group -> piece

def split_name(name):
    """Cut the name into pairs of letters; a leftover letter stays alone."""
    name = normalize(name)
    # range(0, len, 2) jumps two letters at a time; the last slice may hold a single letter
    return [name[i:i + 2] for i in range(0, len(name), 2)]

def write_in_pieces(name):
    """Name -> list of groups, one for each piece of the name."""
    return [PIECES[p] for p in split_name(name)]

pieces = write_in_pieces("Gallipoli")
print(split_name("Gallipoli"), "->", pieces)
print("Rebuilt:", "".join(REVERSE_PIECES[g] for g in pieces))
'''),
    md("""
The name now costs five groups, and those groups are rare: whoever intercepts the messages notices them at once, because they appear where there is usually an "ordinary" word.

### How to guess the meaning of a group

A code is broken like a puzzle: with **frequencies** and **context**. Let us simulate 30 short intercepted messages, written with a fixed structure (who, action, place, time, and STOP at the end). We do not know the book: we only see the numbers.
"""),
    code('''
rnd = random.Random(30)
subjects = ["SOLDIERS", "SHIPS", "SUPPLIES", "SQUADRON"]
actions = ["ARRIVING", "LEAVING", "WAIT"]
places = ["HARBOUR", "CITY", "BRIDGE", "RAILWAY"]
times = ["TOMORROW", "TONIGHT"]

messages = []
for _ in range(30):
    sentence = [rnd.choice(subjects), rnd.choice(actions), rnd.choice(places), rnd.choice(times), "STOP"]
    messages.append(encode(" ".join(sentence)).split())     # .split() cuts the encoded text into a list of groups

for m in messages[:5]:
    print(" ".join(map(str, m)))
print("...")
'''),
    code('''
# one big Counter over all the groups of all the messages
everything = Counter(g for m in messages for g in m)
print("Most frequent groups:")
for group, times_seen in everything.most_common(5):      # most_common gives the groups seen most often
    print(f"  {group}: {times_seen} times")

at_the_end = Counter(m[-1] for m in messages)      # m[-1] is the last group of the message
print("\\nLast group of every message:", dict(at_the_end))
print("First group:", Counter(m[0] for m in messages).most_common(4))
'''),
    md("""
One group appears 30 times, exactly once per message, and always **at the end**: it is a punctuation mark, almost certainly STOP.
In the same way, the four groups that open the messages are the subjects, and the ones that follow are the verbs. The more messages arrive, the more of the book can be rebuilt.
Let us check whether our guess is right (in this case we do have the book).
"""),
    code('''
guess = at_the_end.most_common(1)[0][0]
print("Guess: the group", guess, "is", REVERSE_BOOK[int(guess)])
'''),
    md("""
This is the basic difference:

| | Code | Cipher |
|---|---|---|
| What it replaces | whole words, with groups of digits | letters, or a reshuffling of letters |
| What you need | a book (the secret "dictionary") | a rule and a key |
| How it is broken | frequencies of the groups and context, to rebuild the book | letter frequencies, bigrams, trials on the key |
| Weakness | a lot of traffic = book discovered; missing words spelled in pieces | short keys or long messages |

In real history the two systems meet: a code can be made harder by then adding a secret key to the numbers, and a transposed text can be passed through a second round of encryption.
"""),
    md(f"""
## To go further

- The full story of the telegram, columnar transposition and the puzzle are in the **[article of part 6]({ART})**.
- To refresh your memory: **[part 1]({ART1})** (Caesar and frequency analysis, with [its notebook]({NB1})) and **[part 5]({ART5})**.
- In part 7 Enigma arrives.
- All the parts of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. The letter frequencies are approximate values; the bigrams are counted on Jane Austen's* Pride and Prejudice *(1813, Project Gutenberg #1342, public domain). The codebooks in this notebook are invented.*
"""),
]

nb = notebook(cells)

if "--execute" in sys.argv:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ns = {"__name__": "__main__"}
    count = 0
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        count += 1
        src = "".join(cell["source"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"cell-{cell['id']}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            fig = plt.figure(num); b = io.BytesIO(); fig.savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"] = outs
        cell["execution_count"] = count

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
