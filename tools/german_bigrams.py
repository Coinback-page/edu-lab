"""Count German letter bigrams on Kafka, Die Verwandlung (1915), German Wikisource.

Usage: python3 -I tools/german_bigrams.py CORPUS_DIR > tools/german_bigrams.json
Downloads the 54 transcribed pages (Seite:De Kafka Die Verwandlung 1177-1230.jpg) in batches into
CORPUS_DIR (cached), strips wiki markup, folds ae/oe/ue (umlauts) and ss (sharp s), counts bigrams
inside words only (no bigram across a space). Kafka died in 1924: public domain.
"""
import json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

API = "https://de.wikisource.org/w/api.php"
FIRST, LAST = 1177, 1230


def fetch_batch(numbers):
    titles = [f"Seite:De Kafka Die Verwandlung {n}.jpg" for n in numbers]
    q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                "titles": "|".join(titles), "format": "json", "formatversion": 2})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "CoinBackEdu/1.0 (edu-lab corpus count)"})
    for _ in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["query"]["pages"]
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("retry-after", "30")) + 5)
    sys.exit("rate limited, retry later")


def load(cache):
    cache.mkdir(parents=True, exist_ok=True)
    pages = {}
    todo = [n for n in range(FIRST, LAST + 1) if not (cache / f"{n}.txt").exists()]
    for i in range(0, len(todo), 10):
        for pg in fetch_batch(todo[i:i + 10]):
            n = int(re.search(r"(\d+)\.jpg", pg["title"]).group(1))
            if "revisions" in pg:
                (cache / f"{n}.txt").write_text(pg["revisions"][0]["slots"]["main"]["content"], encoding="utf-8")
        time.sleep(5)
    return [(cache / f"{n}.txt").read_text(encoding="utf-8") for n in range(FIRST, LAST + 1) if (cache / f"{n}.txt").exists()]


def words_of(raw):
    raw = re.sub(r"<noinclude>.*?</noinclude>", " ", raw, flags=re.S)
    raw = re.sub(r"<[^>]+>|\{\{.*?\}\}|\[\[[^\]|]*\|", " ", raw, flags=re.S)
    raw = raw.replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    raw = raw.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
    raw = "".join(c for c in unicodedata.normalize("NFD", raw) if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", raw.lower())


def main():
    bi, uni = Counter(), Counter()
    for raw in load(Path(sys.argv[1])):
        for w in words_of(raw):
            uni.update(w)
            bi.update(w[i:i + 2] for i in range(len(w) - 1))
    tot = sum(bi.values())
    json.dump({"source": "Franz Kafka, Die Verwandlung (1915), de.wikisource.org",
               "letters": sum(uni.values()), "bigrams_total": tot,
               "bigrams": {k.upper(): v for k, v in sorted(bi.items(), key=lambda kv: -kv[1])}},
              sys.stdout, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
