"""Build (and execute) the Spanish notebook for 'Criptografía, parte 5' (running key, one-time pad) for the edu-lab repo.

Usage: python tools/build_vernam_es.py [repo-root]
Writes es/criptografia/05-libreta-de-un-solo-uso-python.ipynb with its outputs filled in
(the cells are executed in one namespace, stdout captured).
"""
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/05-libreta-de-un-solo-uso-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/spanish_bigrams.json").read_text(encoding="utf-8"))
LIBRO = (ROOT / "tools/quijote_opening.txt").read_text(encoding="utf-8").strip()
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART5 = f"https://coinback.page/es/blog/edu/criptografia-parte-5/?{UTM}"
ART6 = f"https://coinback.page/es/blog/edu/criptografia-parte-6/?{UTM}"
ART1 = f"https://coinback.page/es/blog/edu/criptografia-parte-1/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/es/criptografia/01-cifrado-de-cesar-python.ipynb"


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cells):
    for n, cell in enumerate(cells, 1):
        cell["id"] = f"cell-{n:02d}"
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": []},
            "language": "es",
        },
        "cells": cells,
    }


BIGRAM_LITERAL = json.dumps(BIGRAMS["bigrams"], separators=(",", ":"), sort_keys=True)
BIGRAM_TOTAL = BIGRAMS["bigrams_total"]

cells = [
    md(f"""
# Libreta de un solo uso en Python: clave sacada de un libro, clave aleatoria, clave reutilizada

Este es el laboratorio de la **[parte 5 de la serie sobre criptografía]({ART5})** de CoinBack Edu.
El artículo explica por qué el cifrado de Vernam (la *libreta de un solo uso*, en inglés *one-time pad*) es inviolable con tres condiciones: la clave tiene que ser **aleatoria**, **tan larga como el mensaje** y **usarse una sola vez**.
También propone dos enigmas: **resuélvelos primero allí**, sus soluciones no están aquí. En este cuaderno todos los mensajes y todas las claves son nuevos.

Haremos cinco cosas:

1. cifrar con una clave tan larga como el mensaje pero sacada de un libro, y ver que el examen de Kasiski ya no encuentra nada;
2. dejar que el ordenador recupere esa clave, deslizando una palabra probable a lo largo del texto cifrado;
3. cifrar **como se debe**, con una clave aleatoria de verdad, primero con letras y luego con bytes;
4. comprobar que, sin la clave, un mismo texto cifrado puede decir cualquier mensaje de su misma longitud;
5. ver qué pasa cuando dos mensajes se cifran con la **misma** clave, como en el proyecto Venona, y leer los dos.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no rompes nada.
"""),
    md("""
## 0. Las herramientas básicas

Como en el artículo, escribimos los mensajes con letras de la A a la Z, **sin tildes, espacios ni signos** (la `é` pasa a `E`, y la `ñ` a `N`) y contamos **A = 0, B = 1, …, Z = 25**.
Cifrar es **sumar** letra a letra el mensaje y la clave, volviendo a empezar por la A después de la Z (por ejemplo R + G = 17 + 6 = 23 = X); descifrar es **restar**, sumando 26 si el resultado es negativo.

Necesitaremos también un *juez* que diga si una cadena de letras se parece al español. Se basa en los **bigramas**, es decir, los pares de letras consecutivas: en español `ES`, `DE`, `EN` son muy frecuentes y `QX` o `ZK` no existen.
Hemos contado los bigramas del *Quijote* de Cervantes completo (unos 1,65 millones de letras, texto del Proyecto Gutenberg, n.º 2000, sin tildes y con la ñ como N).
Para cada par calculamos cuánto es **más probable en español que en letras tiradas al azar** (hay 26 × 26 = 676 pares posibles, así que cada uno tendría una probabilidad de 1/676) y hacemos la media tomando el logaritmo.
La **puntuación** que sale ronda el 0 para letras al azar y es claramente positiva (a menudo más de 1) para el español. Un par rarísimo nunca cuenta menos de −2, para que un solo accidente no condene un texto entero.
"""),
    code(f'''
import math
import secrets
import unicodedata
from collections import Counter

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Texto cualquiera -> solo letras A-Z en mayúsculas (sin tildes, espacios ni signos; la ñ pasa a N).
def normalizar(texto):
    # guardamos la ñ aparte para que la descomposición no la convierta en n + tilde y se pierda
    texto = texto.replace("ñ", "\\x01").replace("Ñ", "\\x01")
    # NFD separa la letra de su tilde («é» se vuelve «e» + tilde)...
    descompuesto = unicodedata.normalize("NFD", texto)
    # ...así que, al quedarnos solo con A-Z, la tilde desaparece junto con espacios y signos; la ñ guardada vuelve como N
    return "".join("N" if c == "\\x01" else c for c in descompuesto.upper() if "A" <= c <= "Z" or c == "\\x01")

ORD_A = ord("A")  # en Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

# Letra -> número (A = 0, B = 1, ... Z = 25).
def letra_a_numero(letra):
    return ord(letra) - ORD_A

# Número -> letra (0 = A, ... 25 = Z); el % 26 hace que después de la Z se vuelva a empezar por la A.
def numero_a_letra(numero):
    return chr(numero % 26 + ORD_A)

# Dos textos -> su suma letra a letra (A = 0 ... Z = 25), volviendo a la A después de la Z.
def sumar(a, b):
    # zip(a, b) pone juntas las letras de igual posición: (a[0], b[0]), (a[1], b[1]), ...
    return "".join(numero_a_letra(letra_a_numero(x) + letra_a_numero(y)) for x, y in zip(a, b))

# Dos textos -> a menos b letra a letra; el % 26 de Python lleva un resultado negativo de nuevo entre 0 y 25.
def restar(a, b):
    # mismo esquema que la suma pero con un menos: descifrar es la operación inversa de cifrar
    return "".join(numero_a_letra(letra_a_numero(x) - letra_a_numero(y)) for x, y in zip(a, b))

# Clave corta y n -> clave de n letras repitiéndola (MURO pasa a MUROMUROMURO...).
def repetir(clave, n):
    # copiamos la clave las veces necesarias para cubrir n letras y [:n] recorta lo que sobra
    return (clave * (n // len(clave) + 1))[:n]
'''),
    md("""
Comprobemos la lógica con los casos extremos. Python solo sabe sumar **números**: `letra_a_numero` convierte cada letra en un número (A = 0 … Z = 25) restando el código Unicode de la A (`ORD_A`, 65). Después de la operación, `% 26` devuelve el resultado al intervalo de 0 a 25, que equivale a volver a empezar por la A después de la Z. En la resta, el `%` de Python da siempre un resultado positivo: −25 pasa a ser 1.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    suma = letra_a_numero(x) + letra_a_numero(y)
    print(f"{x} + {y} -> {letra_a_numero(x)} + {letra_a_numero(y)} = {suma} ; {suma} % 26 = {suma % 26} -> {numero_a_letra(suma)}")
for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    dif = letra_a_numero(x) - letra_a_numero(y)
    print(f"{x} - {y} -> {letra_a_numero(x)} - {letra_a_numero(y)} = {dif} ; {dif} % 26 = {dif % 26} -> {numero_a_letra(dif)}")
'''),
    code(f'''
# Recuento de pares de letras en el Quijote (M. de Cervantes, 1605), texto completo del Proyecto Gutenberg (n.º 2000), unos 1,65 millones de letras.
BIGRAMAS = {BIGRAM_LITERAL}
TOTAL = {BIGRAM_TOTAL}

# Cadena de letras -> parecido con el español: cuanto más alto el número, más se parece.
def puntuacion(texto):
    total = 0.0
    for i in range(len(texto) - 1):    # ventana de dos letras que avanza de letra en letra
        # probabilidad = (veces vistas + 1) / (total + 676); el +1 evita una probabilidad cero para los pares jamás vistos
        probabilidad = (BIGRAMAS.get(texto[i:i + 2], 0) + 1) / (TOTAL + 676)
        # el logaritmo convierte el producto de muchas probabilidades en una suma, sin redondeos a cero;
        # 676 * probabilidad compara con el azar y max(-2.0, ...) limita el efecto de un par rarísimo
        total += max(-2.0, math.log(676 * probabilidad))
    return total / (len(texto) - 1)

for prueba in ["ELPROFESORENTRO", "RTLPOEOREFESNOR", "QXZKWJVBNMPLTRSX"]:
    print(f"{{prueba:20}} {{puntuacion(prueba):6.2f}}")
'''),
    md("""
El primer texto es español, el segundo son las mismas letras mezcladas y el tercero es ruido: las puntuaciones lo dicen.
"""),
    md("""
## 1. La clave sacada de un libro: ya no hay repeticiones

Dos corresponsales guardan la misma edición de un libro y usan sus letras, una tras otra, como clave. Es la **clave continua** (en inglés *running key*), nombre que le dio William Friedman.
Aquí tienes el comienzo del *Quijote* (Miguel de Cervantes, primera parte, capítulo I; texto de la edición de 1842 en Wikisource, dominio público, con su ortografía antigua).
"""),
    code(f'''
TEXTO_LIBRO = """{LIBRO}"""

LIBRO = normalizar(TEXTO_LIBRO)
print(len(LIBRO), "letras de clave disponibles")
print(LIBRO[:60], "...")
'''),
    md("""
Ciframos un mensaje de 185 letras, **nuevo** (no sale del artículo), con dos claves distintas: el comienzo del libro y una palabra de cuatro letras repetida (MURO).
Le hemos puesto a propósito frases que se repiten, como en un mensaje real, para ver qué hace con ellas el examen de Kasiski.
Recuerda la parte 4: Kasiski busca en el texto cifrado las **secuencias repetidas** (aquí, de cuatro letras). Si la clave vuelve cada *n* letras, dos palabras idénticas que caen en el mismo punto de una vuelta de la clave dan la misma secuencia cifrada, y la **distancia** entre las dos es un múltiplo de *n*.
"""),
    code('''
mensaje = normalizar(
    "Las columnas del ejército salen de la ciudad antes del amanecer. "
    "Las columnas de la retaguardia salen de la estación después de la puesta del sol. "
    "Los caballos de las columnas esperan las órdenes de la ciudad antes de la salida")
n = len(mensaje)
print(n, "letras")

cifrado_libro = sumar(mensaje, LIBRO[:n])
cifrado_muro = sumar(mensaje, repetir("MURO", n))

# Texto y longitud -> secuencias de esa longitud que aparecen más de una vez, con sus posiciones.
def secuencias_repetidas(texto, longitud=4):
    posiciones = {}
    for i in range(len(texto) - longitud + 1):    # ventana que avanza de letra en letra
        # setdefault crea una lista vacía la primera vez que vemos la secuencia y luego añadimos la posición
        posiciones.setdefault(texto[i:i + longitud], []).append(i)
    # nos quedamos solo con las secuencias vistas al menos dos veces
    return {s: p for s, p in posiciones.items() if len(p) > 1}

# Diccionario de repeticiones -> lista de las distancias entre posiciones consecutivas de cada secuencia.
def distancias(repetidas):
    # zip(pos, pos[1:]) forma los pares de posiciones vecinas; b - a es la distancia
    return [b - a for pos in repetidas.values() for a, b in zip(pos, pos[1:])]

for nombre, texto in [("clave sacada del libro", cifrado_libro), ("clave MURO", cifrado_muro)]:
    rep = secuencias_repetidas(texto)
    print(f"{nombre:24} : {len(rep)} secuencias repetidas")

print()
d = distancias(secuencias_repetidas(cifrado_muro))
print("Distancias con la clave MURO:", sorted(Counter(d).items()))
'''),
    md("""
Con la clave corta, el examen encuentra 18 secuencias repetidas y todas las distancias son múltiplos de 4: se lee la longitud de la clave. Con la clave del libro no sale **ninguna** repetición: la clave no vuelve nunca, ya no hay periodo que buscar.
El cálculo final de Kasiski es el máximo común divisor de las distancias:
"""),
    code('''
from math import gcd
from functools import reduce

# reduce aplica gcd (máximo común divisor) a toda la lista; con la clave corta sale un múltiplo de 4
print("MCD de las distancias:", reduce(gcd, d), "-> la clave tiene 4 letras (o un divisor de 4)")
print("Secuencias repetidas con la clave del libro:", secuencias_repetidas(cifrado_libro))
'''),
    md("""
## 2. Pero la clave es español: la palabra probable desliza el ataque

El punto débil de la clave sacada de un libro es que **la clave también es español**. Si adivinamos una palabra del mensaje, podemos restarla del texto cifrado: *cifrado menos mensaje da la clave*. Pero ¿en qué **posición**? Las probamos todas: la palabra probable (en inglés *crib*) se desliza a lo largo del texto cifrado y en cada posición obtenemos un **trozo de clave**.
En la posición equivocada el trozo es ruido; en la correcta es un pedazo de frase del libro, y nuestro juez lo nota: su puntuación es alta.

Mensaje del espía: un texto nuevo, cifrado con las letras de la novela a partir de un punto que la interceptación no revela.
"""),
    code('''
secreto = normalizar("La cita con el coronel es a medianoche junto al gran puente de piedra, detrás de la iglesia")
inicio_secreto = LIBRO.find("DELOSDELANZAENASTILLERO")        # el punto del libro en el que empiezan los corresponsales
cifrado = sumar(secreto, LIBRO[inicio_secreto:inicio_secreto + len(secreto)])
print(len(cifrado), "letras:", cifrado)

# Texto cifrado, palabra y cuántos resultados -> los mejores (puntuación, posición, trozo de clave).
def deslizar(cifrado, palabra, cuantos=3):
    intentos = []
    for p in range(len(cifrado) - len(palabra) + 1):
        # si la palabra estuviera aquí, cifrado - palabra daría el trozo de clave usado en este punto
        trozo = restar(cifrado[p:p + len(palabra)], palabra)
        intentos.append((puntuacion(trozo), p, trozo))
    # las tuplas se ordenan primero por puntuación; reverse=True deja la más alta delante
    return sorted(intentos, reverse=True)[:cuantos]

palabra = "CORONEL"
print(f"\\nPalabra probable: {palabra}")
for s, p, trozo in deslizar(cifrado, palabra):
    print(f"  posición {p:2}  trozo de clave {trozo:12}  puntuación {s:5.2f}")
'''),
    md("""
Una posición destaca claramente sobre las demás. Pero la **puntuación** es solo un indicio: para estar seguros buscamos el trozo en el libro, que el espía tiene. Si aparece, **conocemos toda la clave**: el trozo nos dice en qué punto del libro empieza, y el resto sale solo.
"""),
    code('''
# Texto cifrado y palabra probable -> el mensaje leído si el trozo de clave está en el libro, y None si no.
def recuperar(cifrado, palabra):
    s, p, trozo = deslizar(cifrado, palabra, 1)[0]
    donde = LIBRO.find(trozo)    # find da la posición (desde 0) de la primera aparición, y -1 si no está
    print(f"{palabra}: posición {p}, trozo {trozo}, puntuación {s:.2f}")
    if donde < 0:
        print("  el trozo no está en el libro: falsa pista")
        return None
    inicio = donde - p    # la palabra está en la posición p del cifrado: la clave empieza p letras antes del trozo
    clave = LIBRO[inicio:inicio + len(cifrado)]
    print(f"  el trozo está en el libro, en la letra {donde}: la clave empieza en la letra {inicio}")
    return restar(cifrado, clave)

leido = recuperar(cifrado, "CORONEL")
print("\\nMensaje leído:", leido)
print("¿Correcto?", leido == secreto)
'''),
    md("""
Probemos otras tres palabras. MEDIANOCHE está en el mensaje; PUENTE también, pero es corta; HOSPITAL no está:
"""),
    code('''
for palabra in ["MEDIANOCHE", "PUENTE", "HOSPITAL"]:
    recuperar(cifrado, palabra)
    print()
'''),
    md("""
MEDIANOCHE funciona. PUENTE, con solo seis letras, cae en una falsa pista: una palabra corta da demasiados trozos que se parecen por casualidad al español (por eso el programa lo comprueba en el libro). HOSPITAL, que no está en el mensaje, no lleva a ninguna parte. La comprobación en el libro descarta las salidas en falso.
Por eso una clave continua no es segura, como vio Friedman en 1918: la clave es lengua, y por tanto **adivinable**.
Fíjate en lo que salvó el cálculo: teníamos el libro, y el libro estaba escrito en español. Una clave verdaderamente aleatoria no tiene ni lo uno ni lo otro.
"""),
    md("""
## 3. La libreta de un solo uso, como se debe

Hace falta una clave **aleatoria**, tan larga como el mensaje, que se use una sola vez. En Python, para secretos, se usa el módulo `secrets`, que saca el azar del sistema operativo. El módulo `random` está pensado para simulaciones: produce una serie totalmente predecible a partir de su «semilla», así que no sirve.
"""),
    code('''
import random

# Sin entrada -> ocho números sacados con `random` a partir de la semilla 1.
def sacar_con_semilla():
    generador = random.Random(1)          # la «semilla» es 1
    # el guion bajo `_` indica que el número de vuelta no se usa: solo repetimos 8 veces
    return [generador.randrange(26) for _ in range(8)]

print("random con la misma semilla, dos veces:")
print(sacar_con_semilla())
print(sacar_con_semilla())

# Número n -> n letras sacadas al azar, cada una independiente de las demás.
def clave_aleatoria(n):
    # secrets (y no random) pide el azar al sistema operativo: no es predecible
    return "".join(ALFABETO[secrets.randbelow(26)] for _ in range(n))

print("\\nsecrets, dos sorteos:", clave_aleatoria(8), clave_aleatoria(8))
'''),
    code('''
mensaje = normalizar("Nos vemos en la estación el sábado a mediodía")
clave = clave_aleatoria(len(mensaje))
secreto = sumar(mensaje, clave)

print("Mensaje  :", mensaje)
print("Clave    :", clave)
print("Cifrado  :", secreto)
print("Descifrado:", restar(secreto, clave))
'''),
    md("""
Vuelve a ejecutar la celda: el texto cifrado cambia cada vez, porque la clave cambia.

Los ordenadores no cifran con letras sino con **bytes** (números de 0 a 255). La operación entonces es la **o exclusiva** (XOR, `^` en Python): el resultado es 1 si los dos bits son distintos y 0 si son iguales.
Su ventaja: **cifrar y descifrar son la misma operación**, porque repetir un XOR con la misma clave lo anula. No hay que sumar 26 ni recordar signos.
Con bytes podemos incluso conservar tildes y signos de puntuación.
"""),
    code('''
texto = "¡Nos vemos en la estación el sábado a mediodía!"
octetos = texto.encode("utf-8")              # encode: de texto a bytes; las letras con tilde (y «¡») ocupan dos
clave_octetos = secrets.token_bytes(len(octetos))    # bytes aleatorios que da el sistema

# Datos y clave (misma longitud) -> bytes nuevos, resultado de hacer XOR byte a byte.
def xor(a, b):
    # x ^ y es el XOR: cada bit del resultado vale 1 solo si los dos bits son distintos
    return bytes(x ^ y for x, y in zip(a, b))

cifrado_octetos = xor(octetos, clave_octetos)
# .hex(" ") escribe cada byte con dos cifras hexadecimales (0-9, a-f) separadas por espacios
print("Mensaje :", octetos.hex(" "))
print("Clave   :", clave_octetos.hex(" "))
print("Cifrado :", cifrado_octetos.hex(" "))

otra_vez = xor(cifrado_octetos, clave_octetos)
# decode: de bytes a texto
print("\\nRepitiendo el XOR con la clave:", otra_vez.decode("utf-8"))
print("¿El mismo mensaje?", otra_vez == octetos)
'''),
    md("""
## 4. El secreto perfecto: cualquier mensaje de la misma longitud

Tomemos un texto cifrado de ocho letras (lo hemos elegido al azar: da igual de dónde venga). Para **cada** mensaje de ocho letras podemos calcular la clave que lo habría producido: *clave = cifrado menos mensaje*.
"""),
    code('''
interceptado = "KQZMWFRB"

for candidato in ["ATACAMOS", "PARTIMOS", "RETIRADA", "CERRADOS", "ZZZZZZZZ"]:
    clave = restar(interceptado, candidato)
    comprobacion = sumar(candidato, clave)
    print(f"Si el mensaje es {candidato}, la clave es {clave}  (control: {candidato} + clave = {comprobacion})")
'''),
    md("""
Para cada mensaje de ocho letras hay **una** clave y solo una que da exactamente ese texto cifrado, y si la clave se saca al azar, todas las claves tienen la misma probabilidad: ninguna es más creíble que otra.
Quien intercepta se entera de la longitud del mensaje y nada más. Es el **secreto perfecto** de Shannon. ¿Cuántas claves posibles, y por tanto cuántos mensajes posibles? 26 por cada letra:
"""),
    code('''
for longitud in (8, 20, 30, 100):
    print(f"{longitud:3} letras : 26^{longitud} = {26 ** longitud:,}".replace(",", "."))
'''),
    md("""
Probar todas las claves no sirve de nada: entre ellas salen *todos* los mensajes de la misma longitud, el verdadero y los falsos, y nada permite distinguirlos. (Con la clave sacada de un libro, en cambio, casi todos los intentos daban ruido: el español de la clave delataba el mensaje.)

## 5. La clave usada dos veces: el proyecto Venona

La libreta de un solo uso solo resiste si la clave se emplea **una única vez**. Veamos por qué: dos mensajes nuevos de 86 letras cada uno, cifrados con la **misma** clave aleatoria.
"""),
    code('''
m1 = normalizar("Enviad todos los refuerzos al puente del norte antes de la noche, y el coronel dará las órdenes al capitán")
m2 = normalizar("El general espera vuestro informe el sábado por la mañana, no abandonéis el pueblo sin orden del coronel")
print(len(m1), len(m2), "letras")

clave = clave_aleatoria(len(m1))
c1 = sumar(m1, clave)
c2 = sumar(m2, clave)
print("C1:", c1)
print("C2:", c2)

# La interceptación solo ve C1 y C2. Su diferencia, letra a letra:
diferencia = restar(c1, c2)
print("\\nC1 menos C2          :", diferencia)
print("M1 menos M2 (secreto):", restar(m1, m2))
print("¿Ha desaparecido la clave?", diferencia == restar(m1, m2))
'''),
    md("""
La clave se ha borrado de la diferencia: C1 − C2 = (M1 + K) − (M2 + K) = M1 − M2. El espía no ha encontrado la clave y, sin embargo, tiene ahora **dos textos en español entremezclados**, y ya no ruido.
Donde los dos mensajes tienen la misma letra, sale una A.

¿Cómo separarlos? Con la palabra probable, como en la sección 2, con un pequeño cambio: si una palabra está en el mensaje 1 en la posición *p*, la misma resta da **el trozo del mensaje 2** en esa posición (y a la inversa: *M2 = M1 − (C1 − C2)*).
El juez puntúa ese trozo: si se parece al español, es que la palabra está de verdad ahí.

Hay una dificultad: con una palabra **corta**, el juez se deja engañar por casualidad, porque prueba muchas posiciones.
"""),
    code('''
# Frase y cuántos resultados -> los mejores (puntuación, mensaje, posición, trozo del otro mensaje), probando la frase
# en cada posición, primero como parte del mensaje 1 y luego como parte del 2.
def deslizar_dos(frase, cuantos=3):
    intentos = []
    for p in range(len(diferencia) - len(frase) + 1):
        d = diferencia[p:p + len(frase)]
        otro = restar(frase, d)          # la frase está en M1, M2 = M1 - (C1 - C2)
        intentos.append((puntuacion(otro), 1, p, otro))
        otro = sumar(frase, d)           # la frase está en M2, M1 = M2 + (C1 - C2)
        intentos.append((puntuacion(otro), 2, p, otro))
    return sorted(intentos, reverse=True)[:cuantos]

for s, en, p, otro in deslizar_dos("REFUERZOS"):
    print(f"REFUERZOS en el mensaje {en}, posición {p:2}: el otro mensaje da {otro:10}  puntuación {s:5.2f}")
'''),
    md("""
Los dos primeros resultados se valen casi lo mismo (`REFUERZOS` está de verdad en el mensaje 1, posición 14, pero otro punto lo iguala): una palabra de nueve letras es demasiado corta para que el juez decida. Los analistas de Venona partían de **frases largas y muy probables** (fórmulas, nombres, encabezados). Nosotros también: una frase de al menos diez letras. El programa clasifica cada resultado en tres:

- **hallado**: puntuación de al menos 1 y ventaja clara sobre la segunda mejor posición;
- **ambiguo**: puntuación de al menos 1, pero dos posiciones se valen; no se puede decidir;
- **ruido**: puntuación demasiado baja.
"""),
    code('''
# Frase -> clasifica su mejor resultado como hallado, ambiguo o ruido, lo imprime y lo devuelve.
def veredicto(frase):
    primero, segundo = deslizar_dos(frase, 2)[:2]
    s, en, p, otro = primero
    if s < 1.0:
        estado = "ruido"
    elif s - segundo[0] < 0.3:
        estado = "ambiguo"
    else:
        estado = "hallado"
    print(f"{frase:24} {estado:8} (puntuación {s:5.2f}, siguiente {segundo[0]:5.2f})  en M{en} posición {p:2} -> {otro}")
    return estado, en, p, otro

frases = ["ENVIADTODOSLOSREFUERZOS", "VUESTROINFORME", "NOABANDONEISELPUEBLO", "SINORDENDELCORONEL",
          "REFUERZOS", "HOSPITALMILITAR", "HAYQUEESPERAR"]
hallados = []
for frase in frases:
    estado, en, p, otro = veredicto(frase)
    if estado == "hallado":
        hallados.append((frase, en, p, otro))
'''),
    md("""
Las frases que no están en ninguno de los dos mensajes (HOSPITALMILITAR, HAYQUEESPERAR) dan ruido, y REFUERZOS sola es ambigua: el programa no se inventa nada. Las otras encuentran su sitio, y **cada hallazgo entrega a la vez un trozo del otro mensaje**.
Pongamos todos los trozos en dos líneas: un punto por cada letra que aún no conocemos.
"""),
    code('''
# dos listas de «.» tan largas como el mensaje: iremos escribiendo en ellas los trozos
conocido = {1: ["."] * len(m1), 2: ["."] * len(m1)}

# Mensaje (1 o 2), posición y trozo -> escribe el trozo en ese mensaje a partir de la posición.
def poner(mensaje, posicion, trozo):
    for i, letra in enumerate(trozo):
        conocido[mensaje][posicion + i] = letra

# Sin entrada -> imprime los dos mensajes tal como los conocemos hasta ahora.
def mostrar():
    print("M1:", "".join(conocido[1]))
    print("M2:", "".join(conocido[2]))

for frase, en, p, otro in hallados:
    poner(en, p, frase)                       # la frase adivinada
    poner(3 - en, p, otro)                    # 3 - en es el otro mensaje (3 - 1 = 2, 3 - 2 = 1): ahí va su trozo
mostrar()
'''),
    md("""
Ya leemos trozos al principio de cada mensaje: `ELGENERALESPERAVUESTROINFORME` en el mensaje 2 y, justo encima, `ENVIADTODOSLOSREFUERZOSALPUEN` en el mensaje 1; y también los finales. Falta **alargar**, como en el artículo: completamos una palabra que entrevemos (aquí, `ALPUEN…` debe de ser `AL PUENTE`) y la resta nos da las letras correspondientes del otro mensaje. Si el otro mensaje también se alarga en español, vamos bien; si sale ruido, retrocedemos.
La función `alargar` hace esa resta; las palabras las proponemos nosotros.
"""),
    code('''
# Mensaje, posición y palabra -> escribe la palabra en ese mensaje; el trozo correspondiente del otro se deduce.
def alargar(en, posicion, palabra):
    d = diferencia[posicion:posicion + len(palabra)]    # tramo de la diferencia bajo la palabra
    otro = restar(palabra, d) if en == 1 else sumar(palabra, d)
    poner(en, posicion, palabra)
    poner(3 - en, posicion, otro)
    print(f"M{en} posición {posicion:2} {palabra}  ->  M{3 - en} {otro}")

alargar(1, 23, "ALPUENTEDELNORTEANTESDELANOCHEY")
mostrar()
'''),
    md("""
En el mensaje 1, `AL PUENTE DEL NORTE ANTES DE LA NOCHE Y` hace aparecer en el mensaje 2, en el mismo sitio, `…NFORME EL SÁBADO POR LA MAÑANA NO ABAN…`: cada palabra hallada en un mensaje da el otro, y así se sigue. Con este tramo del medio, los dos mensajes quedan enlazados de punta a punta. Comprobamos si la lectura es la correcta:
"""),
    code('''
print("M1 hallado:", "".join(conocido[1]))
print("M2 hallado:", "".join(conocido[2]))
print("¿M1 correcto?", "".join(conocido[1]) == m1, "| ¿M2 correcto?", "".join(conocido[2]) == m2)
'''),
    md("""
Control final: la clave que se obtiene a partir del mensaje 1 y la que se obtiene a partir del mensaje 2 tienen que ser **la misma**. Es la prueba de que la lectura es coherente, y además es la clave del emisor, que nunca hemos adivinado directamente.
"""),
    code('''
# con un mensaje conocido, la clave se deduce: clave = cifrado - mensaje
clave_1 = restar(c1, "".join(conocido[1]))
clave_2 = restar(c2, "".join(conocido[2]))
print("Clave vía M1:", clave_1)
print("Clave vía M2:", clave_2)
print("¿La misma clave?", clave_1 == clave_2, "| ¿es la clave verdadera?", clave_1 == clave)
'''),
    md("""
Eso es el proyecto Venona en miniatura: nadie rompió el cifrado. Un solo fallo de procedimiento, la clave empleada dos veces (en la realidad, hojas de clave impresas por duplicado), bastó para que dos mensajes hablaran. En el proyecto de verdad había además que romper el código subyacente, de ahí los años de trabajo; pero la puerta estaba abierta.

El precio de la perfección es, pues, el de la **disciplina**: una clave aleatoria, tan larga como el mensaje y jamás dos veces. La clave, además, hay que hacérsela llegar al otro extremo, en persona: el problema del secreto pasa del mensaje a la clave.
"""),
    md(f"""
## Para seguir

- La historia de Vernam, de Mauborgne y del proyecto Venona, el secreto perfecto de Shannon y los dos enigmas están en el **[artículo de la parte 5]({ART5})**.
- Para repasar: la **[parte 1]({ART1})** (César y el análisis de frecuencias, con [su cuaderno]({NB1})).
- Después, la **[parte 6]({ART6})**: cuando la clave perfecta cuesta demasiado, quienes se comunican a diario (los ejércitos, por telégrafo y por radio) buscan otros caminos. Allí seguimos un telegrama alemán de 1917.
- Todos los episodios de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. El comienzo del* Quijote *(Miguel de Cervantes, edición de 1842) procede de Wikisource en español, dominio público; los bigramas se han contado en el texto completo del Proyecto Gutenberg (n.º 2000). Todos los mensajes de este cuaderno son inventados.*
"""),
]


def execute(cells):
    """Run the code cells in one namespace; store stdout as notebook outputs."""
    ns = {"__name__": "__main__"}
    count = 0
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        count += 1
        cell["execution_count"] = count
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"<cell {count}>", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"name": "stdout", "output_type": "stream", "text": buf.getvalue().splitlines(keepends=True)})
        cell["outputs"] = outs
    return ns


nb = notebook(cells)
ns = execute(cells)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
