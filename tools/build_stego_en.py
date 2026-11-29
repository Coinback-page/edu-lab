"""Build and execute the English notebook for 'Cryptography, part 2' (steganography).

Usage: python tools/build_stego_en.py [repo-root]
Code cells and the executor live in tools/stego_engine.py; this file holds the English texts.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/intl/blog/edu/cryptography-part-2/?{UTM}"
ART3 = f"https://coinback.page/intl/blog/edu/cryptography-part-3/?{UTM}"
SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/en/cryptography/"
NB1 = NB + "01-caesar-cipher-python.ipynb"
NB5 = NB + "05-one-time-pad-python.ipynb"

LINES = [
    "Not much has changed in the village since you left.",
    "In the mornings the baker still sings off key.",
    "Grandpa's old clock keeps stopping at noon.",
    "Here the rain has been falling for three days.",
    "Thank you for the book, I have read it twice.",
]

# Identifiers: the neutral names of the engine are already English
IDS = {
    "ZERO": "ZERO", "ONE": "ONE", "ORD_A": "ORD_A",
    "BITS_PER_BYTE": "BITS_PER_BYTE",
    "WIDTH": "WIDTH",
    "HEIGHT": "HEIGHT",
    "SUN_X": "SUN_X",
    "SUN_Y": "SUN_Y",
    "SUN_R": "SUN_RADIUS",
    "LENGTH_BYTES": "LENGTH_BYTES",
    "JPEG_QUALITY": "JPEG_QUALITY",
    "ZOOM_ROWS": "ZOOM_ROWS",
    "SEED": "SEED",
    "BYTE_VALUES": "BYTE_VALUES",
}

TEXTS = {
    "c_bits_per_byte": "one byte = 8 bits (8 binary digits, each 0 or 1)",
    "c_sun_const": "position of the sun's centre (x, y, from 0 to 1) and its radius",
    "c_length_bytes": "how many bytes we use to write the length of the message",
    "c_jpeg_quality": "JPEG quality from 1 to 100: 95 is very high, almost no visible loss",
    "c_zoom_rows": "how many rows at the top we look at",
    "c_byte_values": "a byte can be worth 0 to 255: that is 256 values",
    "c_acr_bank": "lines of an invented letter to a friend: each one starts with a different letter",
    "acr_lines": "\n".join(f'    "{l}",' for l in LINES),
    "d_hide_acr": "Secret word + lines of text -> a letter whose line initials spell the word.",
    "c_used": "the chosen lines, in order",
    "c_candidates": "lines that start with the wanted letter and have not been used yet (l[0] is the first letter of a line)",
    "e_no_line": "No line starts with the letter",
    "c_first": "take the first line available",
    "c_join": "\"\\n\" is the line break: the lines go one under the other",
    "d_read_acr": "Letter -> the first letter of every line, one after the other.",
    "c_read_acr": "splitlines() cuts the text into lines; strip() removes spaces, so empty lines are skipped",
    "acr_secret": "NIGHT",
    "o_read": "Initials of the lines:",
    "o_stats1": "The letter has", "o_stats2": "words and hides", "o_stats3": "letters.",

    "c_zero": "zero-width space (U+200B): it is there, but it takes no room on the screen. It will be the bit 0",
    "c_one": "zero-width non-joiner (U+200C): this one cannot be seen either. It will be the bit 1",
    "d_text_to_bits": "Text -> string of 0s and 1s (8 digits for every byte).",
    "c_text_to_bits": "encode(\"utf-8\") turns the text into bytes (numbers from 0 to 255); format(byte, \"08b\") writes each byte in binary with 8 digits",
    "d_bits_to_text": "String of 0s and 1s -> text (the opposite of text_to_bits).",
    "c_bits_to_text": "the digits are read in groups of 8 (range with step 8); int(group, 2) turns a binary group into a number; bytes(...) puts the bytes back together",
    "d_hide_inv": "Cover sentence + secret -> the sentence with the secret hidden after its first word.",
    "c_invisible": "every digit of the secret becomes an invisible character: 1 -> ONE, 0 -> ZERO",
    "c_partition": "partition(\" \") splits at the first space: first word, the space, the rest of the sentence",
    "d_reveal_inv": "Sentence with invisible characters -> secret.",
    "c_reveal_inv": "keep only the two invisible characters (the others do not count) and turn each one back into a digit",
    "bits_demo": "Ok",
    "c_bits_demo": "every letter is a byte, that is 8 digits: \"O\" = 01001111",
    "zw_cover": "We meet tomorrow at five in front of the library.",
    "zw_secret": "at six",
    "o_cover": "Cover:       ", "o_stego": "With secret: ",
    "o_equal": "Are the two sentences equal for Python?",
    "c_equal": "== compares character by character, and the invisible ones count",
    "o_len_cover": "Length of the cover:        ", "o_len_stego": "Length with the secret:     ",
    "o_extra": "Extra characters:", "o_extra2": "= 8 for each of the", "o_extra3": "bytes of the secret",
    "o_revealed": "Secret read back:",
    "c_show": "to see the invisible ones we replace them with visible marks",
    "c_category": "the Unicode category \"Cf\" (format) collects the characters you cannot see: one line of code is enough to find them",
    "o_suspects": "Invisible characters found:",
    "c_name": "%04X writes the Unicode code in hexadecimal; unicodedata.name gives its name",

    "c_size": "width and height in pixels (the dots of the picture): a thumbnail, so the numbers stay small",
    "c_meshgrid": "meshgrid builds two tables with the position of every pixel: x (horizontal) and y (vertical), both from 0 to 1",
    "c_channels": "each colour is a number from 0 to 255; here it changes slowly from one pixel to the next, like a sky at sunset",
    "c_stack": "stack piles the three colours on top of each other: a table height x width x 3 (red, green, blue); astype(np.uint8) turns them into whole numbers from 0 to 255",
    "c_sun": "a yellow disc: the mask is true where the pixel is inside the circle",
    "o_shape": "Shape:", "o_shape2": "(height, width, colours)",
    "o_dtype": "Type of numbers:", "o_range": "values from",
    "o_first": "First pixel (red, green, blue):",
    "c_first_pixel": "three numbers from 0 to 255",
    "o_binary": "Red of the first pixel in binary:",
    "c_binary": "the rightmost digit is the last bit: it weighs 1 out of 255, changing it moves the colour by one unit",

    "c_clear": "in binary: seven 1s and a 0 at the end; with & the last bit is cleared and the other seven stay untouched",
    "c_header": "the first 16 bits tell how many bytes long the message is",
    "d_hide_img": "Image (table of pixels) + message -> new image with the message in the last bit of the values.",
    "c_payload": "2 bytes with the length (to_bytes), then the bytes of the message",
    "c_unpack": "frombuffer looks at the bytes as a table of numbers; unpackbits splits each byte into 8 values 0/1",
    "c_flatten": "flatten() puts all the values in a row (red, green, blue of the first pixel, then of the second...) and makes a copy: the original does not change",
    "e_too_long": "Message too long for this image",
    "c_write": "& clears the last bit, | puts the bit of the message there: only the first values change, one for each bit",
    "d_reveal_img": "Image with a message -> hidden message.",
    "c_read_header": "& 1 keeps only the last bit; packbits puts 8 bits at a time back into a byte: that is how we find the length",
    "c_read_message": "the last bits of the following values: they are those of the message",
    "img_secret": "Meet at the old mill, six o'clock.",
    "c_astype_int": "astype(int): with numbers from 0 to 255 \"0 - 1\" would give 255 (it starts over); as integers the difference is right",
    "o_secret": "Message:", "o_bits": "Bits to hide:",
    "o_max": "Largest difference between a value and its original:",
    "o_changed": "Values changed:", "o_of": "out of",
    "o_capacity": "Capacity of the image, about:", "o_bytes": "bytes",
    "o_recovered": "Message found:",
    "c_plot": "three panels: the original, the image with the message and the difference between the two",
    "t_original": "Original", "t_stego": "With the message", "t_diff": "Difference (white = changed)",
    "c_no_ticks": "no numbers on the axes: we keep only the frame",
    "c_red_only": "[:6, :, 0] = the first 6 rows, all the columns, only the red channel (number 0)",
    "c_diff_plot": "max(axis=2) takes the largest change among the three colours; x 255 makes it white",

    "d_through": "Image -> saved in memory in the chosen format and read back (as if you sent it to someone).",
    "c_buffer": "a pretend file in memory",
    "c_seek": "takes the pretend file back to its start, so it can be read again",
    "o_png": "After saving as PNG, can the message still be read?",
    "c_jpg_compare": "compare the last bits of the first values, those of the message: != gives true where they differ, sum counts them",
    "o_jpg1": "After the JPEG, message bits changed:", "o_jpg2": "out of", "o_jpg3": "",

    "d_lsb_plane": "Image -> image where every value is 0 (last bit 0) or 255 (last bit 1): only the last bit is visible.",
    "c_lsb_plane": "& 1 keeps only the last bit; x 255 makes it black or white",
    "d_roughness": "Row of pixels -> share of pixels whose last bit differs from the pixel before (0 = orderly, 0.5 = like chance).",
    "c_row_lsb": "the last bit of every value in the row: a table pixels x 3 colours",
    "c_neighbours": "compares each pixel with the previous one, colour by colour (!= gives true or false); mean is the share of \"true\"",
    "o_head": "   row    original   with message",
    "c_zoom": "zoom on the first 6 rows, where the message sits",
    "t_plane_orig": "Last bit of the red, original (first 6 rows)", "t_plane_stego": "Last bit of the red, with the message (first 6 rows)",

    "d_normalize": "Text -> only capital letters A-Z, no accents, spaces or punctuation.",
    "c_nfd": "NFD separates the letter from its accent (\"e\" with an accent becomes \"e\" + accent)",
    "c_keep": "keep only the letters between A and Z: accents vanish together with spaces and punctuation",
    "c_ord_a": "in Unicode ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. The % 26 starts again from A after Z.",
    "d_caesar": "Text (A-Z only) and shift -> every letter moved by that many places.",
    "c_caesar": "for each letter: number + shift, then back to a letter",
    "o_shift": "shifted by",

    "c_shift": "Caesar's key: by how many places the letters move",
    "cae_message": "See you at the old bridge",
    "o_clean": "Cleaned message:     ", "o_encrypted": "Encrypted with Caesar:",
    "c_hide_encrypted": "we hide the encrypted text in the same image, with the same function",
    "o_found": "Taken out of the image:",
    "c_brute": "whoever takes it out has only 26 possible shifts: they try them all",
    "o_brute": "Shift and the text it gives:",

    "long_text": "Tomorrow morning the village market will fill up with stalls: fruit, cheese, cloth and old books. "
                 "We will stroll between the tables without hurrying, then stop at the cafe on the square for a coffee. "
                 "If the weather holds, in the afternoon we will climb to the old mill by the stream to watch the sunset.",
    "d_ones": "Bytes -> for each of the 8 bit positions (the first is the highest) the share of bytes that have a 1.",
    "c_unpack_rows": "unpackbits gives 8 values 0/1 for every byte; reshape(-1, 8) puts them in rows of 8: one row = one byte",
    "c_mean": "the mean of each column is the share of 1s in that position",
    "c_seed": "fixed seed: every run gives the same result. For a real secret you would use secrets, as in part 5",
    "c_key": "a random key as long as the message, as in the Vernam cipher",
    "c_xor": "^ is XOR: it encrypts byte by byte with the key",
    "o_stat_head": "Share of 1s in each position of the byte (first column = highest bit, last column = lowest)",
    "n_plain": "plain text", "n_caesar": "encrypted with Caesar", "n_xor": "encrypted with a random key",
}

MD = {}
MD["intro"] = """
# Steganography in Python: hiding a message in text and in an image

This is the lab for **[part 2 of the cryptography series]({ART2})** on CoinBack Edu.
The article has the story of Histiaeus and the slave with a message on his shaved head, and two puzzles to solve by looking at pictures:
**solve them there first**, their solutions are not here. In this notebook you will find three new ways of hiding a message, and the computer does the work.

Two words to keep in mind (you will see them explained as we go):

- **steganography**: hiding *that* a message exists; cryptography hides its *content* instead;
- **cover**: the "innocent" text or image in which the message is hidden.

We will do five things:

1. hide a word in the **initials of the lines** of an ordinary letter (an *acrostic*);
2. hide a message in a sentence with **invisible characters**, and see that the sentence looks identical but is not;
3. hide a message in an **image**, changing the colour of some dots by *a single unit* out of 255;
4. see how to **unmask** the trick, even if the eye notices nothing;
5. **encrypt and then hide** (with Caesar's cipher from part 1) and understand why steganography alone is not enough.

To run a cell: click it and press **Shift + Enter**. You can change any line, you will not break anything.
"""
MD["s1"] = """
## 1. A message in the initials of the lines

The simplest trick needs no computer: a letter that looks like any letter, in which **the first letter of every line** spells a word. It is called an **acrostic**.
Whoever reads the letter in a hurry thinks of a greeting between friends; whoever knows where to look reads the word.

Below there is a small bank of lines and two functions: one that picks the right lines for the secret word, and one that reads the initials.
"""
MD["s1b"] = """
The letter reads like a letter: nobody would suspect it. But there is a price: to hide five letters we need five lines, that is **one line for every secret letter** ({acr_words} words for five letters).
A long message means a very long letter, and a very long, slightly odd letter raises suspicion. Whoever hides a message always has to choose between **how much** to hide and **how much** to be noticed.

*Try it yourself:* change `ACR_SECRET` to another five-letter word that can be formed with the lines of the bank (for example with the letters N, I, G, H, T), or add more lines to the bank.
"""
MD["s2"] = """
## 2. Invisible characters

A text on a computer is a sequence of **characters**, and not every character can be seen. The Unicode standard, which gives a code to every character of every language, contains a few **zero-width** ones: they are there, but on the screen they take no room.

We use two of them and make an alphabet of two symbols, like the digits 0 and 1 of the binary system:

- invisible character no. 1 -> digit **0**;
- invisible character no. 2 -> digit **1**.

A message becomes a row of 0s and 1s (each letter takes one **byte**, that is 8 digits), the row becomes a row of invisible characters, and the row is slipped into any sentence.
"""
MD["s2b"] = """
The two sentences, printed, **look identical**. For Python they are not: the second one is {extra_chars} characters longer, exactly 8 for every byte of the secret.
The secret is inside, after the first word, and a reader sees nothing. Even when the sentence is copied and pasted, the invisible characters usually come along with it.

The flip side is that **they do not resist whoever looks for them**: a one-line check finds them all. Let us see how.
"""
MD["s3"] = """
## 3. A message in an image

An image on a computer is a **table of pixels** (the dots). Each pixel has three numbers from 0 to 255: how much red, how much green, how much blue. The number 255 is written in binary as `11111111`, the number 254 as `11111110`.
Between 254 and 255 only the **last bit** changes, the one on the far right: the difference is a single unit out of 255, a change that no eye notices. So the last bit of every number is a place where you can **hide a digit**.

The method is called **LSB** (*least significant bit*): the last bit of each value is replaced with a bit of the message.

To avoid downloading anything, we draw the image ourselves: a sky at sunset with a sun, 64 x 48 pixels.
"""
MD["s3b"] = """
The message is inside and can be read, and the image with the message is **indistinguishable from the original by eye**: no value has moved by more than {max_diff}.
Out of {total} values only {changed} changed: the message has {payload_bits} bits and about half of them happened to match the last bit that was already there, so that half needed no change at all.
In the panel on the right, the changed pixels are the few white dots in the first rows, at the top.

**Mind the format.** PNG keeps every value identical (it is "lossless"), so the message survives. JPEG instead saves space by **approximating** the colours: it changes exactly those tiny details where the message hides. After the JPEG, about half of the message bits are wrong: it is like tossing a coin, and the message is lost.
"""
MD["s4"] = """
## 4. Unmasking the trick

The eye sees nothing, but the computer does: it is enough to look **only at the last bit** of every value. In an image drawn by a computer, like ours, the last bit changes slowly, in zones, like the colours. A message, instead, scrambles it: its digits do not follow the picture. (In a real photograph, sensor noise already makes the last bit irregular: there you need statistical tests, but the idea is the same.)

Two ways to see it: **draw** the "last-bit plane" (black where the bit is 0, white where it is 1; here we look only at the red channel) and **measure** how irregular it is, row by row. This discipline is called **steganalysis**: hunting for hidden messages.
"""
MD["s5"] = """
## 5. Encrypt and then hide

Whoever finds a hidden message in plain text, reads it. That is why steganography and cryptography are used together: first you **encrypt** the message, then you hide it. If someone discovers it, all they find is meaningless letters.

We use Caesar's cipher from part 1: every letter moves by a fixed number of places in the alphabet. First the tools: letters become numbers (A = 0, B = 1, ... Z = 25) and after Z we start again from A ("modulo 26").
Let us try the extreme cases, the ones where we "wrap around" to the other side of the alphabet, going backwards too.
"""
MD["s5b"] = """
With `% 26` in Python the number always comes back between 0 and 25, even starting from a negative number: A shifted back by 3 places becomes X.

Now the message: we clean it up (capital letters only), encrypt it, hide it in the same image and take it out again, as whoever discovers it would do.
They do not know by how many places the letters were shifted, but there are only 26 possible shifts: they try them all.
"""
MD["s5c"] = """
You can see it at a glance: row 7 is the only one that makes sense (the message was shifted forward by 7 places, and here we go back by 7). With Caesar the secret stays hidden as long as nobody suspects, but **as soon as someone finds it, it falls in an instant**: the same limit the article describes for Histiaeus.

One last thing. The article says that a well-encrypted text "looks random", and so blends into the noise of a file. Let us measure it: in every byte we count, position by position, the share of bits equal to 1.
Normal text and text encrypted with Caesar leave **fingerprints**: for example the first three columns of the Caesar text are always 0.00, 1.00, 0.00, because capital letters all start with the same binary digits. Text encrypted with a random key (the principle of the Vernam cipher, part 5) has all positions around 0.50, like chance: no fingerprint.
But mind this: encrypting removes the message's *own* fingerprints, not the trace of the insertion: in our smooth image the last-bit plane would still look irregular, as in section 4.
"""
MD["summary"] = """
### What to take home

| Technique | Where it hides | How it is unmasked |
|---|---|---|
| acrostic | in the initials of the lines | read the initials (but you have to know they are there) |
| invisible characters | in a sentence, after the first word | the length does not add up; the Unicode category "Cf" finds them |
| LSB in an image | in the last bit of every value | the last-bit plane is irregular; a JPEG destroys it |
| encrypt, then hide | as above, but with meaningless text | a weak cipher like Caesar falls in 26 tries |

Steganography hides **that** a message exists, cryptography hides **what** it says: each one alone has a weak point, together they cover for each other.
Encrypting with a truly random key, as in part 5, is what makes the bits of the message indistinguishable from noise.
"""
MD["links"] = """
## Going further

- The story of Histiaeus, the origin of the word "steganography" with Trithemius and the two visual puzzles are in the **[article of part 2]({ART2})**.
- In **[part 3]({ART3})**: the Vigenère cipher, where the key becomes a word.
- To revise Caesar: [the notebook of part 1]({NB1}). For the random key: [the notebook of part 5]({NB5}).
- All the instalments of the series: **[CoinBack Edu]({SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. The messages, sentences and image in this notebook are invented: the image is generated by the code, nothing is downloaded.*
"""

stego_engine.build({
    "lang": "en",
    "out": ROOT / "en/cryptography/02-steganography-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
