"""Build the English notebook for 'Cryptography, part 9' (digital steganography, least significant bit) for the edu-lab repo.

Usage: python tools/build_stego_digitale_en.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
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
OUT = ROOT / "en/cryptography/09-digital-steganography-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/intl/blog/edu/cryptography-part-9/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

# Builder-level check of the arithmetic quoted in the markdown (the notebook asserts it again when executed).
assert 1024 * 768 * 3 == 2_359_296 and 2_359_296 // 8 == 294_912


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
# Digital steganography in Python: hiding bits in the least significant bit

This is the lab for **[part 9 of the cryptography series]({ART})** of CoinBack Edu.
The article covers the technique, a puzzle to solve by hand and a short history of hiding places: **solve the puzzle there first**, its solution is not here. In this notebook we use other data and other words.

In part 2 we already hid a message in the colours of an image. Here we go deeper, in nine steps:

1. a **pixel is a number**;
2. a number written in **8 bits**, and how much each bit weighs;
3. the **eight bit planes** of an image;
4. the **capacity**: how much an image can hide, with the arithmetic;
5. drawing a **word** in the last plane: the visual attack;
6. hiding a **scattered text** with a key;
7. the **count of value pairs**, a simple statistical test;
8. **what breaks it**: rounding, blurring, JPEG;
9. three **exercises** for you.

To run a cell: click it and press **Shift + Enter**. Run the cells in order. You can change any line, you will not break anything.
"""),
    md("""
## 1. A pixel is a number

A digital photograph is a grid of little squares, the **pixels**. In a black-and-white image (greyscale) every pixel is **one number from 0 to 255**: 0 is black, 255 is white, and the greys are in between. In a colour image every pixel has three numbers, one for red, one for green, one for blue (RGB).

To have something to look at, we generate a small landscape with a sky, two hills and a sun. It is not a real photo: a formula draws it, with a little random **grain** like that of a camera sensor. The random generator has a fixed **seed**, so you always get the same landscape.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

WIDTH, HEIGHT = 120, 80          # size of the landscape, in pixels
LANDSCAPE_SEED = 2024            # the seed fixes the "grain": same seed, same image
GRAIN_SIGMA = 2.0                # size of the grain (how many grey levels the sensor noise is worth)
BLACK, WHITE = 0, 255            # the two ends of the grey scale
SUN_LEVEL = 250                  # light grey of the sun


# Landscape: (width, height, seed, sigma) -> numpy array of integers 0..255 (uint8)
def landscape(width, height, seed, sigma=GRAIN_SIGMA):
    rng = np.random.default_rng(seed)                      # reproducible random generator
    y, x = np.mgrid[0:height, 0:width]                     # y = row number, x = column number, of every pixel
    sky = 200 - 90 * (y / height)                          # the sky gets darker towards the horizon
    # the line of the hills: two sine waves added together (a slow one, a faster one)
    hills = (height * 0.6 + height * 0.10 * np.sin(x / width * 2 * np.pi * 1.5)
             + height * 0.06 * np.sin(x / width * 2 * np.pi * 4 + 1))
    ground = 60 + 80 * (y - hills) / height                # the ground gets lighter going down
    img = np.where(y < hills, sky, ground)                 # sky above the line, ground below
    sun = (x - 0.72 * width) ** 2 + (y - 0.25 * height) ** 2 < (0.10 * height) ** 2   # a circle
    img = np.where(sun, SUN_LEVEL, img)
    img = img + rng.normal(0, sigma, img.shape)            # grain: Gaussian noise of size sigma
    # round to integers and keep the values inside 0..255 (uint8 = 8-bit unsigned integer)
    return np.clip(np.rint(img), BLACK, WHITE).astype(np.uint8)


img = landscape(WIDTH, HEIGHT, LANDSCAPE_SEED)
print("shape (rows, columns):", img.shape, " type:", img.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(img, cmap="gray", vmin=BLACK, vmax=WHITE)    # vmin/vmax: 0 = black and 255 = white, no contrast stretching
plt.title("The landscape: a grid of numbers")
plt.axis("off")
plt.show()

# A corner of the grid: the first 6 rows and 10 columns. They are numbers, nothing more.
print(img[:6, :10])   # [:6, :10] = from row 0 to 5, from column 0 to 9
'''),
    md("""
That is the whole image: **numbers**. Nothing more. Changing one number by 1 (from 143 to 144, say) changes the grey of that pixel by 1 part in 255.
"""),
    md("""
## 2. A number in 8 bits

The computer writes every number from 0 to 255 with **8 bits**, that is, eight digits that are 0 or 1. Each position has a **weight**, as in decimal digits (units, tens, hundreds) but in powers of 2: from left to right **128, 64, 32, 16, 8, 4, 2, 1**. The number is the sum of the weights of the bits that are on.

Example: `11001000` = 128 + 64 + 8 = **200**.

The last bit, on the right, weighs 1: it is the **least significant bit** (LSB). Changing it moves the number by 1, never more. Changing the first bit (on the left) moves it by 128.
"""),
    code('''
N_BITS = 8                                       # bits in each number (a value from 0 to 255)
# The weights: 1 << k means "a 1 shifted left by k places" = 2 to the power k. With k from 7 to 0 -> 128, 64, ... 1.
WEIGHTS = [1 << k for k in range(N_BITS - 1, -1, -1)]
LSB = 0                                          # plane/position 0 is the last bit, the one that weighs 1
print("weights:", WEIGHTS)


# In binary: number 0..255 -> string of 8 digits 0/1
def to_binary(value):
    return format(value, "08b")                  # "08b" = binary, padded with zeros on the left up to 8 digits


# One bit: (number, position) -> 0 or 1, where position 0 is the last bit and 7 the first
def bit_of(value, position):
    # >> shifts the bits right by "position" places; & 1 keeps only the last bit left
    return (value >> position) & 1


# The extremes and the pair 200 / 201
for v in (0, 255, 200, 201):
    # zip pairs each weight with its bit; adding weight*bit gives the number back
    rebuilt = sum(weight * bit for weight, bit in zip(WEIGHTS, map(int, to_binary(v))))
    print(f"{v:3d} = {to_binary(v)}   (sum of the weights of the bits that are on: {rebuilt})")
    assert rebuilt == v

assert to_binary(200) == "11001000" and to_binary(201) == "11001001"
# 200 and 201 differ only in the last bit: the grey changes by 1 in 255, less than 0.4%
print("difference 200 -> 201:", 201 - 200, "out of", WHITE, f"= {100 * 1 / WHITE:.2f}%")
print("last bit of 200:", bit_of(200, 0), "  of 201:", bit_of(201, 0))
print("first bit of 200:", bit_of(200, 7), "  of 72:", bit_of(72, 7), "  (72 = 01001000 is 200 without the bit worth 128)")
'''),
    md("""
## 3. The eight bit planes

If from the whole image we take **only bit number 7** (the first one, worth 128) we get a new image made only of 0s and 1s: **bit plane 7**. Then plane 6, and so on down to plane 0, which collects the last bits of all the pixels.

The high planes carry the shape of the image; the last one carries only the finest disturbance. Let us look at all eight.
"""),
    code('''
GRID_ROWS, GRID_COLS = 2, 4                      # 8 planes in a 2 x 4 grid


# Bit plane: (image, bit position) -> array of only 0s and 1s with the same shape
def plane(image, position):
    return (image >> position) & 1               # >> brings the wanted bit to the end, & 1 drops all the others


fig, axes = plt.subplots(GRID_ROWS, GRID_COLS, figsize=(11, 5))
# axes.ravel() puts the 2x4 plots in a row; the planes go from 7 (the most important) to 0
for ax, position in zip(axes.ravel(), range(N_BITS - 1, -1, -1)):
    ax.imshow(plane(img, position), cmap="gray", vmin=0, vmax=1)
    ax.set_title(f"plane {position} (weight {1 << position})", fontsize=9)
    ax.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
At the top left plane 7 already shows the landscape (light above, dark below). The lower you go, the more the picture is lost. The last plane, 0, looks like **noise**: white and black dots without a shape. And that is exactly where we will hide messages: if that plane already looks like noise, changing it leaves no obvious traces.
"""),
    md("""
## 4. Capacity: how much can be hidden

Every pixel (or every colour of a pixel) has a last bit that we can use. So the capacity is easy to compute:

**available bits = width × height × channels × bits used per channel**

The **channels** are 1 for grey and 3 for RGB colour. Dividing by 8 gives the **bytes**; a plain text character (a letter without accent) takes 1 byte. Accented letters in UTF-8 take 2.
"""),
    code('''
BITS_PER_BYTE = 8
CHANNELS_GREY, CHANNELS_RGB = 1, 3


# Capacity: (width, height, channels, bits used per channel) -> number of bits that can be hidden
def capacity(width, height, channels, bits_used=1):
    return width * height * channels * bits_used


# The sum done by hand, for the 1024 x 768 colour image that Johnson and Jajodia also use in their 1998 article
bits_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} pixels;  x 3 channels = {bits_1024:,} bits;  / 8 = {bits_1024 // BITS_PER_BYTE:,} bytes")
assert capacity(1024, 768, CHANNELS_RGB) == 2_359_296
assert capacity(1024, 768, CHANNELS_RGB) // BITS_PER_BYTE == 294_912

# The table for a few sizes
SIZES = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'size':>12} {'channels':>9} {'bits':>12} {'characters':>11}")
for width, height in SIZES:
    for channels in (CHANNELS_GREY, CHANNELS_RGB):
        bits = capacity(width, height, channels)
        # // is integer division: how many whole bytes fit in "bits" bits
        print(f"{width:>6} x {height:<4} {channels:>9} {bits:>12,} {bits // BITS_PER_BYTE:>11,}")

# Using 2 bits per channel doubles the capacity, but changes the values by up to 3 (two bits are worth 2 and 1)
print()
print("1024 x 768 RGB, 1 bit per channel:", capacity(1024, 768, CHANNELS_RGB, 1) // BITS_PER_BYTE, "bytes")
print("1024 x 768 RGB, 2 bits per channel:", capacity(1024, 768, CHANNELS_RGB, 2) // BITS_PER_BYTE, "bytes (but the values change by up to 3)")
'''),
    md("""
A page of text of about 2000 characters fits in a small image; an image with 294,912 bytes available would hold about 147 such pages. The price is that **every hidden bit may change a number**: if we fill the whole capacity we change about half of the values, and the statistics of the image change (we will see it in step 7).
"""),
    md("""
## 5. Drawing a word in the last plane

First experiment: instead of a text, we hide a **drawing**. We write the word **BEAM** as a bitmap (an image of 0s and 1s) and put it, pixel by pixel, in the last bit of the image. To draw the letters we need a **5×7 dot-matrix font**: each letter is a grid of 5 columns and 7 rows, `#` = bit 1, `.` = bit 0.

To change the last bit we will use two operations on bits:
- `value & 0b11111110` **clears** the last bit and leaves the other seven untouched (the *mask*);
- `... | bit` then **turns on** the last bit if `bit` is 1 (`|` is the OR).
"""),
    code('''
SCALE = 3                                        # each little square of the letter becomes a 3 x 3 pixel block
COLUMN_GAP = 1                                   # empty columns between one letter and the next (before scaling)
HIGH_MASK = 0b11111110                           # keeps the seven high bits and clears the last one
WORD = "BEAM"                                    # the word to draw

# The 5 x 7 font: one line of text for each row of the letter
FONT = {
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
}


# Word as a bitmap: (word, width, height, scale) -> 0/1 array with the shape of the image, word in the centre
def word_to_bitmap(word, width, height, scale=SCALE):
    font_rows = 7
    # for each row of the font we glue the rows of all the letters, separated by empty columns
    rows = []
    for r in range(font_rows):
        row = ("." * COLUMN_GAP).join(FONT[letter][r] for letter in word)
        rows.append([1 if c == "#" else 0 for c in row])   # list of 0/1: # becomes 1, . becomes 0
    small = np.array(rows, dtype=np.uint8)
    big = np.kron(small, np.ones((scale, scale), dtype=np.uint8))   # kron enlarges: every bit becomes a scale x scale block
    canvas = np.zeros((height, width), dtype=np.uint8)              # background of zeros the size of the image
    r0 = (height - big.shape[0]) // 2                               # // = integer division: starting row to centre it
    c0 = (width - big.shape[1]) // 2
    canvas[r0:r0 + big.shape[0], c0:c0 + big.shape[1]] = big        # paste the word in the middle
    return canvas


# Write into plane 0: (image, array of bits) -> new image with the last bit of every pixel replaced
def write_plane_0(image, bits):
    return (image & HIGH_MASK) | bits            # & clears the last bit, | puts the new one in


word_map = word_to_bitmap(WORD, WIDTH, HEIGHT)
img_beam = write_plane_0(img, word_map)

# How much did the image change? We convert to int16 to subtract without wrapping below zero (uint8 has no sign)
difference = np.abs(img_beam.astype(np.int16) - img.astype(np.int16))
print("largest difference:", difference.max(), "  pixels changed:", int((difference > 0).sum()), "out of", img.size)
assert difference.max() <= 1                    # one single bit changed = at most 1 grey level

fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
axes[0].imshow(img, cmap="gray", vmin=BLACK, vmax=WHITE); axes[0].set_title("original")
axes[1].imshow(img_beam, cmap="gray", vmin=BLACK, vmax=WHITE); axes[1].set_title("with the hidden word")
axes[2].imshow(plane(img_beam, LSB), cmap="gray", vmin=0, vmax=1); axes[2].set_title("plane 0 of the new image")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.show()
# reading: plane 0 of the new image is exactly the bitmap we wrote
assert np.array_equal(plane(img_beam, LSB), word_map)
'''),
    md("""
To the eye the first two images are the same (the largest difference is 1 in 255), but **plane 0** shows the word. This is the **visual attack**: whoever is suspicious only has to look at the last plane. Here the word shows because we wrote the whole plane with **orderly** zeros and ones; a real message, of scattered bits that look random, would not show like this. That is what we do in step 6.
"""),
    md("""
## 6. A hidden text, with scattered bits

In part 2 the bits of the message went into the first pixels, one after the other. Here we do it differently: the bits go to **scattered** places, in a random order that depends on a **key** (a number). Whoever does not have the key does not know where to look, and plane 0 no longer shows shapes.

The message is preceded by a **header** of 16 bits with its length in bytes, so the reader knows when to stop. The writer and the reader generate the **same permutation** (the same random order) using the same seed.
"""),
    code('''
HEADER_BITS = 16                                 # 16 bits to write the length of the text (up to 65535 bytes)
KEY = 31415                                      # the secret seed: same seed, same permutation
MESSAGE = "The lighthouse turns on at nine."     # a test message (it is not the solution of any puzzle)


# From text to bits: string -> list of 0/1 (UTF-8, 8 bits per byte, heaviest bit first)
def text_to_bits(text):
    data = text.encode("utf-8")                  # string -> bytes
    return [(byte >> k) & 1 for byte in data for k in range(N_BITS - 1, -1, -1)]   # for each byte, its 8 bits from left to right


# From bits to text: list of 0/1 -> string (the inverse operation)
def bits_to_text(bits):
    # each group of 8 bits becomes a byte again: bit i is worth 2 to the power (7 - i), so we add b << (7 - i)
    data = bytes(sum(b << (N_BITS - 1 - i) for i, b in enumerate(bits[n:n + N_BITS])) for n in range(0, len(bits), N_BITS))
    return data.decode("utf-8", errors="replace")   # "replace": if the bytes are not valid text, puts the symbol ? in their place


# Pixel order: (number of pixels, key) -> random permutation of the indices 0..n-1, the same for writer and reader
def pixel_order(n_pixels, key):
    return np.random.default_rng(key).permutation(n_pixels)


# Hide: (image, text, key) -> new image with header and text scattered in the last bit
def hide_scattered(image, text, key):
    text_bytes = len(text.encode("utf-8"))
    bits = [(text_bytes >> k) & 1 for k in range(HEADER_BITS - 1, -1, -1)] + text_to_bits(text)   # length + text
    flat = image.ravel().copy()                  # ravel: the array becomes a single row of pixels; copy: we do not touch the original
    assert len(bits) <= flat.size, "message too long for this image"
    places = pixel_order(flat.size, key)[:len(bits)]          # the first len(bits) places of the random order
    flat[places] = (flat[places] & HIGH_MASK) | np.array(bits, dtype=np.uint8)   # same mask as before, but only in those places
    return flat.reshape(image.shape)


# Read: (image, key) -> text read in the same places
def read_scattered(image, key):
    flat = image.ravel()
    places = pixel_order(flat.size, key)
    last_bits = (flat[places] & 1).tolist()      # & 1 keeps only the last bit of each pixel, in the order of the key
    text_bytes = sum(b << (HEADER_BITS - 1 - i) for i, b in enumerate(last_bits[:HEADER_BITS]))   # put the 16 bits back together
    end = HEADER_BITS + text_bytes * N_BITS
    if end > len(last_bits):
        return "(nonsense header: is the key wrong?)"
    return bits_to_text(last_bits[HEADER_BITS:end])


img_scattered = hide_scattered(img, MESSAGE, KEY)
read_back = read_scattered(img_scattered, KEY)
print("read with the right key:", repr(read_back))
assert read_back == MESSAGE
print("read with a wrong key:", repr(read_scattered(img_scattered, KEY + 1))[:70])

diff = np.abs(img_scattered.astype(np.int16) - img.astype(np.int16))
print("largest difference:", diff.max(), " pixels changed:", int((diff > 0).sum()), "out of", img.size)
assert diff.max() <= 1

fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
axes[0].imshow(plane(img, LSB), cmap="gray", vmin=0, vmax=1); axes[0].set_title("original plane 0")
axes[1].imshow(plane(img_scattered, LSB), cmap="gray", vmin=0, vmax=1); axes[1].set_title("plane 0 with the message")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Both planes 0 look like noise: by eye you cannot tell which one holds the message. And whoever reads with the wrong key finds only meaningless characters. Careful, though: **hiding well from the eye does not mean hiding from calculations**. We see it now.
"""),
    md("""
## 7. Pairs of values: a simple statistical test

In 1999 **Andreas Westfeld and Andreas Pfitzmann** (*Attacks on Steganographic Systems*) described a statistical attack on the least significant bit. The idea starts from a fact: changing the last bit moves a value **inside a pair**, `2k` ↔ `2k+1` (for example 100 ↔ 101, never 101 ↔ 102). So embedding mixes the two numbers of the pair, and if the hidden bits are random (50% zeros, 50% ones) in the end **the two values of each pair appear almost the same number of times**.

An untouched photo, instead, often has unbalanced pairs. The test counts how many pixels have each value and compares the two members of each pair.

**What the chi-square (χ²) we compute measures.** For each pair with *a* pixels of value `2k` and *b* of value `2k+1`, the term `(a − b)² / (a + b)` is small if the two counts are almost equal and large if they are very different. We add up the terms and divide by the number of pairs: that is the **score**. With pairs that are equal "by chance" the score stays near **1**; well above 1 means clearly unbalanced pairs, as in an unmodified image of this kind.

For the tests we need a larger image (320 × 240) with all the values present. We use two versions: a **smooth** one and a **retouched** one (darkened by a factor 0.62 and rounded, as happens when a photo is retouched: the counts of the values become irregular).
"""),
    code('''
BIG_WIDTH, BIG_HEIGHT = 320, 240                 # a larger image: many pixels are needed for stable statistics
BIG_SIGMA = 3.0                                  # more grain, so that all the values appear
DARKEN_FACTOR = 0.62                             # the "retouch": every value is multiplied by 0.62 and rounded
COUNT_THRESHOLD = 10                             # skip the pairs with fewer than 10 pixels in all (counts too small)
RANDOM_SEED = 99                                 # seed of the random bits we hide
SHARES = (0.0, 0.25, 0.5, 1.0)                   # what part of the pixels we use for hidden bits: 0%, 25%, 50%, 100%

cover_smooth = landscape(BIG_WIDTH, BIG_HEIGHT, 5, sigma=BIG_SIGMA)
# retouch: multiply, round (rint), keep in 0..255 and go back to uint8
cover_retouched = np.clip(np.rint(cover_smooth.astype(float) * DARKEN_FACTOR), BLACK, WHITE).astype(np.uint8)


# Counts: image -> vector of 256 numbers, how many pixels have each value 0..255
def counts(image):
    return np.bincount(image.ravel(), minlength=WHITE + 1)


# Pair score: image -> chi-square divided by the number of pairs used (about 1 = pairs equal by chance)
def pair_score(image):
    h = counts(image).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = counts of 0,2,4,... ; h[1::2] = counts of 1,3,5,...
    total = a + b
    usable = total >= COUNT_THRESHOLD            # only the pairs with enough pixels
    terms = (a - b) ** 2 / np.where(usable, total, 1)   # np.where avoids divisions by zero in the discarded pairs
    return terms[usable].sum() / usable.sum()


# Random embedding: (image, share of pixels used, seed) -> image with random bits in the last bit of that share of pixels
def paste_random_bits(image, share, seed):
    rng = np.random.default_rng(seed)
    flat = image.ravel().copy()
    n = int(share * flat.size)                   # how many pixels we change
    places = rng.permutation(flat.size)[:n]      # n random places
    flat[places] = (flat[places] & HIGH_MASK) | rng.integers(0, 2, n).astype(np.uint8)   # random bits 0/1
    return flat.reshape(image.shape)


print(f"{'share used':>12} {'smooth':>8} {'retouched':>10}")
for share in SHARES:
    s_smooth = pair_score(paste_random_bits(cover_smooth, share, RANDOM_SEED))
    s_retouched = pair_score(paste_random_bits(cover_retouched, share, RANDOM_SEED))
    print(f"{share:>11.0%} {s_smooth:>8.2f} {s_retouched:>10.2f}")

# Histogram of a few pairs, before and after embedding at 100% (retouched image)
stego_100 = paste_random_bits(cover_retouched, 1.0, RANDOM_SEED)
FIRST_VALUE, N_PAIRS_SHOWN = 60, 6               # we show the values 60..71, that is, six pairs
values = np.arange(FIRST_VALUE, FIRST_VALUE + 2 * N_PAIRS_SHOWN)
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for ax, image, title in ((axes[0], cover_retouched, "before"), (axes[1], stego_100, "after (100% random bits)")):
    h = counts(image)[values]
    colours = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in values]   # % 2: remainder of the division by 2, 0 = even (blue), 1 = odd (orange)
    ax.bar(values, h, color=colours)
    ax.set_title(f"{title}: even (blue) and odd (orange)")
    ax.set_xticks(values)
plt.tight_layout()
plt.show()

assert pair_score(cover_retouched) > 10 * pair_score(stego_100)    # the difference here is clear
'''),
    md("""
In the retouched image, **before**, the bars of each pair are very different; **after**, the two colours of each pair become almost equal and the score falls towards 1, gradually as the share grows. In the smooth image the score starts lower and falls less.

What we have **not** shown:
- this is a **simple** test, to understand the idea. If the starting image already has nearly equal pairs, or if little is hidden (the share is low), the score is not enough;
- a score alone does not say "there is a message", it only says "this image has statistics that resemble those of an image with random bits inside";
- real detectors, born after the 1999 article, are **more refined** and also work with short messages. The purpose of this cell is to show that hiding in the last bit **changes the statistics**, even if the eye sees nothing.
"""),
    md("""
## 8. What breaks the message

In a PNG image every value stays as it is. But many images online are **JPEG**, a format that saves space by **throwing away the finest details**, exactly those of the last bit. Johnson and Jajodia (1998) warn indeed that last-bit methods do not survive lossy compression. Let us measure it.

The test: we write random bits in the whole of plane 0, then we subject the image to various "damages" and count **how many bits read back differ from those written**. If the message survived, the percentage would be 0%. A bit drawn at random is wrong 50% of the time: ~50% means the message is completely lost.
"""),
    code('''
import io
from PIL import Image

JPEG_QUALITIES = (100, 95, 90, 75, 50)           # JPEG qualities to try (100 = the best)
MESSAGE_SEED = 7                                 # seed of the random bits of the test


# Percentage of wrong bits: (bits written, image read back) -> % of last bits different from those written
def error_percentage(bits_written, image_read):
    return 100 * float(np.mean((image_read & 1) != bits_written))   # != compares pixel by pixel; mean of True/False = the share that differ


# Damage 1: quantisation to multiples of 4 (rounds each value down to the nearest multiple of 4)
def round_to_4(image):
    return (image // 4) * 4                      # // = integer division, then x4 again: the last two bits become 0


# Damage 2: noise of +-1 on half of the pixels
def noise_plus_minus_1(image, seed=MESSAGE_SEED):
    rng = np.random.default_rng(seed)
    step = rng.integers(-1, 2, image.shape) * (rng.random(image.shape) < 0.5)   # -1, 0 or +1, but only in half of the pixels
    return np.clip(image.astype(np.int16) + step, BLACK, WHITE).astype(np.uint8)


# Damage 3: 3 x 3 blur (every pixel becomes the average of itself and its 8 neighbours)
def blur_3x3(image):
    f = np.pad(image.astype(float), 1, mode="edge")   # pad: adds a 1-pixel frame copying the edge
    h, w = image.shape
    # adds the 9 versions of the image shifted by -1, 0, +1 vertically and horizontally, then divides by 9
    total = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(total / 9).astype(np.uint8)


# Damage 4: JPEG in memory (without saving files): (image, quality) -> image after compression and reopening
def through_jpeg(image, quality):
    buffer = io.BytesIO()                        # a "file" that lives only in memory
    Image.fromarray(image, "L").save(buffer, format="JPEG", quality=quality)   # "L" = 8-bit grey
    buffer.seek(0)                               # back to the start of the file before reading it again
    return np.array(Image.open(buffer))


# Damage 0, for comparison: PNG in memory (lossless compression)
def through_png(image):
    buffer = io.BytesIO()
    Image.fromarray(image, "L").save(buffer, format="PNG")
    buffer.seek(0)
    return np.array(Image.open(buffer))


bits_written = np.random.default_rng(MESSAGE_SEED).integers(0, 2, img.shape).astype(np.uint8)   # one random bit per pixel
stego_full = write_plane_0(img, bits_written)

results = {"PNG (lossless)": error_percentage(bits_written, through_png(stego_full)),
           "round to multiples of 4": error_percentage(bits_written, round_to_4(stego_full)),
           "noise +-1 on half the pixels": error_percentage(bits_written, noise_plus_minus_1(stego_full)),
           "3x3 blur": error_percentage(bits_written, blur_3x3(stego_full))}
for q in JPEG_QUALITIES:
    results[f"JPEG quality {q}"] = error_percentage(bits_written, through_jpeg(stego_full, q))

for name, errors in results.items():
    print(f"{name:>28}: {errors:5.1f}% of wrong bits")

assert results["PNG (lossless)"] == 0.0                                      # PNG keeps all the bits
assert results["JPEG quality 100"] > 0                                       # even the top quality does not keep all the bits
assert all(results[f"JPEG quality {q}"] > 40 for q in JPEG_QUALITIES if q <= 95)   # from quality 95 down the message is lost

fig, ax = plt.subplots(figsize=(9, 3.6))
ax.barh(list(results.keys())[::-1], list(results.values())[::-1], color="#555555")   # [::-1] reverses the order, so the first is at the top
ax.axvline(50, color="#cc3333", linestyle="--")      # 50% = bits drawn at random
ax.set_xlabel("wrong bits (%)  (the red line is 50%: message lost)")
plt.tight_layout()
plt.show()
'''),
    md("""
PNG keeps everything (0%). Rounding, blurring or lossy compression ruin the bits: with rounding to multiples of 4, the blur and JPEG from quality 95 down the error is around 50%, that is, the message disappears; the ±1 noise gets about a third of them wrong. Even JPEG at quality 100 is not exact: in this image about 9% of the bits come back wrong, and in a message a single wrong bit can change a letter. Whoever wants a message that survives recompression must use other techniques (which work on the JPEG coefficients, not on the pixels) and correct the errors. This lab stops here.
"""),
    md("""
## 9. Three exercises for you

The solutions are not given: you find them by running the code.

**Exercise 1: capacity.** A page of a book has about 2000 characters without accents. How many pages would you hide in a 640 × 480 colour image using 1 bit per channel? And with 2 bits? Use the function `capacity`.
"""),
    code('''
# Exercise 1: how many pages of 2000 characters (1 byte each) fit in 640 x 480 RGB?
CHARACTERS_PER_PAGE = 2000
bits_used_trial = 1                              # try 2 as well
bytes_available = capacity(640, 480, CHANNELS_RGB, bits_used_trial) // BITS_PER_BYTE
print("pages:", bytes_available // CHARACTERS_PER_PAGE)
'''),
    md("""
**Exercise 2: another word.** The `FONT` has only four letters. Add the **L** (5 columns, 7 rows, `#` and `.`) and draw the word "LAMB" (the other three letters are already there) or another you like, defining the letters that are missing. Then look at plane 0.
"""),
    code('''
# Exercise 2: add letters to FONT and change MY_WORD
FONT["L"] = ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]
MY_WORD = "LAMB"                                 # change this word (use only letters that are in FONT)
img_mine = write_plane_0(img, word_to_bitmap(MY_WORD, WIDTH, HEIGHT))
plt.figure(figsize=(5, 3.4))
plt.imshow(plane(img_mine, LSB), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Exercise 3: another plane.** If we hide the bitmap in plane 3 instead of plane 0, how much does the image change (largest difference) and at what point does the eye begin to see the word on the surface? Try planes 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Exercise 3: write the bitmap in plane p (not only plane 0)
TRIAL_PLANE = 3                                  # change from 0 to 7 and run again


# Write in any plane: (image, bits, position) -> image with that bit replaced
def write_in_plane(image, bits, position):
    mask = WHITE ^ (1 << position)               # ^ = XOR: 255 with a single bit off, the one of the position
    return (image & mask) | (bits << position)   # clear that bit and put the new one in, shifted into place


img_plane = write_in_plane(img, word_map, TRIAL_PLANE)
diff_plane = np.abs(img_plane.astype(np.int16) - img.astype(np.int16)).max()
print(f"plane {TRIAL_PLANE}: largest difference {diff_plane}")
plt.figure(figsize=(5, 3.4))
plt.imshow(img_plane, cmap="gray", vmin=BLACK, vmax=WHITE)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Going further

- The technique, the puzzle to solve by hand and a short history of hiding places are in the **[part 9 article]({ART})**.
- All the instalments of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, texts CC BY 4.0. The landscape is generated by a formula, the words and messages are invented for this notebook. Sources cited: N. F. Johnson and S. Jajodia, "Exploring Steganography: Seeing the Unseen", IEEE Computer, 1998; A. Westfeld and A. Pfitzmann, "Attacks on Steganographic Systems", Information Hiding, 1999.*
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
           "--with", "pillow", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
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
