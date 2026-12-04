"""Count Spanish letter bigrams on Don Quijote (Cervantes, 1605/1615), Project Gutenberg #2000.

Usage: python3 -I tools/spanish_bigrams.py CORPUS_DIR > tools/spanish_bigrams.json
Downloads the plain text in 250 KB ranges (the mirror cuts long responses) into CORPUS_DIR/pg2000.txt (cached),
keeps the text between the Gutenberg start and end markers, strips accents and folds n-tilde into N (as the CoinBack
widgets do), counts bigrams inside words only (no bigram across a space). Also writes CORPUS_DIR/letters.txt
(all letters, A-Z, no spaces) and CORPUS_DIR/words.txt (one word per line) for trigram and word-list experiments.
Cervantes died in 1616: public domain.
"""
import json, re, sys, time, unicodedata, urllib.request
from collections import Counter
from pathlib import Path

URL = "https://gutenberg.pglaf.org/cache/epub/2000/pg2000.txt"
STEP = 250_000


def download(dest):
    if dest.exists():
        return dest.read_text(encoding="utf-8")
    parts, start = [], 0
    while True:
        for _ in range(5):
            req = urllib.request.Request(URL, headers={"User-Agent": "CoinBack-edu-research/1.0", "Range": f"bytes={start}-{start + STEP - 1}"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = r.read()
            except Exception:
                data = b""
            if len(data) == STEP or (data and b"END OF THE PROJECT" in data):
                break
            time.sleep(3)
        parts.append(data)
        if len(data) < STEP:
            break
        start += STEP
    raw = b"".join(parts)
    dest.write_bytes(raw)
    return raw.decode("utf-8")


def words_of(text):
    a, b = text.index("*** START OF"), text.index("*** END OF")
    text = text[text.index("\n", a):b]
    text = text.replace("ñ", "\x01").replace("Ñ", "\x01")   # keep n-tilde apart from the accents
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    text = text.replace("\x01", "n")                         # n-tilde folded into N
    return re.findall(r"[a-z]+", text.lower())


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    words = words_of(download(out / "pg2000.txt"))
    bi, uni = Counter(), Counter()
    for w in words:
        uni.update(w)
        bi.update(w[i:i + 2] for i in range(len(w) - 1))
    (out / "letters.txt").write_text("".join(words).upper(), encoding="utf-8")
    (out / "words.txt").write_text("\n".join(words).upper(), encoding="utf-8")
    json.dump({"source": "Miguel de Cervantes, Don Quijote de la Mancha (1605, 1615), Project Gutenberg #2000",
               "letters": sum(uni.values()), "bigrams_total": sum(bi.values()),
               "bigrams": {k.upper(): v for k, v in sorted(bi.items(), key=lambda kv: -kv[1])}},
              sys.stdout, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
