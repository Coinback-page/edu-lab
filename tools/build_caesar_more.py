"""Build the Caesar-cipher notebooks for fr, de, sr (same structure as it/en, localised text,
code identifiers, letter handling and frequency tables computed in letter_frequencies.json)."""
import json
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
FREQ = json.loads((HERE / "letter_frequencies.json").read_text(encoding="utf-8"))
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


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
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                         "language_info": {"name": "python"}, "colab": {"provenance": []},
                         "language": lang},
            "cells": cells}


def freq_literal(lang, name):
    f = FREQ[lang]["freq"]
    items = [f'"{l}": {f[l]:.2f}' for l in ALPHABET]
    rows = [", ".join(items[i:i + 7]) for i in range(0, 26, 7)]
    return f"{name} = {{\n    " + ",\n    ".join(rows) + ",\n}"


L = {}

# ------------------------------------------------------------------ français
L["fr"] = dict(
    path="fr/cryptographie/01-chiffre-de-cesar-python.ipynb",
    art=f"https://coinback.page/fr/blog/edu/cryptographie-partie-1/?{UTM}",
    series=f"https://coinback.page/fr/blog/edu/?{UTM}",
    replacements={"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE"},
    plain=("Suétone raconte que César, quand il devait écrire quelque chose de confidentiel, "
           "décalait chaque lettre de trois rangs dans l'alphabet. L'ennemi ne voyait que des mots "
           "sans aucun sens. Mais une langue a ses habitudes : certaines lettres reviennent bien plus "
           "souvent que d'autres, et ces habitudes survivent au chiffrement. Il suffit de les compter."),
    short="Zut, quel flop",
    id=dict(norm="enlever_accents", subs="REMPLACEMENTS", old="ancien", new="nouveau", ALPH="ALPHABET", enc="cesar", dec="dechiffrer", txt="texte", key="cle",
            res="resultat", dec_str="decompose", msg="message", ciph="chiffre", s="phrase", once="une_fois",
            icp="intercepte", fq="frequences", lets="lettres", cnt="comptage", TAB="FRANCAIS",
            exp="attendues", top="haut", bot="bas", chi="khi_deux", obs="observees", brk="casser_cesar",
            crypt="cryptogramme", scores="scores", best="meilleure", found="cle_trouvee", short="court"),
    t=dict(
        title="# Le chiffre de César en Python : chiffrer, déchiffrer et le casser",
        intro="""Voici le laboratoire de la **[partie 1 de la série sur la cryptographie]({art})** de CoinBack Edu.
L'article raconte l'histoire (Suétone, la tablette mésopotamienne, al-Kindi, ROT13) et propose trois énigmes à résoudre avec un papier et un crayon :
**résolvez-les d'abord là-bas**, les solutions ne sont pas ici.

Ici, on fait la partie fastidieuse à la main :

1. écrire le chiffre en quelques lignes ;
2. essayer les 25 clés d'un coup (force brute) ;
3. laisser l'ordinateur trouver la clé en comptant les lettres, comme le suggérait al-Kindi au IXe siècle.

Pour exécuter une cellule : cliquez dessus et appuyez sur **Maj + Entrée**. Vous pouvez modifier n'importe quelle ligne, vous ne casserez rien.""",
        s1="""## 1. Décaler une lettre

L'alphabet a 26 lettres. Numérotons-les de 0 (A) à 25 (Z) : chiffrer avec la clé 3 revient à ajouter 3 et, après le Z, à repartir du A.
Ce « repartir » est l'opération **modulo 26** (`% 26` en Python) : `(23 + 3) % 26 = 0`, donc le X devient A.

Les lettres accentuées (é, è, à, ç…) deviennent la lettre sans accent, et œ devient oe : les Romains ne les connaissaient pas, et le chiffre reste plus simple.""",
        norm_doc="é -> e, ç -> c, œ -> oe : on sépare la lettre de son accent et on jette l'accent.",
        enc_doc="Décale chaque lettre de `cle` rangs. Espaces et ponctuation ne changent pas.",
        dec_doc="Déchiffrer, c'est chiffrer à l'envers.",
        try_md="À vous : écrivez votre prénom et choisissez une clé. Avec la clé 1, vous chiffrez comme Auguste ; avec la 3, comme César.",
        try_msg="Rendez-vous à huit heures devant le Colisée",
        lbl_enc="Chiffré :  ", lbl_dec="Déchiffré :",
        rot_md="""## 2. ROT13 : la clé qui s'annule toute seule

Avec la clé 13, on fait un demi-tour d'alphabet. Deux demi-tours font un tour complet : appliquer ROT13 deux fois redonne le texte de départ.
Python l'a déjà dans le module `codecs` : vérifions qu'il donne le même résultat que notre fonction.""",
        rot_s="Attention : spoiler sur la fin du film", rot_same="Identique à codecs ?",
        bf_md="""## 3. Force brute : essayer toutes les clés

Les clés utiles ne sont que 25 (la 26e redonne le texte en clair). Pour un ordinateur, les essayer toutes est instantané.

Voici un message intercepté. Nous ne connaissons pas la clé : affichons toutes les possibilités et cherchons à l'œil la ligne qui a un sens.""",
        kindi_md="""Ça marche, mais il faut encore lire 25 lignes. Et si les clés se comptaient par millions ? L'ordinateur doit **reconnaître** tout seul le bon texte.

## 4. L'idée d'al-Kindi : compter les lettres

En français, la lettre la plus courante est de loin le E, suivie de S et A. Le chiffre de César change les lettres, mais pas le nombre de fois où elles apparaissent :
si E est la lettre la plus fréquente du texte en clair, la plus fréquente du cryptogramme sera celle en laquelle le E a été transformé.

Comptons les lettres du message intercepté.""",
        fq_doc="Pourcentage de chaque lettre A-Z dans le texte.",
        fq_title="Fréquence des lettres dans le message intercepté (%)",
        table_md="""Comparons maintenant avec les fréquences typiques du français. Nous les avons calculées nous-mêmes sur environ 245 000 lettres
de cinq articles de Wikipédia en français (Rome, Eau, Histoire, Mathématiques, Musique), accents retirés.
Les lettres presque absentes reçoivent une petite valeur plutôt que zéro.""",
        top_title="Français typique (%)", bot_title="Message intercepté (%)",
        chi_md="""Les deux silhouettes se ressemblent, mais celle du bas est **décalée**. De combien de rangs ? C'est exactement la clé.

Pour laisser l'ordinateur décider, on mesure l'écart entre deux silhouettes avec le **khi-deux** : pour chaque lettre
`(observée − attendue)² / attendue`, puis on additionne. Plus le nombre est petit, plus le texte « ressemble à du français ».
On essaie toutes les clés et on garde celle qui a le score le plus bas.""",
        chi_title="Khi-deux pour chaque clé : plus bas = plus proche du français",
        found_lbl="Clé trouvée :",
        fail_md="""L'ordinateur ne parle pas français : il sait seulement compter. Et pourtant, il trouve la clé tout seul.

**Quand est-ce que ça échoue ?** Avec des messages très courts, les fréquences sont trop irrégulières. Essayez de casser une phrase de trois mots :
parfois, c'est la mauvaise clé qui gagne. Al-Kindi le savait déjà : il faut assez de texte.""",
        end_md="""## Pour aller plus loin

- La faiblesse du chiffre de César, c'est qu'une seule clé couvre tout le message : chaque E devient toujours la même lettre, et le comptage le trahit.
  Les cryptographes ont répondu de deux façons : cacher le message lui-même (stéganographie) et utiliser une clé différente pour chaque lettre (Vigenère).
- L'histoire complète, la tablette mésopotamienne et les trois énigmes sont dans l'**[article de la partie 1]({art})**.
- Tous les épisodes de la série : **[CoinBack Edu]({series})**.

*Texte et code : CoinBack Edu. Code sous licence MIT, textes CC BY 4.0. Fréquences du français calculées sur des articles de Wikipédia, valeurs arrondies.*""",
    ),
)

# ------------------------------------------------------------------ Deutsch
L["de"] = dict(
    path="de/kryptografie/01-caesar-chiffre-python.ipynb",
    art=f"https://coinback.page/de/blog/edu/kryptografie-teil-1/?{UTM}",
    series=f"https://coinback.page/de/blog/edu/?{UTM}",
    replacements={"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"},
    plain=("Sueton berichtet, dass Caesar, wenn er etwas Vertrauliches schreiben musste, jeden "
           "Buchstaben um drei Stellen im Alphabet verschob. Der Feind sah nur Wörter ohne Sinn. "
           "Aber eine Sprache hat ihre Gewohnheiten: Manche Buchstaben kehren viel öfter wieder als "
           "andere, und diese Gewohnheiten überleben die Verschlüsselung. Man muss sie nur zählen."),
    short="Quax jobbt im Zoo",
    id=dict(norm="umlaute_ersetzen", subs="ERSETZUNGEN", old="alt", new="neu", ALPH="ALPHABET", enc="caesar", dec="entschluesseln", txt="text", key="schluessel",
            res="ergebnis", dec_str="zerlegt", msg="nachricht", ciph="geheim", s="satz", once="einmal",
            icp="abgefangen", fq="haeufigkeiten", lets="buchstaben", cnt="anzahl", TAB="DEUTSCH",
            exp="erwartet", top="oben", bot="unten", chi="chi_quadrat", obs="beobachtet", brk="caesar_knacken",
            crypt="geheimtext", scores="werte", best="bester", found="gefunden", short="kurz"),
    t=dict(
        title="# Die Caesar-Chiffre in Python: verschlüsseln, entschlüsseln und knacken",
        intro="""Das ist das Labor zu **[Teil 1 der Kryptografie-Reihe]({art})** auf CoinBack Edu.
Im Artikel steht die Geschichte (Sueton, die mesopotamische Tontafel, al-Kindi, ROT13), dazu drei Rätsel für Papier und Stift:
**Löse sie zuerst dort**, hier gibt es keine Lösungen.

Hier erledigen wir den Teil, der von Hand mühsam ist:

1. die Chiffre in wenigen Zeilen schreiben;
2. alle 25 Schlüssel auf einmal ausprobieren (Brute Force);
3. den Computer den Schlüssel durch Buchstabenzählen finden lassen, wie es al-Kindi im 9. Jahrhundert vorschlug.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.""",
        s1="""## 1. Einen Buchstaben verschieben

Das Alphabet hat 26 Buchstaben. Nummerieren wir sie von 0 (A) bis 25 (Z): Mit Schlüssel 3 verschlüsseln heißt 3 addieren und nach dem Z wieder bei A anfangen.
Dieses Weiterzählen im Kreis ist die Operation **modulo 26** (`% 26` in Python): `(23 + 3) % 26 = 0`, also wird X zu A.

Umlaute schreiben wir wie in alten Telegrammen aus (ä → ae, ö → oe, ü → ue), ß wird zu ss: Die Römer kannten sie nicht, und die Chiffre bleibt einfacher.""",
        norm_doc="ä -> ae, ö -> oe, ü -> ue, ß -> ss; andere Akzente (é) fallen weg.",
        enc_doc="Verschiebt jeden Buchstaben um `schluessel` Stellen. Leer- und Satzzeichen bleiben gleich.",
        dec_doc="Entschlüsseln heißt rückwärts verschlüsseln.",
        try_md="Jetzt du: Schreib deinen Namen und wähle einen Schlüssel. Mit Schlüssel 1 verschlüsselst du wie Augustus, mit 3 wie Caesar.",
        try_msg="Treffen um acht Uhr vor dem Kolosseum",
        lbl_enc="Verschlüsselt:", lbl_dec="Entschlüsselt:",
        rot_md="""## 2. ROT13: der Schlüssel, der sich selbst aufhebt

Mit Schlüssel 13 dreht man das Alphabet um die Hälfte. Zwei halbe Drehungen ergeben eine ganze: Zweimal ROT13 liefert den Ausgangstext zurück.
Python hat es schon im Modul `codecs`: Prüfen wir, ob es dasselbe Ergebnis liefert wie unsere Funktion.""",
        rot_s="Achtung: Spoiler zum Ende des Films", rot_same="Gleich wie codecs?",
        bf_md="""## 3. Brute Force: alle Schlüssel ausprobieren

Es gibt nur 25 sinnvolle Schlüssel (der 26. ergibt wieder den Klartext). Für einen Computer ist das ein Augenblick.

Hier ist eine abgefangene Nachricht. Den Schlüssel kennen wir nicht: Wir geben alle Möglichkeiten aus und suchen mit bloßem Auge die Zeile, die Sinn ergibt.""",
        kindi_md="""Das klappt, aber wir müssen immer noch 25 Zeilen lesen. Und wenn es Millionen Schlüssel gäbe? Der Computer muss den richtigen Text selbst **erkennen**.

## 4. Al-Kindis Idee: Buchstaben zählen

Im Deutschen sind E, N und I die häufigsten Buchstaben, das E mit großem Abstand. Die Caesar-Chiffre ändert die Buchstaben, aber nicht, wie oft sie vorkommen:
Ist E der häufigste Buchstabe im Klartext, dann ist der häufigste Buchstabe im Geheimtext der, zu dem das E geworden ist.

Zählen wir die Buchstaben der abgefangenen Nachricht.""",
        fq_doc="Anteil jedes Buchstabens A-Z am Text, in Prozent.",
        fq_title="Buchstabenhäufigkeit in der abgefangenen Nachricht (%)",
        table_md="""Jetzt vergleichen wir mit den typischen Häufigkeiten im Deutschen. Wir haben sie selbst berechnet, aus rund 247 000 Buchstaben
von fünf Artikeln der deutschen Wikipedia (Rom, Wasser, Geschichte, Mathematik, Musik), mit ae, oe, ue und ss wie oben.
Fast fehlende Buchstaben bekommen einen kleinen Wert statt null.""",
        top_title="Typisches Deutsch (%)", bot_title="Abgefangene Nachricht (%)",
        chi_md="""Die beiden Profile ähneln sich, aber das untere ist **verschoben**. Um wie viele Stellen? Genau das ist der Schlüssel.

Damit der Computer entscheidet, messen wir den Unterschied zweier Profile mit dem **Chi-Quadrat**-Wert: für jeden Buchstaben
`(beobachtet − erwartet)² / erwartet`, dann alles addieren. Je kleiner die Zahl, desto „deutscher“ sieht der Text aus.
Wir probieren alle Schlüssel und behalten den mit dem niedrigsten Wert.""",
        chi_title="Chi-Quadrat je Schlüssel: niedriger = näher am Deutschen",
        found_lbl="Gefundener Schlüssel:",
        fail_md="""Der Computer kann kein Deutsch, er kann nur zählen. Trotzdem findet er den Schlüssel allein.

**Wann scheitert es?** Bei sehr kurzen Nachrichten sind die Häufigkeiten zu unregelmäßig. Versuch, einen kurzen Satz zu knacken:
Manchmal gewinnt der falsche Schlüssel. Al-Kindi wusste das schon: Man braucht genug Text.""",
        end_md="""## Wie es weitergeht

- Die Schwäche der Caesar-Chiffre: Ein einziger Schlüssel gilt für die ganze Nachricht. Jedes E wird immer zum selben Buchstaben, und das Zählen verrät es.
  Kryptografen haben auf zwei Arten geantwortet: die Nachricht selbst verstecken (Steganografie) und für jeden Buchstaben einen anderen Schlüssel verwenden (Vigenère).
- Die ganze Geschichte, die mesopotamische Tontafel und die drei Rätsel stehen im **[Artikel zu Teil 1]({art})**.
- Alle Folgen der Reihe: **[CoinBack Edu]({series})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Buchstabenhäufigkeiten des Deutschen aus Wikipedia-Artikeln berechnet, gerundet.*""",
    ),
)

# ------------------------------------------------------------------ srpski (latinica)
L["sr"] = dict(
    path="sr/kriptografija/01-cezarova-sifra-python.ipynb",
    art=f"https://coinback.page/rs/blog/edu/kriptografija-prvi-deo/?{UTM}",
    series=f"https://coinback.page/rs/blog/edu/?{UTM}",
    replacements={"đ": "d", "Đ": "D"},
    plain=("Svetonije priča da je Cezar, kad je morao da napiše nešto poverljivo, pomerao svako "
           "slovo za tri mesta u abecedi. Neprijatelj je video samo reči bez smisla. Ali jezik ima "
           "svoje navike: neka slova se vraćaju mnogo češće od drugih, i te navike preživljavaju "
           "šifrovanje. Dovoljno je da ih prebrojiš."),
    short="Žuta kuća",
    id=dict(norm="ukloni_kvacice", subs="ZAMENE", old="staro", new="novo", ALPH="ABECEDA", enc="cezar", dec="desifruj", txt="tekst", key="kljuc",
            res="rezultat", dec_str="razlozeno", msg="poruka", ciph="sifrovano", s="recenica", once="jednom",
            icp="presretnuto", fq="ucestalosti", lets="slova", cnt="broj", TAB="SRPSKI",
            exp="ocekivane", top="gore", bot="dole", chi="hi_kvadrat", obs="uocene", brk="razbij_cezara",
            crypt="kriptogram", scores="rezultati", best="najbolji", found="pronadjen", short="kratko"),
    t=dict(
        title="# Cezarova šifra u Pythonu: šifrovanje, dešifrovanje i razbijanje",
        intro="""Ovo je laboratorija uz **[prvi deo serijala o kriptografiji]({art})** na CoinBack Edu.
U članku je priča (Svetonije, mesopotamska glinena pločica, al-Kindi, ROT13) i tri zagonetke za papir i olovku:
**prvo ih reši tamo**, ovde nema rešenja.

Ovde radimo deo koji je ručno naporan:

1. napisati šifru u nekoliko redova;
2. isprobati svih 25 ključeva odjednom (gruba sila);
3. pustiti računar da sam nađe ključ brojanjem slova, kako je predlagao al-Kindi u IX veku.

Da pokreneš ćeliju, klikni na nju i pritisni **Shift + Enter**. Možeš da menjaš bilo koji red, ništa nećeš pokvariti.""",
        s1="""## 1. Pomeranje slova

Šifra radi sa 26 slova od A do Z. Numerišimo ih od 0 (A) do 25 (Z): šifrovati ključem 3 znači dodati 3 i, posle Z, krenuti ponovo od A.
To vraćanje na početak je operacija **po modulu 26** (`% 26` u Pythonu): `(23 + 3) % 26 = 0`, pa X postaje A.

Slova sa kvačicama pretvaramo u osnovno slovo: č i ć → c, š → s, ž → z, đ → d. Rimljani ih nisu imali, a šifra ostaje jednostavnija.""",
        norm_doc="č, ć -> c, š -> s, ž -> z, đ -> d (đ nema kvačicu koja se može odvojiti, pa ga menjamo ručno).",
        enc_doc="Pomera svako slovo za `kljuc` mesta. Razmaci i interpunkcija ostaju isti.",
        dec_doc="Dešifrovanje je šifrovanje unazad.",
        try_md="Sad ti: napiši svoje ime i izaberi ključ. Sa ključem 1 šifruješ kao Avgust, sa 3 kao Cezar.",
        try_msg="Vidimo se u osam ispred Koloseuma",
        lbl_enc="Šifrovano:  ", lbl_dec="Dešifrovano:",
        rot_md="""## 2. ROT13: ključ koji sam sebe poništava

Ključ 13 je pola kruga abecede. Dva polukruga čine pun krug: dvostruka primena ROT13 vraća početni tekst.
Python ga već ima u modulu `codecs`: proverimo da li daje isti rezultat kao naša funkcija.""",
        rot_s="Pazi: spojler o kraju filma", rot_same="Isto kao codecs?",
        bf_md="""## 3. Gruba sila: isprobaj sve ključeve

Korisnih ključeva ima samo 25 (26. vraća otvoreni tekst). Računar ih sve isproba u trenu.

Evo presretnute poruke. Ključ ne znamo: ispisujemo sve mogućnosti i okom tražimo red koji ima smisla.""",
        kindi_md="""Radi, ali i dalje moramo da pročitamo 25 redova. A šta ako bi ključeva bilo na milione? Računar mora sam da **prepozna** pravi tekst.

## 4. Al-Kindijeva ideja: brojanje slova

U srpskom su najčešća slova A, I, E i O. Cezarova šifra menja slova, ali ne i koliko se puta pojavljuju:
ako je A najčešće slovo otvorenog teksta, najčešće slovo kriptograma biće ono u koje se A pretvorilo.

Prebrojmo slova presretnute poruke.""",
        fq_doc="Procenat svakog slova A-Z u tekstu.",
        fq_title="Učestalost slova u presretnutoj poruci (%)",
        table_md="""Sada poređenje sa tipičnim učestalostima u srpskom. Izračunali smo ih sami, na oko 140.000 slova iz pet članaka
srpske Vikipedije u latinici (Rim, Voda, Istorija, Matematika, Muzika), bez kvačica.
Slova Q, W, X i Y u srpskom skoro da ne postoje: dajemo im malu vrednost umesto nule.""",
        top_title="Tipičan srpski (%)", bot_title="Presretnuta poruka (%)",
        chi_md="""Dva profila liče jedan na drugi, ali je donji **pomeren**. Za koliko mesta? To je upravo ključ.

Da bi računar sam odlučio, razliku između dva profila merimo **hi-kvadrat** testom: za svako slovo
`(uočeno − očekivano)² / očekivano`, pa sve saberemo. Što je broj manji, to tekst više „liči na srpski“.
Isprobamo sve ključeve i zadržimo onaj sa najmanjim rezultatom.""",
        chi_title="Hi-kvadrat za svaki ključ: manje = bliže srpskom",
        found_lbl="Pronađeni ključ:",
        fail_md="""Računar ne zna srpski: zna samo da broji. Pa ipak sam pronalazi ključ.

**Kada ne uspeva?** Kod veoma kratkih poruka učestalosti su previše neravnomerne. Probaj da razbiješ kratku rečenicu:
ponekad pobedi pogrešan ključ. Al-Kindi je to već znao: potrebno je dovoljno teksta.""",
        end_md="""## Šta dalje

- Slabost Cezarove šifre je u tome što jedan ključ važi za celu poruku: svako A uvek postaje isto slovo, i brojanje ga odaje.
  Kriptografi su odgovorili na dva načina: sakrili su samu poruku (steganografija) i uveli drugačiji ključ za svako slovo (Viženerova šifra).
- Cela priča, mesopotamska pločica i tri zagonetke su u **[članku prvog dela]({art})**.
- Svi nastavci serijala: **[CoinBack Edu]({series})**.

*Tekst i kod: CoinBack Edu. Kod pod MIT licencom, tekstovi CC BY 4.0. Učestalosti slova u srpskom izračunate na člancima sa Vikipedije, zaokružene vrednosti.*""",
    ),
)


def normalise(text, replacements):
    for a, b in replacements.items():
        text = text.replace(a, b)
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def shift(text, key):
    return "".join(chr((ord(c) - 65 + key) % 26 + 65) if "A" <= c <= "Z"
                   else chr((ord(c) - 97 + key) % 26 + 97) if "a" <= c <= "z" else c for c in text)


def build(lang):
    c = L[lang]
    t = {k: v.format(art=c["art"], series=c["series"]) for k, v in c["t"].items()}
    i = c["id"]
    secret = shift(normalise(c["plain"], c["replacements"]), 11).upper()
    repl = ", ".join(f'"{a}": "{b}"' for a, b in c["replacements"].items())
    return [
        md(t["title"] + "\n\n" + t["intro"]),
        md(t["s1"]),
        code(f'''
import unicodedata

{i["subs"]} = {{{repl}}}

def {i["norm"]}({i["txt"]}):
    """{t["norm_doc"]}"""
    for {i["old"]}, {i["new"]} in {i["subs"]}.items():
        {i["txt"]} = {i["txt"]}.replace({i["old"]}, {i["new"]})
    {i["dec_str"]} = unicodedata.normalize("NFD", {i["txt"]})
    return "".join(c for c in {i["dec_str"]} if not unicodedata.combining(c))

def {i["enc"]}({i["txt"]}, {i["key"]}):
    """{t["enc_doc"]}"""
    {i["res"]} = []
    for c in {i["norm"]}({i["txt"]}):
        if "A" <= c <= "Z":
            {i["res"]}.append(chr((ord(c) - ord("A") + {i["key"]}) % 26 + ord("A")))
        elif "a" <= c <= "z":
            {i["res"]}.append(chr((ord(c) - ord("a") + {i["key"]}) % 26 + ord("a")))
        else:
            {i["res"]}.append(c)
    return "".join({i["res"]})

def {i["dec"]}({i["txt"]}, {i["key"]}):
    """{t["dec_doc"]}"""
    return {i["enc"]}({i["txt"]}, -{i["key"]})

print({i["enc"]}("VENI VIDI VICI", 3))
print({i["dec"]}("YHQL YLGL YLFL", 3))
'''),
        md(t["try_md"]),
        code(f'''
{i["msg"]} = "{t["try_msg"]}"
{i["key"]} = 3

{i["ciph"]} = {i["enc"]}({i["msg"]}, {i["key"]})
print("{t["lbl_enc"]}", {i["ciph"]})
print("{t["lbl_dec"]}", {i["dec"]}({i["ciph"]}, {i["key"]}))
'''),
        md(t["rot_md"]),
        code(f'''
import codecs

{i["s"]} = "{t["rot_s"]}"
{i["once"]} = {i["enc"]}({i["s"]}, 13)
print({i["once"]})
print({i["enc"]}({i["once"]}, 13))
print("{t["rot_same"]}", {i["once"]} == codecs.encode({i["s"]}, "rot_13"))
'''),
        md(t["bf_md"]),
        code(f'''
{i["icp"]} = "{secret}"

for k in range(1, 26):
    print(f"{{k:2}}: {{{i["dec"]}({i["icp"]}, k)[:60]}}")
'''),
        md(t["kindi_md"]),
        code(f'''
from collections import Counter
import matplotlib.pyplot as plt

{i["ALPH"]} = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def {i["fq"]}({i["txt"]}):
    """{t["fq_doc"]}"""
    {i["lets"]} = [c for c in {i["norm"]}({i["txt"]}).upper() if c in {i["ALPH"]}]
    {i["cnt"]} = Counter({i["lets"]})
    return [100 * {i["cnt"]}[l] / len({i["lets"]}) for l in {i["ALPH"]}]

plt.figure(figsize=(10, 3))
plt.bar(list({i["ALPH"]}), {i["fq"]}({i["icp"]}), color="#444")
plt.title("{t["fq_title"]}")
plt.show()
'''),
        md(t["table_md"]),
        code(freq_literal(lang, i["TAB"]) + f'''
{i["exp"]} = [{i["TAB"]}[l] for l in {i["ALPH"]}]

fig, ({i["top"]}, {i["bot"]}) = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
{i["top"]}.bar(list({i["ALPH"]}), {i["exp"]}, color="#c9a227")
{i["top"]}.set_title("{t["top_title"]}")
{i["bot"]}.bar(list({i["ALPH"]}), {i["fq"]}({i["icp"]}), color="#444")
{i["bot"]}.set_title("{t["bot_title"]}")
plt.tight_layout()
plt.show()
'''),
        md(t["chi_md"]),
        code(f'''
def {i["chi"]}({i["txt"]}):
    {i["obs"]} = {i["fq"]}({i["txt"]})
    return sum((o - a) ** 2 / a for o, a in zip({i["obs"]}, {i["exp"]}))

def {i["brk"]}({i["crypt"]}):
    {i["scores"]} = {{k: {i["chi"]}({i["dec"]}({i["crypt"]}, k)) for k in range(26)}}
    {i["best"]} = min({i["scores"]}, key={i["scores"]}.get)
    return {i["best"]}, {i["scores"]}

{i["found"]}, {i["scores"]} = {i["brk"]}({i["icp"]})

plt.figure(figsize=(10, 3))
plt.bar(range(26), [{i["scores"]}[k] for k in range(26)], color="#444")
plt.bar([{i["found"]}], [{i["scores"]}[{i["found"]}]], color="#c9a227")
plt.xticks(range(26))
plt.title("{t["chi_title"]}")
plt.show()

print("{t["found_lbl"]}", {i["found"]})
print({i["dec"]}({i["icp"]}, {i["found"]}))
'''),
        md(t["fail_md"]),
        code(f'''
{i["short"]} = {i["enc"]}("{c["short"]}", 7)
{i["found"]}, _ = {i["brk"]}({i["short"]})
print({i["short"]}, "->", {i["found"]}, "->", {i["dec"]}({i["short"]}, {i["found"]}))
'''),
        md(t["end_md"]),
    ]


if __name__ == "__main__":
    for lang in sys.argv[2:] or L:
        p = OUT / L[lang]["path"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(notebook(build(lang), lang), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", p)
