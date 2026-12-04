"""Build and execute the Spanish notebook for 'Criptografia, parte 3' (cifrado de Vigenere).

Usage: python tools/build_vigenere_es.py [repo-root]
The builder runs every code cell itself (no Jupyter needed) and stores the outputs in the .ipynb.
Bigrams: tools/spanish_bigrams.json (Don Quijote, Gutenberg #2000).
"""
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/03-cifrado-de-vigenere-python.ipynb"
BIGRAMS = json.loads((ROOT / "tools/spanish_bigrams.json").read_text(encoding="utf-8"))
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART3 = f"https://coinback.page/es/blog/edu/criptografia-parte-3/?{UTM}"
ART4 = f"https://coinback.page/es/blog/edu/criptografia-parte-4/?{UTM}"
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

# relato breve inventado para este laboratorio (unas 1200 letras)
TEXTO_LARGO = (
    "Todas las mañanas, antes de que el sol asomara por encima de los tejados del pueblo, Rafael bajaba al puerto "
    "con su vieja bicicleta y su abrigo de lana. La lonja abría temprano: los pescadores descargaban las cajas "
    "todavía mojadas, las gaviotas daban vueltas sobre los barcos y en el aire había olor a sal y a café. Rafael "
    "compraba siempre lo mismo, tres lenguados y unos calamares, pero se detenía con gusto a charlar con todo el "
    "mundo. Sabía quién había tenido buena pesca y quién había vuelto con las redes vacías, y sabía también que "
    "el viento que viene del norte, en otoño, trae los días más cortos y las noches más frías. Después de la "
    "lonja pasaba por la panadería, donde el panadero le guardaba siempre una barra todavía caliente, y luego "
    "volvía a casa por el camino que bordea el viejo faro. Desde arriba, desde la ventana de la cocina, miraba "
    "cómo el mar cambiaba de color: primero gris, después verde y al final azul claro, como el cielo después de "
    "una tormenta. Preparaba la comida sin prisa, porque por la tarde vendrían los nietos y la casa, que durante "
    "toda la semana estaba en silencio, se llenaría de voces, de juegos y de risas. Cuando el sol empezaba a "
    "ponerse, Rafael encendía la lámpara de la mesa, abría el cuaderno en el que desde hacía tiempo escribía sus "
    "recuerdos y contaba el día como si se lo explicara a un viejo amigo que vive lejos. No había ninguna prisa "
    "por acabar, y nadie lo esperaba: las palabras llegaban solas, una tras otra, como las olas que desde siempre "
    "llegan a la playa."
)

cells = [
    md(f"""
# Cuando César ya no basta: el laboratorio del cifrado de Vigenère

Este es el laboratorio de la **[parte 3 de la serie sobre criptografía]({ART3})** de CoinBack Edu.
En el artículo están la historia de Alberti, Bellaso y Vigenère, la tabla y dos enigmas para resolver con lápiz y papel: **resuélvelos primero allí**, aquí no están sus soluciones.
En este cuaderno el trabajo lo hace el ordenador, con ejemplos nuevos: otras claves, otros mensajes.

Un pequeño mapa de términos (los verás definidos poco a poco):

- **texto en claro**: el mensaje antes de cifrarlo; **texto cifrado**: después;
- **clave**: la palabra que decide *cuánto* se desplaza cada letra (en César era un solo número, aquí es una palabra);
- **frecuencia**: cuántas veces, de cada cien letras, aparece una letra concreta.

Haremos cinco cosas:

1. cifrar y descifrar con una palabra clave, con la misma cuenta que se hace en la tabla;
2. imprimir la **tabla de Vigenère** y comprobar que da los mismos resultados que la cuenta;
3. ver con un gráfico **por qué contar letras ya no funciona**;
4. probar **todas** las claves cortas, y contar por qué con una clave larga no se puede;
5. vislumbrar el truco que usará la parte 4: una clave de 4 letras hace **cuatro cifrados de César mezclados**.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no rompes nada.
"""),
    md("""
## 0. Las herramientas: letras como números

Para que el ordenador haga las cuentas, cada letra se convierte en un número: A = 0, B = 1, … Z = 25. Cifrar es **sumar** al número de la letra el número de la letra de la clave; si se pasa de 25, se vuelve a empezar desde 0 (se dice «módulo 26»). Descifrar es **restar**.

El mensaje se «limpia» siempre igual: todo en mayúsculas, sin tildes, espacios ni signos de puntuación, y con la Ñ escrita como N. De eso se encarga `normalizar`.
"""),
    code('''
import unicodedata

def normalizar(texto):
    """Texto cualquiera -> solo letras A-Z mayúsculas, sin tildes, espacios ni puntuación (la Ñ pasa a N)."""
    # NFD separa la letra de su tilde ("é" se convierte en "e" + tilde, "ñ" en "n" + virgulilla)...
    descompuesto = unicodedata.normalize("NFD", texto)
    # ...así, al quedarnos solo con las letras entre A y Z, la tilde desaparece junto con espacios y puntuación
    return "".join(c for c in descompuesto.upper() if "A" <= c <= "Z")

ORD_A = ord("A")  # en Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90
LETRAS = 26       # las letras del alfabeto que usamos: de la A a la Z

def letra_a_numero(letra):
    """Letra -> número: A = 0, B = 1, ... Z = 25."""
    return ord(letra) - ORD_A

def numero_a_letra(numero):
    """Número -> letra: 0 = A, 1 = B, ... El % 26 hace volver a empezar por la A después de la Z."""
    return chr(numero % LETRAS + ORD_A)

print(normalizar("¡Hola, está lloviendo en España!"))
print(letra_a_numero("D"), numero_a_letra(3))
'''),
    md("""
### La cuenta, paso a paso

Python conoce las letras como códigos numéricos (Unicode): `ord("A")` vale 65, `ord("B")` vale 66 y así hasta `ord("Z")` = 90. Nosotros queremos A = 0, así que restamos `ORD_A`. Para volver de número a letra, se vuelve a sumar `ORD_A`.
El `% 26` («resto de dividir entre 26») hace que después de la Z se vuelva a empezar por la A.
Probemos los casos extremos: A + A (no se desplaza nada), Z + Z (se pasa de 25 y tiene que «dar la vuelta»), y las restas, incluida una que baja de cero. En Python el `%` siempre da un resultado de 0 a 25, incluso con un número negativo.
"""),
    code('''
for x, y in [("A", "A"), ("Z", "Z")]:
    n = letra_a_numero(x) + letra_a_numero(y)
    print(f"{x} + {y}:  {letra_a_numero(x)} + {letra_a_numero(y)} = {n},  {n} % 26 = {n % LETRAS}  ->  {numero_a_letra(n)}")

for x, y in [("A", "A"), ("Z", "Z"), ("A", "Z")]:
    n = letra_a_numero(x) - letra_a_numero(y)
    print(f"{x} - {y}:  {letra_a_numero(x)} - {letra_a_numero(y)} = {n},  {n} % 26 = {n % LETRAS}  ->  {numero_a_letra(n)}")
'''),
    md("""
## 1. Cifrar y descifrar con una palabra clave

El cifrado de Vigenère es un César en el que el desplazamiento **cambia en cada letra**: la palabra clave se escribe debajo del mensaje, repetida las veces que haga falta, y cada letra del mensaje se desplaza lo que vale la letra de la clave que tiene debajo (A = 0 puestos, B = 1 puesto, C = 2 puestos, …).

- `repetir_clave` alarga la clave hasta la longitud del mensaje;
- `cifrar` suma letra a letra; `descifrar` resta.
"""),
    code('''
def repetir_clave(clave, n):
    """Clave corta -> clave de n letras, repitiéndola (FARO se convierte en FAROFAROFARO...)."""
    # se copia la clave las veces necesarias para cubrir n letras y se corta lo que sobra con [:n]
    return (clave * (n // len(clave) + 1))[:n]

def cifrar(texto, clave):
    """Cifra con Vigenère: cada letra se desplaza lo que vale la letra de la clave que tiene debajo."""
    larga = repetir_clave(clave, len(texto))
    # zip(texto, larga) empareja las letras en la misma posición: (texto[0], larga[0]), (texto[1], larga[1]), ...
    return "".join(numero_a_letra(letra_a_numero(t) + letra_a_numero(k)) for t, k in zip(texto, larga))

def descifrar(cifrado, clave):
    """Descifra con Vigenère: la operación inversa, es decir, se resta en lugar de sumar."""
    larga = repetir_clave(clave, len(cifrado))
    # el % 26 dentro de numero_a_letra también arregla los resultados negativos
    return "".join(numero_a_letra(letra_a_numero(c) - letra_a_numero(k)) for c, k in zip(cifrado, larga))

mensaje = normalizar("El tren sale a las siete desde la vía dos")
clave = "FARO"
cifrado = cifrar(mensaje, clave)

# imprimimos los tres textos uno debajo de otro, en grupos de 20 letras, para ver qué clave cae bajo qué letra
larga = repetir_clave(clave, len(mensaje))
for i in range(0, len(mensaje), 20):
    print("En claro:", mensaje[i:i + 20])
    print("Clave:   ", larga[i:i + 20])
    print("Cifrado: ", cifrado[i:i + 20])
    print()

print("Descifrado:", descifrar(cifrado, clave))
print("¿Vuelve al mensaje?", descifrar(cifrado, clave) == mensaje)
'''),
    md("""
**Un caso especial.** Si la clave tiene **una sola letra**, cada letra se desplaza siempre lo mismo: es exactamente el cifrado de César. El Vigenère es, pues, un César «con varias marchas».
Con la clave `D` (D = 3) obtenemos el César con desplazamiento 3; con la clave `A` (A = 0) no cambia nada.
"""),
    code('''
print(cifrar("HOLAMUNDO", "D"))   # César con desplazamiento 3: cada letra avanza 3 puestos
print(cifrar("HOLAMUNDO", "A"))   # A = 0 puestos: el texto se queda igual
print(cifrar("HOLAMUNDO", "DA"))  # dos letras: se desplaza 3, luego 0, luego 3, luego 0...
'''),
    md("""
## 2. La tabla de Vigenère, impresa por el ordenador

En el artículo la tabla es una herramienta que se puede tocar. Aquí la **construimos**: la fila de la letra de clave `K` es el alfabeto que empieza por `K`. Se cifra buscando la letra en claro en la columna de arriba, la letra de la clave en la fila de la izquierda, y leyendo el cruce.

La construimos con la cuenta de antes: en la fila `K` y la columna `T` está la letra `T + K`. Después comprobamos, en **todas** las 26 × 26 = 676 casillas, que leer la tabla y hacer la suma dan el mismo resultado.
"""),
    code('''
ALFABETO = "".join(numero_a_letra(n) for n in range(LETRAS))   # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# una fila por cada letra de clave: la fila K contiene, en orden, T + K para cada letra T del alfabeto
tabla = {k: "".join(numero_a_letra(letra_a_numero(t) + letra_a_numero(k)) for t in ALFABETO) for k in ALFABETO}

print("    " + " ".join(ALFABETO))          # la cabecera: las letras en claro, en columna
for k in ALFABETO:
    print(f"{k}   " + " ".join(tabla[k]))   # a la izquierda la letra de la clave, luego su fila

# comprobación: la casilla (fila k, columna t) es siempre igual al resultado de cifrar(t, k)
todo_igual = all(tabla[k][letra_a_numero(t)] == cifrar(t, k) for k in ALFABETO for t in ALFABETO)
print("\\n¿La tabla y la cuenta dan siempre el mismo resultado?", todo_igual)
'''),
    md("""
Algo que notar: cada fila es un cifrado de César (el alfabeto desplazado), y cada letra aparece **una sola vez** en cada fila y en cada columna. Por eso la letra en claro no se «pierde»: conociendo la letra de la clave, se vuelve a encontrar en su fila.
"""),
    md("""
## 3. Por qué contar letras ya no funciona

Con César, la letra más frecuente del texto cifrado es aquella en la que se ha convertido la letra más frecuente de la lengua (en español, la **E** o la **A**): basta con contar, y es el método de al-Kindi. Veámoslo en un texto real, luego ciframos el mismo texto con Vigenère y comparamos.

El texto es un relato breve **escrito para este laboratorio** (unas 1200 letras). Calculamos la frecuencia de cada letra, en porcentaje.
"""),
    code('''
from collections import Counter
import matplotlib.pyplot as plt

TEXTO = normalizar("""@@TEXTO@@""")
print(len(TEXTO), "letras")

def frecuencias(texto):
    """Para cada letra A-Z, el porcentaje de veces que aparece en el texto."""
    # Counter cuenta cuántas veces aparece cada letra; .get(l, 0) da 0 para las letras que no aparecen nunca
    conteo = Counter(texto)
    return [100 * conteo.get(l, 0) / len(texto) for l in ALFABETO]

def letra_mas_frecuente(texto):
    """La letra que aparece más veces y su porcentaje."""
    f = frecuencias(texto)
    # max con key=... busca el índice del porcentaje más alto; luego se pasa del índice a la letra
    i = max(range(LETRAS), key=lambda n: f[n])
    return ALFABETO[i], f[i]

cesar = cifrar(TEXTO, "K")            # clave de una sola letra: es un César (K = 10 puestos)
vigenere = cifrar(TEXTO, "VELERO")    # clave de 6 letras: Vigenère de verdad

for nombre, texto in [("en claro", TEXTO), ("César (K)", cesar), ("Vigenère (VELERO)", vigenere)]:
    letra, porcentaje = letra_mas_frecuente(texto)
    print(f"{nombre:20} letra más frecuente: {letra}  {porcentaje:.1f}%")
print(f"Si todas las letras fueran iguales serían {100 / LETRAS:.1f}% cada una.")
'''),
    code('''
fig, ejes = plt.subplots(3, 1, figsize=(10, 7), sharey=True)   # tres gráficos uno encima de otro, con la misma escala vertical
for eje, (titulo, texto) in zip(ejes, [("Texto en claro", TEXTO),
                                       ("Cifrado con César (clave K)", cesar),
                                       ("Cifrado con Vigenère (clave VELERO)", vigenere)]):
    f = frecuencias(texto)
    maximo = max(f)
    # las barras más altas en oro, las demás en gris: así se ve dónde están los picos
    eje.bar(list(ALFABETO), f, color=["#c9a227" if v == maximo else "#999" for v in f])
    eje.set_title(titulo, fontsize=10)
    eje.set_ylabel("%")
plt.tight_layout()
plt.show()
'''),
    md("""
En el primer gráfico hay picos nítidos (las vocales, la **E**, la **A**…) y letras casi ausentes. Con César el dibujo es **idéntico pero desplazado**: los picos son los mismos, en otras posiciones. Con Vigenère los picos se **aplanan**, porque la misma letra en claro acaba, según la posición, en letras distintas.

Contar solo funciona si cada letra cifrada depende de **un único** desplazamiento. Lo ponemos a prueba en la sección siguiente.
"""),
    md(f"""
## 4. Probar todas las claves

Si la clave es corta, un ordenador puede **probar todas las claves**. Para reconocer qué intento da un texto en español usamos los **bigramas**: los pares de letras consecutivas. En español `UE`, `EN`, `DE` son frecuentísimos, `QX` no existe.
Hemos contado los bigramas del *Quijote* (más de un millón de letras; solo se cuentan los pares dentro de una palabra). A cada texto le damos una puntuación sumando el logaritmo de la probabilidad de cada par (con un +1 en cada par, para que los pares nunca vistos no lo pongan todo a cero).
Cuanto más alta es la puntuación (menos negativa), más «suena» a español el texto. Dividimos por el número de pares: así se pueden comparar textos de longitud distinta.
"""),
    code('''
import math

# Recuento de pares de letras en el Quijote (M. de Cervantes, 1605 y 1615), unos 1,27 millones de pares.
BIGRAMAS = @@BIGRAMAS@@
TOTAL = @@TOTAL@@
PARES_POSIBLES = LETRAS * LETRAS   # 26 x 26 = 676 pares de letras posibles

def puntuacion(texto):
    """Cuánto se parece el texto al español: cuanto más alto el número (menos negativo), más se parece."""
    # para cada par de letras vecinas: probabilidad = (veces vistas + 1) / (total + 676).
    # El +1 evita probabilidades cero en los pares nunca vistos. El logaritmo convierte
    # el producto de muchas probabilidades en una suma, que el ordenador maneja sin redondear a cero
    suma_log = sum(math.log((BIGRAMAS.get(texto[i:i + 2], 0) + 1) / (TOTAL + PARES_POSIBLES))
                   for i in range(len(texto) - 1))
    return suma_log / (len(texto) - 1)    # media por par

for prueba in ["ELTRENSALEALASSIETE", "LRSLEENATAESEIALETS", "QXZKWJVBNMPLTRSXYZK"]:
    print(f"{prueba:21} {puntuacion(prueba):6.2f}")
'''),
    md("""
El primero es una frase en español, el segundo tiene las **mismas letras** mezcladas y ya tiene una puntuación más baja, el tercero es al azar y tiene una puntuación mucho más baja.

**Primera prueba: César contra Vigenère.** Con César las claves posibles son solo 26 (una por letra): las probamos todas y nos quedamos con la que da la mejor puntuación. Lo hacemos con los dos textos cifrados de la sección 3, el de César (clave `K`) y el de Vigenère (clave `VELERO`), aplicando **una sola** letra de clave a todo el texto.
"""),
    code('''
def romper_cesar(cifrado):
    """Prueba las 26 letras de clave en todo el texto: devuelve (puntuación, letra, texto) del mejor intento."""
    # para cada letra del alfabeto desciframos todo el texto con esa sola letra y calculamos la puntuación;
    # max elige la tupla con el primer elemento (la puntuación) más alto
    return max((puntuacion(descifrar(cifrado, k)), k, descifrar(cifrado, k)) for k in ALFABETO)

for nombre, texto in [("César (K)", cesar), ("Vigenère (VELERO)", vigenere)]:
    p, k, leido = romper_cesar(texto)
    print(f"{nombre:20} mejor: {k}  puntuación {p:.2f}  {leido[:45]}...")
'''),
    md("""
Con César el método encuentra la clave `K` y el texto se lee, con una puntuación de español de verdad. Con Vigenère la **mejor** de las 26 letras da letras sin sentido y una puntuación mucho más baja: ninguna letra sola puede descifrar un texto en el que el desplazamiento cambia en cada posición.
Por eso el cifrado resistió unos tres siglos.

**Segunda prueba: todas las claves de 3 letras.** Ahora un mensaje nuevo, cifrado con una clave de **3 letras** que «olvidamos»: de aquí en adelante la variable `interceptado` es todo lo que ve quien espía.
`itertools.product(ALFABETO, repeat=3)` produce, una tras otra, **todas** las combinaciones de tres letras (AAA, AAB, AAC, … ZZZ).
"""),
    code('''
from itertools import product

interceptado = cifrar(normalizar("Mañana llevo el pan al viejo molino junto al río antes de que llegue la lluvia"), "SOL")
print("Interceptado:", interceptado, len(interceptado), "letras")

def probar_todas_las_claves(cifrado, longitud):
    """Prueba cada clave de esa longitud: devuelve la lista (puntuación, clave), de mejor a peor."""
    resultados = []
    # product(ALFABETO, repeat=longitud) da todas las secuencias de esa longitud; "".join las convierte en palabras
    for letras_clave in product(ALFABETO, repeat=longitud):
        clave_prueba = "".join(letras_clave)
        resultados.append((puntuacion(descifrar(cifrado, clave_prueba)), clave_prueba))
    # las tuplas se ordenan por el primer elemento (la puntuación); reverse=True pone la más alta arriba
    return sorted(resultados, reverse=True)

clasificacion = probar_todas_las_claves(interceptado, 3)
print(len(clasificacion), "claves probadas (26 x 26 x 26)")
print(f"{'clave':>7} {'puntuación':>11}  principio del texto descifrado")
for p, k in clasificacion[:5]:
    print(f"{k:>7} {p:11.2f}  {descifrar(interceptado, k)[:40]}")
'''),
    md("""
En lo más alto hay una puntuación claramente más alta que las demás, y el texto descifrado **se lee**: la clave está encontrada, sin saber nada de ella.

**¿Y con una clave más larga?** Cada letra más multiplica por 26 el número de claves. Contemos, y estimemos cuánto tardaría si el ordenador probara **mil millones de claves por segundo** (una hipótesis generosa: cada prueba exige también descifrar y puntuar).
"""),
    code('''
PRUEBAS_POR_SEGUNDO = 1_000_000_000   # hipótesis: mil millones de claves por segundo
SEGUNDOS_EN_UN_ANO = 60 * 60 * 24 * 365

print(f"{'letras':>7} {'claves posibles':>28}  tiempo a mil millones de pruebas por segundo")
for n in [2, 3, 4, 6, 8, 10, 12, 16, 20]:
    claves = LETRAS ** n    # para cada puesto, 26 opciones independientes
    segundos = claves / PRUEBAS_POR_SEGUNDO
    if segundos < 1:
        tiempo = "menos de un segundo"
    elif segundos < 3600:
        tiempo = f"{segundos / 60:.1f} minutos".replace(".", ",")
    elif segundos < 3600 * 24:
        tiempo = f"{segundos / 3600:.1f} horas".replace(".", ",")
    elif segundos < SEGUNDOS_EN_UN_ANO:
        tiempo = f"{segundos / 86400:.1f} días".replace(".", ",")
    else:
        tiempo = f"{segundos / SEGUNDOS_EN_UN_ANO:,.0f} años".replace(",", ".")   # punto como separador de miles, a la española
    print(f"{n:7} {claves:28,}".replace(",", ".") + f"  {tiempo}")
'''),
    md("""
Con 3 o 4 letras el ordenador acaba en un instante; con 8 letras hacen falta unos minutos, con 10 unos días, con 12 letras unos tres años, con 20 letras cientos de miles de millones de años, decenas de veces la edad del universo (unos 13.800 millones de años).
**Ojo:** esto no quiere decir que el Vigenère con clave larga sea seguro. La fuerza bruta es el método más ingenuo: en la **parte 4** veremos cómo se encuentra la longitud de la clave *sin* probarlas todas, y el cifrado cae igualmente.
"""),
    md("""
## 5. Una pista para la parte 4: cuatro Césares mezclados

Una clave de 4 letras usa la primera letra en las posiciones 1, 5, 9, 13… la segunda en las posiciones 2, 6, 10, 14… y así sucesivamente. Si **sabemos** que la clave mide 4, podemos ordenar el texto cifrado en **4 columnas**: en la primera columna ponemos las letras de las posiciones 1, 5, 9…, en la segunda las de las posiciones 2, 6, 10… Y en cada columna el desplazamiento es siempre el mismo: **es un cifrado de César**.

Aquí la clave es conocida; cómo se descubre la longitud cuando no lo es, lo vemos en la parte 4.
"""),
    code('''
CLAVE_5 = "MURO"    # una clave de 4 letras
LONGITUD = len(CLAVE_5)
cifrado_largo = cifrar(TEXTO, CLAVE_5)

def columnas(texto, cuantas):
    """Divide el texto en `cuantas` columnas: la primera tiene las letras 1, 1+cuantas, ..., la segunda 2, 2+cuantas, ..."""
    # texto[j::cuantas] empieza en la letra j y salta de `cuantas` en `cuantas`
    return [texto[j::cuantas] for j in range(cuantas)]

columnas_cifradas = columnas(cifrado_largo, LONGITUD)
columnas_claras = columnas(TEXTO, LONGITUD)

for j in range(LONGITUD):
    # ¿la columna j del cifrado es el César de la columna j del texto en claro con solo la letra de clave j?
    es_un_cesar = cifrar(columnas_claras[j], CLAVE_5[j]) == columnas_cifradas[j]
    print(f"columna {j + 1}: {columnas_cifradas[j][:30]}...   ¿es un César con la letra de clave {CLAVE_5[j]}? {es_un_cesar}")
'''),
    code('''
COLUMNAS_PRUEBA = 4    # cuántas columnas hacemos: aquí sabemos que la clave mide 4

columnas_prueba = columnas(cifrado_largo, COLUMNAS_PRUEBA)
fig, ejes = plt.subplots(2, 2, figsize=(10, 5), sharey=True)
for j, eje in enumerate(ejes.flat):    # .flat recorre las cuatro casillas del 2x2 una tras otra
    f = frecuencias(columnas_prueba[j])
    maximo = max(f)
    eje.bar(list(ALFABETO), f, color=["#c9a227" if v == maximo else "#999" for v in f])
    eje.set_title(f"columna {j + 1}", fontsize=10)
plt.tight_layout()
plt.show()

letra, porcentaje = letra_mas_frecuente(cifrado_largo)
print(f"En el texto cifrado entero la letra más frecuente es {letra} con {porcentaje:.1f}%.")
for j in range(COLUMNAS_PRUEBA):
    letra, porcentaje = letra_mas_frecuente(columnas_prueba[j])
    print(f"En la columna {j + 1}: {letra} con {porcentaje:.1f}%.")
'''),
    md("""
En el texto entero la distribución es plana, pero **columna por columna** los picos vuelven: cada columna tiene un solo desplazamiento, así que sus picos son los del español, solo que desplazados. Basta con partir el texto del modo correcto y cada uno de los cuatro trozos se rompe como un César.

**Pruébalo tú.** En la celda de arriba cambia `COLUMNAS_PRUEBA` de 4 a 3 (o a 5) y vuelve a ejecutarla: las columnas ya no coinciden con las vueltas de la clave y las barras vuelven a quedar bajas y uniformes. Queda una pregunta: si no sabemos la longitud de la clave, ¿cómo se descubre? De eso se ocupa la parte 4.
"""),
    md(f"""
## Para seguir

- La historia completa, la tabla y los dos enigmas están en el **[artículo de la parte 3]({ART3})**.
- En la **[parte 4]({ART4})** vemos cómo se rompe el Vigenère sin probar todas las claves.
- Para repasar César y el análisis de frecuencias: [el cuaderno de la parte 1]({NB1}).
- Todas las entregas de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. El relato y los mensajes de este cuaderno son inventados; los bigramas están contados sobre el* Quijote *de Miguel de Cervantes (1605 y 1615, Proyecto Gutenberg n.º 2000, dominio público).*
"""),
]

# los marcadores @@...@@ de los bloques de código se rellenan con los datos reales
for cell in cells:
    if cell["cell_type"] == "code":
        src = "".join(cell["source"])
        src = src.replace("@@TEXTO@@", TEXTO_LARGO).replace("@@BIGRAMAS@@", BIGRAM_LITERAL).replace("@@TOTAL@@", str(BIGRAM_TOTAL))
        cell["source"] = src.splitlines(keepends=True)


def run_cells(nb):
    ns = {"__name__": "__main__"}
    count = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        count += 1
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
        outs = []
        if buf.getvalue():
            outs.append({"output_type": "stream", "name": "stdout",
                         "text": buf.getvalue().splitlines(keepends=True)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=80)
            outs.append({"output_type": "display_data", "metadata": {},
                         "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        cell["outputs"], cell["execution_count"] = outs, count
        print(f"--- cell {count}")
        print(buf.getvalue())


nb = notebook(cells)
run_cells(nb)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
