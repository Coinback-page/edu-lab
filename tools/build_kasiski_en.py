"""Build and execute the English notebook for 'Cryptography, part 4' (how Vigenere fell: Kasiski, index of coincidence, columns).

Usage: python tools/build_kasiski_en.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
The language-neutral code lives in tools/kasiski_core.py; this file holds everything written in English.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "en/cryptography/04-kasiski-method-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/intl/blog/edu/cryptography-part-4/?{UTM}"
ART5 = f"https://coinback.page/intl/blog/edu/cryptography-part-5/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/en/cryptography/01-caesar-cipher-python.ipynb"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/en/cryptography/03-vigenere-cipher-python.ipynb"

# English letter frequencies: the same approximate values as the part 1 notebook.
FREQ = {
    "A": 8.17, "B": 1.29, "C": 2.78, "D": 4.25, "E": 12.70, "F": 2.23, "G": 2.02,
    "H": 6.09, "I": 6.97, "J": 0.15, "K": 0.77, "L": 4.03, "M": 2.41, "N": 6.75,
    "O": 7.51, "P": 1.93, "Q": 0.10, "R": 5.99, "S": 6.33, "T": 9.06, "U": 2.76,
    "V": 0.98, "W": 2.36, "X": 0.15, "Y": 1.97, "Z": 0.07,
}

# Lewis Carroll, Alice's Adventures in Wonderland (1865; text of the 1866 edition), chapter I: the opening. Public domain; text from en.wikisource.org.
TEXT = ("Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: "
        "once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, "
        "\"and what is the use of a book,\" thought Alice, \"without pictures or conversations?\" "
        "So she was considering in her own mind, (as well as she could, for the hot day made her feel very sleepy and stupid,) "
        "whether the pleasure of making a daisy-chain would be worth the trouble of getting up and picking the daisies, "
        "when suddenly a white rabbit with pink eyes ran close by her. "
        "There was nothing so very remarkable in that; nor did Alice think it so very much out of the way to hear the Rabbit "
        "say to itself, \"Oh dear! Oh dear! I shall be too late!\" (when she thought it over afterwards, it occurred to her "
        "that she ought to have wondered at this, but at the time it all seemed quite natural;) but when the Rabbit actually "
        "took a watch out of its waistcoat-pocket, and looked at it, and then hurried on, Alice started to her feet, for it "
        "flashed across her mind that she had never before seen a rabbit with either a waistcoat-pocket, or a watch to take "
        "out of it, and, burning with curiosity, she ran across the field after it, and was just in time to see it pop down "
        "a large rabbit-hole under the hedge.")

V = {
    # --- tools
    "c_ord_a": 'in Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "the letters of the alphabet we use, A to Z",
    "c_group": "ciphertext is written in groups of 5 letters, as in old telegrams",
    "f_normalize": "normalize", "a_text": "text", "a_letter": "letter", "a_number": "number",
    "d_normalize": "Any text -> only capital letters A-Z, with no accents, spaces or punctuation.",
    "normalize_body": (
        "    # NFD splits a letter from its accent (\"é\" becomes \"e\" + accent)...\n"
        "    decomposed = unicodedata.normalize(\"NFD\", text.upper())\n"
        "    # ...so keeping only the characters between A and Z drops accents, spaces and punctuation together\n"
        "    return \"\".join(c for c in decomposed if \"A\" <= c <= \"Z\")"),
    "f_to_num": "letter_to_number", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "number_to_letter",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. The % 26 starts again from A after Z.",
    "c_mod": "the remainder of the division by 26 always lands between 0 and 25, even for a negative number",
    "f_encrypt": "encrypt", "a_key": "key", "a_shift": "shift",
    "d_encrypt": "Plaintext + key -> ciphertext (Vigenère): each letter moves forward by the value of the matching key letter.",
    "c_enumerate": "enumerate gives the position i together with the letter",
    "c_key_cycle": "the % makes the key start again from its first letter after the last one",
    "f_decrypt": "decrypt",
    "d_decrypt": "Ciphertext + key -> plaintext: the same sum, but with a minus.",
    "c_minus": "taking the shift away undoes the shift made when encrypting",
    "f_groups": "in_groups",
    "d_groups": "Text -> the same text split into groups of 5 letters, easier to read.",
    "c_groups": "range(0, len, 5) gives the positions 0, 5, 10, ...: from each one we cut a piece of 5 letters",
    "c_smoke": "quick test: ABC with key BCD gives BDF, and going back we return to ABC",
    # --- message
    "c_source": "# Lewis Carroll, Alice's Adventures in Wonderland (1865; text of the 1866 edition), chapter I, the opening. Public domain (en.wikisource.org).",
    "v_text": "text", "v_plain": "plain", "v_cipher": "cipher",
    "text": TEXT, "key": "LANTERN",
    "c_key": "7 letters, a word the reader does not know",
    "w_letters": "letters", "preview": "96",
    "c_roundtrip": "if the encryption is right, decrypting gives the starting text back (otherwise Python stops)",
    # --- Kasiski
    "c_min_seq": "we look for sequences of at least 3 letters",
    "c_max_key": "we try key lengths from 2 to 12",
    "long_seq": "8", "c_long_seq": "a repeat of 8 letters almost never happens by chance",
    "c_shown": "we only show the first 5",
    "w_long_found": "repeats of 8 letters (we show at most 5; pieces of one long repeat show up several times, shifted by one letter)",
    "c_list_slice": "list(...)[:5] takes only the first 5 items",
    "w_right_letters": "Key letters right:",
    "c_right_short": "how many letters of the key found match the real ones",
    "f_repeated": "repeated_sequences",
    "d_repeated": "Text -> dictionary {sequence: positions} for the sequences that appear at least twice (positions counted from 1).",
    "c_defaultdict": "a dictionary that creates an empty list by itself for every new sequence",
    "c_window": "a window sliding one letter at a time along the text",
    "c_pos1": "we count from 1, as in the article",
    "c_keep2": "we keep only the sequences seen at least twice",
    "f_distances": "distances", "a_repeated": "repeated",
    "d_distances": "Dictionary of repeats -> list of all distances between two occurrences of the same sequence.",
    "c_pairs": "all pairs of occurrences: if a sequence appears 3 times, there are 3 pairs",
    "f_multiples": "multiples", "a_dists": "dists",
    "d_multiples": "List of distances -> {L: how many distances are multiples of L}, for L from 2 to 12.",
    "c_multiples": "d % L == 0 means d divides by L with no remainder; sum(1 for ...) counts the cases where that happens",
    "f_estimate": "kasiski_length",
    "d_estimate": "List of distances -> the length that divides more distances than chance would.",
    "c_excess": "a random distance is a multiple of L with probability 1/L, so chance divides len/L distances. What counts is the excess over chance.",
    "c_max_key_fn": "max with key= picks the L with the highest excess",
    "v_repeated": "repeated", "v_dists": "dists",
    "w_seq3": "repeated sequences of 3 letters", "w_dists": "distances",
    "c_long_repeats": "Long repeats almost never happen by chance: we look at those first.",
    "v_long": "long", "w_positions": "positions", "w_distances": "distances",
    "c_one_seq": "distances between all the pairs of this one sequence",
    "v_counts": "counts",
    "c_chance": "how many distances we would expect to be divisible by L if they were random numbers",
    "w_header": "length | divisible | by chance | excess",
    "c_bar": "a bar of # as long as the excess",
    "w_estimate": "Length estimated by Kasiski:",
    "v_estimate": "length",
    # --- IC
    "f_ic": "coincidence_index",
    "d_ic": "Text -> probability that two letters picked at random (without putting back) are equal.",
    "c_counter": "Counter counts how many times each letter appears",
    "c_ic_formula": "for each letter: c ordered pairs (c * (c - 1)); we divide by all possible pairs, n * (n - 1)",
    "f_mean_ic": "mean_index",
    "d_mean_ic": "Text and length L -> the average coincidence index of the L columns.",
    "c_columns": "text[i::L] takes one letter every L, starting from the i-th: that is column i",
    "v_freq": "ENGLISH",
    "c_total_freq": "the percentages in the table add up to about 100: we divide by the total to get probabilities",
    "c_lang_ic": "sum of the squared probabilities: two equal letters in an English text",
    "c_random_ic": "if all 26 letters had the same probability",
    "w_lang_ic": "English index:", "w_random_ic": "random letters:",
    "c_zip": "zip pairs each length with its value",
    "c_bar_ic": "a longer bar for a higher index",
    "c_line": "dashed line: the index of real English text",
    "w_lang_line": "English", "w_random_line": "random letters",
    "w_x_label": "key length tried", "w_y_label": "average coincidence index",
    "c_close": "\"close to the highest\" means at least 90% of the top value",
    "c_highest": "the highest index found among all the lengths tried",
    "c_next": "next takes the first (shortest) length whose index is close to the highest",
    "w_first_high": "First length with an index close to the highest:",
    # --- chi-square
    "f_chi": "chi_distance", "a_column": "column",
    "d_chi": "Column and shift -> distance from English (chi-square): the smaller, the more the shifted-back column looks like English.",
    "c_observed": "how many times the column holds the letter that, shifted back, would become plain_letter",
    "c_expected": "how many times we would expect plain_letter in an English column this long",
    "c_chi_term": "each letter adds (observed - expected)^2 / expected: many big differences = not much like English",
    "f_best_shift": "best_shift",
    "d_best_shift": "Column -> (best shift, the two smallest distances).",
    "c_all_shifts": "we try all 26 possible shifts",
    "c_index_min": "index finds the position of the smallest value; sorted(...)[:2] keeps the two best",
    "f_find_key": "find_key",
    "d_find_key": "Ciphertext and length L -> the key of L letters (one letter per column).",
    "c_column_i": "column i holds the letters encrypted with the i-th letter of the key",
    "w_column": "column", "w_letter_key": "key letter", "w_distance_best": "best distance",
    "w_distance_second": "second",
    "v_found": "found_key", "w_found_key": "Key found:", "w_real_key": "real key:",
    "read_len": "120", "w_all_good": "Is the decrypted text identical to the original?",
    # --- failures
    "c_short_len": "36 letters = only 5 or 6 letters per column",
    "w_rep_short": "Repeated sequences found:",
    "c_rep_short": "with so little text there are none: Kasiski has nothing to work with",
    "c_tell_length": "We help the method: we tell it the right length ourselves. The columns are too short all the same.",
    "c_long_key": "# Now we change the key: a whole phrase (the first line of the poem that opens Carroll's book), that is, a long key.",
    "long_key": "ALLINTHEGOLDENAFTERNOON", "w_letters_key": "key letters",
    "f_best_ic_length": "length_by_index",
    "d_best_ic": "Text -> the length (from 2 to 40) with the highest average coincidence index.",
    "c_best_ic": "max with key= picks the L for which mean_index is largest",
    "c_sizes": "the same text, cut to different lengths: fewer and fewer letters per column",
    "c_kasiski_best": "the length that divides the most distances (\"--\" if there are no repeats)",
    "c_right": "how many letters of the key found match the real ones",
    "w_kasiski_says": "Kasiski says", "w_ic_says": "index says", "w_key_letters_ok": "key letters right",
    "c_given_length": "we give the method the right length, 23",
    "c_bar_scale": "each # is worth 0.0025 of index (index × 400), so the bars fit on one line",
    "c_max_tried": "we try lengths up to 40: with a long key the right length is not small",
    "freq_table": K.freq_literal(FREQ, "ENGLISH"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# The Kasiski method in Python: how the Vigenère cipher falls

This is the lab for **[part 4 of the cryptography series]({ART4})** from CoinBack Edu.
The article has Babbage, Kasiski and two puzzles to solve with the interactive tools: **solve them there first**, because this notebook contains neither their messages nor their keys.
Here we have a new message, encrypted with a new key, and the computer does the work: you watch how it goes about it.

A small map of the terms (each one is defined again as we go):

- **plaintext** and **ciphertext**: the message before and after encryption;
- **key**: the word that decides how far each letter moves; it repeats in a loop, so it has a **length**;
- **column**: the ciphertext letters encrypted with the *same* key letter (together they are one Caesar cipher);
- **repeat** and **distance**: a piece of ciphertext that shows up again, and how many letters lie between the two appearances.

We will do four things:

1. **Kasiski, automatically**: the computer finds the repeated sequences, measures the distances and proposes the key length;
2. **index of coincidence**: a second, independent measure that confirms the length;
3. **columns and chi-square**: split into columns, one per key letter, and break each column like a Caesar cipher: the key and the text come out on their own;
4. **when the method loses its grip**: a message that is too short, a key that is too long.

To run a cell: click it and press **Shift + Enter**. You can change any line, you will not break anything.
"""),
        K.md("""
## 0. The tools: letters as numbers

As in part 3, every letter is a number: A = 0, B = 1, … Z = 25. Encrypting with the key means **adding** the message and the key letter by letter (the key repeats in a loop);
if the sum goes past 25 we start again from 0 (this is called "modulo 26"). Decrypting means **subtracting**.
The functions below do exactly this and are called `encrypt` and `decrypt`. We will build all the other functions of the notebook as we go.
"""),
        K.code(tools),
        K.md("""
### The sums, step by step

Python knows letters as numeric codes (Unicode): `ord("A")` is 65, `ord("B")` is 66, and so on up to `ord("Z")` = 90. We want A = 0, so we subtract `ORD_A`.
The `% 26` ("remainder of the division by 26") starts again from A after Z. Let us try the extreme cases: two As, two Zs (the sum goes past 25 and has to "wrap around"), and A minus Z, which goes below zero:
in Python `%` always gives a result from 0 to 25, even with a negative number.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Two Zs add up to 50, and 50 % 26 = 24, which is Y. A minus Z is −25, and −25 % 26 = 1, which is B: encrypting is an addition that goes round in a circle.
"""),
        K.md("""
## 1. A new message

The text to encrypt is the opening of *Alice's Adventures in Wonderland* by Lewis Carroll (1865, public domain; text of the 1866 edition from en.wikisource.org): LENGTH letters once cleaned up.
The key has seven letters and is new (it is not one of those in the article). We put it in a constant `KEY` only to encrypt: **from here on the computer must behave like an enemy** who holds nothing but `cipher`, knowing neither the text nor the key.
The real text is only needed at the end, to check whether we guessed right.
""".replace("LENGTH", "1,025")),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, automatically

The idea from the article, in one line: if the same sequence of letters in the plaintext falls twice in the same phase of the key, it is encrypted the same way, and shows up again identical in the ciphertext.
The **distance** between the two appearances is then a **multiple of the key length**. Here the computer looks for *all* the 3-letter sequences that repeat, computes all the distances and counts, for each length from 2 to 12, how many distances it divides.

Two warnings. A 3-letter sequence can repeat by pure chance: these are "noise distances" and they divide at random. And small lengths (2, 3) divide many distances just because they are small.
Repeats of 8 letters, on the other hand, are almost always genuine: we print them separately.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
The computer found 107 repeated sequences of 3 letters, giving 163 distances. The 8-letter repeats are all pieces of a single long one, which comes back after 133 letters (133 = 7 × 19).

How to read the table: "divisible" is how many of the 163 distances are multiples of that length; "by chance" is how many we would expect if the distances were just any numbers (163 divided by the length); "excess" is the difference, that is, how much the length explains *beyond chance*.
The 2 divides `81` distances, but any numbers would give `81.5`: excess `-0.5`, nothing. The 7 divides `133` against the `23.3` of chance: excess `109.7`, far above everything else. The estimated length is 7.
"""),
        K.md("""
## 3. The index of coincidence: a second opinion

Kasiski looks at *repeats*. A different measure looks at *frequencies*: the **index of coincidence** (William Friedman, 1922). It is a probability: if I pick two letters at random from the same text, what is the probability that they are equal?

- In an **English** text some letters are far more common than the others (E, T, A, O), so we often pick two equal letters: the index is high.
- In a text **encrypted with several alphabets** the letters are mixed up and all roughly equally likely: the index moves towards 1/26, the value for random letters.

If we split the ciphertext into columns of the **right length**, each column is a single Caesar cipher: it has the shape of English again, and the column's index goes back up. With a wrong length every column mixes different shifts and the index stays low.
So we compute the average index over the columns for each length we try, and look at it in a chart. For the "English" reference we use the same frequency table as the part 1 notebook.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
How to read it: English has an index of `0.066`, random letters `0.038`. Every length we try gives a value around `0.042`, close to random, except one: length 7 gives `0.069`, English-like. With the right length each column holds a single shift, and English shows through again. The rule "the first length whose index is at least 90% of the highest" gives 7.
Kasiski and the index of coincidence are two independent measures, one looking at repeats and the other at frequencies, and they agree: the key has 7 letters.
"""),
        K.md("""
## 4. Columns and chi-square: the key comes out on its own

With the length in hand, every column is a Caesar cipher and frequency analysis takes care of it, as in part 1, here done by the computer.
For every possible shift (26) we compare the column, shifted back, with English frequencies. The comparison is called **chi-square** (χ²): for each letter we take the difference between how many times it appears and how many times we would *expect* to see it in an English text of that length,
we square it (so differences above and below count the same and big ones weigh a lot) and divide by the expected count (so the same gap weighs more for a rare letter than for a common one). We add up the 26 letters. **The smaller the total, the more the column looks like English.** The shift with the smallest total gives the key letter. In the program we call this total the "distance" from English: it is not the distance between two repeats seen earlier.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
For each column the best shift has a small distance (from `14.4` to `40.2`), while the runner-up is far away (at least `385.6`): no doubt. The key found is `LANTERN`, the same as the real one, and the decrypted text begins with `ALICEWASBEGINNINGTOGETVERYTIRED`: "Alice was beginning to get very tired", with no spaces because we removed them.
The computer broke the Vigenère cipher in four steps (repeats, index, columns, chi-square) without knowing the key or the language beyond the frequency table.
"""),
        K.md("""
## 5. When the method loses its grip

So far everything runs smoothly because the message is long enough and the key short enough. Let us take away the two comforts, one at a time.

**A message that is too short.** We keep only the first 36 letters of the ciphertext.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
With 36 letters the computer finds no repeated sequence at all: Kasiski has nothing to measure. Even when we hand it the right length, the columns hold 5 or 6 letters and chi-square more or less guesses: the key it finds is `LNNZEGN`, and four letters out of seven are right. The text that comes out cannot be read.
"""),
        K.md("""
**A key that is too long.** Now the key is not a word but a whole line of verse, 23 letters, and the text (1,025 letters) is the same as before.
To see how the grip is lost, we cut the message to different lengths and each time ask Kasiski, the index of coincidence (which this time we try up to 40) and chi-square what they think.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Let us read the rows. **Kasiski** gives a different answer at each cut (12, 8, 2, 2) and never guesses 23: with a 23-letter key the cycle comes back once every 23 letters, 1,025 letters hold fewer than 45 turns, and almost all the repeats it finds are chance.
The **index of coincidence**, tried up to 40, says 23 every time: looking at the frequencies of all the columns together is sturdier than looking for repeats. But knowing the length is not enough: **chi-square** needs columns with enough letters. With 150 letters (about 6 per column) only `13/23` key letters are right, with 300 letters `22/23`, with 450 `21/23`, and with the whole text `23/23`.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
The first line is what the computer reads with 300 letters and the right length, the second is the real text. The English is easy to recognise (`ALICEWARBEGINNING…` instead of `ALICEWASBEGINNING…`), and a single wrong key letter spoils one text letter in 23: a human reader fixes these typos without trouble.
With fewer letters per column the errors multiply, and the text stops being readable (see the 150-letter row above).
"""),
        K.md("""
### What to take home

| Step | What it measures | When it holds | When it gives way |
|---|---|---|---|
| Kasiski | distances between repeated sequences | long text, short key | short text, long key: few genuine repeats |
| Index of coincidence | how much a column looks like the language | even with short columns, as long as you try a wide range of lengths | columns of one or two letters: the values get too jumpy |
| Chi-square | the shift that makes the column "English" | roughly 15 to 20 letters per column or more | fewer letters per column: the key letter is a guess |

In one line: the Vigenère cipher holds as long as the text is short *compared with the key*. To get rid of repeats altogether, a key as long as the message is enough: that is part 5.
"""),
        K.md(f"""
## Going further

- The story of Babbage and Kasiski, the tools and the two puzzles are in the **[part 4 article]({ART4})**.
- In **[part 5]({ART5})**: what happens when the key is as long as the message and never repeats (book key, one-time pad).
- To revise Caesar and frequency analysis: [the part 1 notebook]({NB1}); for the Vigenère cipher step by step: [the part 3 notebook]({NB3}).
- All the episodes of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. The sample message is the opening of Lewis Carroll's* Alice's Adventures in Wonderland *(1865, public domain; text of the 1866 edition, en.wikisource.org); the long key is the first line of the poem that opens the book. English letter frequencies are approximate, rounded values, the same as in part 1.*
"""),
    ]
    return cells


if __name__ == "__main__":
    nb = K.notebook(build(), "en")
    CHECKS = ["107 repeated sequences", "163 distances", "NNTSGVSR: positions [748, 881], distances [133]",
              "81.5", "-0.5", "133", "23.3", "109.7", "Length estimated by Kasiski: 7",
              "0.066", "0.038", "0.042", "0.069", "First length with an index close to the highest: 7",
              "14.4", "40.2", "385.6", "Key found: LANTERN", "ALICEWASBEGINNINGTOGETVERYTIRED", "True",
              "Repeated sequences found: 0", "Key found: LNNZEGN", "Key letters right: 4 / 7",
              "Kasiski says 12 | index says 23 | key letters right 13/23", "Kasiski says  8 | index says 23 | key letters right 22/23",
              "Kasiski says  2 | index says 23 | key letters right 21/23", "Kasiski says  2 | index says 23 | key letters right 23/23",
              "ALICEWARBEGINNING"]
    K.finish(nb, OUT, CHECKS)
