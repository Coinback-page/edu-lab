"""Build the Caesar-cipher notebooks (it, en) for the edu-lab repo."""
import json
import sys
import unicodedata
from pathlib import Path

OUT = Path(sys.argv[1])
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"


def caesar(text, key):
    out = []
    for ch in unicodedata.normalize("NFD", text):
        if unicodedata.combining(ch):
            continue
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + key) % 26 + 65))
        elif "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + key) % 26 + 97))
        else:
            out.append(ch)
    return "".join(out)


import itertools
_ids = itertools.count(1)


def _cell_id():
    return f"cell-{next(_ids):02d}"


def md(src):
    return {"cell_type": "markdown", "id": _cell_id(), "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "id": _cell_id(), "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells, lang):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": lang,
        },
        "cells": cells,
    }


# ---------------------------------------------------------------- Italiano
IT_PLAIN = ("Svetonio racconta che Cesare, quando doveva scrivere qualcosa di riservato, "
            "spostava ogni lettera di tre posti nell'alfabeto. Il nemico vedeva solo parole "
            "senza senso. Ma una lingua ha le sue abitudini: alcune lettere tornano molto più "
            "spesso di altre, e queste abitudini sopravvivono alla cifratura. Basta contarle.")
IT_SECRET = caesar(IT_PLAIN, 11).upper()
IT_ART = f"https://coinback.page/it/blog/edu/crittografia-parte-1/?{UTM}"
IT_SERIES = f"https://coinback.page/it/blog/edu/?{UTM}"

it_cells = [
    md(f"""
# Il cifrario di Cesare in Python: cifrare, decifrare e romperlo

Questo è il laboratorio della **[parte 1 della serie sulla crittografia]({IT_ART})** di CoinBack Edu.
Nell'articolo trovi la storia (Svetonio, la tavoletta dello smalto, al-Kindi, ROT13) e tre enigmi da risolvere con carta e penna:
**risolvili prima lì**, qui non ci sono le soluzioni.

Qui facciamo la parte che a mano è noiosa:

1. scrivere il cifrario in poche righe;
2. provare tutte le 25 chiavi in un colpo (forza bruta);
3. far trovare la chiave al computer contando le lettere, come suggeriva al-Kindi nel IX secolo.

Per eseguire una cella: cliccaci sopra e premi **Maiuscolo + Invio**. Puoi cambiare qualsiasi riga, non rompi niente.
"""),
    md("""
## 1. Spostare una lettera

L'alfabeto ha 26 lettere. Numeriamole da 0 (A) a 25 (Z): cifrare con chiave 3 vuol dire sommare 3 e, se si supera la Z, ripartire dalla A.
Quel «ripartire» è l'operazione **modulo 26** (`% 26` in Python): `(23 + 3) % 26 = 0`, cioè la X diventa A.

Le lettere accentate (à, è, ì, ò, ù) le trasformiamo nella lettera senza accento: i Romani non le avevano e il cifrario resta più semplice.
"""),
    code('''
import unicodedata

def togli_accenti(testo):
    """È -> E, à -> a: separa la lettera dall'accento e butta l'accento."""
    scomposto = unicodedata.normalize("NFD", testo)
    return "".join(c for c in scomposto if not unicodedata.combining(c))

def cesare(testo, chiave):
    """Sposta ogni lettera di `chiave` posti. Spazi e punteggiatura restano uguali."""
    risultato = []
    for c in togli_accenti(testo):
        if "A" <= c <= "Z":
            risultato.append(chr((ord(c) - ord("A") + chiave) % 26 + ord("A")))
        elif "a" <= c <= "z":
            risultato.append(chr((ord(c) - ord("a") + chiave) % 26 + ord("a")))
        else:
            risultato.append(c)
    return "".join(risultato)

def decifra(testo, chiave):
    """Decifrare è cifrare all'indietro."""
    return cesare(testo, -chiave)

print(cesare("VENI VIDI VICI", 3))
print(decifra("YHQL YLGL YLFL", 3))
'''),
    md("""
Prova tu: scrivi il tuo nome e scegli una chiave. Con chiave 1 cifri come Augusto, con 3 come Cesare.
"""),
    code('''
messaggio = "Ci vediamo alle otto davanti al Colosseo"
chiave = 3

cifrato = cesare(messaggio, chiave)
print("Cifrato:  ", cifrato)
print("Decifrato:", decifra(cifrato, chiave))
'''),
    md("""
## 2. ROT13: la chiave che si annulla da sola

Con chiave 13 si fa mezzo giro dell'alfabeto. Due mezzi giri fanno un giro intero: applicare ROT13 due volte restituisce il testo di partenza.
Python lo ha già pronto nel modulo `codecs`: controlliamo che dia lo stesso risultato della nostra funzione.
"""),
    code('''
import codecs

frase = "Attenzione: spoiler sul finale"
una_volta = cesare(frase, 13)
print(una_volta)
print(cesare(una_volta, 13))
print("Uguale a codecs?", una_volta == codecs.encode(frase, "rot_13"))
'''),
    md(f"""
## 3. Forza bruta: provare tutte le chiavi

Le chiavi utili sono solo 25 (la 26 riporta al testo in chiaro). Per un computer provarle tutte è istantaneo.

Ecco un messaggio intercettato. Non sappiamo la chiave: stampiamo tutte le possibilità e cerchiamo a occhio la riga che ha senso.
"""),
    code(f'''
intercettato = "{IT_SECRET}"

for k in range(1, 26):
    print(f"{{k:2}}: {{decifra(intercettato, k)[:60]}}")
'''),
    md("""
Funziona, ma tocca ancora a noi leggere 25 righe. E se le chiavi fossero milioni? Serve un modo per far **riconoscere** al computer il testo giusto.

## 4. L'idea di al-Kindi: contare le lettere

In italiano le lettere più comuni sono E, A, I, O. La cifratura di Cesare cambia le lettere, ma non quante volte compaiono:
se la E è la più frequente nel testo in chiaro, nel crittogramma la più frequente sarà la lettera in cui la E è stata trasformata.

Contiamo le lettere del messaggio intercettato.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def frequenze(testo):
    """Percentuale di ogni lettera A-Z nel testo."""
    lettere = [c for c in togli_accenti(testo).upper() if c in ALFABETO]
    conteggio = Counter(lettere)
    return [100 * conteggio[l] / len(lettere) for l in ALFABETO]

plt.figure(figsize=(10, 3))
plt.bar(list(ALFABETO), frequenze(intercettato), color="#444")
plt.title("Frequenza delle lettere nel messaggio intercettato (%)")
plt.show()
'''),
    md("""
Ora confrontiamo con le frequenze tipiche dell'italiano (valori approssimati, da grandi raccolte di testi).
Le lettere J, K, W, X, Y in italiano compaiono quasi solo in parole straniere: le mettiamo a un valore piccolo invece che a zero.
"""),
    code('''
ITALIANO = {
    "A": 11.74, "B": 0.92, "C": 4.50, "D": 3.73, "E": 11.79, "F": 0.95, "G": 1.64,
    "H": 1.54, "I": 11.28, "J": 0.01, "K": 0.01, "L": 6.51, "M": 2.51, "N": 6.88,
    "O": 9.83, "P": 3.05, "Q": 0.51, "R": 6.37, "S": 4.98, "T": 5.62, "U": 3.01,
    "V": 2.10, "W": 0.01, "X": 0.01, "Y": 0.01, "Z": 0.49,
}
attese = [ITALIANO[l] for l in ALFABETO]

fig, (sopra, sotto) = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
sopra.bar(list(ALFABETO), attese, color="#c9a227")
sopra.set_title("Italiano tipico (%)")
sotto.bar(list(ALFABETO), frequenze(intercettato), color="#444")
sotto.set_title("Messaggio intercettato (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
Le due sagome si somigliano, ma quella in basso è **spostata**. Di quanti posti? È proprio la chiave.

Per farlo decidere al computer misuriamo quanto due sagome sono diverse con il **chi quadro**: per ogni lettera
`(osservata − attesa)² / attesa`, poi si somma. Più il numero è piccolo, più il testo «sembra italiano».
Proviamo tutte le chiavi e teniamo quella con il punteggio più basso.
"""),
    code('''
def chi_quadro(testo):
    osservate = frequenze(testo)
    return sum((o - a) ** 2 / a for o, a in zip(osservate, attese))

def rompi_cesare(crittogramma):
    punteggi = {k: chi_quadro(decifra(crittogramma, k)) for k in range(26)}
    migliore = min(punteggi, key=punteggi.get)
    return migliore, punteggi

chiave_trovata, punteggi = rompi_cesare(intercettato)

plt.figure(figsize=(10, 3))
plt.bar(range(26), [punteggi[k] for k in range(26)], color="#444")
plt.bar([chiave_trovata], [punteggi[chiave_trovata]], color="#c9a227")
plt.xticks(range(26))
plt.title("Chi quadro per ogni chiave: più basso = più simile all'italiano")
plt.show()

print("Chiave trovata:", chiave_trovata)
print(decifra(intercettato, chiave_trovata))
'''),
    md("""
Il computer non sa l'italiano: sa solo contare. Eppure trova la chiave da solo.

**Quando non funziona?** Con messaggi molto corti le frequenze sono troppo irregolari. Prova a rompere una frase di tre parole:
a volte vince la chiave sbagliata. Al-Kindi lo sapeva già: serve abbastanza testo.
"""),
    code('''
corto = cesare("Zuppa di zucca", 7)
chiave_trovata, _ = rompi_cesare(corto)
print(corto, "->", chiave_trovata, "->", decifra(corto, chiave_trovata))
'''),
    md(f"""
## Per andare avanti

- La debolezza del cifrario di Cesare è che la chiave è una sola per tutto il messaggio: ogni E diventa sempre la stessa lettera, e il conteggio la tradisce.
  I crittografi hanno risposto in due modi: nascondere il messaggio stesso (steganografia) e usare una chiave diversa per ogni lettera (Vigenère).
- La storia completa, la tavoletta mesopotamica e i tre enigmi sono nell'**[articolo della parte 1]({IT_ART})**.
- Tutte le puntate della serie: **[CoinBack Edu]({IT_SERIES})**.

*Testo e codice: CoinBack Edu. Codice con licenza MIT, testi CC BY 4.0. Le frequenze dell'italiano sono valori approssimati e arrotondati.*
"""),
]

# ---------------------------------------------------------------- English
EN_PLAIN = ("Suetonius tells us that Caesar, whenever he had something confidential to write, "
            "shifted every letter three places along the alphabet. The enemy saw only words "
            "without meaning. But a language has its habits: some letters come back far more "
            "often than others, and those habits survive the encryption. You only need to count them.")
EN_SECRET = caesar(EN_PLAIN, 11).upper()
EN_ART = f"https://coinback.page/intl/blog/edu/cryptography-part-1/?{UTM}"
EN_SERIES = f"https://coinback.page/intl/blog/edu/?{UTM}"

en_cells = [
    md(f"""
# Caesar cipher in Python: encrypt, decrypt and break it

This is the lab for **[part 1 of the cryptography series]({EN_ART})** on CoinBack Edu.
The article has the history (Suetonius, the glaze tablet, al-Kindi, ROT13) and three puzzles to solve with pen and paper:
**solve them there first**, there are no solutions here.

Here we do the part that is tedious by hand:

1. write the cipher in a few lines;
2. try all 25 keys at once (brute force);
3. let the computer find the key by counting letters, as al-Kindi suggested in the 9th century.

To run a cell, click it and press **Shift + Enter**. Change any line you like, you cannot break anything.
"""),
    md("""
## 1. Shifting a letter

The alphabet has 26 letters. Number them from 0 (A) to 25 (Z): encrypting with key 3 means adding 3 and, past Z, starting again from A.
That wrap-around is the **modulo 26** operation (`% 26` in Python): `(23 + 3) % 26 = 0`, so X becomes A.
"""),
    code('''
def caesar(text, key):
    """Shift every letter by `key` places. Spaces and punctuation stay as they are."""
    result = []
    for c in text:
        if "A" <= c <= "Z":
            result.append(chr((ord(c) - ord("A") + key) % 26 + ord("A")))
        elif "a" <= c <= "z":
            result.append(chr((ord(c) - ord("a") + key) % 26 + ord("a")))
        else:
            result.append(c)
    return "".join(result)

def decrypt(text, key):
    """Decrypting is encrypting backwards."""
    return caesar(text, -key)

print(caesar("VENI VIDI VICI", 3))
print(decrypt("YHQL YLGL YLFL", 3))
'''),
    md("""
Your turn: type your own name and pick a key. Key 1 encrypts like Augustus, key 3 like Caesar.
"""),
    code('''
message = "Meet me at eight in front of the Colosseum"
key = 3

encrypted = caesar(message, key)
print("Encrypted:", encrypted)
print("Decrypted:", decrypt(encrypted, key))
'''),
    md("""
## 2. ROT13: the key that cancels itself

Key 13 is half a turn of the alphabet. Two half turns make a full one: applying ROT13 twice gives back the original text.
Python already ships it in the `codecs` module: let's check it agrees with our function.
"""),
    code('''
import codecs

sentence = "Warning: spoiler about the ending"
once = caesar(sentence, 13)
print(once)
print(caesar(once, 13))
print("Same as codecs?", once == codecs.encode(sentence, "rot_13"))
'''),
    md("""
## 3. Brute force: try every key

There are only 25 useful keys (26 brings back the plaintext). For a computer, trying them all is instant.

Here is an intercepted message. We do not know the key: print every possibility and spot the line that makes sense.
"""),
    code(f'''
intercepted = "{EN_SECRET}"

for k in range(1, 26):
    print(f"{{k:2}}: {{decrypt(intercepted, k)[:60]}}")
'''),
    md("""
It works, but we still have to read 25 lines. What if there were millions of keys? The computer has to **recognise** the right text by itself.

## 4. Al-Kindi's idea: count the letters

In English the most common letters are E, T, A, O. Caesar's cipher changes the letters, but not how often they appear:
if E is the most frequent letter of the plaintext, the most frequent letter of the cryptogram is whatever E turned into.

Let's count the letters of the intercepted message.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def frequencies(text):
    """Percentage of each letter A-Z in the text."""
    letters = [c for c in text.upper() if c in ALPHABET]
    counts = Counter(letters)
    return [100 * counts[l] / len(letters) for l in ALPHABET]

plt.figure(figsize=(10, 3))
plt.bar(list(ALPHABET), frequencies(intercepted), color="#444")
plt.title("Letter frequency in the intercepted message (%)")
plt.show()
'''),
    md("""
Now compare it with typical English letter frequencies (approximate values from large collections of text).
"""),
    code('''
ENGLISH = {
    "A": 8.17, "B": 1.29, "C": 2.78, "D": 4.25, "E": 12.70, "F": 2.23, "G": 2.02,
    "H": 6.09, "I": 6.97, "J": 0.15, "K": 0.77, "L": 4.03, "M": 2.41, "N": 6.75,
    "O": 7.51, "P": 1.93, "Q": 0.10, "R": 5.99, "S": 6.33, "T": 9.06, "U": 2.76,
    "V": 0.98, "W": 2.36, "X": 0.15, "Y": 1.97, "Z": 0.07,
}
expected = [ENGLISH[l] for l in ALPHABET]

fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
top.bar(list(ALPHABET), expected, color="#c9a227")
top.set_title("Typical English (%)")
bottom.bar(list(ALPHABET), frequencies(intercepted), color="#444")
bottom.set_title("Intercepted message (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
The two shapes look alike, but the bottom one is **shifted**. By how many places? That is exactly the key.

To let the computer decide, we measure how different two shapes are with the **chi-squared** statistic: for each letter
`(observed − expected)² / expected`, then add them up. The smaller the number, the more the text "looks English".
Try every key and keep the one with the lowest score.
"""),
    code('''
def chi_squared(text):
    observed = frequencies(text)
    return sum((o - e) ** 2 / e for o, e in zip(observed, expected))

def break_caesar(cryptogram):
    scores = {k: chi_squared(decrypt(cryptogram, k)) for k in range(26)}
    best = min(scores, key=scores.get)
    return best, scores

found_key, scores = break_caesar(intercepted)

plt.figure(figsize=(10, 3))
plt.bar(range(26), [scores[k] for k in range(26)], color="#444")
plt.bar([found_key], [scores[found_key]], color="#c9a227")
plt.xticks(range(26))
plt.title("Chi-squared for each key: lower = closer to English")
plt.show()

print("Key found:", found_key)
print(decrypt(intercepted, found_key))
'''),
    md("""
The computer does not know English: it can only count. Still, it finds the key on its own.

**When does it fail?** With very short messages the frequencies are too irregular. Try to break a three-word sentence:
sometimes the wrong key wins. Al-Kindi already knew it: you need enough text.
"""),
    code('''
short = caesar("Zebras jump quickly", 7)
found_key, _ = break_caesar(short)
print(short, "->", found_key, "->", decrypt(short, found_key))
'''),
    md(f"""
## Where to go next

- The weakness of Caesar's cipher is that one key covers the whole message: every E always becomes the same letter, and counting gives it away.
  Cryptographers answered in two ways: hiding the message itself (steganography) and using a different key for every letter (Vigenère).
- The full story, the Mesopotamian tablet and the three puzzles are in the **[part 1 article]({EN_ART})**.
- Every instalment of the series: **[CoinBack Edu]({EN_SERIES})**.

*Text and code: CoinBack Edu. Code under the MIT licence, text CC BY 4.0. English letter frequencies are approximate, rounded values.*
"""),
]

for rel, cells, lang in [
    ("it/crittografia/01-cifrario-di-cesare-python.ipynb", it_cells, "it"),
    ("en/cryptography/01-caesar-cipher-python.ipynb", en_cells, "en"),
]:
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(notebook(cells, lang), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", p)
