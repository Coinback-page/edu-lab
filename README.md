# CoinBack Edu Lab

Interactive Python notebooks for the [CoinBack Edu](https://coinback.page/intl/blog/edu/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) articles.
Each notebook is the hands-on part of an article: the story is in the article, the code is here.
Click **Open in Colab** to run it in the browser, nothing to install.

Notebooks are written in each language of the article, with that language's own letter handling and frequency table.

## Cryptography

### 1. Caesar cipher, ROT13, frequency analysis

| Language | Notebook | Article |
|----------|----------|---------|
| English | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/en/cryptography/01-caesar-cipher-python.ipynb) · [source](en/cryptography/01-caesar-cipher-python.ipynb) | [article](https://coinback.page/intl/blog/edu/cryptography-part-1/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |
| Italiano | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/01-cifrario-di-cesare-python.ipynb) · [source](it/crittografia/01-cifrario-di-cesare-python.ipynb) | [articolo](https://coinback.page/it/blog/edu/crittografia-parte-1/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |
| Français | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/fr/cryptographie/01-chiffre-de-cesar-python.ipynb) · [source](fr/cryptographie/01-chiffre-de-cesar-python.ipynb) | [article](https://coinback.page/fr/blog/edu/cryptographie-partie-1/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |
| Deutsch | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/01-caesar-chiffre-python.ipynb) · [source](de/kryptografie/01-caesar-chiffre-python.ipynb) | [Artikel](https://coinback.page/de/blog/edu/kryptografie-teil-1/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |
| Srpski | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/sr/kriptografija/01-cezarova-sifra-python.ipynb) · [source](sr/kriptografija/01-cezarova-sifra-python.ipynb) | [članak](https://coinback.page/rs/blog/edu/kriptografija-prvi-deo/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |

### 6. Columnar transposition, code vs cipher (Zimmermann telegram)

| Language | Notebook | Article |
|----------|----------|---------|
| Italiano | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/it/crittografia/06-trasposizione-a-colonne-python.ipynb) · [source](it/crittografia/06-trasposizione-a-colonne-python.ipynb) | [articolo](https://coinback.page/it/blog/edu/crittografia-parte-6/?utm_source=github&utm_medium=readme&utm_campaign=edu-crypto) |

## How the notebooks are built

`tools/build_caesar.py` (en, it) and `tools/build_caesar_more.py` (fr, de, sr) generate the part 1 notebooks; `tools/build_trasposizione.py` generates part 6 (it).
French, German and Serbian letter frequencies in `tools/letter_frequencies.json` were computed from five
Wikipedia articles per language (Rome, Water, History, Mathematics, Music), diacritics removed.

## Licence

Code: [MIT](LICENSE). Notebook text: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), credit "CoinBack Edu".
