"""Count French letter bigrams on Madame Bovary (Flaubert, 1857), French Wikisource.

Usage: python3 -I tools/french_bigrams.py CORPUS_DIR > tools/french_bigrams.json
Downloads the 35 chapters into CORPUS_DIR (cached), strips HTML and accents,
counts bigrams inside words only (no bigram across a space). Also writes CORPUS_DIR/letters.txt
(all letters, A-Z, no spaces) for trigram experiments.
"""
import html, json, urllib.error, re, sys, time, unicodedata, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

PAGES = [f"Première partie/{i}" for i in range(1, 10)] + \
        [f"Deuxième partie/{i:02d}" for i in range(1, 16)] + \
        [f"Troisième partie/{i:02d}" for i in range(1, 12)]
API = "https://fr.wikisource.org/w/api.php"


def fetch(page, dest):
    if dest.exists():
        return dest.read_text(encoding="utf-8")
    q = urllib.parse.urlencode({"action": "parse", "page": "Madame Bovary/" + page, "prop": "text", "format": "json", "formatversion": 2})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "CoinBack-edu-research/1.0 (edu-lab corpus count)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = json.load(r)["parse"]["text"]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            time.sleep(int(e.headers.get("Retry-After") or 30) + 5)
            return fetch(page, dest)
        raise
    dest.write_text(text, encoding="utf-8")
    time.sleep(8)
    return text


def letters_only(raw):
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S)
    raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    raw = raw.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    raw = "".join(c for c in unicodedata.normalize("NFD", raw) if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", raw.lower())


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    bi, uni, allwords = Counter(), Counter(), []
    for page in PAGES:
        words = letters_only(fetch(page, out / ("p-" + page.replace("/", "-") + ".html")))
        allwords += words
        for w in words:
            uni.update(w)
            bi.update(w[i:i + 2] for i in range(len(w) - 1))
    (out / "letters.txt").write_text("".join(allwords).upper(), encoding="utf-8")
    tot = sum(bi.values())
    json.dump({"source": "Gustave Flaubert, Madame Bovary (1857), fr.wikisource.org, parties I-III",
               "letters": sum(uni.values()), "bigrams_total": tot,
               "bigrams": {k.upper(): v for k, v in sorted(bi.items(), key=lambda kv: -kv[1])}},
              sys.stdout, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
