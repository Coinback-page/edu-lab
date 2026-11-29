"""Build and execute the English notebook for 'Cryptography, part 3' (Vigenère cipher).

Usage: python tools/build_vigenere.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/03-vigenere-cipher-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/english_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/intl/blog/edu/cryptography-part-3/?{UTM}"
ART4 = f"https://coinback.page/intl/blog/edu/cryptography-part-4/?{UTM}"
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


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

LONG_TEXT = (
    "Every morning, before the sun came up over the rooftops of the village, Daniel walked down to the harbour "
    "with his old bicycle and his heavy woollen coat. The fish market opened early: the fishermen unloaded "
    "their wet crates, the gulls circled above the boats, and the air smelled of salt and coffee. Daniel always "
    "bought the same things, two bream and a handful of squid, but he never left without a long talk with "
    "everybody there. He knew who had a good catch and who had come back with empty nets, and he knew that the "
    "wind from the north, in autumn, brings shorter days and colder nights. After the market he stopped at the "
    "bakery, where the baker kept a warm loaf aside for him, and then he climbed the road that runs along the old "
    "lighthouse towards his house. From the kitchen window he watched the sea change its colour: first grey, then "
    "green, and at last the pale blue of the sky after a storm. He prepared lunch without any hurry, because in "
    "the afternoon his grandchildren would arrive and the house, which stayed quiet all week long, would fill "
    "with voices, games and laughter. When the sun began to go down, Daniel lit the lamp on the table, opened "
    "the notebook in which he had written his memories for years, and told the story of the day as if he were "
    "explaining it to an old friend who lived far away. There was no need to finish quickly, and nobody was "
    "waiting for him: the words came by themselves, one after another, like the waves that have always reached "
    "the beach."
)

cells = [
    md(f"""
# When Caesar is no longer enough: the Vigenère cipher lab

This is the lab for **[part 3 of the cryptography series]({ART3})** by CoinBack Edu.
The article tells the story of Alberti, Bellaso and Vigenère, shows the table and gives you two puzzles to solve with pen and paper: **solve them there first**, their solutions are not here.
In this notebook the computer does the work, with new examples: other keys, other messages.

A small map of the terms (you will see each one defined as we go):

- **plaintext**: the message before encrypting it; **ciphertext**: after;
- **key**: the word that decides *by how much* each letter is shifted (in Caesar it was a single number, here it is a word);
- **frequency**: how many times, out of a hundred letters, a given letter appears.

We will do five things:

1. encrypt and decrypt with a keyword, using the same arithmetic you do on the table;
2. print the **Vigenère table** and check that it gives the same results as the arithmetic;
3. see with a chart **why counting letters stops working**;
4. try **all** the short keys, and count why a long key makes that impossible;
5. glimpse the trick of part 4: a 4-letter key makes **four Caesar ciphers mixed together**.

To run a cell: click on it and press **Shift + Enter**. You can change any line, you will not break anything.
"""),
    md("""
## 0. The tools: letters as numbers

To let the computer do the arithmetic, every letter becomes a number: A = 0, B = 1, … Z = 25. Encrypting means **adding** the number of the key letter to the number of the letter; if the result goes past 25 we start again from 0 (this is called "modulo 26"). Decrypting means **subtracting**.

The message is always "cleaned" in the same way: all capitals, no accents, spaces or punctuation. `normalize` does that.
"""),
    code('''
import unicodedata

def normalize(text):
    """Any text -> only the capital letters A-Z, without accents, spaces or punctuation."""
    # NFD splits a letter from its accent ("é" becomes "e" + accent)...
    decomposed = unicodedata.normalize("NFD", text)
    # ...so by keeping only the letters between A and Z the accent disappears, together with spaces and punctuation
    return "".join(c for c in decomposed.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
LETTERS = 26      # the letters of the alphabet we use: A to Z

def letter_to_number(letter):
    """Letter -> number: A = 0, B = 1, ... Z = 25."""
    return ord(letter) - ORD_A

def number_to_letter(number):
    """Number -> letter: 0 = A, 1 = B, ... The % 26 starts again from A after Z."""
    return chr(number % LETTERS + ORD_A)

print(normalize("Hello, it's one o'clock!"))
print(letter_to_number("D"), number_to_letter(3))
'''),
    md("""
### The arithmetic, step by step

Python knows letters as numeric codes (Unicode): `ord("A")` is 65, `ord("B")` is 66 and so on up to `ord("Z")` = 90. We want A = 0, so we subtract `ORD_A`. To go back, from number to letter, we add `ORD_A` again.
The `% 26` ("remainder of the division by 26") starts again from A after Z.
Let us try the extreme cases: A + A (nothing moves), Z + Z (goes past 25 and has to "wrap around"), and the subtractions, including one that goes below zero. In Python the `%` always gives a result from 0 to 25, even for a negative number.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = letter_to_number(x) + letter_to_number(y)
    print(f"{x} + {y}:  {letter_to_number(x)} + {letter_to_number(y)} = {n},  {n} % 26 = {n % LETTERS}  ->  {number_to_letter(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = letter_to_number(x) - letter_to_number(y)
    print(f"{x} - {y}:  {letter_to_number(x)} - {letter_to_number(y)} = {n},  {n} % 26 = {n % LETTERS}  ->  {number_to_letter(n)}")
'''),
    md("""
## 1. Encrypting and decrypting with a keyword

The Vigenère cipher is a Caesar in which the shift **changes at every letter**: the keyword is written under the message, repeated as many times as needed, and each letter of the message is shifted by the value of the key letter under it (A = 0 places, B = 1 place, C = 2 places, …).

- `repeat_key` stretches the key to the length of the message;
- `encrypt` adds letter by letter; `decrypt` subtracts.
"""),
    code('''
def repeat_key(key, n):
    """Short key -> long key of n letters, repeating it around (LAMP becomes LAMPLAMPLAMP...)."""
    # we copy the key enough times to cover n letters and then cut the extra part with [:n]
    return (key * (n // len(key) + 1))[:n]

def encrypt(text, key):
    """Encrypt with Vigenère: each letter is shifted by the value of the key letter under it."""
    long_key = repeat_key(key, len(text))
    # zip(text, long_key) pairs the letters in the same position: (text[0], long_key[0]), (text[1], long_key[1]), ...
    return "".join(number_to_letter(letter_to_number(t) + letter_to_number(k)) for t, k in zip(text, long_key))

def decrypt(ciphertext, key):
    """Decrypt with Vigenère: the inverse operation, we subtract instead of adding."""
    long_key = repeat_key(key, len(ciphertext))
    # the % 26 inside number_to_letter also fixes the negative results
    return "".join(number_to_letter(letter_to_number(c) - letter_to_number(k)) for c, k in zip(ciphertext, long_key))

message = normalize("The train leaves at seven from platform two")
key = "LAMP"
ciphertext = encrypt(message, key)

# we print the three texts one under the other, in groups of 20 letters, so you can see which key letter falls under which letter
long_key = repeat_key(key, len(message))
for i in range(0, len(message), 20):
    print("Plain:     ", message[i:i + 20])
    print("Key:       ", long_key[i:i + 20])
    print("Ciphertext:", ciphertext[i:i + 20])
    print()

print("Decrypted:", decrypt(ciphertext, key))
print("Back to the message?", decrypt(ciphertext, key) == message)
'''),
    md("""
**A special case.** If the key has **a single letter**, every letter is always shifted by the same amount: that is exactly Caesar's cipher. Vigenère is therefore a Caesar "with several gears".
With the key `D` (D = 3) we get Caesar with shift 3; with the key `A` (A = 0) nothing changes.
"""),
    code('''
print(encrypt("HELLOWORLD", "D"))   # Caesar with shift 3: every letter moves forward 3 places
print(encrypt("HELLOWORLD", "A"))   # A = 0 places: the text stays the same
print(encrypt("HELLOWORLD", "DA"))  # two letters: we shift by 3, then by 0, then by 3, then by 0...
'''),
    md("""
## 2. The Vigenère table, printed by the computer

In the article the table is a tool to touch. Here we **build** it: the row of the key letter `K` is the alphabet starting from `K`. To encrypt, you look for the plaintext letter in the column at the top, the key letter in the row on the left, and read the crossing.

We build it with the arithmetic from before: in row `K` and column `T` there is the letter `T + K`. Then we check, on **all** the 26 × 26 = 676 cells, that reading the table and doing the addition give the same result.
"""),
    code('''
ALPHABET = "".join(number_to_letter(n) for n in range(LETTERS))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# one row for each key letter: row K holds, in order, T + K for every letter T of the alphabet
table = {k: "".join(number_to_letter(letter_to_number(t) + letter_to_number(k)) for t in ALPHABET) for k in ALPHABET}

print("    " + " ".join(ALPHABET))          # the header: the plaintext letters, as columns
for k in ALPHABET:
    print(f"{k}   " + " ".join(table[k]))   # on the left the key letter, then its row

# check: the cell (row k, column t) is always equal to the result of encrypt(t, k)
all_equal = all(table[k][letter_to_number(t)] == encrypt(t, k) for k in ALPHABET for t in ALPHABET)
print("\\nDo the table and the arithmetic always agree?", all_equal)
'''),
    md("""
One thing to notice: every row is a Caesar cipher (the alphabet shifted), and every letter appears **exactly once** in each row and column. That is why the plaintext letter is never "lost": knowing the key letter, you find it again in the row.
"""),
    md("""
## 3. Why counting letters stops working

With Caesar, the most frequent letter of the ciphertext is the one into which the most frequent letter of the language (in English **E**) was turned: just count, and that is al-Kindi's method. Let us see it on a real text, then encrypt the same text with Vigenère and compare.

The text is a short story **written for this lab** (about 1,200 letters). We compute the frequency of each letter, as a percentage.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TEXT = normalize("""@@TEXT@@""")
print(len(TEXT), "letters")

def frequencies(text):
    """For each letter A-Z, the percentage of times it appears in the text."""
    # Counter counts how many times each letter appears; .get(l, 0) gives 0 for letters that never appear
    counts = Counter(text)
    return [100 * counts.get(l, 0) / len(text) for l in ALPHABET]

def most_frequent_letter(text):
    """The letter that appears most often and its percentage."""
    f = frequencies(text)
    # max with key=... finds the index of the highest percentage; then we go from the index back to the letter
    i = max(range(LETTERS), key=lambda n: f[n])
    return ALPHABET[i], f[i]

caesar = encrypt(TEXT, "K")             # a one-letter key is a Caesar (K = 10 places)
vigenere = encrypt(TEXT, "SAILING")     # a 7-letter key: real Vigenère

for name, text in [("plaintext", TEXT), ("Caesar (K)", caesar), ("Vigenere (SAILING)", vigenere)]:
    letter, percentage = most_frequent_letter(text)
    print(f"{name:20} most frequent letter: {letter}  {percentage:.1f}%")
print(f"If all letters were equal they would be {100 / LETTERS:.1f}% each.")
'''),
    code('''
fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # three charts one above the other, with the same vertical scale
for axis, (title, text) in zip(axes, [("Plaintext", TEXT),
                                      ("Encrypted with Caesar (key K)", caesar),
                                      ("Encrypted with Vigenère (key SAILING)", vigenere)]):
    f = frequencies(text)
    highest = max(f)
    # the tallest bar in gold, the others in grey: this shows where the peaks are
    axis.bar(list(ALPHABET), f, color=["#c9a227" if v == highest else "#999" for v in f])
    axis.set_title(title, fontsize=10)
    axis.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
In the first chart there are sharp peaks (the vowels, the **E**…) and letters that are almost absent. With Caesar the picture is **identical but shifted**: the same peaks, in other positions. With Vigenère the peaks **flatten out**, because the same plaintext letter ends up, depending on its position, in different letters.

Counting works only if every ciphertext letter depends on **one single** shift. We test it in the next section.
"""),
    md("""
## 4. Trying all the keys

If the key is short, a computer can **try all the keys**. To recognise which attempt gives English text we use **bigrams**: pairs of consecutive letters. In English `TH`, `HE`, `IN` are very frequent, `QX` does not exist.
We counted the bigrams of *Pride and Prejudice* by Jane Austen (1813, public domain, Project Gutenberg #1342, over half a million letters; only pairs inside a word are counted). Each text gets a score by adding the logarithm of the probability of each pair (with a +1 on every pair, so that pairs never seen do not wipe everything out).
The higher the score (the less negative), the more the text "sounds" English. We divide by the number of pairs, so texts of different lengths can be compared.
"""),
    code('''
import math

# Count of letter pairs in Pride and Prejudice (J. Austen, 1813), about 435 thousand pairs.
BIGRAMS = @@BIGRAMS@@
TOTAL = @@TOTAL@@
POSSIBLE_PAIRS = LETTERS * LETTERS   # 26 x 26 = 676 possible pairs of letters

def score(text):
    """How much the text looks like English: the higher (less negative) the number, the more it does."""
    # for every pair of neighbouring letters: probability = (times seen + 1) / (total + 676).
    # The +1 avoids zero probabilities for pairs never seen. The logarithm turns the product of many
    # probabilities into a sum, which the computer handles without rounding to zero
    log_sum = sum(math.log((BIGRAMS.get(text[i:i + 2], 0) + 1) / (TOTAL + POSSIBLE_PAIRS))
                  for i in range(len(text) - 1))
    return log_sum / (len(text) - 1)    # average per pair

for trial in ["THETRAINLEAVESAT", "TRTHAEINLEVASTEA", "QXZKWJVBNMPLTRSX"]:
    print(f"{trial:18} {score(trial):6.2f}")
'''),
    md("""
The first is an English sentence, the second has the **same letters** shuffled, the third is random: the score separates them well.

**First test: Caesar against Vigenère.** With Caesar there are only 26 possible keys (one per letter): we try them all and keep the one with the best score. Let us do it on the two ciphertexts of section 3, the Caesar one (key `K`) and the Vigenère one (key `SAILING`), applying **a single** key letter to the whole text.
"""),
    code('''
def break_caesar(ciphertext):
    """Try the 26 key letters on the whole text: returns (score, letter, text) of the best attempt."""
    # for each letter of the alphabet we decrypt the whole text with that one letter and compute the score;
    # max picks the tuple with the highest first element (the score)
    return max((score(decrypt(ciphertext, k)), k, decrypt(ciphertext, k)) for k in ALPHABET)

for name, text in [("Caesar (K)", caesar), ("Vigenere (SAILING)", vigenere)]:
    s, k, readable = break_caesar(text)
    print(f"{name:20} best: {k}  score {s:.2f}  {readable[:45]}...")
'''),
    md("""
With Caesar the method finds the key `K` and the text is readable, with a score of real English. With Vigenère the **best** of the 26 letters gives meaningless letters and a much lower score: no single letter can decrypt a text in which the shift changes at every position.
This is why the cipher resisted for about three centuries.

**Second test: all the 3-letter keys.** Now a new message, encrypted with a key of **3 letters** that we "forget": from here on the variable `intercepted` is all that a spy sees.
`itertools.product(ALPHABET, repeat=3)` produces, one after the other, **all** the combinations of three letters (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

intercepted = encrypt(normalize("I will bring the bread to the old mill by the river before the rain comes"), "OAK")
print("Intercepted:", intercepted, len(intercepted), "letters")

def try_all_keys(ciphertext, length):
    """Try every key of that length: returns the list (score, key), best first."""
    results = []
    # product(ALPHABET, repeat=length) gives all the sequences of that length; "".join turns them into words
    for key_letters in product(ALPHABET, repeat=length):
        trial_key = "".join(key_letters)
        results.append((score(decrypt(ciphertext, trial_key)), trial_key))
    # tuples are sorted by their first element (the score); reverse=True puts the highest on top
    return sorted(results, reverse=True)

ranking = try_all_keys(intercepted, 3)
print(len(ranking), "keys tried (26 x 26 x 26)")
print(f"{'key':>5} {'score':>7}  start of the decrypted text")
for s, k in ranking[:5]:
    print(f"{k:>5} {s:7.2f}  {decrypt(intercepted, k)[:40]}")
'''),
    md("""
In first place there is a score clearly higher than the others, and the decrypted text **is readable**: the key is found, without knowing anything about it.

**And with a longer key?** Every extra letter multiplies the number of keys by 26. Let us count, and estimate how long it would take if the computer tried **a billion keys per second** (a generous assumption: each attempt also has to decrypt and compute the score).
"""),
    code('''
TRIES_PER_SECOND = 1_000_000_000   # assumption: a billion keys per second
SECONDS_PER_YEAR = 60 * 60 * 24 * 365

print(f"{'letters':>8} {'possible keys':>28}  time at a billion tries per second")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    keys = LETTERS ** n    # for each position, 26 independent choices
    seconds = keys / TRIES_PER_SECOND
    if seconds < 1:
        duration = "less than a second"
    elif seconds < 3600:
        duration = f"{seconds / 60:.1f} minutes"
    elif seconds < 3600 * 24:
        duration = f"{seconds / 3600:.1f} hours"
    elif seconds < SECONDS_PER_YEAR:
        duration = f"{seconds / 86400:.1f} days"
    else:
        duration = f"{seconds / SECONDS_PER_YEAR:,.0f} years"
    print(f"{n:8} {keys:28,}  {duration}")
'''),
    md("""
With 3 or 4 letters the computer finishes in a flash; with 8 letters it takes a few minutes, with 10 a couple of days, with 12 about three years, and with 20 letters hundreds of billions of years, tens of times the age of the universe (about 13.8 billion years).
**Careful:** this does not mean Vigenère with a long key is safe. Brute force is the most naive method: in **part 4** we will see how to find the length of the key *without* trying them all, and the cipher falls anyway.
"""),
    md("""
## 5. A hint for part 4: four Caesars mixed together

A 4-letter key uses its first letter on positions 1, 5, 9, 13… the second on positions 2, 6, 10, 14… and so on. If we **know** that the key is 4 letters long, we can arrange the ciphertext in **4 columns**: in the first column we put the letters at positions 1, 5, 9…, in the second those at positions 2, 6, 10… And in each column the shift is always the same: **it is a Caesar cipher**.

Here the key is known; how to find its length when it is not, we see in part 4.
"""),
    code('''
KEY_5 = "ROSE"    # a 4-letter key
KEY_LENGTH = len(KEY_5)
long_ciphertext = encrypt(TEXT, KEY_5)

def columns(text, how_many):
    """Split the text into `how_many` columns: the first has letters 1, 1+how_many, ..., the second 2, 2+how_many, ..."""
    # text[j::how_many] starts from letter j and jumps `how_many` letters at a time
    return [text[j::how_many] for j in range(how_many)]

cipher_columns = columns(long_ciphertext, KEY_LENGTH)
plain_columns = columns(TEXT, KEY_LENGTH)

for j in range(KEY_LENGTH):
    # is column j of the ciphertext the Caesar of column j of the plaintext, with only key letter j?
    is_caesar = encrypt(plain_columns[j], KEY_5[j]) == cipher_columns[j]
    print(f"column {j + 1}: {cipher_columns[j][:30]}...   is it a Caesar with key letter {KEY_5[j]}? {is_caesar}")
'''),
    code('''
COLUMNS_TRIED = 4    # how many columns we make: here we know the key is 4 letters long

columns_tried = columns(long_ciphertext, COLUMNS_TRIED)
fig, axes = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, axis in enumerate(axes.flat):    # .flat walks through the four cells of the 2x2 one after the other
    f = frequencies(columns_tried[j])
    highest = max(f)
    axis.bar(list(ALPHABET), f, color=["#c9a227" if v == highest else "#999" for v in f])
    axis.set_title(f"column {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

letter, percentage = most_frequent_letter(long_ciphertext)
print(f"In the whole ciphertext the most frequent letter is {letter} with {percentage:.1f}%.")
for j in range(COLUMNS_TRIED):
    letter, percentage = most_frequent_letter(columns_tried[j])
    print(f"In column {j + 1}: {letter} with {percentage:.1f}%.")
'''),
    md("""
In the whole text the distribution is flat, but **column by column** the peaks come back: each column has a single shift, so its peaks are those of English, just moved. Cut the text the right way and each of the four pieces breaks like a Caesar.

**Try it yourself.** In the cell above change `COLUMNS_TRIED` from 4 to 3 (or to 5) and run it again: the columns no longer match the turns of the key and the bars become low and even again. The question that remains: if we do not know the length of the key, how do we find it? Part 4 answers it.
"""),
    md(f"""
## To go further

- The full story, the table and the two puzzles are in the **[part 3 article]({ART3})**.
- In **[part 4]({ART4})** we see how to break Vigenère without trying all the keys.
- To review Caesar and frequency analysis: [the part 1 notebook]({NB1}).
- All the episodes of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, texts CC BY 4.0. The story and the messages in this notebook are invented; the bigrams are counted on* Pride and Prejudice *by Jane Austen (1813, public domain, Project Gutenberg #1342).*
"""),
]

# the @@...@@ placeholders in the code cells are filled with the real data
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TEXT@@", LONG_TEXT).replace("@@BIGRAMS@@", BIGRAM_LITERAL).replace("@@TOTAL@@", str(BIGRAM_TOTAL))
        cell["source"] = src.splitlines(keepends=True)


def run_cells(nb):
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


nb = notebook(cells)
run_cells(nb)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
