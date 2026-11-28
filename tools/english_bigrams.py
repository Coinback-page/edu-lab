"""Count English letter bigrams on Pride and Prejudice (Jane Austen, 1813), Project Gutenberg #1342 (public domain).

Usage: python3 -I tools/english_bigrams.py PATH_TO_1342-0.txt > tools/english_bigrams.json
Get the text from https://gutenberg.pglaf.org/1/3/4/1342/1342-0.txt (mirror of gutenberg.org).
Counts bigrams inside words only (no pair across a space), accents stripped, A-Z only.
"""
import json, re, sys, unicodedata
from collections import Counter

text = open(sys.argv[1], encoding="utf-8").read()
text = text[text.index("*** START"):text.index("*** END")]
text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
words = re.findall(r"[a-z]+", text.lower())
bi = Counter()
for w in words:
    for i in range(len(w) - 1):
        bi[w[i:i + 2].upper()] += 1
out = {"source": "Jane Austen, Pride and Prejudice (1813), Project Gutenberg #1342, public domain",
       "letters": sum(map(len, words)), "bigrams_total": sum(bi.values()),
       "bigrams": dict(sorted(bi.items(), key=lambda kv: -kv[1]))}
json.dump(out, sys.stdout, indent=0)
