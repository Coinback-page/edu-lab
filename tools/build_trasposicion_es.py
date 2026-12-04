"""Build (and execute) the Spanish notebook for 'Criptografía, parte 6' (columnar transposition) for the edu-lab repo.

Usage: python tools/build_trasposicion_es.py [repo-root]
Writes es/criptografia/06-transposicion-por-columnas-python.ipynb with its outputs filled in
(the cells are executed in one namespace, stdout and matplotlib figures captured).
Needs tools/spanish_bigrams.json (made by tools/spanish_bigrams.py from Don Quijote, Project Gutenberg #2000).
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/06-transposicion-por-columnas-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/spanish_bigrams.json").read_text(encoding="utf-8"))
# Spanish letter frequencies in %, Wikipedia "Letter frequency" table (n-tilde folded into N);
# the same table the CoinBack widgets use (widgets/public/shared/frequency.js).
FREQ = dict((p[0], float(p[1:])) for p in (
    "A12.53 B1.42 C4.68 D5.86 E13.68 F0.69 G1.01 H0.70 I6.25 J0.44 K0.01 L4.97 M3.15 "
    "N6.71 O8.68 P2.51 Q0.88 R6.87 S7.98 T4.63 U3.93 V0.90 W0.02 X0.22 Y0.90 Z0.52").split())
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-6/?{UTM}"
ART1 = f"https://coinback.page/es/blog/edu/criptografia-parte-1/?{UTM}"
ART5 = f"https://coinback.page/es/blog/edu/criptografia-parte-5/?{UTM}"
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
FREQ_ITEMS = [f'"{l}": {FREQ[l]:.2f}' for l in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
FREQ_LITERAL = "ESPANOL = {\n    " + ",\n    ".join(", ".join(FREQ_ITEMS[i:i + 7]) for i in range(0, 26, 7)) + ",\n}"

cells = [
    md(f"""
# Transposición por columnas en Python: cifrarla, reconocerla y romperla

Este es el laboratorio de la **[parte 6 de la serie sobre criptografía]({ART})** de CoinBack Edu.
El artículo cuenta la historia del telegrama Zimmermann (enero de 1917), la diferencia entre *código* y *cifrado* y el enigma que se resuelve a mano:
**resuélvelo primero allí**, la solución no está aquí. En este cuaderno encontrarás otros ejercicios, con otros mensajes y otras claves.

El telegrama Zimmermann viajaba en un **código**: palabras enteras sustituidas por grupos de números. En la serie nos interesa también la otra familia de métodos, la que **no cambia las letras, sino que las mezcla**: la transposición.

Haremos cuatro cosas:

1. escribir la transposición por columnas con unas pocas funciones;
2. comprobar, con las frecuencias, si un texto cifrado es una transposición;
3. romper una probando todos los órdenes de las columnas, y ver por qué la fuerza bruta acaba quedándose corta;
4. construir un pequeño código y ver cómo se puede adivinar el significado de sus grupos.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no estropeas nada.
"""),
    md("""
## 1. La transposición por columnas

Se elige una **palabra clave** (por ejemplo `CASA`). El mensaje se escribe en filas bajo las letras de la clave, con tantas columnas como letras tiene la clave.
Después se leen las columnas **en el orden alfabético de las letras de la clave**: primero la columna bajo la letra más cercana a la A, luego la siguiente, y así sucesivamente.
Si una letra aparece dos veces (las dos A de `CASA`), se leen de izquierda a derecha.

Si la última fila queda incompleta, las columnas de la izquierda son las más largas.

Las letras siguen siendo las mismas, solo cambia el **orden**. Empecemos por las funciones: `normalizar` quita acentos, espacios y signos de puntuación, convierte la Ñ en N y pone todo en mayúsculas (el alfabeto de trabajo son las 26 letras de la A a la Z).
"""),
    code('''
import unicodedata

def normalizar(texto):
    """Solo letras A-Z en mayúsculas: sin acentos, sin espacios, sin signos; la Ñ pasa a N."""
    # NFD separa la letra de su acento («é» pasa a «e» + acento; «ñ» pasa a «n» + tilde)...
    descompuesto = unicodedata.normalize("NFD", texto)
    # ...así que, al quedarnos solo con las letras de la A a la Z, el acento desaparece junto con espacios y signos
    return "".join(c for c in descompuesto.upper() if "A" <= c <= "Z")

def orden_clave(clave):
    """Números de las columnas en el orden en que hay que leerlas.
    Letras iguales: primero la de la izquierda."""
    clave = normalizar(clave)
    # ordenamos los números de columna 0, 1, 2... con el criterio (letra de la clave, posición):
    # la letra decide el orden y la posición desempata las letras iguales
    return sorted(range(len(clave)), key=lambda i: (clave[i], i))

def cifrar(texto, clave):
    """Escribe el texto en filas bajo la clave y lee las columnas en el orden de la clave."""
    texto = normalizar(texto)
    n = len(normalizar(clave))    # n = número de columnas
    # texto[columna::n] toma una letra de cada n desde `columna`: es justo esa columna de la cuadrícula
    return "".join(texto[columna::n] for columna in orden_clave(clave))

def descifrar_con_orden(cifrado, orden):
    """Devuelve las columnas a su sitio, sabiendo en qué orden se leyeron."""
    n = len(orden)
    # divmod da cociente y resto de una vez: cuántas filas completas hay y cuántas columnas tienen una letra más
    filas_completas, de_mas = divmod(len(cifrado), n)
    columnas, inicio = {}, 0
    for columna in orden:
        largo = filas_completas + (1 if columna < de_mas else 0)  # las primeras columnas son más largas
        columnas[columna] = cifrado[inicio:inicio + largo]
        inicio += largo
    # releemos la cuadrícula fila por fila, columna por columna (saltando las casillas vacías de la última fila)
    return "".join(columnas[c][r] for r in range(filas_completas + 1) for c in range(n) if r < len(columnas[c]))

def descifrar(cifrado, clave):
    """Descifra con la clave: saca de ella el orden de las columnas y las devuelve a su sitio."""
    return descifrar_con_orden(cifrado, orden_clave(clave))

cifrado = cifrar("El telegrama parte de Berlín", "CASA")
print(cifrado)
print(descifrar(cifrado, "CASA"))
'''),
    md("""
El resultado `LEMRELERPEENELAADRTGATBI` es el del ejemplo del artículo (en grupos de cinco letras: `LEMRE LERPE ENELA ADRTG ATBI`). Para ver qué ocurre, mostremos la cuadrícula: el texto en filas y las columnas numeradas en el orden de lectura.
"""),
    code('''
def mostrar_cuadricula(texto, clave):
    """Muestra la cuadrícula: la clave, el número de orden de cada columna y el texto escrito en filas."""
    texto, clave = normalizar(texto), normalizar(clave)
    n = len(clave)
    # enumerate da (posición, columna) en el orden de lectura: de ahí sacamos «la columna X se lee en N-ésimo lugar»
    numeros = {col: pos + 1 for pos, col in enumerate(orden_clave(clave))}
    print("  ".join(clave))
    print("  ".join(str(numeros[i]) for i in range(n)))
    print("-" * (3 * n - 2))
    for r in range(0, len(texto), n):    # avanzamos de n en n letras: cada paso es una fila
        print("  ".join(texto[r:r + n]))

mostrar_cuadricula("El telegrama parte de Berlín", "CASA")
'''),
    md("""
Ahora te toca a ti: cambia el mensaje y la clave. ¿Qué pasa si la clave es tan larga como el mensaje? ¿Y si solo tiene una letra?
"""),
    code('''
mensaje = "El general llegará mañana con los refuerzos"
clave = "RADIO"

secreto = cifrar(mensaje, clave)
print("Cifrado:   ", secreto)
print("Descifrado:", descifrar(secreto, clave))
'''),
    md("""
## 2. ¿Es una transposición? Las frecuencias lo dicen

En la parte 1 rompimos el cifrado César contando letras: cada letra se sustituía, así que la silueta de las frecuencias se desplazaba.
La transposición hace lo contrario: **las letras son las de partida**, así que las frecuencias siguen siendo las del español.
Es una pista valiosa: si un criptograma tiene las frecuencias de un texto en español pero sigue siendo ilegible, es probable que las letras solo se hayan mezclado.

Comparemos tres textos: el original, el mismo texto transpuesto y el mismo texto cifrado con César. Para César hace falta un poco de aritmética: cada letra se convierte en un número (A = 0 … Z = 25; Python da a cada letra un código Unicode, `ord("A")` vale 65, `ord("B")` vale 66, y así sucesivamente, y nosotros restamos 65 con `ORD_A`), se suma el desplazamiento y el `% 26` hace que tras la Z se vuelva a empezar por la A. Como medida usamos el chi cuadrado de la parte 1: cuanto más bajo, más se parece el texto al español.
"""),
    code(f'''
from collections import Counter

ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Frecuencias (en %) de la tabla del español de Wikipedia, con la Ñ contada como N (como en la parte 1 y en los widgets del artículo).
{FREQ_LITERAL}

def frecuencias(texto):
    """Porcentaje de cada letra A-Z en el texto -> lista de 26 números."""
    letras = normalizar(texto)
    conteo = Counter(letras)    # Counter cuenta cuántas veces aparece cada letra
    return [100 * conteo[l] / len(letras) for l in ALFABETO]

def chi_cuadrado(texto):
    """Distancia entre las frecuencias del texto y las del español: cuanto más baja, más se parece."""
    # por cada letra: (observado - esperado)^2 / esperado; zip junta cada frecuencia observada con su letra
    return sum((o - ESPANOL[l]) ** 2 / ESPANOL[l] for o, l in zip(frecuencias(texto), ALFABETO))

def porcentaje_vocales(texto):
    """Porcentaje de vocales en el texto."""
    letras = normalizar(texto)
    # c in "AEIOU" vale True o False; al sumar los True (que valen 1) contamos las vocales
    return 100 * sum(c in "AEIOU" for c in letras) / len(letras)

ORD_A = ord("A")  # en Unicode, ord("A") = 65, ord("B") = 66, ... ord("Z") = 90

def letra_a_numero(letra):
    """A = 0, B = 1, ... Z = 25."""
    return ord(letra) - ORD_A

def numero_a_letra(numero):
    """0 = A, 1 = B, ... 25 = Z; % 26: después de la Z se vuelve a empezar por la A."""
    return chr(numero % 26 + ORD_A)

def cesar(texto, clave):
    """Desplaza cada letra `clave` puestos: la Z desplazada 1 se convierte en A."""
    # letra -> número, sumamos el desplazamiento, número -> letra (el % 26 está dentro de numero_a_letra)
    return "".join(numero_a_letra(letra_a_numero(c) + clave) for c in normalizar(texto))

# Z desplazada 1: 25 + 1 = 26, y 26 % 26 = 0 -> A
print("Z desplazada 1 ->", cesar("Z", 1), "; A desplazada 3 ->", cesar("A", 3))

# Los extremos del alfabeto: A + A, Z + Z y A - Z (el % 26 de Python deja el resultado entre 0 y 25 incluso si es negativo)
print("A + A =", letra_a_numero("A"), "+", letra_a_numero("A"), "=", letra_a_numero("A") + letra_a_numero("A"), "->", numero_a_letra(letra_a_numero("A") + letra_a_numero("A")))
print("Z + Z =", letra_a_numero("Z"), "+", letra_a_numero("Z"), "=", letra_a_numero("Z") + letra_a_numero("Z"), "->", numero_a_letra(letra_a_numero("Z") + letra_a_numero("Z")))
print("A - Z =", letra_a_numero("A"), "-", letra_a_numero("Z"), "=", letra_a_numero("A") - letra_a_numero("Z"), "->", numero_a_letra(letra_a_numero("A") - letra_a_numero("Z")))

original = ("Comandante, esta noche hemos captado un largo mensaje de la estación de radio enemiga. "
            "El texto habla de barcos que salen del puerto al amanecer y de tropas que marchan hacia la frontera. "
            "Pedimos instrucciones antes de que el enemigo cambie de frecuencia.")

muestras = {{
    "en claro": normalizar(original),
    "transpuesto (clave CUADERNOS)": cifrar(original, "CUADERNOS"),
    "César (clave 3)": cesar(original, 3),
}}

print(f"{{'texto':32}} {{'chi cuadr.':>10}} {{'vocales %':>10}}")
for nombre, texto in muestras.items():
    print(f"{{nombre:32}} {{chi_cuadrado(texto):10.1f}} {{porcentaje_vocales(texto):10.1f}}")
'''),
    md("""
Las primeras líneas impresas comprueban el desplazamiento de César y los extremos del alfabeto: la letra se convierte en número (A = 0 … Z = 25, restando el código Unicode de la A, `ORD_A`, que es 65), se suma la clave y `% 26` hace volver a empezar tras la Z (Z = 25, 25 + 1 = 26, 26 % 26 = 0: A). Con `Z + Z` la suma pasa de 25 (50) y el resto devuelve 24 (Y); con `A - Z` sale −25, y Python lo deja en 1 (B), de modo que nunca nos salimos del alfabeto.

El texto transpuesto tiene **exactamente** las frecuencias del original (mismas letras, mismo número), no así el texto de César: su chi cuadrado es mucho más alto.
El **porcentaje de vocales** lo confirma: en español ronda el 45 % y la transposición no lo toca, mientras que César lo desplaza (las vocales se convierten en otras letras).
Es una prueba clásica de los criptoanalistas: mirar cuántas letras son vocales para saber con qué tipo de cifrado se está tratando.

Eso sí, es un indicio, no una prueba. Con muy poco texto las frecuencias oscilan mucho, y un cifrado que combine transposición y sustitución esconde las dos huellas.
"""),
    code('''
import matplotlib.pyplot as plt

fig, ejes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
# un gráfico encima de otro para cada texto; zip asocia cada gráfico con su texto y su color
for eje, (nombre, texto), color in zip(ejes, muestras.items(), ["#c9a227", "#444", "#888"]):
    eje.bar(list(ALFABETO), frecuencias(texto), color=color)
    eje.set_title(nombre + " (%)")
plt.tight_layout()
plt.show()
'''),
    md("""
## 3. Fuerza bruta: probar todos los órdenes de las columnas

Si se sabe (o se adivina) cuántas columnas hay, basta con probar **todos los órdenes posibles**. Con *n* columnas hay *n*! (factorial: 1·2·3·…·*n*).
Para reconocer el orden correcto hace falta un juez automático. Usamos los **bigramas**, es decir, las parejas de letras consecutivas: en español `ES`, `DE`, `EN`, `EL` son muy frecuentes, mientras que `QX` o `ZK` no existen.
Hemos contado los bigramas del *Quijote* (casi 1,7 millones de letras, sin acentos y con la Ñ como N; texto de Cervantes, dominio público, del Proyecto Gutenberg): a cada candidato le damos una puntuación sumando el logaritmo de la probabilidad de cada pareja (con un +1 en cada pareja, para que una pareja que nunca se ha visto no lo ponga todo a cero). Cuanto más alta la puntuación, más «suena» a español.
"""),
    code(f'''
import math

# Recuento de parejas de letras en el Quijote (M. de Cervantes, 1605 y 1615), texto del Proyecto Gutenberg n.º 2000.
BIGRAMAS = {BIGRAM_LITERAL}
TOTAL = {BIGRAM_TOTAL}

def puntuacion(texto):
    """Parecido al español: cuanto mayor (menos negativo) es el número, más se parece el texto."""
    # por cada pareja de letras vecinas: probabilidad = (veces vista + 1) / (total + 676).
    # El +1 evita una probabilidad nula para las parejas nunca vistas. El logaritmo convierte
    # el producto de muchas probabilidades en una suma, que el ordenador maneja sin redondear a cero
    return sum(math.log((BIGRAMAS.get(texto[i:i + 2], 0) + 1) / (TOTAL + 676))
               for i in range(len(texto) - 1))

for prueba in ["LAESTACIONDERADIO", "ALDEOAIERTCNIOSDA", "QXZKWJVBNMPLTRSXQZKJW"]:
    print(f"{{prueba:24}} {{puntuacion(prueba):8.1f}}")
'''),
    md("""
Ahora un mensaje interceptado que **no es** el del artículo: es nuestro, la clave tiene seis letras, así que los órdenes posibles son 6! = 720. Probémoslos todos y quedémonos con los cinco mejores.
"""),
    code('''
from itertools import permutations

interceptado = cifrar("La estación de radio repite el mensaje cada noche antes del alba", "PLUMAS")
print(interceptado, len(interceptado), "letras")

candidatos = []
# permutations(range(6)) genera las 720 maneras de ordenar las columnas 0..5
for orden in permutations(range(6)):
    texto = descifrar_con_orden(interceptado, list(orden))
    candidatos.append((puntuacion(texto), orden, texto))
candidatos.sort(reverse=True)    # de la puntuación más alta a la más baja: el primero es el orden más «español»

print(len(candidatos), "órdenes probados")
for p, orden, texto in candidatos[:5]:
    print(f"{p:8.1f}  {orden}  {texto}")
'''),
    md("""
El primero de la clasificación es el mensaje correcto, y se lee enseguida. Los demás candidatos son casi español: están todas las letras, pero las sílabas quedan cortadas.

Con 6 columnas funciona. ¿Y con 8, 10, 15?
"""),
    code('''
from math import factorial

for n in (5, 6, 8, 10, 12, 15, 20):
    print(f"{n:2} columnas: {factorial(n):>27,} órdenes".replace(",", "."))

# ¿Cuánto tardaría este ordenador? Midamos la velocidad con los 720 órdenes de antes.
import time
inicio = time.perf_counter()
for orden in permutations(range(6)):
    puntuacion(descifrar_con_orden(interceptado, list(orden)))
por_segundo = 720 / (time.perf_counter() - inicio)
print(f"\\nUnos {por_segundo:,.0f} candidatos por segundo.".replace(",", "."))
años = round(factorial(15) / por_segundo / 3600 / 24 / 365)
print(f"15 columnas: unos {años:,} {'año' if años == 1 else 'años'} de cálculo.".replace(",", "."))
'''),
    md("""
Con 10 columnas ya son 3,6 millones de órdenes; con 15, más de un billón (un millón de millones). La fuerza bruta se acaba.

Pero hay otro camino, el que seguían a mano los criptoanalistas con papel y tijeras: **ir arreglando las columnas poco a poco**, quedándose con cada movimiento que mejore el texto.
El programa hace lo mismo: parte de un orden al azar, intercambia dos columnas, **se queda con el intercambio solo si la puntuación sube**, y repite hasta que ningún intercambio mejora (se llama *escalada de colina*, en inglés *hill climbing*).
Puede quedarse atascado en un orden «casi bueno»; por eso se vuelve a lanzar desde puntos de partida al azar (los *reinicios*). La semilla fija del generador aleatorio hace que el resultado sea reproducible.

El mensaje de abajo tiene unas 200 letras y una clave de 9: 9! = 362 880 órdenes, pero probaremos solo unas decenas de miles.
"""),
    code('''
import random

mensaje_largo = cifrar(original, "CUADERNOS")
n = 9

def escalar(cifrado, n, azar):
    """Una escalada: intercambia dos columnas y se queda con el cambio si la puntuación mejora."""
    orden = list(range(n))
    azar.shuffle(orden)    # partimos de un orden al azar: cada «reinicio» arranca de un punto distinto
    mejor = puntuacion(descifrar_con_orden(cifrado, orden))
    mejorado = True
    # repetimos las rondas de intercambios mientras al menos uno mejore la puntuación (si no, hemos llegado a la cima)
    while mejorado:
        mejorado = False
        for i in range(n):
            for j in range(i + 1, n):
                orden[i], orden[j] = orden[j], orden[i]    # intercambia las columnas i y j
                p = puntuacion(descifrar_con_orden(cifrado, orden))
                if p > mejor:
                    mejor, mejorado = p, True
                else:
                    orden[i], orden[j] = orden[j], orden[i]  # deshace el intercambio
    return mejor, orden

azar = random.Random(42)  # semilla fija: mismo resultado en cada ejecución
# La escalada puede detenerse en una «colina» baja (un máximo local): por eso la repetimos 60 veces
# desde puntos de partida al azar (reinicios) y nos quedamos con el mejor resultado
mejor_absoluto = (float("-inf"), None)
for reinicio in range(1, 61):
    p, orden = escalar(mensaje_largo, n, azar)
    if p > mejor_absoluto[0]:
        mejor_absoluto = (p, orden)
        print(f"reinicio {reinicio:2}: puntuación {p:8.1f}  {descifrar_con_orden(mensaje_largo, orden)[:60]}...")

p, orden = mejor_absoluto
print()
print(descifrar_con_orden(mensaje_largo, orden))
print("¿Orden correcto?", orden == orden_clave("CUADERNOS"))
'''),
    md("""
Algunas escaladas terminan en un orden que solo tiene sentido a medias (el texto es correcto pero «girado», con columnas mal colocadas); otras llegan a la cima. Por eso hacen falta los reinicios: entre muchos intentos baratos, alguno lo consigue.

El método no sabe español: solo conoce parejas de letras. Basta, si el mensaje es lo bastante largo. Con mensajes cortos el juez se equivoca, y con una **doble transposición** (se transpone dos veces, con dos claves) el problema se vuelve mucho más difícil.
"""),
    md("""
## 4. ¿Código o cifrado?

Hasta ahora hemos trabajado con **letras**. El telegrama Zimmermann no era así: estaba escrito en un **código**, un libro en el que a cada palabra (o frase) le corresponde un grupo de números.
Quien escribía buscaba la palabra en el libro y copiaba el número; quien recibía hacía lo contrario. Si el libro es secreto, los números parecen no tener ningún sentido.

Construyamos un mini libro **inventado** (sin relación alguna con los libros reales de la época): una columna para cifrar, otra para descifrar.
"""),
    code('''
import random

PALABRAS = ["STOP", "LLEGAN", "SALEN", "SOLDADOS", "BARCOS", "VIVERES", "FERROCARRIL", "PUENTE",
            "NORTE", "SUR", "HOY", "ALBA", "PUERTO", "CIUDAD", "ATAQUE", "CRUZAN",
            "CONFIRMAD", "ORDEN", "URGENTE", "SECRETO", "ESCUADRON", "MENSAJE"]

azar = random.Random(1917)
# sample saca números todos distintos (sin repetición): dos palabras nunca tendrán el mismo grupo
grupos = azar.sample(range(1000, 10000), len(PALABRAS))   # un grupo de 4 cifras por palabra
CODIGO = dict(zip(PALABRAS, grupos))                      # palabra -> grupo (para cifrar)
LIBRO_INVERSO = {g: p for p, g in CODIGO.items()}         # grupo -> palabra (para descifrar)

def codificar(frase):
    """Frase -> grupos de 4 cifras, uno por palabra."""
    return " ".join(str(CODIGO[palabra]) for palabra in frase.split())

def decodificar(texto):
    """Grupos de cifras -> frase, con el libro inverso."""
    return " ".join(LIBRO_INVERSO[int(g)] for g in texto.split())

senal = codificar("BARCOS LLEGAN PUERTO HOY STOP")
print(senal)
print(decodificar(senal))
'''),
    md("""
Un código tiene una gran ventaja: es corto y rápido de usar. Pero tiene dos puntos débiles:

- **nunca cambia**: la misma palabra es siempre el mismo grupo, así que cuantos más mensajes se interceptan, más se aprende;
- **no contiene todas las palabras**: un nombre que falta se escribe por trozos, letra a letra (o sílaba a sílaba), con grupos especiales.

El segundo punto es justo lo que pasó en el telegrama: en el libro de códigos usado para el tramo hacia México faltaba la palabra *Arizona*, y se escribió con cuatro grupos, uno por cada trozo del nombre (*Texas*, en cambio, necesitó dos).
Hagámoslo también nosotros, con una pequeña tabla de sílabas inventada.
"""),
    code('''
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
azar = random.Random(7)
# sample saca números todos distintos: así ningún número del libro vale para dos trozos distintos
sueltas = azar.sample(range(100, 1000), 26)                    # un número de 3 cifras por letra suelta
parejas = azar.sample(range(10000, 100000), 26 * 26)           # un número de 5 cifras por pareja de letras
SILABAS = dict(zip(LETRAS, sueltas))                           # letra suelta -> número
SILABAS.update(zip([a + b for a in LETRAS for b in LETRAS], parejas))   # pareja de letras -> número
INVERSO = {g: s for s, g in SILABAS.items()}    # diccionario al revés: número -> trozo de nombre

def trocear(nombre):
    """Parte el nombre en parejas de letras; la letra que sobre se queda sola."""
    nombre = normalizar(nombre)
    # range(0, len, 2) avanza de dos en dos: nombre[i:i + 2] es la pareja que empieza en i
    return [nombre[i:i + 2] for i in range(0, len(nombre), 2)]

def escribir_por_trozos(nombre):
    """Nombre -> lista de números del libro, uno por trozo de 1-2 letras."""
    return [SILABAS[p] for p in trocear(nombre)]

trozos = escribir_por_trozos("Cartagena")
print(trocear("Cartagena"), "->", trozos)
print("Reconstruido:", "".join(INVERSO[g] for g in trozos))
'''),
    md("""
Ahora el nombre cuesta cinco grupos, y esos grupos son raros: quien intercepta los mensajes los nota enseguida, porque aparecen donde normalmente habría una palabra «normal».

### Cómo adivinar el significado de un grupo

Un código se rompe como un rompecabezas: con las **frecuencias** y el **contexto**. Simulemos 30 mensajes cortos interceptados, escritos con una estructura fija (sujeto, acción, lugar, momento y, al final, STOP). No conocemos el libro: solo vemos los números.
"""),
    code('''
azar = random.Random(30)
sujetos = ["SOLDADOS", "BARCOS", "VIVERES", "ESCUADRON"]
acciones = ["LLEGAN", "SALEN", "CRUZAN"]
lugares = ["PUERTO", "CIUDAD", "PUENTE", "FERROCARRIL"]
momentos = ["HOY", "ALBA"]

mensajes = []
for _ in range(30):
    frase = [azar.choice(sujetos), azar.choice(acciones), azar.choice(lugares), azar.choice(momentos), "STOP"]
    mensajes.append(codificar(" ".join(frase)).split())       # lista de grupos

for m in mensajes[:5]:
    print(" ".join(map(str, m)))
print("...")
'''),
    code('''
# un solo Counter sobre todos los grupos de todos los mensajes (dos «for» anidados: primero los mensajes, luego los grupos)
todos = Counter(g for m in mensajes for g in m)
print("Grupos más frecuentes:")
for grupo, veces in todos.most_common(5):
    print(f"  {grupo}: {veces} veces")

al_final = Counter(m[-1] for m in mensajes)    # m[-1] es el último elemento de la lista
print("\\nÚltimo grupo de cada mensaje:", dict(al_final))
print("Primer grupo:", Counter(m[0] for m in mensajes).most_common(4))
'''),
    md("""
Un solo grupo aparece 30 veces, exactamente una vez por mensaje, y siempre **al final**: es un signo de puntuación, casi seguro STOP.
Del mismo modo, los cuatro grupos que abren los mensajes son los sujetos, y los que los siguen son los verbos. Cuantos más mensajes llegan, más se reconstruye el libro.
Comprobemos si nuestra hipótesis es correcta (nosotros, aquí, sí tenemos el libro).
"""),
    code('''
hipotesis = al_final.most_common(1)[0][0]
print("Hipótesis: el grupo", hipotesis, "es", LIBRO_INVERSO[int(hipotesis)])
'''),
    md("""
Esta es la diferencia de fondo:

| | Código | Cifrado |
|---|---|---|
| Qué sustituye | palabras enteras, por grupos de números | letras, o una mezcla de letras |
| Hace falta | un libro (el «diccionario» secreto) | una regla y una clave |
| Se rompe con | las frecuencias de los grupos y el contexto, para reconstruir el libro | las frecuencias de las letras, los bigramas, pruebas con la clave |
| Punto débil | mucho tráfico = libro descubierto; palabras que faltan y se escriben por trozos | claves cortas o mensajes largos |

En la historia real los dos sistemas se encuentran: un código se puede reforzar añadiendo después una clave secreta a los números, y un texto transpuesto puede pasar por una segunda vuelta de cifrado.
"""),
    md(f"""
## Para seguir

- La historia completa del telegrama, la transposición por columnas y el enigma están en el **[artículo de la parte 6]({ART})**.
- Para repasar: la **[parte 1]({ART1})** (César y el análisis de frecuencias, con [su cuaderno]({NB1})) y la **[parte 5]({ART5})**.
- En la parte 7 llega Enigma.
- Todos los episodios de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Las frecuencias de las letras son valores aproximados (tabla del español de Wikipedia); los bigramas están contados sobre el* Quijote *de Cervantes (Proyecto Gutenberg n.º 2000). Los libros de código de este cuaderno son inventados.*
"""),
]


def execute(cells):
    """Run the code cells in one namespace; store stdout and matplotlib figures as notebook outputs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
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
        for num in plt.get_fignums():
            fig = plt.figure(num)
            png = io.BytesIO()
            fig.savefig(png, format="png", dpi=80)
            outs.append({"data": {"image/png": base64.b64encode(png.getvalue()).decode(),
                                  "text/plain": ["<Figure size 800x560 with 3 Axes>"]},
                         "metadata": {}, "output_type": "display_data"})
        plt.close("all")
        cell["outputs"] = outs
    return ns


nb = notebook(cells)
ns = execute(cells)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
