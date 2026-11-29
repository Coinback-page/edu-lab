"""Shared engine for the 'Cryptography, part 2: steganography' lab notebooks (it, en, fr, de, sr).

Each language builder (tools/build_stego.py, tools/build_stego_<lang>.py) holds the native texts, identifiers and comments
of its language and calls `build(lang_config)`. The code cells below are skeletons: `@name@` is replaced by the
language's identifier, `<<key>>` by a native comment/docstring/string from its text table.
The engine runs every code cell itself (no Jupyter needed), stores the outputs and fills the numbers quoted in the
markdown from the executed namespace, so the prose always matches the printed output.
"""
import base64
import contextlib
import io
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# --------------------------------------------------------------------------------------------------
# Code skeletons (language-neutral)
# --------------------------------------------------------------------------------------------------
CODE = {}

CODE["acr"] = r'''
# <<c_acr_bank>>
@LINES@ = [
<<acr_lines>>
]

def @hide_acr@(@secret@, @lines@):
    """<<d_hide_acr>>"""
    @used@ = []    # <<c_used>>
    for @letter@ in @secret@.upper():
        # <<c_candidates>>
        @cands@ = [@l@ for @l@ in @lines@ if @l@[0].upper() == @letter@ and @l@ not in @used@]
        if not @cands@:
            raise ValueError("<<e_no_line>> " + @letter@)
        @used@.append(@cands@[0])    # <<c_first>>
    return "\n".join(@used@)    # <<c_join>>

def @read_acr@(@text@):
    """<<d_read_acr>>"""
    # <<c_read_acr>>
    return "".join(@l@[0] for @l@ in @text@.splitlines() if @l@.strip())

@ACR_SECRET@ = "<<acr_secret>>"
@note@ = @hide_acr@(@ACR_SECRET@, @LINES@)
print(@note@)
print()
print("<<o_read>>", @read_acr@(@note@))
@acr_words@ = len(@note@.split())
print("<<o_stats1>>", @acr_words@, "<<o_stats2>>", len(@ACR_SECRET@), "<<o_stats3>>")
'''

CODE["zw1"] = r'''
import unicodedata

@BITS_PER_BYTE@ = 8    # <<c_bits_per_byte>>

@ZERO@ = "\u200b"   # <<c_zero>>
@ONE@ = "\u200c"    # <<c_one>>

def @text_to_bits@(@text@):
    """<<d_text_to_bits>>"""
    # <<c_text_to_bits>>
    return "".join(format(@b@, f"0{@BITS_PER_BYTE@}b") for @b@ in @text@.encode("utf-8"))

def @bits_to_text@(@bits@):
    """<<d_bits_to_text>>"""
    # <<c_bits_to_text>>
    @data@ = bytes(int(@bits@[i:i + @BITS_PER_BYTE@], 2) for i in range(0, len(@bits@), @BITS_PER_BYTE@))
    return @data@.decode("utf-8")

def @hide_inv@(@cover@, @secret@):
    """<<d_hide_inv>>"""
    @bits@ = @text_to_bits@(@secret@)
    # <<c_invisible>>
    @invisible@ = "".join(@ONE@ if @bit@ == "1" else @ZERO@ for @bit@ in @bits@)
    # <<c_partition>>
    @first@, @space@, @rest@ = @cover@.partition(" ")
    return @first@ + @invisible@ + @space@ + @rest@

def @reveal_inv@(@text@):
    """<<d_reveal_inv>>"""
    # <<c_reveal_inv>>
    @bits@ = "".join("1" if @c@ == @ONE@ else "0" for @c@ in @text@ if @c@ in (@ZERO@, @ONE@))
    return @bits_to_text@(@bits@)

print(@text_to_bits@("<<bits_demo>>"))    # <<c_bits_demo>>
'''

CODE["zw2"] = r'''
@COVER@ = "<<zw_cover>>"
@ZW_SECRET@ = "<<zw_secret>>"
@stego_text@ = @hide_inv@(@COVER@, @ZW_SECRET@)

print("<<o_cover>>", @COVER@)
print("<<o_stego>>", @stego_text@)
print()
print("<<o_equal>>", @COVER@ == @stego_text@)    # <<c_equal>>
print("<<o_len_cover>>", len(@COVER@))
print("<<o_len_stego>>", len(@stego_text@))
@extra_chars@ = len(@stego_text@) - len(@COVER@)
print("<<o_extra>>", @extra_chars@, "<<o_extra2>>", len(@ZW_SECRET@.encode("utf-8")), "<<o_extra3>>")
print()
print("<<o_revealed>>", @reveal_inv@(@stego_text@))
'''

CODE["zw3"] = r'''
# <<c_show>>
@shown@ = @stego_text@.replace(@ZERO@, "<0>").replace(@ONE@, "<1>")
print(@shown@)
print()

# <<c_category>>
@suspects@ = [@c@ for @c@ in @stego_text@ if unicodedata.category(@c@) == "Cf"]
print("<<o_suspects>>", len(@suspects@))
for @c@ in sorted(set(@suspects@)):
    print("  U+%04X" % ord(@c@), unicodedata.name(@c@))    # <<c_name>>
'''

CODE["img1"] = r'''
import numpy as np
import matplotlib.pyplot as plt

@WIDTH@, @HEIGHT@ = 64, 48    # <<c_size>>

# <<c_meshgrid>>
@x@, @y@ = np.meshgrid(np.linspace(0, 1, @WIDTH@), np.linspace(0, 1, @HEIGHT@))

# <<c_channels>>
@red@ = 255 * (0.35 + 0.60 * @y@)
@green@ = 255 * (0.20 + 0.45 * @y@ * (1 - 0.4 * @x@))
@blue@ = 255 * (0.85 - 0.70 * @y@ + 0.10 * @x@)

# <<c_stack>>
@original@ = np.stack([@red@, @green@, @blue@], axis=2).astype(np.uint8)

# <<c_sun>>
@SUN_X@, @SUN_Y@, @SUN_R@ = 0.7, 0.45, 0.14    # <<c_sun_const>>
@sun@ = (@x@ - @SUN_X@) ** 2 + (@y@ - @SUN_Y@) ** 2 < @SUN_R@ ** 2
@original@[@sun@] = (255, 220, 120)

print("<<o_shape>>", @original@.shape, "<<o_shape2>>")
print("<<o_dtype>>", @original@.dtype, "<<o_range>>", @original@.min(), "-", @original@.max())
print("<<o_first>>", @original@[0, 0])    # <<c_first_pixel>>
print("<<o_binary>>", format(int(@original@[0, 0, 0]), f"0{@BITS_PER_BYTE@}b"))    # <<c_binary>>
'''

CODE["img2"] = r'''
@CLEAR_LSB@ = 0b11111110    # <<c_clear>>
@LENGTH_BYTES@ = 2          # <<c_length_bytes>>
@HEADER_BITS@ = @LENGTH_BYTES@ * @BITS_PER_BYTE@    # <<c_header>>

def @hide_img@(@pixels@, @secret@):
    """<<d_hide_img>>"""
    @data@ = @secret@.encode("utf-8")
    # <<c_payload>>
    @payload@ = len(@data@).to_bytes(@LENGTH_BYTES@, "big") + @data@
    # <<c_unpack>>
    @bits@ = np.unpackbits(np.frombuffer(@payload@, dtype=np.uint8))
    @flat@ = @pixels@.flatten()    # <<c_flatten>>
    if len(@bits@) > len(@flat@):
        raise ValueError("<<e_too_long>>")
    # <<c_write>>
    @flat@[:len(@bits@)] = (@flat@[:len(@bits@)] & @CLEAR_LSB@) | @bits@
    return @flat@.reshape(@pixels@.shape)

def @reveal_img@(@pixels@):
    """<<d_reveal_img>>"""
    @flat@ = @pixels@.flatten()
    # <<c_read_header>>
    @length@ = int.from_bytes(np.packbits(@flat@[:@HEADER_BITS@] & 1).tobytes(), "big")
    @end@ = @HEADER_BITS@ + @BITS_PER_BYTE@ * @length@
    # <<c_read_message>>
    @bits@ = @flat@[@HEADER_BITS@:@end@] & 1
    return np.packbits(@bits@).tobytes().decode("utf-8")

@IMG_SECRET@ = "<<img_secret>>"
@stego@ = @hide_img@(@original@, @IMG_SECRET@)

# <<c_astype_int>>
@difference@ = np.abs(@original@.astype(int) - @stego@.astype(int))
@max_diff@ = @difference@.max()
@changed@ = int((@difference@ > 0).sum())
@total@ = @difference@.size
@payload_bits@ = @BITS_PER_BYTE@ * (@LENGTH_BYTES@ + len(@IMG_SECRET@.encode("utf-8")))

print("<<o_secret>>", @IMG_SECRET@)
print("<<o_bits>>", @payload_bits@)
print("<<o_max>>", @max_diff@)
print("<<o_changed>>", @changed@, "<<o_of>>", @total@)
print("<<o_capacity>>", @total@ // @BITS_PER_BYTE@, "<<o_bytes>>")
print("<<o_recovered>>", @reveal_img@(@stego@))

# <<c_plot>>
@fig@, @axes@ = plt.subplots(1, 3, figsize=(10, 3.2))
@axes@[0].imshow(@original@)
@axes@[0].set_title("<<t_original>>")
@axes@[1].imshow(@stego@)
@axes@[1].set_title("<<t_stego>>")
@axes@[2].imshow(@difference@.max(axis=2) * 255, cmap="gray", vmin=0, vmax=255)    # <<c_diff_plot>>
@axes@[2].set_title("<<t_diff>>")
for @ax@ in @axes@:
    @ax@.set_xticks([])    # <<c_no_ticks>>
    @ax@.set_yticks([])
plt.tight_layout()
plt.show()
'''

CODE["img3"] = r'''
import io
from PIL import Image

def @through@(@pixels@, @fmt@, **@options@):
    """<<d_through>>"""
    @buffer@ = io.BytesIO()    # <<c_buffer>>
    Image.fromarray(@pixels@).save(@buffer@, format=@fmt@, **@options@)
    @buffer@.seek(0)    # <<c_seek>>
    return np.array(Image.open(@buffer@).convert("RGB"))

@png_back@ = @through@(@stego@, "PNG")
print("<<o_png>>", @reveal_img@(@png_back@) == @IMG_SECRET@)

@JPEG_QUALITY@ = 95    # <<c_jpeg_quality>>
@jpg_back@ = @through@(@stego@, "JPEG", quality=@JPEG_QUALITY@)
# <<c_jpg_compare>>
@wrong@ = int((@jpg_back@.flatten()[:@payload_bits@] & 1 != @stego@.flatten()[:@payload_bits@] & 1).sum())
print("<<o_jpg1>>", @wrong@, "<<o_jpg2>>", @payload_bits@, "<<o_jpg3>>")
'''

CODE["det1"] = r'''
def @lsb_plane@(@pixels@):
    """<<d_lsb_plane>>"""
    return (@pixels@ & 1) * 255    # <<c_lsb_plane>>

def @roughness@(@row@):
    """<<d_roughness>>"""
    @values@ = @row@ & 1    # <<c_row_lsb>>
    # <<c_neighbours>>
    return float(np.mean(@values@[1:] != @values@[:-1]))

@ZOOM_ROWS@ = 6    # <<c_zoom_rows>>
print("<<o_head>>")
@rough_orig@, @rough_stego@ = [], []
for @r@ in range(@ZOOM_ROWS@):
    @rough_orig@.append(@roughness@(@original@[@r@]))
    @rough_stego@.append(@roughness@(@stego@[@r@]))
    print(f"{@r@:>6}   {@rough_orig@[-1]:>10.2f}   {@rough_stego@[-1]:>10.2f}")

# <<c_zoom>>
@fig@, @axes@ = plt.subplots(2, 1, figsize=(10, 2.6))
@axes@[0].imshow(@lsb_plane@(@original@)[:@ZOOM_ROWS@, :, 0], cmap="gray", aspect="auto", interpolation="nearest")    # <<c_red_only>>
@axes@[0].set_title("<<t_plane_orig>>")
@axes@[1].imshow(@lsb_plane@(@stego@)[:@ZOOM_ROWS@, :, 0], cmap="gray", aspect="auto", interpolation="nearest")
@axes@[1].set_title("<<t_plane_stego>>")
for @ax@ in @axes@:
    @ax@.set_xticks([])
    @ax@.set_yticks([])
plt.tight_layout()
plt.show()
'''

CODE["cae1"] = r'''
def @normalize@(@text@):
    """<<d_normalize>>"""
    # <<c_nfd>>
    @decomposed@ = unicodedata.normalize("NFD", @text@)
    # <<c_keep>>
    return "".join(@c@ for @c@ in @decomposed@.upper() if "A" <= @c@ <= "Z")

@ORD_A@ = ord("A")  # <<c_ord_a>>

def @letter_to_number@(@letter@):
    """<<d_l2n>>"""
    return ord(@letter@) - @ORD_A@

def @number_to_letter@(@number@):
    """<<d_n2l>>"""
    return chr(@number@ % 26 + @ORD_A@)

def @caesar@(@text@, @shift@):
    """<<d_caesar>>"""
    # <<c_caesar>>
    return "".join(@number_to_letter@(@letter_to_number@(@c@) + @shift@) for @c@ in @text@)

for @a@, @s@ in [("A", 3), ("Z", 3), ("A", -3), ("Z", -3)]:
    @n@ = @letter_to_number@(@a@) + @s@
    print(f"{@a@} <<o_shift>> {@s@:+}:  {@letter_to_number@(@a@)} {@s@:+} = {@n@},  {@n@} % 26 = {@n@ % 26}  ->  {@number_to_letter@(@n@)}")
'''

CODE["cae2"] = r'''
@SHIFT@ = 7    # <<c_shift>>
@CAE_MESSAGE@ = "<<cae_message>>"

@clean@ = @normalize@(@CAE_MESSAGE@)
@encrypted@ = @caesar@(@clean@, @SHIFT@)
print("<<o_clean>>", @clean@)
print("<<o_encrypted>>", @encrypted@)

# <<c_hide_encrypted>>
@stego2@ = @hide_img@(@original@, @encrypted@)
@found@ = @reveal_img@(@stego2@)
print("<<o_found>>", @found@)
print()

# <<c_brute>>
print("<<o_brute>>")
for @s@ in range(26):
    print(f"{@s@:>2}  {@caesar@(@found@, -@s@)}")
'''

CODE["stat"] = r'''
import random

@LONG_TEXT@ = ("<<long_text>>")

def @ones_per_bit@(@data@):
    """<<d_ones>>"""
    # <<c_unpack_rows>>
    @bits@ = np.unpackbits(np.frombuffer(@data@, dtype=np.uint8)).reshape(-1, @BITS_PER_BYTE@)
    return @bits@.mean(axis=0)    # <<c_mean>>

@plain@ = @LONG_TEXT@.encode("utf-8")
@caesar_bytes@ = @caesar@(@normalize@(@LONG_TEXT@), @SHIFT@).encode("ascii")

@SEED@ = 2024    # <<c_seed>>
@BYTE_VALUES@ = 256    # <<c_byte_values>>
@rng@ = random.Random(@SEED@)
@key@ = bytes(@rng@.randrange(@BYTE_VALUES@) for _ in @plain@)    # <<c_key>>
@xor_bytes@ = bytes(@p@ ^ @k@ for @p@, @k@ in zip(@plain@, @key@))    # <<c_xor>>

print("<<o_stat_head>>")
for @name@, @data@ in [("<<n_plain>>", @plain@), ("<<n_caesar>>", @caesar_bytes@), ("<<n_xor>>", @xor_bytes@)]:
    @fractions@ = @ones_per_bit@(@data@)
    print(f"{@name@:<40}" + "  ".join(f"{@f@:4.2f}" for @f@ in @fractions@))
'''

# --------------------------------------------------------------------------------------------------
# Order of the cells
# --------------------------------------------------------------------------------------------------
ORDER = [
    ("md", "intro"),
    ("md", "s1"), ("code", "acr"), ("md", "s1b"),
    ("md", "s2"), ("code", "zw1"), ("code", "zw2"), ("md", "s2b"), ("code", "zw3"),
    ("md", "s3"), ("code", "img1"), ("code", "img2"), ("md", "s3b"), ("code", "img3"),
    ("md", "s4"), ("code", "det1"),
    ("md", "s5"), ("code", "cae1"), ("md", "s5b"), ("code", "cae2"), ("md", "s5c"), ("code", "stat"),
    ("md", "summary"), ("md", "links"),
]

# names (keys of the identifier table) whose values the markdown quotes
VALUE_KEYS = ["acr_words", "extra_chars", "max_diff", "changed", "total", "payload_bits", "wrong"]


def _fill(skeleton, ids, texts):
    def ident(m):
        return ids.get(m.group(1), m.group(1))

    def text(m):
        return texts[m.group(1)]

    out = re.sub(r"<<([A-Za-z0-9_]+)>>", text, skeleton)
    out = re.sub(r"@([A-Za-z0-9_]+)@", ident, out)
    return out


def _md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def _code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def build(cfg):
    """Build, execute and write the notebook of one language. cfg: lang, out, ids, texts, md (templates)."""
    ids, texts = cfg["ids"], cfg["texts"]
    cells, keys = [], []
    for kind, key in ORDER:
        if kind == "code":
            cells.append(_code(_fill(CODE[key], ids, texts)))
        else:
            cells.append(_md("@@MD:" + key))
        keys.append((kind, key))
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"

    ns = {"__name__": "__main__"}
    count = 0
    for cell in cells:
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

    values = {k: ns[ids.get(k, k)] for k in VALUE_KEYS}
    values = {k: (int(v) if hasattr(v, "item") or isinstance(v, int) else v) for k, v in values.items()}
    md_values = dict(values)
    md_values.update(cfg.get("md_extra", {}))
    for cell, (kind, key) in zip(cells, keys):
        if kind == "md":
            cell["source"] = cfg["md"][key].format(**md_values).strip("\n").splitlines(keepends=True)

    nb = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                     "language_info": {"name": "python"}, "colab": {"provenance": []}, "language": cfg["lang"]},
        "cells": cells,
    }
    out = Path(cfg["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out)
