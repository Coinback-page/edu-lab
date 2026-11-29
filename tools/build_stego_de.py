"""Baut und fuehrt das deutsche Notebook zu 'Kryptografie, Teil 2' (Steganografie) aus.

Aufruf: python tools/build_stego_de.py [repo-root]
Die Code-Zellen und der Ausfuehrer liegen in tools/stego_engine.py; diese Datei enthaelt die deutschen Texte.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/de/blog/edu/kryptografie-teil-2/?{UTM}"
ART3 = f"https://coinback.page/de/blog/edu/kryptografie-teil-3/?{UTM}"
SERIES = f"https://coinback.page/de/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/de/kryptografie/"
NB1 = NB + "01-caesar-chiffre-python.ipynb"
NB5 = NB + "05-one-time-pad-python.ipynb"

ZEILEN = [
    "Hier hat es seit drei Tagen nicht aufgehört zu regnen.",
    "Auf dem Markt spricht jeder nur noch vom Wetter.",
    "Früh am Morgen singt der Bäcker immer noch falsch.",
    "Eigentlich hat sich seit deiner Abreise kaum etwas verändert.",
    "Nächste Woche schicke ich dir das Buch zurück.",
]

IDS = {
    "BITS_PER_BYTE": "BITS_PRO_BYTE",
    "WIDTH": "BREITE",
    "HEIGHT": "HOEHE",
    "SUN_X": "SONNE_X",
    "SUN_Y": "SONNE_Y",
    "SUN_R": "SONNE_RADIUS",
    "LENGTH_BYTES": "LAENGE_BYTES",
    "JPEG_QUALITY": "JPEG_QUALITAET",
    "ZOOM_ROWS": "ZEILEN_VERGROESSERT",
    "SEED": "STARTWERT",
    "BYTE_VALUES": "BYTE_WERTE",
    "LINES": "ZEILEN", "hide_acr": "akrostichon_verstecken", "secret": "geheimnis", "lines": "zeilen", "used": "gewaehlt",
    "letter": "buchstabe", "cands": "kandidaten", "read_acr": "akrostichon_lesen", "text": "text",
    "ACR_SECRET": "GEHEIMWORT", "note": "brief", "acr_words": "woerter_brief",
    "ZERO": "NULL", "ONE": "EINS", "text_to_bits": "text_zu_bits", "bits_to_text": "bits_zu_text",
    "bits": "folge", "bit": "ziffer", "data": "daten", "hide_inv": "unsichtbar_verstecken", "invisible": "unsichtbare",
    "first": "erstes", "space": "leerzeichen", "rest": "rest", "cover": "huelle", "reveal_inv": "unsichtbar_lesen",
    "COVER": "HUELLE", "ZW_SECRET": "UNSICHTBARES_GEHEIMNIS", "stego_text": "mit_geheimnis",
    "extra_chars": "zeichen_mehr", "shown": "sichtbar", "suspects": "verdaechtige",
    "red": "rot", "green": "gruen", "blue": "blau", "original": "original", "sun": "sonne",
    "CLEAR_LSB": "LETZTES_BIT_LOESCHEN", "HEADER_BITS": "KOPF_BITS", "hide_img": "in_bild_verstecken",
    "pixels": "pixel", "payload": "nutzlast", "flat": "hintereinander", "reveal_img": "aus_bild_lesen",
    "length": "laenge", "end": "ende", "IMG_SECRET": "NACHRICHT", "stego": "mit_nachricht",
    "difference": "unterschied", "max_diff": "groesster_unterschied", "changed": "geaenderte_werte",
    "total": "alle_werte", "payload_bits": "nachricht_bits", "through": "durchschicken", "fmt": "bildformat",
    "options": "optionen", "buffer": "speicher", "png_back": "aus_png", "jpg_back": "aus_jpeg", "wrong": "falsche_bits",
    "lsb_plane": "letzte_bit_ebene", "roughness": "unregelmaessigkeit", "row": "zeile", "values": "werte",
    "rough_orig": "unregel_original", "rough_stego": "unregel_mit_nachricht",
    "normalize": "normalisiere", "decomposed": "zerlegt", "ORD_A": "ORD_A",
    "letter_to_number": "buchstabe_zu_zahl", "number_to_letter": "zahl_zu_buchstabe", "caesar": "caesar",
    "shift": "verschiebung", "SHIFT": "VERSCHIEBUNG", "CAE_MESSAGE": "CAESAR_NACHRICHT", "clean": "sauber",
    "encrypted": "verschluesselt", "stego2": "mit_verschluesseltem", "found": "gefunden", "LONG_TEXT": "LANGER_TEXT",
    "ones_per_bit": "einsen_je_bit", "plain": "klartext", "caesar_bytes": "caesar_bytes", "rng": "zufall",
    "key": "schluessel", "xor_bytes": "xor_bytes", "fractions": "anteile", "name": "name",
}

TEXTS = {
    "c_bits_per_byte": "ein Byte = 8 Bits (8 Binärziffern, jede 0 oder 1)",
    "c_sun_const": "Lage des Sonnenmittelpunkts (x, y, von 0 bis 1) und sein Radius",
    "c_length_bytes": "wie viele Bytes wir für die Länge der Nachricht benutzen",
    "c_jpeg_quality": "JPEG-Qualität von 1 bis 100: 95 ist sehr hoch, kaum sichtbarer Verlust",
    "c_zoom_rows": "wie viele Zeilen oben wir betrachten",
    "c_byte_values": "ein Byte kann 0 bis 255 wert sein: das sind 256 Werte",
    "c_acr_bank": "Zeilen eines erfundenen Briefs an einen Freund: Jede beginnt mit einem anderen Buchstaben",
    "acr_lines": "\n".join(f'    "{l}",' for l in ZEILEN),
    "d_hide_acr": "Geheimwort + Textzeilen → Brief, dessen Zeilenanfänge das Wort bilden.",
    "c_used": "die gewählten Zeilen, der Reihe nach",
    "c_candidates": "Zeilen, die mit dem gesuchten Buchstaben beginnen und noch nicht benutzt sind (l[0] ist der erste Buchstabe einer Zeile)",
    "e_no_line": "Keine Zeile beginnt mit dem Buchstaben",
    "c_first": "wir nehmen die erste verfügbare Zeile",
    "c_join": "\"\\n\" ist der Zeilenumbruch: Die Zeilen stehen untereinander",
    "d_read_acr": "Brief → der erste Buchstabe jeder Zeile, hintereinander.",
    "c_read_acr": "splitlines() zerlegt den Text in Zeilen; strip() entfernt Leerzeichen, so werden leere Zeilen übersprungen",
    "acr_secret": "HAFEN",
    "o_read": "Zeilenanfänge:",
    "o_stats1": "Der Brief hat", "o_stats2": "Wörter und versteckt", "o_stats3": "Buchstaben.",

    "c_zero": "Leerzeichen mit Breite null (U+200B): Er ist da, braucht aber auf dem Bildschirm keinen Platz. Er wird das Bit 0",
    "c_one": "Zero-Width-Non-Joiner, ein Nicht-Verbinder mit Breite null (U+200C): Auch er ist nicht zu sehen. Er wird das Bit 1",
    "d_text_to_bits": "Text → Kette aus 0 und 1 (8 Ziffern pro Byte).",
    "c_text_to_bits": "encode(\"utf-8\") macht aus dem Text Bytes (Zahlen von 0 bis 255); format(byte, \"08b\") schreibt jedes Byte binär mit 8 Ziffern",
    "d_bits_to_text": "Kette aus 0 und 1 → Text (das Gegenteil von text_zu_bits).",
    "c_bits_to_text": "die Ziffern werden in Achtergruppen gelesen (range mit Schrittweite 8); int(gruppe, 2) macht aus einer Binärgruppe eine Zahl; bytes(...) fügt die Bytes zusammen",
    "d_hide_inv": "Hüllsatz + Geheimnis → der Satz mit dem Geheimnis nach dem ersten Wort versteckt.",
    "c_invisible": "jede Ziffer des Geheimnisses wird ein unsichtbares Zeichen: 1 → EINS, 0 → NULL",
    "c_partition": "partition(\" \") teilt beim ersten Leerzeichen: erstes Wort, das Leerzeichen, der Rest des Satzes",
    "d_reveal_inv": "Satz mit unsichtbaren Zeichen → Geheimnis.",
    "c_reveal_inv": "behalten werden nur die beiden unsichtbaren Zeichen (die anderen zählen nicht), und jedes wird wieder zu einer Ziffer",
    "bits_demo": "Ok",
    "c_bits_demo": "jeder Buchstabe ist ein Byte, also 8 Ziffern: \"O\" = 01001111",
    "zw_cover": "Wir treffen uns morgen um fünf vor der Bibliothek.",
    "zw_secret": "um sechs",
    "o_cover": "Hülle:          ", "o_stego": "Mit Geheimnis:  ",
    "o_equal": "Sind die beiden Sätze für Python gleich?",
    "c_equal": "== vergleicht Zeichen für Zeichen, und die unsichtbaren zählen mit",
    "o_len_cover": "Länge der Hülle:            ", "o_len_stego": "Länge mit dem Geheimnis:    ",
    "o_extra": "Zusätzliche Zeichen:", "o_extra2": "= 8 für jedes der", "o_extra3": "Bytes des Geheimnisses",
    "o_revealed": "Gelesenes Geheimnis:",
    "c_show": "um die unsichtbaren Zeichen zu sehen, ersetzen wir sie durch sichtbare Marken",
    "c_category": "die Unicode-Kategorie \"Cf\" (Format) sammelt die Zeichen, die man nicht sieht: Eine Zeile Code genügt, um sie aufzuspüren",
    "o_suspects": "Gefundene unsichtbare Zeichen:",
    "c_name": "%04X schreibt den Unicode-Code hexadezimal; unicodedata.name liefert den Namen",

    "c_size": "Breite und Höhe in Pixeln (den Punkten des Bildes): ein Vorschaubild, damit die Zahlen klein bleiben",
    "c_meshgrid": "meshgrid baut zwei Tabellen mit der Position jedes Pixels: x (waagerecht) und y (senkrecht), beide von 0 bis 1",
    "c_channels": "jede Farbe ist eine Zahl von 0 bis 255; hier ändert sie sich langsam von Pixel zu Pixel, wie ein Himmel bei Sonnenuntergang",
    "c_stack": "stack legt die drei Farben übereinander: Tabelle Höhe × Breite × 3 (Rot, Grün, Blau); astype(np.uint8) macht ganze Zahlen von 0 bis 255 daraus",
    "c_sun": "eine gelbe Scheibe: Die Maske ist wahr, wo das Pixel im Kreis liegt",
    "o_shape": "Form:", "o_shape2": "(Höhe, Breite, Farben)",
    "o_dtype": "Zahlentyp:", "o_range": "Werte von",
    "o_first": "Erstes Pixel (Rot, Grün, Blau):",
    "c_first_pixel": "drei Zahlen von 0 bis 255",
    "o_binary": "Rot des ersten Pixels binär:",
    "c_binary": "die Ziffer ganz rechts ist das letzte Bit: Es wiegt 1 von 255, sie zu ändern verschiebt die Farbe um eine Einheit",

    "c_clear": "binär: sieben Einsen und am Ende eine Null; mit & wird das letzte Bit gelöscht und die anderen sieben bleiben unberührt",
    "c_header": "die ersten 16 Bits sagen, wie viele Bytes lang die Nachricht ist",
    "d_hide_img": "Bild (Tabelle aus Pixeln) + Nachricht → neues Bild mit der Nachricht im letzten Bit der Werte.",
    "c_payload": "2 Bytes mit der Länge (to_bytes), dann die Bytes der Nachricht",
    "c_unpack": "frombuffer betrachtet die Bytes als Tabelle von Zahlen; unpackbits zerlegt jedes Byte in 8 Werte 0/1",
    "c_flatten": "flatten() legt alle Werte hintereinander (Rot, Grün, Blau des ersten Pixels, dann des zweiten ...) und macht eine Kopie: Das Original bleibt unverändert",
    "e_too_long": "Nachricht zu lang für dieses Bild",
    "c_write": "& löscht das letzte Bit, | setzt dort das Bit der Nachricht ein: Nur die ersten Werte ändern sich, einer pro Bit",
    "d_reveal_img": "Bild mit Nachricht → versteckte Nachricht.",
    "c_read_header": "& 1 behält nur das letzte Bit; packbits fasst je 8 Bits wieder zu einem Byte zusammen: So finden wir die Länge",
    "c_read_message": "die letzten Bits der folgenden Werte: Das sind die der Nachricht",
    "img_secret": "Treffpunkt: alte Mühle, sechs Uhr.",
    "c_astype_int": "astype(int): bei Zahlen von 0 bis 255 ergäbe \"0 - 1\" die 255 (es geht von vorn los); als ganze Zahlen stimmt der Unterschied",
    "o_secret": "Nachricht:", "o_bits": "Zu versteckende Bits:",
    "o_max": "Größter Unterschied zwischen einem Wert und seinem Original:",
    "o_changed": "Geänderte Werte:", "o_of": "von",
    "o_capacity": "Fassungsvermögen des Bildes, etwa:", "o_bytes": "Bytes",
    "o_recovered": "Gefundene Nachricht:",
    "c_plot": "drei Felder: das Original, das Bild mit der Nachricht und der Unterschied zwischen beiden",
    "t_original": "Original", "t_stego": "Mit der Nachricht", "t_diff": "Unterschied (weiß = geändert)",
    "c_no_ticks": "keine Zahlen an den Achsen: Wir lassen nur den Rahmen",
    "c_red_only": "[:6, :, 0] = die ersten 6 Zeilen, alle Spalten, nur der Rotkanal (Nummer 0)",
    "c_diff_plot": "max(axis=2) nimmt die größte Änderung unter den drei Farben; × 255 macht sie weiß",

    "d_through": "Bild → im Speicher im gewählten Format gespeichert und wieder gelesen (als würdest du es jemandem schicken).",
    "c_buffer": "eine Schein-Datei im Speicher",
    "c_seek": "setzt die Schein-Datei an den Anfang zurück, damit man sie wieder lesen kann",
    "o_png": "Lässt sich die Nachricht nach dem Speichern als PNG noch lesen?",
    "c_jpg_compare": "wir vergleichen die letzten Bits der ersten Werte, also die der Nachricht: != ergibt wahr, wo sie sich unterscheiden, sum zählt sie",
    "o_jpg1": "Nach dem JPEG geänderte Nachrichten-Bits:", "o_jpg2": "von", "o_jpg3": "",

    "d_lsb_plane": "Bild → Bild, in dem jeder Wert 0 (letztes Bit 0) oder 255 (letztes Bit 1) ist: Man sieht nur das letzte Bit.",
    "c_lsb_plane": "& 1 behält nur das letzte Bit; × 255 macht es schwarz oder weiß",
    "d_roughness": "Pixelzeile → Anteil der Pixel, deren letztes Bit sich von dem des Pixels davor unterscheidet (0 = geordnet, 0,5 = wie der Zufall).",
    "c_row_lsb": "das letzte Bit jedes Wertes der Zeile: eine Tabelle Pixel × 3 Farben",
    "c_neighbours": "vergleicht jedes Pixel mit dem vorigen, Farbe für Farbe (!= ergibt wahr oder falsch); mean ist der Anteil von \"wahr\"",
    "o_head": "  Zeile   Original   mit Nachricht",
    "c_zoom": "wir vergrößern die ersten 6 Zeilen, wo die Nachricht sitzt",
    "t_plane_orig": "Letztes Bit des Rots, Original (erste 6 Zeilen)", "t_plane_stego": "Letztes Bit des Rots, mit der Nachricht (erste 6 Zeilen)",

    "d_normalize": "Text → nur Großbuchstaben A-Z, ohne Akzente, Leerzeichen oder Satzzeichen.",
    "c_nfd": "NFD trennt den Buchstaben von seinem Akzent (\"é\" wird zu \"e\" + Akzent)",
    "c_keep": "wir behalten nur die Buchstaben zwischen A und Z: Der Akzent verschwindet zusammen mit Leerzeichen und Satzzeichen",
    "c_ord_a": "in Unicode ist ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. Das % 26 beginnt nach dem Z wieder bei A.",
    "d_caesar": "Text (nur A-Z) und Verschiebung → jeder Buchstabe um so viele Stellen verschoben.",
    "c_caesar": "für jeden Buchstaben: Zahl + Verschiebung, dann wieder Buchstabe",
    "o_shift": "verschoben um",

    "c_shift": "der Schlüssel von Caesar: um wie viele Stellen die Buchstaben wandern",
    "cae_message": "Wir treffen uns an der alten Brücke",
    "o_clean": "Bereinigte Nachricht:     ", "o_encrypted": "Mit Caesar verschlüsselt:  ",
    "c_hide_encrypted": "wir verstecken den verschlüsselten Text im selben Bild, mit derselben Funktion",
    "o_found": "Aus dem Bild geholt:",
    "c_brute": "wer ihn herausholt, hat nur 26 mögliche Verschiebungen: Er probiert sie alle",
    "o_brute": "Verschiebung und der Text, der dabei herauskommt:",

    "long_text": "Morgen früh füllt sich der Markt im Dorf mit Ständen: Obst, Käse, Stoffe und alte Bücher. "
                 "Wir schlendern ohne Eile zwischen den Tischen entlang und kehren dann im Café am Platz auf einen Kaffee ein. "
                 "Wenn das Wetter hält, steigen wir am Nachmittag zur alten Mühle am Bach hinauf und schauen uns den Sonnenuntergang an.",
    "d_ones": "Bytes → für jede der 8 Bitstellen (die erste ist die höchste) der Anteil der Bytes mit einer 1.",
    "c_unpack_rows": "unpackbits liefert 8 Werte 0/1 pro Byte; reshape(-1, 8) ordnet sie in Zeilen zu 8: eine Zeile = ein Byte",
    "c_mean": "der Mittelwert jeder Spalte ist der Anteil der Einsen an dieser Stelle",
    "c_seed": "fester Startwert: Jeder Durchlauf liefert dasselbe Ergebnis. Für ein echtes Geheimnis nähme man secrets, wie in Teil 5",
    "c_key": "ein zufälliger Schlüssel, so lang wie die Nachricht, wie bei der Vernam-Chiffre",
    "c_xor": "^ ist XOR: Es verschlüsselt Byte für Byte mit dem Schlüssel",
    "o_stat_head": "Anteil der Einsen an jeder Stelle des Bytes (erste Spalte = höchstes Bit, letzte = niedrigstes)",
    "n_plain": "Klartext", "n_caesar": "mit Caesar verschlüsselt", "n_xor": "mit Zufallsschlüssel verschlüsselt",
}

MD = {}
MD["intro"] = """
# Steganografie in Python: eine Nachricht in Text und in einem Bild verstecken

Das ist das Labor zu **[Teil 2 der Kryptografie-Reihe]({ART2})** auf CoinBack Edu.
Im Artikel stehen die Geschichte von Histiaios und dem Sklaven mit der Nachricht auf dem kahlgeschorenen Kopf und zwei Rätsel, die du beim Betrachten von Bildern lösen sollst:
**Löse sie zuerst dort**, ihre Lösungen stehen hier nicht. In diesem Notebook findest du dafür drei neue Wege, eine Nachricht zu verstecken, und der Computer erledigt die Arbeit.

Zwei Wörter, die du dir merken solltest (sie werden unterwegs erklärt):

- **Steganografie**: verbergen, *dass* es eine Nachricht gibt; die Kryptografie verbirgt stattdessen ihren *Inhalt*;
- **Hülle**: der „harmlose“ Text oder das Bild, in dem die Nachricht steckt.

Wir machen fünf Dinge:

1. ein Wort in den **Zeilenanfängen** eines gewöhnlichen Briefs verstecken (ein *Akrostichon*);
2. eine Nachricht mit **unsichtbaren Zeichen** in einem Satz verstecken und sehen, dass der Satz gleich aussieht, aber nicht gleich ist;
3. eine Nachricht in einem **Bild** verstecken, indem wir die Farbe einiger Punkte um *eine einzige Einheit* von 255 ändern;
4. sehen, wie man den Trick **entlarvt**, auch wenn das Auge nichts bemerkt;
5. **erst verschlüsseln, dann verstecken** (mit der Caesar-Chiffre aus Teil 1) und verstehen, warum Steganografie allein nicht genügt.

Eine Zelle ausführen: anklicken und **Umschalt + Enter** drücken. Du kannst jede Zeile ändern, kaputt machen kannst du nichts.
"""
MD["s1"] = """
## 1. Eine Nachricht in den Zeilenanfängen

Der einfachste Trick braucht keinen Computer: ein Brief, der aussieht wie jeder andere, in dem **der erste Buchstabe jeder Zeile** ein Wort bildet. Das nennt man ein **Akrostichon**.
Wer den Brief flüchtig liest, denkt an einen Gruß unter Freunden; wer weiß, wo er hinschauen muss, liest das Wort.

Unten findest du einen kleinen Vorrat an Zeilen und zwei Funktionen: Die eine wählt die passenden Zeilen für das Geheimwort, die andere liest die Anfangsbuchstaben.
"""
MD["s1b"] = """
Der Brief liest sich wie ein Brief: Niemand würde etwas ahnen. Aber es hat seinen Preis: Um fünf Buchstaben zu verstecken, braucht man fünf Zeilen, also **eine Zeile pro Geheimbuchstabe** ({acr_words} Wörter für fünf Buchstaben).
Eine lange Nachricht bedeutet einen sehr langen Brief, und ein sehr langer, etwas seltsamer Brief weckt Verdacht. Wer eine Nachricht versteckt, muss immer abwägen zwischen **wie viel** er versteckt und **wie sehr** er auffällt.

*Probier es selbst:* Ändere `GEHEIMWORT` in ein anderes Wort mit fünf Buchstaben, das sich aus den Zeilen des Vorrats bilden lässt (zum Beispiel mit den Buchstaben H, A, F, E, N), oder füge dem Vorrat weitere Zeilen hinzu.
"""
MD["s2"] = """
## 2. Unsichtbare Zeichen

Ein Text im Computer ist eine Folge von **Zeichen**, und nicht jedes Zeichen sieht man. Der Unicode-Standard, der jedem Zeichen jeder Sprache einen Code gibt, enthält einige **mit Breite null**: Sie sind da, brauchen aber auf dem Bildschirm keinen Platz.

Wir nehmen zwei davon und machen daraus ein Alphabet aus zwei Symbolen, wie die Ziffern 0 und 1 des Binärsystems:

- unsichtbares Zeichen Nr. 1 → Ziffer **0**;
- unsichtbares Zeichen Nr. 2 → Ziffer **1**.

Eine Nachricht wird zu einer Reihe aus 0 und 1 (jeder Buchstabe belegt ein **Byte**, also 8 Ziffern), die Reihe wird zu einer Reihe unsichtbarer Zeichen, und die schieben wir in einen beliebigen Satz.
"""
MD["s2b"] = """
Die beiden Sätze **sehen ausgegeben gleich aus**. Für Python sind sie es nicht: Der zweite ist um {extra_chars} Zeichen länger, genau 8 pro Byte des Geheimnisses.
Das Geheimnis steckt drin, nach dem ersten Wort, und ein Leser sieht nichts. Auch wenn man den Satz kopiert und einfügt, kommen die unsichtbaren Zeichen meist mit.

Die Kehrseite: **Wer sie sucht, findet sie.** Eine Prüfung in einer Zeile entdeckt alle. Sehen wir, wie.
"""
MD["s3"] = """
## 3. Eine Nachricht in einem Bild

Ein Bild im Computer ist eine **Tabelle aus Pixeln** (den Punkten). Jedes Pixel hat drei Zahlen von 0 bis 255: wie viel Rot, wie viel Grün, wie viel Blau. Die Zahl 255 schreibt sich binär `11111111`, die 254 `11111110`.
Zwischen 254 und 255 ändert sich nur das **letzte Bit**, das ganz rechts: Der Unterschied ist eine einzige Einheit von 255, eine Änderung, die kein Auge bemerkt. Das letzte Bit jeder Zahl ist also ein Platz, an dem man **eine Ziffer verstecken** kann.

Die Methode heißt **LSB** (englisch *least significant bit*, „niedrigstwertiges Bit“): Das letzte Bit jedes Wertes wird durch ein Bit der Nachricht ersetzt.

Damit nichts heruntergeladen werden muss, zeichnen wir das Bild selbst: ein Himmel bei Sonnenuntergang mit einer Sonne, 64 × 48 Pixel.
"""
MD["s3b"] = """
Die Nachricht steckt drin und lässt sich lesen, und das Bild mit der Nachricht ist **mit dem Auge vom Original nicht zu unterscheiden**: Kein Wert hat sich um mehr als {max_diff} verschoben.
Von {total} Werten haben sich nur {changed} geändert: Die Nachricht hat {payload_bits} Bits, und etwa die Hälfte davon stimmte zufällig schon mit dem letzten Bit überein, das dort war; diese Hälfte musste also gar nichts ändern.
Im rechten Feld sind die geänderten Pixel die wenigen weißen Punkte in den ersten Zeilen, oben.

**Achtung beim Format.** PNG behält jeden Wert unverändert (es ist „verlustfrei“), also überlebt die Nachricht. JPEG dagegen spart Platz, indem es die Farben **annähert**: Es ändert genau die winzigen Details, in denen sich die Nachricht versteckt. Nach dem JPEG ist etwa die Hälfte der Nachrichten-Bits falsch: Das ist wie ein Münzwurf, und die Nachricht ist verloren.
"""
MD["s4"] = """
## 4. Den Trick entlarven

Das Auge sieht nichts, der Computer schon: Es genügt, **nur das letzte Bit** jedes Wertes anzusehen. In einem am Computer gezeichneten Bild wie unserem ändert sich das letzte Bit langsam, zonenweise, wie die Farben. Eine Nachricht dagegen bringt es durcheinander: Ihre Ziffern folgen nicht dem Bild. (In einem echten Foto macht das Rauschen des Sensors das letzte Bit ohnehin unregelmäßig: Dort braucht man statistische Tests, aber die Idee ist dieselbe.)

Zwei Wege, das zu sehen: die „Ebene des letzten Bits“ **zeichnen** (schwarz, wo das Bit 0 ist, weiß, wo es 1 ist; hier schauen wir nur auf den Rotkanal) und ihre Unregelmäßigkeit Zeile für Zeile **messen**. Diese Disziplin heißt **Steganalyse**: die Jagd nach versteckten Nachrichten.
"""
MD["s5"] = """
## 5. Erst verschlüsseln, dann verstecken

Wer eine versteckte Nachricht im Klartext findet, liest sie. Deshalb benutzt man Steganografie und Kryptografie zusammen: Erst **verschlüsselt** man die Nachricht, dann versteckt man sie. Wenn jemand sie entdeckt, findet er nur sinnlose Buchstaben.

Wir benutzen die Caesar-Chiffre aus Teil 1: Jeder Buchstabe wandert um eine feste Zahl von Stellen im Alphabet. Zuerst das Werkzeug: Buchstaben werden zu Zahlen (A = 0, B = 1, … Z = 25), und nach dem Z beginnt es wieder bei A („modulo 26“).
Probieren wir die Extremfälle, in denen man auf die andere Seite des Alphabets „herumläuft“, auch rückwärts.
"""
MD["s5b"] = """
Mit `% 26` landet die Zahl in Python immer zwischen 0 und 25, auch wenn man bei einer negativen Zahl beginnt: A um 3 Stellen zurückverschoben wird zu X.

Jetzt die Nachricht: Wir bereinigen sie (nur Großbuchstaben), verschlüsseln sie, verstecken sie im selben Bild und holen sie wieder heraus, wie es jemand täte, der sie entdeckt.
Er weiß nicht, um wie viele Stellen die Buchstaben verschoben sind, aber es gibt nur 26 mögliche Verschiebungen: Er probiert sie alle.
"""
MD["s5c"] = """
Man sieht es auf einen Blick: Zeile 7 ist die einzige, die Sinn ergibt (die Nachricht war um 7 Stellen nach vorn verschoben, und hier geht es um 7 zurück). Mit Caesar bleibt das Geheimnis verborgen, solange niemand etwas ahnt, aber **sobald jemand es findet, fällt es im Nu**: dieselbe Grenze, die der Artikel für Histiaios beschreibt.

Noch eine letzte Sache. Der Artikel sagt, ein gut verschlüsselter Text „wirkt zufällig“ und geht deshalb im Rauschen einer Datei unter. Messen wir das: In jedem Byte zählen wir, Stelle für Stelle, den Anteil der Bits, die 1 sind.
Normaler Text und mit Caesar verschlüsselter Text hinterlassen **Fingerabdrücke**: Zum Beispiel sind die ersten drei Spalten des Caesar-Textes immer 0.00, 1.00, 0.00, weil Großbuchstaben alle mit denselben Binärziffern beginnen. Ein mit einem Zufallsschlüssel verschlüsselter Text (das Prinzip der Vernam-Chiffre, Teil 5) hat alle Stellen um 0.50, wie der Zufall: kein Fingerabdruck.
Aber Vorsicht: Verschlüsseln nimmt der Nachricht ihre *eigenen* Fingerabdrücke, nicht die Spur des Einfügens: In unserem glatten Bild bliebe die Ebene des letzten Bits unregelmäßig, wie in Abschnitt 4.
"""
MD["summary"] = """
### Was du mitnimmst

| Technik | Wo sie sich versteckt | Wie man sie entlarvt |
|---|---|---|
| Akrostichon | in den Zeilenanfängen | die Anfangsbuchstaben lesen (aber man muss wissen, dass sie da sind) |
| unsichtbare Zeichen | in einem Satz, nach dem ersten Wort | die Länge stimmt nicht; die Unicode-Kategorie „Cf“ spürt sie auf |
| LSB in einem Bild | im letzten Bit jedes Wertes | die Ebene des letzten Bits ist unregelmäßig; ein JPEG zerstört sie |
| erst verschlüsseln, dann verstecken | wie oben, aber mit sinnlosem Text | eine schwache Chiffre wie Caesar fällt nach 26 Versuchen |

Steganografie verbirgt, **dass** es eine Nachricht gibt, Kryptografie verbirgt, **was** sie sagt: Jede für sich hat eine Schwachstelle, zusammen decken sie sich gegenseitig.
Mit einem wirklich zufälligen Schlüssel zu verschlüsseln, wie in Teil 5, macht die Bits der Nachricht vom Rauschen ununterscheidbar.
"""
MD["links"] = """
## Zum Weiterlesen

- Die Geschichte von Histiaios, der Ursprung des Wortes „Steganografie“ bei Trithemius und die beiden Bilderrätsel stehen im **[Artikel zu Teil 2]({ART2})**.
- In **[Teil 3]({ART3})**: die Vigenère-Chiffre, bei der der Schlüssel zu einem Wort wird.
- Zum Auffrischen von Caesar: [das Notebook zu Teil 1]({NB1}). Für den Zufallsschlüssel: [das Notebook zu Teil 5]({NB5}).
- Alle Folgen der Reihe: **[CoinBack Edu]({SERIES})**.

*Text und Code: CoinBack Edu. Code unter MIT-Lizenz, Texte CC BY 4.0. Die Nachrichten, Sätze und das Bild in diesem Notebook sind erfunden: Das Bild wird vom Code erzeugt, nichts wird heruntergeladen.*
"""

stego_engine.build({
    "lang": "de",
    "out": ROOT / "de/kryptografie/02-steganografie-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
