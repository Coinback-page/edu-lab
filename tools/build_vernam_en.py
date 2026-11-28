"""Build the English notebook for 'Cryptography, part 5' (running key, one-time pad, key reuse) for the edu-lab repo.

Usage: python tools/build_vernam_en.py [repo-root] [--execute]
--execute runs every code cell (plain Python, no Jupyter needed) and stores the outputs in the notebook.
The book text (first 1,200 letters of Wuthering Heights, chapter 1) is read from tools/wuthering_opening.txt
(letters only, built from Project Gutenberg #768) and embedded in the notebook so it runs standalone on Colab.
"""
import base64, contextlib, io, json, sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
ROOT = Path(args[0]) if args else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/05-one-time-pad-python.ipynb"
BIG = json.loads((ROOT / "tools/english_bigrams.json").read_text(encoding="utf-8"))
BOOK = (ROOT / "tools/wuthering_opening.txt").read_text(encoding="utf-8").strip()[:1200]
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-5/?{UTM}"
ART6 = f"https://coinback.page/intl/blog/edu/cryptography-part-6/?{UTM}"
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


BIGRAM_LITERAL = json.dumps(BIG["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIG["bigrams_total"]
LETTERS = BIG["letters"]
BOOK_LINES = "\n".join(f'    "{BOOK[i:i + 60]}"' for i in range(0, len(BOOK), 60))

cells = [
    md(f"""
# The one-time pad in Python: the key that is a book, the key that is random, the key used twice

This is the lab for **[part 5 of the cryptography series]({ART})** on CoinBack Edu.
The article explains the Vernam cipher (also called the **one-time pad**): a secret key as long as the message, completely random, used only once. It is unbreakable on those three conditions, and it falls when one of them is missing. It ends with two puzzles to solve by hand: **solve them there first**, their answers are not here. In this notebook everything is new: other messages, other keys.

We will do five things:

1. use the opening of a **book** as a very long key, and see that the repeats of part 4 disappear;
2. see that a book is still language, and let the computer find a **probable word** in a new message;
3. do it **properly**: a random key from the computer, with letters and with bytes;
4. see why **perfect secrecy** is perfect: any message of the same length is equally possible;
5. **reuse a key** (the Venona problem) and read two messages at once.

To run a cell, click on it and press **Shift + Enter**. You can change any line, you cannot break anything.
"""),
    md("""
## 0. The tools

We write the messages with the capital letters A-Z only: `normalize` removes accents, spaces and punctuation, and turns everything into capitals. Letters become numbers, **A = 0, B = 1, ... Z = 25**. Python already knows a number for every character (its Unicode code): `ord("A")` is 65, `ord("B")` is 66 and so on up to `ord("Z")` = 90. Subtracting the code of `A` gives our 0-25 numbers. To encrypt we **add** the key letter to the message letter; to decrypt we **subtract** it. If the result goes past Z (or below A) we start again from the other end: this is the arithmetic "modulo 26" of part 3, the same as the Vigenère cipher.
"""),
    code('''
import unicodedata

def normalize(text):
    """Only the capital letters A-Z: no accents, spaces or punctuation."""
    # NFD splits a letter from its accent ("é" becomes "e" + accent)...
    decomposed = unicodedata.normalize("NFD", text)
    # ...so by keeping only the letters between A and Z the accent disappears, together with spaces and punctuation
    return "".join(c for c in decomposed.upper() if "A" <= c <= "Z")

ORD_A = ord("A")   # in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def number(letter):
    """Letter -> number: A = 0, B = 1, ... Z = 25."""
    return ord(letter) - ORD_A

def letter(n):
    """Number -> letter. `% 26`: after Z we start again from A."""
    return chr(n % 26 + ORD_A)

def add(message, key):
    """Encrypt: add the key letter to each message letter (A = 0 ... Z = 25, starting again from A after Z)."""
    # zip(message, key) pairs the letters in the same position of the two texts: (m[0], k[0]), (m[1], k[1]), ...
    return "".join(letter(number(m) + number(k)) for m, k in zip(message, key))

def subtract(ciphertext, key):
    """Decrypt: subtract the key letter from each ciphertext letter (same scheme as add, with a minus)."""
    # decrypting is the inverse of encrypting; a negative result is brought back to 0-25 by `% 26` in letter()
    return "".join(letter(number(c) - number(k)) for c, k in zip(ciphertext, key))

def groups(text, size=5):
    """Text -> the same text cut in groups of `size` letters, easier to read."""
    return " ".join(text[i:i + size] for i in range(0, len(text), size))

print(add("HELLO", "XMCKL"), "<-", "HELLO + XMCKL")
print(subtract("EQNVZ", "XMCKL"))
'''),
    md("""
Let us follow the arithmetic on the extreme letters, the first (A) and the last (Z). Python's `%` always gives a result between 0 and 25, even when the number is negative: that is exactly the "start again from the other end".
"""),
    code('''
for a, b in [("A", "A"), ("Z", "Z")]:
    total = number(a) + number(b)
    print(f"{a} + {b} -> {number(a)} + {number(b)} = {total}, {total} % 26 = {total % 26} -> {letter(total)}")

for a, b in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    diff = number(a) - number(b)
    print(f"{a} - {b} -> {number(a)} - {number(b)} = {diff}, {diff} % 26 = {diff % 26} -> {letter(diff)}")
'''),
    md(f"""
Our **judge** of English will be the **bigrams**, the pairs of consecutive letters. In English `TH`, `HE`, `ER`, `IN` are very frequent, while `QX` or `ZK` hardly ever occur.
We counted the bigrams of *Pride and Prejudice* by Jane Austen (1813, public domain, Project Gutenberg #1342, about {LETTERS:,} letters). The `score` of a text is the sum of the logarithms of the probabilities of its pairs (with a +1 on every pair, so that pairs never seen do not wipe everything out). **The higher the score, the more the text sounds like English.** Scores are negative numbers: about -5 per pair is what English text gets, -6 or lower is scrambled, around -10 is noise.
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

for trial in ["THEPATROLISHERE", "HTEAPRTOLSIHREE", "QXZKWJVBNMPLTRS"]:
    print(f"{{trial:18}} {{score(trial) / (len(trial) - 1):6.2f}} per pair")
'''),
    md("""
## 1. A key as long as the message: the book key

Two correspondents own the **same copy of a book**. The letters of the book, one after another, are the key: the first letter of the message is added to the first letter of the book, and so on. Nothing repeats, because a book is long. William Friedman called this a **running key** (the key *runs* through the text without going round).

Our book is the opening of *Wuthering Heights* (Emily Brontë, 1847, public domain, from Project Gutenberg #768), the same one used in the article. Below are its first 1,200 letters, spaces and punctuation removed with the same rule as the messages.
"""),
    code(f'''
BOOK = (
{BOOK_LINES}
)

print(len(BOOK), "letters of key available")
print(groups(BOOK[:60]))
'''),
    md("""
Now a new message, in several sentences. We encrypt it twice: once with a **short key** that goes round (`MOOR`, four letters, like STAR in part 4) and once with the **book key**. Then we do the Kasiski test of part 4: we look for **sequences of four letters that appear more than once** in the ciphertext. With a short key, a repeated piece of message that falls at the same point of the round gives the same piece of ciphertext, and the distance between the two copies is a multiple of the key length.
"""),
    code('''
text = """The captain asked the engineers to repair the bridge before the winter, because the army needs the bridge to carry the supplies to the northern villages. The engineers answered that the bridge was older than the town and that the river had weakened the stones. The captain replied that the stones would hold until the first snow and that the army would pay for the repairs."""
message = normalize(text)
print(len(message), "letters")

def repeated_sequences(ciphertext, length=4):
    """Every sequence of `length` letters that appears at least twice, with the places where it starts."""
    seen = {}
    for i in range(len(ciphertext) - length + 1):     # a window sliding one letter at a time
        # setdefault creates an empty list the first time a sequence is seen, then we add the position
        seen.setdefault(ciphertext[i:i + length], []).append(i)
    # we keep only the sequences seen at least twice
    return {s: places for s, places in seen.items() if len(places) > 1}

short_key = "MOOR"
# the short key is repeated enough times to cover the message, then the excess is cut off with [:len(message)]
with_short = add(message, (short_key * 200)[:len(message)])
with_book = add(message, BOOK[:len(message)])

for name, ciphertext in [("short key MOOR", with_short), ("book key", with_book)]:
    found = repeated_sequences(ciphertext)
    print(f"{name}: {len(found)} repeated sequences of 4 letters")
    for sequence, places in list(found.items())[:4]:
        print("   ", sequence, "at", places, "-> distance", places[1] - places[0])
'''),
    md("""
With the short key the same sequences come back and their distances (16, 48, 72, 268...) are all **multiples of 4**: the key length is revealed. With the book key there is **nothing**: no repeats, no distances, nothing for Kasiski to use. Let us check it with the greatest common divisor of the distances, which is what part 4 used.
"""),
    code('''
from math import gcd
from functools import reduce

def kasiski_length(ciphertext):
    """Greatest common divisor of the distances between repeated sequences: the likely key length (or None)."""
    # zip(places, places[1:]) pairs each place with the next one: distance = difference between the two
    distances = [b - a for places in repeated_sequences(ciphertext).values()
                 for a, b in zip(places, places[1:])]
    # reduce applies gcd (greatest common divisor) to the whole list, two numbers at a time
    return reduce(gcd, distances) if distances else None

print("short key: the distances share the factor", kasiski_length(with_short))
print("book key: ", kasiski_length(with_book), "(no distances, no key length)")
'''),
    md("""
## 2. But a book is language: the computer drags a probable word

The book key defeats Kasiski, but it has a weakness: **the key is English text, and so is the message**. Two English texts added together are not random noise.

The attacker's tool is the **crib** (a *probable word*: a word we bet is in the message). If the word `MIDNIGHT` is in the message at some position, then **ciphertext minus word = the key at that position**. We do not know the position, so we try all of them: this is **crib dragging** (we *drag* the word along the ciphertext). At every position we get a piece of key, and we ask the judge: is this piece of key English? Only at the right position it is, because the key really is a piece of a book. At the other positions it is noise.

Here is a **new message** (not the one of the article), encrypted with a stretch of the book that starts somewhere in the middle. The notebook knows the message; the eavesdropper, and we from now on, only see the ciphertext.
"""),
    code('''
secret_message = normalize("The patrol will cross the river at midnight, so keep the lanterns dark and the horses quiet until the signal comes from the hill")
start = 200                                    # where in the book the key starts: unknown to the eavesdropper
book_key = BOOK[start:start + len(secret_message)]
new_ciphertext = add(secret_message, book_key)
print(groups(new_ciphertext), "-", len(new_ciphertext), "letters")
'''),
    md("""
We drag `MIDNIGHT` along the ciphertext. For every position we subtract the word from the ciphertext, we get a candidate piece of key and we give it a score; the table shows the five best, with the score per pair.
"""),
    code('''
def drag(ciphertext, word):
    """All positions of a probable word, from the best to the worst: (score per pair, position, piece of key)."""
    results = []
    for position in range(len(ciphertext) - len(word) + 1):
        # if the word were here, ciphertext - word would give the piece of key used at that point
        piece = subtract(ciphertext[position:position + len(word)], word)
        results.append((score(piece) / (len(word) - 1), position, piece))   # per pair, so words of any length compare
    # tuples sort by their first element (the score); reverse=True puts the highest on top
    return sorted(results, reverse=True)

for s, position, piece in drag(new_ciphertext, "MIDNIGHT")[:5]:
    print(f"position {position:3}   key piece {piece}   {s:6.2f} per pair")
'''),
    md("""
The best position is the first one, and its key piece `ISTSHEAV` reads like English: *...ist's Heav...*. The runner-up, `THTENIEP`, and the others are noise.

Now we **extend**. We know a piece of the key and a piece of the message; both are English, so we alternate guesses. The helper `reveal` takes a guess about the *key* or about the *message* at a position, and shows what the other one is.
"""),
    code('''
def reveal(ciphertext, position, guess, is_key):
    """If `guess` is the key (or the message) at `position`, what is the message (or the key) there?"""
    piece = ciphertext[position:position + len(guess)]
    return subtract(piece, guess)             # ciphertext - key = message, and ciphertext - message = key

# The key piece ISTSHEAV looks like "...ist's Heav..." -> we bet the key goes on with HEAVEN.
print(reveal(new_ciphertext, 28, "ISTSHEAVEN", is_key=True), " <- the message at positions 28-37")
'''),
    md("""
The message now reads `MIDNIGHTSO`: *...midnight, so...* The bet was right. We continue: after "so" a verb is likely. We bet on the message `SOKEEP` and read the key it gives.
"""),
    code('''
print(reveal(new_ciphertext, 28, "MIDNIGHTSOKEEP", is_key=False), " <- the key at positions 28-41")
'''),
    md("""
The key now reads `ISTSHEAVENANDM`: *...ist's Heaven and M...*. If you have read the novel you know what comes next (*a perfect misanthropist's Heaven: and Mr Heathcliff...*); if not, any English reader sees that a name is coming. Each guess in one text gives us letters of the other, and both must keep reading as English. This is how Friedman and the others worked: **the computer ranks, the human guesses the words**.

One last remark. Here we **have** the book (we are the correspondents, or we stole a copy). In that case the attack is even simpler: try **every starting point** of the book and keep the best.
"""),
    code('''
# max with key=... returns the starting point whose decrypted text scores highest
best = max(range(len(BOOK) - len(new_ciphertext) + 1),
           key=lambda s: score(subtract(new_ciphertext, BOOK[s:s + len(new_ciphertext)])))
print("The key starts at letter", best, "of the book")
print(subtract(new_ciphertext, BOOK[best:best + len(new_ciphertext)]))
'''),
    md("""
So the book key is **not** a good key: it is language, and it can be dragged. It is fine only against someone who does not know the book *and* has no idea where it is. And the *only* thing that cannot be dragged is a key that is **not** language: a random one.

## 3. The one-time pad done right: a random key

For a true one-time pad the key must be random, as long as the message, and used once. In Python the module `random` is **not** suitable for secrets (its numbers are predictable by design); the module **`secrets`** takes randomness from the operating system, as used for passwords and cryptographic keys.
"""),
    code('''
import secrets

def random_key(length):
    """A random key of capital letters, one letter per letter of the message."""
    # secrets (not random) asks the operating system for randomness: it cannot be predicted.
    # The underscore `_` says that we do not need the loop counter, we just repeat `length` times
    return "".join(letter(secrets.randbelow(26)) for _ in range(length))

plaintext = normalize("Send the parcel to the old mill when the bell rings")
key = random_key(len(plaintext))
ciphertext = add(plaintext, key)

print("message:   ", groups(plaintext))
print("key:       ", groups(key))
print("ciphertext:", groups(ciphertext))
print("decrypted: ", groups(subtract(ciphertext, key)))
'''),
    md("""
Run the cell again: the key, and so the ciphertext, change every time. The same message becomes any text.

Computers do not work with 26 letters but with **bytes** (numbers from 0 to 255). The one-time pad on bytes uses the operation **XOR** (*exclusive or*): for every bit, the result is 1 if the two bits are different, 0 if they are equal. XOR has a nice property, which we saw in the notes of the article: **doing it twice with the same key gives the message back**, so encrypting and decrypting are the same operation.
"""),
    code('''
def xor(data, key):
    """XOR byte by byte between data and key (same length) -> new bytes."""
    # a ^ b is the XOR: each bit of the result is 1 only if the two bits are different
    return bytes(d ^ k for d, k in zip(data, key))

# encode turns text into bytes (the "é" takes two bytes in UTF-8); bytes are what the computer really encrypts
message_bytes = "Send the parcel to the old mill: the café is closed.".encode("utf-8")   # accents and punctuation are fine now
key_bytes = secrets.token_bytes(len(message_bytes))     # random bytes from the system

encrypted = xor(message_bytes, key_bytes)
# .hex() writes each byte as two hexadecimal digits (0-9 and a-f), so that we can read it
print("key (hex):       ", key_bytes.hex())
print("encrypted (hex): ", encrypted.hex())
print("encrypted twice: ", xor(encrypted, key_bytes).decode("utf-8"))   # decode: from bytes back to text
'''),
    md("""
## 4. Why it is perfect: every message is possible

Take an intercepted ciphertext of 12 letters. The attacker does not know the key. We show that **for any message of 12 letters there is a key that produces exactly this ciphertext**: just subtract the message from the ciphertext, letter by letter.
"""),
    code('''
intercepted = add(normalize("Fire at sunset"), random_key(12))      # we do not print the message: nobody knows it
print("intercepted:", groups(intercepted))

for wish in ["SAILATMIDDAY", "CLOSETHEGATE", "OPENTHEDOORS", "SENDTHEMONEY", "XQZJKWPLMNBV"]:
    assert len(wish) == len(intercepted)                 # the check stops with an error if the lengths differ
    needed_key = subtract(intercepted, wish)
    assert add(wish, needed_key) == intercepted          # check: this key really gives this ciphertext
    print(f"if the message was {wish}, the key was {needed_key}")
'''),
    md("""
Every message is possible, even the nonsense one `XQZJKWPLMNBV`, and each comes with **one** key. If the keys are drawn at random, all are **equally likely**: no message is more credible than another, so the ciphertext reveals nothing except the length. This is **perfect secrecy**.

How many keys are there? 26 choices for each of the 12 letters:
"""),
    code('''
n = len(intercepted)
# {26 ** n:,} writes the number with thousands separators
print(f"26^{n} = {26 ** n:,} possible keys, one for each of the {26 ** n:,} messages of {n} letters")
print(f"for 100 letters: a number with {len(str(26 ** 100))} digits")
'''),
    md("""
Note the difference from the book key of section 2: there we could discard the keys that did not look like English, and only one reading survived. With a random key **no** key can be discarded.

## 5. When the key is used twice: the two-time pad

Now the mistake behind the Venona project (the same key sheets were printed twice): two messages **M1** and **M2** encrypted with the **same** key K. The eavesdropper subtracts the two ciphertexts:

**C1 − C2 = (M1 + K) − (M2 + K) = M1 − M2**

The key has vanished, and what is left is the difference of two English texts: no longer random. Let us build a new pair (the notebook knows the two messages and the key; we pretend we only see the ciphertexts).
"""),
    code('''
message1 = normalize("The meeting will take place on the island and nobody must know the reason")
message2 = normalize("Fetch the maps and the weather reports from the northern harbour at dawn")
assert len(message1) == len(message2)

reused_key = random_key(len(message1))           # the same key used twice: the mistake
cipher1 = add(message1, reused_key)
cipher2 = add(message2, reused_key)

print("C1:", groups(cipher1))
print("C2:", groups(cipher2))

difference = subtract(cipher1, cipher2)
print("C1 - C2:", groups(difference))
print("it is exactly M1 - M2:", difference == subtract(message1, message2))
'''),
    md("""
From now on we only use `cipher1`, `cipher2` and `difference`. The crib dragging is the same, with one change: if the word is in **message 1**, then **message 2 = word − difference** at that position; if it is in **message 2**, then **message 1 = word + difference**. At the right position the *other* message also turns into English, with no guess about the key at all. We try both cases at every position and score the other message's piece. Our probable word: `MEETING`.
"""),
    code('''
def drag_two(difference, word):
    """Try the word in message 1 and in message 2 at every position: (score per pair, position, in which message, piece of the other)."""
    results = []
    for position in range(len(difference) - len(word) + 1):
        d = difference[position:position + len(word)]
        in_1 = subtract(word, d)                  # if the word is in message 1, this is message 2
        in_2 = add(word, d)                       # if the word is in message 2, this is message 1
        results.append((score(in_1) / (len(word) - 1), position, 1, in_1))
        results.append((score(in_2) / (len(word) - 1), position, 2, in_2))
    return sorted(results, reverse=True)

for s, position, which, other in drag_two(difference, "MEETING")[:5]:
    print(f"word in message {which} at position {position:2}   the other message reads {other}   {s:6.2f} per pair")
'''),
    md("""
The best line says: if `MEETING` is in message 1 at position 3, message 2 reads `CHTHEMA` there: *...ch the ma...*, a piece of English. We keep it and we **reconstruct** the two messages by alternating guesses, as in section 2. The helper `put` writes a guessed word into one message and shows what appears in the other (dots are the letters we do not know yet).
"""),
    code('''
# two lists of "." as long as the message: as we guess pieces, we write them in place of the dots
known1 = ["."] * len(difference)
known2 = ["."] * len(difference)

def put(which, position, word):
    """The word is in message `which` at `position`: write it, and write what it gives in the other message."""
    d = difference[position:position + len(word)]
    other = subtract(word, d) if which == 1 else add(word, d)
    first, second = (word, other) if which == 1 else (other, word)
    for i in range(len(word)):                  # one letter at a time, in both messages
        known1[position + i], known2[position + i] = first[i], second[i]
    print("message 1:", "".join(known1))
    print("message 2:", "".join(known2))
    print()

put(1, 3, "MEETING")
'''),
    md("""
Message 2 shows `CHTHEMA` at positions 3-9: the start of a sentence that looks like *fetch the maps*. Let us bet on it, writing `FETCHTHEMAPS` at position 0 of message 2.
"""),
    code('''
put(2, 0, "FETCHTHEMAPS")
'''),
    md("""
Message 1 now reads `THEMEETINGWI`: *the meeting wi...*, it can only continue with *will*. And in message 2, after *maps* we expect *and the...*
"""),
    code('''
put(1, 0, "THEMEETINGWILL")
put(2, 12, "ANDTHEWEATHER")
'''),
    md("""
Message 1 now reads *take place on*: we bet on *the island*, and message 2 answers with *reports fr...*. We then write the rest of message 2 (*from the northern harbour at dawn*) in one go.
"""),
    code('''
put(1, 14, "TAKEPLACEONTHEISLAND")
put(2, 25, "REPORTSFROMTHENORTHERNHARBOURATDAWN")
'''),
    md("""
Message 2 is now complete, and so is message 1: once one of the two is known, the difference gives the other for free. Both are read. Now the final check, which shows what we have really recovered: **the key**. Subtracting each message from its own ciphertext must give the same sequence of random letters, and it does.
"""),
    code('''
recovered1 = "".join(known1)      # from list of letters to string
# with a known message the key follows at once: key = ciphertext - message
recovered2 = "".join(known2)
print("key from message 1:", groups(subtract(cipher1, recovered1)))
print("key from message 2:", groups(subtract(cipher2, recovered2)))
print("same key:", subtract(cipher1, recovered1) == subtract(cipher2, recovered2) == reused_key)
print("the messages are", recovered1 == message1 and recovered2 == message2 and "correct" or "not correct")
'''),
    md("""
That is the Venona story in a few lines: nobody ever *found* the key, and nobody had to. Reusing it **once** was enough to put the two messages on the table. For the key of a one-time pad "used once" is not a recommendation, it is **the condition** that holds the whole thing up.

(In the real Venona the messages were first a *code* of four-digit groups, and then the key was added digit by digit: the work was much harder than here. But the principle is the one you just ran.)
"""),
    md(f"""
## To go further

- The full story, Shannon's proof and the two puzzles are in the **[article of part 5]({ART})**. To refresh your memory: **[part 1]({ART.replace("part-5", "part-1")})** (Caesar and frequency analysis, with [its notebook]({NB1})).
- In **[part 6]({ART6})** we read the Zimmermann telegram of 1917, see the difference between a code and a cipher, and meet transposition, with its own lab.
- All the parts of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. The bigrams are counted on Jane Austen's* Pride and Prejudice *(1813, Project Gutenberg #1342, public domain); the book key is the opening of Emily Brontë's* Wuthering Heights *(1847, Project Gutenberg #768, public domain). All the messages in this notebook are invented.*
"""),
]

nb = notebook(cells)

if "--execute" in sys.argv:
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
        cell["outputs"] = outs
        cell["execution_count"] = count

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("written", OUT)
