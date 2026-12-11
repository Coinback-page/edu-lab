"""Build the English notebook for 'Cryptography, part 10' (key exchange: Diffie-Hellman, RSA, key length).

Usage: python tools/build_scambio_chiavi_en.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
Numbers deliberately differ from the article (its puzzle, its worked example and its 3 x 5 example).
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/10-key-exchange-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-10/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

# Numbers of the exercises, solved here so that the hidden solutions in the markdown are computed, never typed by hand.
EX1_BASE, EX1_EXP, EX1_MOD = 7, 222, 19
EX1_RES = pow(EX1_BASE, EX1_EXP, EX1_MOD)
EX2_P, EX2_Q, EX2_E, EX2_MSG = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_MSG < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_ENC = pow(EX2_MSG, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_SECRET_A, EX3_SECRET_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_SECRET_A, EX3_P), pow(EX3_G, EX3_SECRET_B, EX3_P)
EX3_K = pow(EX3_B, EX3_SECRET_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_SECRET_B, EX3_P)
# the three exercises must not reuse the article's numbers
assert EX3_P not in (13, 53) and EX2_N != 15 and EX3_A not in (7, 12)
assert len(str(2 ** 2048)) == 617   # a 2048-bit number has 617 decimal digits (used in the text)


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
# Key exchange in Python: Diffie-Hellman, RSA and key length

This is the lab for **[part 10 of the cryptography series]({ART})** of CoinBack Edu.
The article has the history and the puzzle to solve by hand: **solve it there first**, its solution is not here. In this notebook we use other numbers.

We work in six steps:

1. **clock arithmetic** (remainders and powers) by hand and with `pow()`;
2. the **Diffie-Hellman key exchange** with small numbers, with the secrets chosen by you;
3. **Eve**, who hears the public line and tries every exponent: how long it takes as p grows, and why real numbers have about 617 digits;
4. a **miniature RSA**: generating keys with small primes, encrypting and decrypting;
5. **factorisation** by trial division and how the time grows with the number of digits;
6. three **exercises** for you, with hidden solutions.

To run a cell: click it and press **Shift + Enter**. Run the cells in order. You can change any line, you will not break anything. The whole notebook runs in under half a minute.
"""),
    md("""
## 1. Clock arithmetic

The **remainder** of a division is what is left over: 47 divided by 5 is 9 with remainder 2, because 47 = 9 × 5 + 2. In Python the remainder is written `%`: `47 % 5` is 2.

A clock works like this: if it is 9 o'clock and you add 5 hours, the dial shows 2, not 14. The **modulus** is the number of hours on the dial (here 12): after every full turn you start again from 0.

An **exponent** says how many times a number (the **base**) is multiplied by itself: 2^4 = 2 × 2 × 2 × 2 = 16. In Python raising to a power is written `**`.

A **prime number** is a number greater than 1 that is divisible only by 1 and by itself (7, 23, 101). The dial of the key exchange has a prime number of hours, which we call **p**.
"""),
    code('''
# Remainder and a 12-hour clock
DIVIDEND, DIVISOR = 47, 5
print(f"{DIVIDEND} = {DIVIDEND // DIVISOR} x {DIVISOR} + {DIVIDEND % DIVISOR}")   # // = whole quotient, % = remainder

DIAL_HOURS = 12
START_HOUR, HOURS_TO_ADD = 9, 5
print("hour on the dial:", (START_HOUR + HOURS_TO_ADD) % DIAL_HOURS)


# Modular power "by hand": (base, exponent, modulus) -> base^exponent mod modulus, multiplying one step at a time
def power_mod_by_hand(base, exponent, modulus):
    result = 1
    for _ in range(exponent):                       # _ = we do not need the counter, only the repetition
        result = (result * base) % modulus          # take the remainder at every step: the numbers stay small
    return result


# The powers of a base on a dial of EXAMPLE_P hours: they come out "jumbled", with no obvious order
EXAMPLE_P, EXAMPLE_BASE = 23, 5
powers = [power_mod_by_hand(EXAMPLE_BASE, e, EXAMPLE_P) for e in range(1, EXAMPLE_P)]   # exponents 1 to 22
print(f"powers of {EXAMPLE_BASE} on a dial of {EXAMPLE_P} hours:", powers)
assert sorted(powers) == list(range(1, EXAMPLE_P))   # the 22 powers are all the numbers from 1 to 22, each once

# Python has a ready-made, much faster function: pow(base, exponent, modulus)
assert all(power_mod_by_hand(EXAMPLE_BASE, e, EXAMPLE_P) == pow(EXAMPLE_BASE, e, EXAMPLE_P) for e in range(1, 200))
print("pow() gives the same results")

# With 3 arguments pow() never builds the huge number: it needs a few dozen steps even for a 100-digit exponent
HUGE_EXPONENT = 10 ** 100
print("pow with a 101-digit exponent:", pow(EXAMPLE_BASE, HUGE_EXPONENT, EXAMPLE_P))
'''),
    md("""
Computing the power **is easy and fast** (`pow`, even with giant numbers). Going back, from the result to the exponent, has no shortcut: this is the **discrete logarithm**, and the security of the key exchange rests on this difficulty.

Notice one more thing: on the 23-hour dial the powers of 5 touch **every** number from 1 to 22. The base 5 is "well chosen". Not every base does this: try changing `EXAMPLE_BASE` to 2 or 22 and run again (the `assert` stops and tells you where).
"""),
    md("""
## 2. Diffie-Hellman with small numbers

Alice and Bob want to agree on a **key** (a secret number) on a line where Eve can hear. They proceed like this:

1. They make the modulus **p** and the base **g** public.
2. Alice picks a secret number **a** and sends **A = g^a mod p**. Bob picks **b** and sends **B = g^b mod p**.
3. Alice computes **B^a mod p**, Bob computes **A^b mod p**. The result is the same, because both get g^(a·b) mod p: it is the **shared key K**.

Eve knows p, g, A and B, but neither a nor b.
"""),
    code('''
P_DH, G_DH = 23, 5              # public: the modulus (a prime) and the base
SECRET_ALICE = 9                # Alice's secret: change it (a number from 2 to 21)
SECRET_BOB = 14                 # Bob's secret: change this one too


# Public number: (base, secret, modulus) -> base^secret mod modulus, the one that can be said out loud
def public_number(g, secret, p):
    return pow(g, secret, p)


A = public_number(G_DH, SECRET_ALICE, P_DH)       # Alice sends A
B = public_number(G_DH, SECRET_BOB, P_DH)         # Bob sends B
print(f"Eve hears: p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

key_alice = pow(B, SECRET_ALICE, P_DH)            # Alice uses Bob's number and her own secret
key_bob = pow(A, SECRET_BOB, P_DH)                # Bob uses Alice's number and his own secret
print("Alice's key:", key_alice)
print("Bob's key:  ", key_bob)
assert key_alice == key_bob                       # the same key, and no secret was ever spoken

# The key is used with an ordinary cipher: here Caesar's shift (part 1 of the series).
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABET_LENGTH = len(ALPHABET)


# Caesar: (text, shift) -> text with every letter moved forward by "shift" places (backward if negative)
def caesar(text, shift):
    return "".join(ALPHABET[(ALPHABET.index(c) + shift) % ALPHABET_LENGTH] for c in text)


WORD = "SUNSET"
shift = key_alice % ALPHABET_LENGTH
assert shift != 0, "with shift 0 the word would not change: pick other secrets"
encrypted = caesar(WORD, shift)                   # Alice encrypts with the shared key
print(f"Alice encrypts {WORD} with shift {shift}: {encrypted}")
print("Bob decrypts:", caesar(encrypted, -key_bob % ALPHABET_LENGTH))   # -K mod 26 = move back by K places
assert caesar(encrypted, -key_bob % ALPHABET_LENGTH) == WORD
'''),
    md("""
Diffie-Hellman **does not encrypt the message**: it only gets Alice and Bob to agree on a key, which they then use with any cipher.

Try changing the two secrets and run again. Try a bigger modulus too: **p = 101** and **g = 2** (here as well the powers of 2 touch every number from 1 to 100).
"""),
    md("""
## 3. Eve tries every exponent

Eve wants to find a starting from A: she looks for the exponent that gives A. Knowing no shortcut, she **tries 1, 2, 3, ...** until `g^exponent mod p` equals A. The number of attempts is at most p − 1.

With a small modulus it takes an instant. Let us measure how long it takes **as p grows**. We pick primes with 3, 4, 5, 6 and 7 digits and, to measure the worst case, a secret near the end of the cycle (Eve has to try almost all of them).
"""),
    code('''
import math
import time
import numpy as np
import matplotlib.pyplot as plt


# Primality by division: n is prime if no number from 2 up to the square root of n divides it
def is_prime(n):
    if n < 2:
        return False
    divisor = 2
    while divisor * divisor <= n:           # it is enough to go up to the square root of n
        if n % divisor == 0:
            return False
        divisor += 1
    return True


# Next prime: (n) -> the smallest prime greater than or equal to n
def prime_from(n):
    while not is_prime(n):
        n += 1
    return n


# Prime divisors of a number (without repeats): needed to recognise a "well chosen" base
def prime_divisors(n):
    primes, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            primes.add(d)
            n //= d
        d += 1
    if n > 1:
        primes.add(n)
    return primes


# Well chosen base: the smallest g whose powers touch every number from 1 to p-1
def find_base(p):
    for g in range(2, p):
        # g is fine if g^((p-1)/q) mod p is not 1 for any prime divisor q of p-1
        if all(pow(g, (p - 1) // q, p) != 1 for q in prime_divisors(p - 1)):
            return g


# Eve's attack: (g, A, p) -> (exponent found, number of attempts), trying 1, 2, 3, ... one at a time
def discrete_log(g, A, p):
    value = 1
    for exponent in range(1, p):
        value = (value * g) % p             # g^exponent mod p, one step at a time
        if value == A:
            return exponent, exponent


DIGITS_TO_TRY = [3, 4, 5, 6, 7]             # how many digits p has (each row has one more: 10 times larger)
DISTANCE_FROM_END = 2                       # the secret is p - 2: almost the last possible exponent
rows = []                                   # (digits, p, attempts, seconds)
for digits in DIGITS_TO_TRY:
    p = prime_from(10 ** (digits - 1))      # the smallest prime with that many digits
    g = find_base(p)
    secret = p - DISTANCE_FROM_END
    A_test = pow(g, secret, p)
    t0 = time.perf_counter()                # high-resolution clock
    found, attempts = discrete_log(g, A_test, p)
    seconds = time.perf_counter() - t0
    assert pow(g, found, p) == A_test       # Eve found an exponent that works
    rows.append((digits, p, attempts, seconds))
    print(f"p with {digits} digits ({p:>8}): {attempts:>8} attempts, {seconds:8.4f} seconds")

digits_v, p_v, attempts_v, seconds_v = zip(*rows)   # zip(*...) splits the columns of the table
fig, axis = plt.subplots(figsize=(6, 3.8))
axis.loglog(p_v, attempts_v, "o-", color="#555555")   # log scale on both axes: 10 times p = about 10 times the attempts
axis.set_xlabel("p (log scale)")
axis.set_ylabel("Eve's attempts (log scale)")
axis.set_title("Trying every exponent")
plt.tight_layout()
plt.show()
'''),
    md("""
Every extra digit in p multiplies the attempts (and the time) by about **10**. The time grows like p, that is, **exponentially in the number of digits**. Let us do the calculation for a real p.

A **2048-bit** number has **617 decimal digits**. How long would Eve take with the same method, even assuming a computer far faster than ours?
"""),
    code('''
REAL_P_DIGITS = 617                         # decimal digits of a 2048-bit number
SECONDS_PER_YEAR = 365 * 24 * 3600
UNIVERSE_AGE_YEARS = 13.8e9                 # about 13.8 billion years
SPEED_FACTOR = 10 ** 9                      # a generous assumption: a billion times faster than our code

seconds_per_attempt = seconds_v[-1] / attempts_v[-1]           # measured on the last row
log10_attempts = REAL_P_DIGITS - 1                              # about 10^616 attempts
log10_years = (log10_attempts + math.log10(seconds_per_attempt / SPEED_FACTOR)
               - math.log10(SECONDS_PER_YEAR))                  # logarithms: the numbers are too big for floats
print(f"attempts: about 10^{log10_attempts}")
print(f"years: about 10^{log10_years:.0f}")
print(f"age of the universe: about 10^{math.log10(UNIVERSE_AGE_YEARS):.0f} years")
assert log10_years > 500
'''),
    md("""
Conclusion: trying every exponent is not an option. With a 7-digit p a laptop needs a fraction of a second; with 617 digits the time exceeds the age of the universe by hundreds of orders of magnitude.

An honest caveat: trying everything is the **worst** method. For real numbers there are much cleverer algorithms that need less work. This is why real sizes are chosen far larger than would be enough against trying every exponent, and why standards bodies such as NIST give 2048 bits as the minimum.
"""),
    md("""
## 4. A miniature RSA

RSA (from the initials of Rivest, Shamir and Adleman) is another public-key system: two different keys, one to **encrypt** (public) and one to **decrypt** (private). You generate them like this:

1. Pick two prime numbers **p** and **q** and compute **n = p × q**.
2. Compute **φ = (p − 1) × (q − 1)**. It is the secret number of "turns" needed to build the private key.
3. Pick a public exponent **e** that has no divisor in common with φ.
4. Compute the private exponent **d** such that **e × d** leaves remainder 1 when divided by φ (`pow(e, -1, phi)` does it).

The public key is the pair (n, e). To encrypt a number **m** smaller than n: **c = m^e mod n**. To decrypt: **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # the two secret primes (tiny: this is a toy)
E_RSA = 17                      # public exponent
NUMBER_TO_ENCRYPT = 1234        # must be smaller than n

assert is_prime(P_RSA) and is_prime(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # public part of the key
phi = (P_RSA - 1) * (Q_RSA - 1)                     # kept secret
assert math.gcd(E_RSA, phi) == 1                    # gcd = greatest common divisor: e and phi must have none
d = pow(E_RSA, -1, phi)                             # private exponent (the inverse of e modulo phi)
print(f"public key: n = {n}, e = {E_RSA}")
print(f"private key: d = {d}   (phi = {phi} stays secret)")
assert (E_RSA * d) % phi == 1

assert NUMBER_TO_ENCRYPT < n
encrypted = pow(NUMBER_TO_ENCRYPT, E_RSA, n)        # encrypt with the PUBLIC key
decrypted = pow(encrypted, d, n)                    # decrypt with the PRIVATE key
print(f"{NUMBER_TO_ENCRYPT} -> {encrypted} -> {decrypted}")
assert decrypted == NUMBER_TO_ENCRYPT

# A short text: every letter becomes a number (A = 1, ..., Z = 26) and is encrypted on its own
RSA_WORD = "TATTOO"
numbers = [ALPHABET.index(c) + 1 for c in RSA_WORD]         # +1 because 0 would encrypt to 0
encrypted_numbers = [pow(m, E_RSA, n) for m in numbers]
print(RSA_WORD, "->", numbers, "->", encrypted_numbers)
back = "".join(ALPHABET[pow(c, d, n) - 1] for c in encrypted_numbers)
assert back == RSA_WORD
print("decrypted:", back)
'''),
    md("""
Notice that the letter T appears three times in "TATTOO" and **gives the same encrypted number every time**. Encrypting letter by letter is a substitution cipher, and letter frequencies (part 4 of the series) break it in an instant. Real RSA encrypts large blocks, with extra safeguards. Here what matters is the mechanism.

The security lies here: whoever knows only (n, e) can work out d if they manage to **factor n**, that is, find p and q again. With n = 2773 it is easy. Let us see how the effort grows.
"""),
    md("""
## 5. Factoring by division

The simplest method is **trial division**: try dividing n by 2, 3, 4, ... until a division is exact. It is enough to go up to the square root of n. With numbers of many digits the work grows quickly. We measure with n = p × q, where p and q have 3, 4, 5, 6 and 7 digits (worst case: the two factors are close).
"""),
    code('''
# Factoring by division: (n) -> (first factor found, divisions tried); odd divisors after 2
def factor(n):
    if n % 2 == 0:
        return 2, 1
    tried = 1
    divisor = 3
    while divisor * divisor <= n:           # beyond the square root of n there cannot be a smaller factor
        tried += 1
        if n % divisor == 0:
            return divisor, tried
        divisor += 2                        # odd numbers only
    return n, tried                         # no divisor: n is prime


# Eve against the miniature RSA of the previous section: she recovers p and q from n and then the private key
factor_found, _ = factor(n)
assert factor_found in (P_RSA, Q_RSA)
eve_phi = (factor_found - 1) * (n // factor_found - 1)
eve_d = pow(E_RSA, -1, eve_phi)
print(f"Eve factored {n} = {factor_found} x {n // factor_found} and worked out d = {eve_d}")
assert eve_d == d

# How the work grows with the digits
factor_rows = []                            # (digits of n, divisions tried, seconds)
for digits in [3, 4, 5, 6, 7]:
    small_prime = prime_from(10 ** (digits - 1))    # smaller factor: the first prime with "digits" digits
    large_prime = prime_from(small_prime + 1)       # the next prime: the two factors are close
    number = small_prime * large_prime
    t0 = time.perf_counter()
    found, tried = factor(number)
    seconds = time.perf_counter() - t0
    assert found == small_prime
    factor_rows.append((len(str(number)), tried, seconds))
    print(f"n with {len(str(number)):>2} digits: {tried:>8} divisions, {seconds:8.4f} seconds")

digits_n, divisions, seconds_f = zip(*factor_rows)
fig, axis = plt.subplots(figsize=(6, 3.8))
axis.semilogy(digits_n, divisions, "o-", color="#555555")   # log scale vertically: a straight line = exponential growth
axis.set_xlabel("digits of n")
axis.set_ylabel("divisions tried (log scale)")
axis.set_title("Factoring by division")
plt.tight_layout()
plt.show()

ratio = divisions[-1] / divisions[-2]       # how many times the work grows when n gets 2 more digits
print(f"with 2 more digits in n the work is about {ratio:.0f} times larger")
assert 5 < ratio < 20                       # about 10 times per 2 digits: the work grows like the square root of n
'''),
    md("""
Every **two** extra digits in n the work by division grows by about **10 times**: it grows like the square root of n. For a 617-digit n it would take about 10^308 divisions. Here too there are methods much cleverer than trial division, which researchers have used to factor numbers of hundreds of digits; but no known method makes a well-chosen 617-digit n easy. This is why RSA keys get longer over the years instead of staying the same.
"""),
    md(f"""
## 6. Three exercises for you

Try on your own first, then open the solution.

**Exercise 1: a power on the dial.** What is {EX1_BASE}^{EX1_EXP} mod {EX1_MOD}? Compute it with `pow` and then, if you like, with `power_mod_by_hand`.
"""),
    code(f'''
# Exercise 1
print(pow({EX1_BASE}, {EX1_EXP}, {EX1_MOD}))   # then try changing the numbers
'''),
    md(f"""
<details>
<summary>Solution to exercise 1</summary>

The result is **{EX1_RES}**. The code `pow({EX1_BASE}, {EX1_EXP}, {EX1_MOD})` computes it directly. If you list the powers of {EX1_BASE} on the {EX1_MOD}-hour dial with `power_mod_by_hand` you see that they repeat in turns: that is why even a huge exponent gives a small number.
</details>
"""),
    md(f"""
**Exercise 2: an RSA of your own.** With p = {EX2_P}, q = {EX2_Q} and e = {EX2_E}, find n, φ and d, then encrypt the number {EX2_MSG} and check that decrypting gives {EX2_MSG} back.
"""),
    code(f'''
# Exercise 2: write the code yourself, using the variables of section 4 as a model
P_EX, Q_EX, E_EX, MSG_EX = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_MSG}
# n = ...
# phi = ...
# d = pow(E_EX, -1, phi)
# encrypted = ...
'''),
    md(f"""
<details>
<summary>Solution to exercise 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (indeed {EX2_E} × {EX2_D} = {EX2_E * EX2_D} leaves remainder 1 when divided by {EX2_PHI}).
The number {EX2_MSG} encrypts to **{EX2_ENC}**, and decrypting with d gives {EX2_MSG} back.
</details>
"""),
    md(f"""
**Exercise 3: you are Eve.** On a public line you hear p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alice) and B = {EX3_B} (Bob). Find Alice's secret with `discrete_log`, then compute the shared key.
"""),
    code(f'''
# Exercise 3: use discrete_log(g, A, p) from section 3 and then pow(B, a, p)
P_EVE, G_EVE, A_EVE, B_EVE = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Solution to exercise 3</summary>

`discrete_log({EX3_G}, {EX3_A}, {EX3_P})` finds a = **{EX3_SECRET_A}**. The key is `pow({EX3_B}, {EX3_SECRET_A}, {EX3_P})` = **{EX3_K}**. You can check from the other side: Bob's secret is {EX3_SECRET_B} and `pow({EX3_A}, {EX3_SECRET_B}, {EX3_P})` gives the same {EX3_K}.
</details>
"""),
    md(f"""
## Going further

- The history and the puzzle to solve by hand are in the **[article of part 10]({ART})**.
- All the parts of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text under CC BY 4.0. The numbers and words are invented for this notebook. Sources cited: W. Diffie and M. E. Hellman, "New Directions in Cryptography", IEEE Transactions on Information Theory, 1976; R. L. Rivest, A. Shamir and L. Adleman, "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems", Communications of the ACM, 1978; NIST SP 800-57 Part 1 Rev. 5, 2020.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT, "cells:", len(cells))

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
    t0 = time.time()
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print(f"execution OK ({time.time() - t0:.1f} s including startup)")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
