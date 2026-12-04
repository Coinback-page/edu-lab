"""Build the Spanish (Spain) Caesar-cipher notebook for the edu-lab repo.

Usage: python3 tools/build_caesar_es.py <repo root>
Written natively in Spanish, same sections as the Italian notebook plus a
worked A/Z extremes example. Frequencies come from tools/letter_frequencies.json ("es").
"""
import itertools
import json
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-1/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"
FREQ = json.loads((HERE / "letter_frequencies.json").read_text(encoding="utf-8"))["es"]["freq"]
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_ids = itertools.count(1)


def caesar(text, key):
    """Build-time helper: text + key -> shifted text (accents and N-tilde folded)."""
    out = []
    for ch in unicodedata.normalize("NFD", text.replace("ñ", "n").replace("Ñ", "N")):
        if unicodedata.combining(ch):
            continue
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + key) % 26 + 65))
        elif "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + key) % 26 + 97))
        else:
            out.append(ch)
    return "".join(out)


def md(src):
    return {"cell_type": "markdown", "id": "x", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "id": "x", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def freq_literal():
    items = [f'"{l}": {FREQ[l]:.2f}' for l in ALPHABET]
    rows = [", ".join(items[i:i + 7]) for i in range(0, 26, 7)]
    return "ESPANOL = {\n    " + ",\n    ".join(rows) + ",\n}"


PLAIN = ("Suetonio cuenta que César, cuando tenía que escribir algo reservado, desplazaba cada letra "
         "tres puestos en el alfabeto. El enemigo solo veía palabras sin sentido. Pero una lengua tiene "
         "sus costumbres: algunas letras vuelven mucho más a menudo que otras, y esas costumbres "
         "sobreviven al cifrado. Basta con contarlas.")
SECRET = caesar(PLAIN, 11).upper()

cells = [
    md(f"""
# El cifrado César en Python: cifrar, descifrar y romperlo

Este es el laboratorio de la **[parte 1 de la serie sobre criptografía]({ART})** de CoinBack Edu.
En el artículo tienes la historia (Suetonio, la tablilla del esmalte, al-Kindi, ROT13) y tres enigmas para resolver con lápiz y papel:
**resuélvelos primero allí**, aquí no hay soluciones.

Aquí hacemos la parte que a mano resulta pesada:

1. escribir el cifrado en pocas líneas;
2. probar las 25 claves de golpe (fuerza bruta);
3. dejar que el ordenador encuentre la clave contando letras, como proponía al-Kindi en el siglo IX.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no vas a romper nada.
"""),
    md("""
## 1. Desplazar una letra

El alfabeto tiene 26 letras. Numerémoslas de 0 (A) a 25 (Z): cifrar con clave 3 es sumar 3 y, si nos pasamos de la Z, volver a empezar por la A.
Ese «volver a empezar» es la operación **módulo 26** (`% 26` en Python): `(23 + 3) % 26 = 0`, es decir, la X se convierte en A.

Trabajamos con las 26 letras del alfabeto internacional: las vocales con tilde (á, é, í, ó, ú, ü) pasan a su letra sin tilde y la Ñ se escribe N.
Los romanos no tenían ni tildes ni eñes, y así el cifrado queda más sencillo.
"""),
    code('''
import unicodedata

# Los caracteres son números en Unicode: ord("A") vale 65 y ord("a") vale 97.
# Con estas constantes no hace falta escribir 65 ni 97 a mano.
ORD_A = ord("A")      # posición de la A mayúscula en la tabla Unicode
ORD_a = ord("a")      # posición de la a minúscula en la tabla Unicode

# Texto -> el mismo texto sin tildes y con la Ñ convertida en N (é -> e, ñ -> n).
def quitar_tildes(texto):
    texto = texto.replace("ñ", "n").replace("Ñ", "N")      # la ñ no se descompone sola: la cambiamos antes
    descompuesto = unicodedata.normalize("NFD", texto)     # separa cada letra de su tilde (é -> e + ´)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))  # tira las tildes sueltas

# Texto y clave -> texto con cada letra desplazada `clave` puestos. Espacios y signos no cambian.
def cesar(texto, clave):
    resultado = []
    for c in quitar_tildes(texto):
        if "A" <= c <= "Z":
            # letra -> número 0-25, suma la clave, % 26 da la vuelta, y de nuevo a letra
            resultado.append(chr((ord(c) - ORD_A + clave) % 26 + ORD_A))
        elif "a" <= c <= "z":
            resultado.append(chr((ord(c) - ORD_a + clave) % 26 + ORD_a))  # igual, pero en minúsculas
        else:
            resultado.append(c)  # espacios, cifras y signos se quedan como están
    return "".join(resultado)

# Texto cifrado y clave -> texto en claro. Descifrar es cifrar hacia atrás.
def descifrar(texto, clave):
    return cesar(texto, -clave)

print(cesar("VENI VIDI VICI", 3))
print(descifrar("YHQL YLGL YLFL", 3))
'''),
    md("""
### Los extremos: A, Z y los números negativos

Los casos que más confunden son los de los bordes del alfabeto. Con A = 0 y Z = 25:

- **A + A**: `(0 + 0) % 26 = 0`, otra vez A. Sumar la clave 0 no mueve nada.
- **Z + Z**: `(25 + 25) % 26 = 50 % 26 = 24`, es decir, Y. Pasarse de la Z hace que la cuenta dé la vuelta.
- **A − Z**: `(0 - 25) % 26 = 1`, es decir, B. En Python el resto de un número negativo **nunca es negativo**: `-25 % 26` da 1.
  Por eso descifrar (restar) funciona con la misma fórmula, sin casos especiales.
"""),
    code('''
# Dos letras -> la suma de sus posiciones (0-25) dando la vuelta al alfabeto.
def sumar_letras(a, b):
    return chr((ord(a) - ORD_A + ord(b) - ORD_A) % 26 + ORD_A)

# Dos letras -> la resta de sus posiciones (0-25); el % 26 arregla los negativos.
def restar_letras(a, b):
    return chr((ord(a) - ORD_A - (ord(b) - ORD_A)) % 26 + ORD_A)

print("A + A =", sumar_letras("A", "A"))   # 0 + 0 = 0   -> A
print("Z + Z =", sumar_letras("Z", "Z"))   # 25 + 25 = 50 -> 50 % 26 = 24 -> Y
print("A - Z =", restar_letras("A", "Z"))  # 0 - 25 = -25 -> -25 % 26 = 1 -> B
print("-25 % 26 =", -25 % 26)              # en Python da 1, no -25
'''),
    md("""
Ahora prueba tú: escribe un mensaje y elige una clave. Con clave 1 cifras como Augusto, con 3 como César.
"""),
    code('''
mensaje = "Quedamos a las ocho delante del Coliseo"
clave = 3

cifrado = cesar(mensaje, clave)
print("Cifrado:   ", cifrado)
print("Descifrado:", descifrar(cifrado, clave))
'''),
    md("""
## 2. ROT13: la clave que se anula sola

Con clave 13 damos media vuelta al alfabeto. Dos medias vueltas son una vuelta entera: aplicar ROT13 dos veces devuelve el texto de partida.
Python ya lo trae en el módulo `codecs`: comprobemos que da el mismo resultado que nuestra función.
"""),
    code('''
import codecs

frase = "Atención: spoiler del final"
una_vez = cesar(frase, 13)
print(una_vez)
print(cesar(una_vez, 13))
# codecs no quita tildes, así que le damos la frase ya sin tildes para comparar
print("¿Igual que codecs?", una_vez == codecs.encode(quitar_tildes(frase), "rot_13"))
'''),
    md("""
## 3. Fuerza bruta: probar todas las claves

Las claves útiles son solo 25 (la 26 devuelve el texto en claro). Para un ordenador probarlas todas es instantáneo.

Aquí tienes un mensaje interceptado. No conocemos la clave: imprimimos todas las posibilidades y buscamos a ojo la línea que tiene sentido.
"""),
    code(f'''
interceptado = "{SECRET}"

for k in range(1, 26):
    print(f"{{k:2}}: {{descifrar(interceptado, k)[:60]}}")
'''),
    md("""
Funciona, pero seguimos teniendo que leer 25 líneas. ¿Y si las claves fueran millones? Hace falta que el ordenador **reconozca** por sí mismo el texto correcto.

## 4. La idea de al-Kindi: contar las letras

En español las letras más comunes son E, A, O, S. El cifrado César cambia las letras, pero no cuántas veces aparecen:
si la E es la más frecuente del texto en claro, en el criptograma la más frecuente será la letra en la que se haya convertido la E.

Contemos las letras del mensaje interceptado.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Texto -> lista de 26 porcentajes, uno por letra A-Z.
def frecuencias(texto):
    letras = [c for c in quitar_tildes(texto).upper() if c in ALFABETO]  # solo letras, sin espacios ni signos
    conteo = Counter(letras)                                              # cuántas veces sale cada letra
    return [100 * conteo[l] / len(letras) for l in ALFABETO]             # pasa el conteo a porcentaje

plt.figure(figsize=(10, 3))
plt.bar(list(ALFABETO), frecuencias(interceptado), color="#444")
plt.title("Frecuencia de las letras en el mensaje interceptado (%)")
plt.show()
'''),
    md("""
Ahora comparamos con las frecuencias típicas del español (valores aproximados, de la tabla de frecuencias de letras de la Wikipedia, con la Ñ contada como N).
La K y la W casi solo aparecen en palabras extranjeras: tienen un valor muy pequeño, pero no cero.
"""),
    code(freq_literal() + '''
esperadas = [ESPANOL[l] for l in ALFABETO]   # la tabla, en el mismo orden que el alfabeto

fig, (arriba, abajo) = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
arriba.bar(list(ALFABETO), esperadas, color="#c9a227")
arriba.set_title("Español típico (%)")
abajo.bar(list(ALFABETO), frecuencias(interceptado), color="#444")
abajo.set_title("Mensaje interceptado (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
Las dos siluetas se parecen, pero la de abajo está **desplazada**. ¿Cuántos puestos? Esa es justo la clave.

Para que lo decida el ordenador medimos cuánto se diferencian dos siluetas con el **chi cuadrado**: para cada letra
`(observada − esperada)² / esperada`, y se suma todo. Cuanto más pequeño es el número, más «parece español» el texto.
Probamos todas las claves y nos quedamos con la de puntuación más baja.
"""),
    code('''
# Texto -> número: lo lejos que están sus frecuencias de las del español (menor = más parecido).
def chi_cuadrado(texto):
    observadas = frecuencias(texto)
    return sum((o - e) ** 2 / e for o, e in zip(observadas, esperadas))

# Criptograma -> (mejor clave, puntuación de cada clave del 0 al 25).
def romper_cesar(criptograma):
    puntuaciones = {k: chi_cuadrado(descifrar(criptograma, k)) for k in range(26)}  # prueba las 26 claves
    mejor = min(puntuaciones, key=puntuaciones.get)                                # la de menor chi cuadrado
    return mejor, puntuaciones

clave_hallada, puntuaciones = romper_cesar(interceptado)

plt.figure(figsize=(10, 3))
plt.bar(range(26), [puntuaciones[k] for k in range(26)], color="#444")
plt.bar([clave_hallada], [puntuaciones[clave_hallada]], color="#c9a227")   # la ganadora, en dorado
plt.xticks(range(26))
plt.title("Chi cuadrado de cada clave: más bajo = más parecido al español")
plt.show()

print("Clave hallada:", clave_hallada)
print(descifrar(interceptado, clave_hallada))
'''),
    md("""
El ordenador no sabe español: solo sabe contar. Y aun así encuentra la clave él solo.

**¿Cuándo falla?** Con mensajes muy cortos las frecuencias son demasiado irregulares. Prueba a romper una frase de tres palabras:
a veces gana la clave equivocada. Al-Kindi ya lo sabía: hace falta texto suficiente.
"""),
    code('''
corto = cesar("SHORTPLACEHOLDER", 7)
clave_hallada, _ = romper_cesar(corto)
print(corto, "->", clave_hallada, "->", descifrar(corto, clave_hallada))
'''),
    md(f"""
## Para seguir

- La debilidad del cifrado César es que hay una sola clave para todo el mensaje: cada E se convierte siempre en la misma letra, y el recuento la delata.
  Los criptógrafos respondieron de dos maneras: esconder el mensaje mismo (esteganografía) y usar una clave distinta para cada letra (Vigenère).
- La historia completa, la tablilla mesopotámica y los tres enigmas están en el **[artículo de la parte 1]({ART})**.
- Todas las entregas de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Las frecuencias del español son valores aproximados y redondeados.*
"""),
]

SHORT = sys.argv[2] if len(sys.argv) > 2 else "Un buen jamón"
for c in cells:
    c["source"] = [s.replace("SHORTPLACEHOLDER", SHORT) for s in c["source"]]
for n, c in enumerate(cells, 1):
    c["id"] = f"cell-{n:02d}"
nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}, "language": "es"},
      "cells": cells}
p = OUT / "es/criptografia/01-cifrado-de-cesar-python.ipynb"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", p)
