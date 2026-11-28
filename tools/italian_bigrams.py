"""Count Italian letter bigrams on I promessi sposi (1840), Italian Wikisource.

Usage: python3 -I tools/italian_bigrams.py CORPUS_DIR > tools/italian_bigrams.json
Downloads the 38 chapters into CORPUS_DIR (cached), strips HTML and accents,
counts bigrams inside words only (no bigram across a space).
"""
import html, json, urllib.error, re, sys, time, unicodedata, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

ROMAN = ["I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII","XIV","XV","XVI","XVII",
         "XVIII","XIX","XX","XXI","XXII","XXIII","XXIV","XXV","XXVI","XXVII","XXVIII","XXIX","XXX",
         "XXXI","XXXII","XXXIII","XXXIV","XXXV","XXXVI","XXXVII","XXXVIII"]
API = "https://it.wikisource.org/w/api.php"

def fetch(page, dest):
    if dest.exists():
        return dest.read_text(encoding="utf-8")
    q = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "text", "format": "json", "formatversion": 2})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "CoinBackEdu/1.0 (edu-lab corpus count)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = json.load(r)["parse"]["text"]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            sys.exit(f"429 on {page}, Retry-After={e.headers.get('Retry-After')}: stop, retry later")
        raise
    dest.write_text(text, encoding="utf-8")
    time.sleep(3)
    return text

def letters_only(raw):
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S)
    raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    raw = "".join(c for c in unicodedata.normalize("NFD", raw) if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", raw.lower())

def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    bi, uni = Counter(), Counter()
    for n in ROMAN:
        words = letters_only(fetch(f"I promessi sposi (1840)/Capitolo {n}", out / f"cap-{n}.html"))
        for w in words:
            uni.update(w)
            bi.update(w[i:i+2] for i in range(len(w) - 1))
    tot = sum(bi.values())
    json.dump({"source": "Alessandro Manzoni, I promessi sposi (1840), it.wikisource.org, chapters I-XXXVIII",
               "letters": sum(uni.values()), "bigrams_total": tot,
               "bigrams": {k.upper(): v for k, v in sorted(bi.items(), key=lambda kv: -kv[1])}},
              sys.stdout, ensure_ascii=False, indent=0)

if __name__ == "__main__":
    main()
