"""Count Serbian letter bigrams and letter frequencies on Borisav Stankovic, Necista krv (1910), sr.wikisource.org.

Usage: python3 -I tools/serbian_bigrams.py CORPUS_DIR > tools/serbian_bigrams.json
Downloads the chapters (batches of 10 titles, polite delays, honours Retry-After) into CORPUS_DIR (cached),
strips wikitext, transliterates Cyrillic to Latin without diacritics (dj -> d, dz for the Cyrillic dzhe),
counts bigrams inside words only (no bigram across a space).
"""
import json, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path

API = "https://sr.wikisource.org/w/api.php"
SRC = "абвгдђежзијклљмнњопрстћуфхцчџш"
DST = "a b v g d d e z z i j k l lj m n nj o p r s t c u f h c c dz s".split()
MAP = dict(zip(SRC, DST))


def get(**p):
    p.update(format="json", formatversion=2)
    for _ in range(6):
        req = urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers={"User-Agent": "CoinBackEdu/1.0 (edu-lab corpus count)"})
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 30) + 10)
    sys.exit("giving up after repeated 429")


def fetch_all(out):
    out.mkdir(parents=True, exist_ok=True)
    titles = [x["title"] for x in get(action="query", list="allpages", apprefix="Нечиста крв/", aplimit=100)["query"]["allpages"]]
    for i in range(0, len(titles), 10):
        d = get(action="query", prop="revisions", rvprop="content", rvslots="main", titles="|".join(titles[i:i + 10]))
        for p in d["query"]["pages"]:
            (out / f"{p['pageid']}.txt").write_text(p["revisions"][0]["slots"]["main"]["content"], encoding="utf-8")
        time.sleep(15)


def words_of(txt):
    txt = re.sub(r"\{\{[^{}]*\}\}", " ", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", txt)
    for w in re.findall(r"[Ѐ-ӿa-zA-ZčćšžđČĆŠŽĐ]+", txt):
        o = "".join(MAP.get(ch, ch) for ch in w.lower())
        o = "".join(c for c in unicodedata.normalize("NFD", o) if not unicodedata.combining(c))
        o = re.sub("[^a-z]", "", o)
        if o:
            yield o


def main():
    out = Path(sys.argv[1])
    if not list(out.glob("*.txt")):
        fetch_all(out)
    bi, uni = Counter(), Counter()
    for f in sorted(out.glob("*.txt")):
        for w in words_of(f.read_text(encoding="utf-8")):
            uni.update(w)
            bi.update(w[i:i + 2] for i in range(len(w) - 1))
    tot = sum(uni.values())
    json.dump({"source": "Borisav Stanković, Nečista krv (1910), sr.wikisource.org, glave I-XXXIII (javno vlasništvo)",
               "letters": tot, "bigrams_total": sum(bi.values()),
               "letter_percent": {k.upper(): round(100 * v / tot, 2) for k, v in sorted(uni.items())},
               "bigrams": {k.upper(): v for k, v in sorted(bi.items(), key=lambda kv: -kv[1])}},
              sys.stdout, ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()
