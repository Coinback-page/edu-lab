"""Construye el cuaderno en español de 'Criptografía, parte 9' (esteganografía digital, bit menos significativo) para el repositorio edu-lab.

Uso: python tools/build_stego_digitale_es.py [raíz-del-repo] [--keep-outputs]

El cuaderno se escribe limpio (sin salidas). Después el constructor ejecuta una copia con nbconvert para comprobar
que cada celda y cada assert funcionan; con --keep-outputs la copia ejecutada (con salidas y gráficos) sustituye
al archivo limpio.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/09-esteganografia-digital-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-9/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"

# Comprobación, en el constructor, de la aritmética citada en el texto (el cuaderno la vuelve a comprobar al ejecutarse).
assert 1024 * 768 * 3 == 2_359_296 and 2_359_296 // 8 == 294_912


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


cells = [
    md(f"""
# Esteganografía digital en Python: ocultar bits en el bit menos significativo

Este es el laboratorio de la **[parte 9 de la serie sobre criptografía]({ART})** de CoinBack Edu.
En el artículo está la técnica explicada paso a paso, el rompecabezas para resolver a mano y una breve historia (de la tinta invisible al micropunto): **resuélvelo primero allí**, aquí no está su solución. En este cuaderno usamos otros datos y otras palabras.

En la parte 2 ya ocultamos un mensaje en los colores de una imagen. Aquí vamos más a fondo, en nueve pasos:

1. un **píxel es un número**;
2. un número escrito en **8 bits**, y cuánto pesa cada bit;
3. los **ocho planos de bits** de una imagen;
4. la **capacidad**: cuánto se puede ocultar en una imagen, con las cuentas;
5. dibujar una **palabra** en el último plano: el ataque visual;
6. ocultar un **texto repartido** con una clave;
7. el **recuento de pares de valores**, una prueba estadística sencilla;
8. **qué lo rompe**: redondeos, desenfoque, JPEG;
9. tres **ejercicios** para ti.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Ejecuta las celdas por orden. Puedes cambiar cualquier línea, no estropeas nada.
"""),
    md("""
## 1. Un píxel es un número

Una fotografía digital es una cuadrícula de cuadritos, los **píxeles**. En una imagen en blanco y negro (en tonos de gris) cada píxel es **un número de 0 a 255**: 0 es negro, 255 es blanco y en medio están los grises. En una imagen en color cada píxel tiene tres números, uno para el rojo, uno para el verde y uno para el azul (RGB).

Para tener algo que mirar, generamos un pequeño paisaje con un cielo, dos colinas y un sol. No es una foto de verdad: lo dibuja una fórmula, con algo de **grano** aleatorio, como el del sensor de una cámara. El generador aleatorio tiene una **semilla** (*seed*) fija, así que siempre obtienes el mismo paisaje.
"""),
    code('''
import numpy as np
import matplotlib.pyplot as plt

ANCHO, ALTO = 120, 80            # dimensiones del paisaje, en píxeles
SEMILLA_PAISAJE = 2024           # la semilla fija el "grano": misma semilla, misma imagen
SIGMA_GRANO = 2.0                # amplitud del grano (cuánto vale, en niveles de gris, la perturbación del sensor)
NEGRO, BLANCO = 0, 255           # los dos extremos de los tonos de gris
NIVEL_SOL = 250                  # gris claro del sol


# Paisaje: (ancho, alto, semilla, sigma) -> matriz numpy de números enteros 0..255 (uint8)
def paisaje(ancho, alto, semilla, sigma=SIGMA_GRANO):
    rng = np.random.default_rng(semilla)                   # generador aleatorio reproducible
    y, x = np.mgrid[0:alto, 0:ancho]                       # y = número de fila, x = número de columna, de cada píxel
    cielo = 200 - 90 * (y / alto)                          # el cielo se oscurece al bajar hacia el horizonte
    # la línea de las colinas: dos ondas seno sumadas (una lenta y otra más rápida)
    colinas = (alto * 0.6 + alto * 0.10 * np.sin(x / ancho * 2 * np.pi * 1.5)
               + alto * 0.06 * np.sin(x / ancho * 2 * np.pi * 4 + 1))
    tierra = 60 + 80 * (y - colinas) / alto                # la tierra se aclara al bajar
    img = np.where(y < colinas, cielo, tierra)             # por encima de la línea cielo, por debajo tierra
    sol = (x - 0.72 * ancho) ** 2 + (y - 0.25 * alto) ** 2 < (0.10 * alto) ** 2   # un círculo
    img = np.where(sol, NIVEL_SOL, img)
    img = img + rng.normal(0, sigma, img.shape)            # grano: ruido gaussiano de amplitud sigma
    # redondeamos a enteros y mantenemos los valores dentro de 0..255 (uint8 = entero de 8 bits sin signo)
    return np.clip(np.rint(img), NEGRO, BLANCO).astype(np.uint8)


img = paisaje(ANCHO, ALTO, SEMILLA_PAISAJE)
print("forma (filas, columnas):", img.shape, " tipo:", img.dtype)

plt.figure(figsize=(6, 4))
plt.imshow(img, cmap="gray", vmin=NEGRO, vmax=BLANCO)   # vmin/vmax: 0 = negro y 255 = blanco, sin estirar los contrastes
plt.title("El paisaje: una cuadrícula de números")
plt.axis("off")
plt.show()

# Una esquina de la cuadrícula: las 6 primeras filas y 10 columnas. Son números, y nada más.
print(img[:6, :10])   # [:6, :10] = de la fila 0 a la 5, de la columna 0 a la 9
'''),
    md("""
Eso es toda la imagen: **números**. Nada más. Cambiar un número en 1 (de 143 a 144, por ejemplo) cambia el gris de ese píxel en 1 parte de 255.
"""),
    md("""
## 2. Un número en 8 bits

El ordenador escribe cada número de 0 a 255 con **8 bits**, es decir, ocho cifras que valen 0 o 1. Cada posición tiene un **peso**, como en las cifras decimales (unidades, decenas, centenas) pero en potencias de 2: de izquierda a derecha **128, 64, 32, 16, 8, 4, 2, 1**. El número es la suma de los pesos de los bits que valen 1.

Ejemplo: `11001000` = 128 + 64 + 8 = **200**.

El último bit, el de la derecha, pesa 1: es el **bit menos significativo** (en inglés *least significant bit*, LSB). Cambiarlo mueve el número en 1, nunca más. Cambiar el primer bit (a la izquierda) lo mueve en 128.
"""),
    code('''
N_BITS = 8                                       # bits de cada número (un valor de 0 a 255)
# Los pesos: 1 << k significa "un 1 desplazado k lugares a la izquierda" = 2 elevado a k. Con k de 7 a 0 -> 128, 64, ... 1.
PESOS = [1 << k for k in range(N_BITS - 1, -1, -1)]
BIT_MENOS_SIGNIFICATIVO = 0                      # el plano/posición 0 es el último bit, el que pesa 1
print("pesos:", PESOS)


# En binario: número 0..255 -> cadena de 8 cifras 0/1
def en_binario(valor):
    return format(valor, "08b")                  # "08b" = binario, rellenado con ceros a la izquierda hasta 8 cifras


# Un bit: (número, posición) -> 0 o 1, donde la posición 0 es el último bit y la 7 el primero
def bit_de(valor, posicion):
    # >> desplaza los bits a la derecha "posicion" lugares; & 1 se queda solo con el último bit que queda
    return (valor >> posicion) & 1


# Los extremos y la pareja 200 / 201
for v in (0, 255, 200, 201):
    # zip empareja cada peso con su bit; sumando peso*bit se recupera el número
    reconstruido = sum(peso * bit for peso, bit in zip(PESOS, map(int, en_binario(v))))
    print(f"{v:3d} = {en_binario(v)}   (suma de los pesos de los bits que valen 1: {reconstruido})")
    assert reconstruido == v

assert en_binario(200) == "11001000" and en_binario(201) == "11001001"
# 200 y 201 se diferencian solo en el último bit: el gris cambia en 1 sobre 255, menos del 0,4 %
print("diferencia 200 -> 201:", 201 - 200, "sobre", BLANCO, f"= {100 * 1 / BLANCO:.2f} %")
print("último bit de 200:", bit_de(200, 0), "  de 201:", bit_de(201, 0))
print("primer bit de 200:", bit_de(200, 7), "  de 72:", bit_de(72, 7), "  (72 = 01001000 es 200 sin el bit de 128)")
'''),
    md("""
## 3. Los ocho planos de bits

Si de toda la imagen tomamos **solo el bit número 7** (el primero, el de 128) obtenemos una imagen nueva de solo 0 y 1: el **plano de bits 7**. Luego el plano 6, y así hasta el plano 0, que reúne los últimos bits de todos los píxeles.

Los planos altos llevan la forma de la imagen; el último lleva solo la perturbación más fina. Miremos los ocho.
"""),
    code('''
N_FILAS_REJILLA, N_COLUMNAS_REJILLA = 2, 4       # 8 planos en una rejilla de 2 x 4


# Plano de bits: (imagen, posición del bit) -> matriz de solo 0 y 1 con la misma forma
def plano(imagen, posicion):
    return (imagen >> posicion) & 1              # >> lleva el bit buscado al final, & 1 descarta todos los demás


fig, ejes = plt.subplots(N_FILAS_REJILLA, N_COLUMNAS_REJILLA, figsize=(11, 5))
# ejes.ravel() pone los 2x4 gráficos en fila; los planos van del 7 (el más importante) al 0
for eje, posicion in zip(ejes.ravel(), range(N_BITS - 1, -1, -1)):
    eje.imshow(plano(img, posicion), cmap="gray", vmin=0, vmax=1)
    eje.set_title(f"plano {posicion} (peso {1 << posicion})", fontsize=9)
    eje.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Arriba a la izquierda, el plano 7 ya muestra el paisaje (claro arriba, oscuro abajo). Cuanto más se baja, más se pierde la imagen. El último plano, el 0, parece **ruido**: puntos blancos y negros sin forma. Y es justo ahí donde ocultaremos los mensajes: si ese plano ya parece ruido, cambiarlo no deja huellas evidentes.
"""),
    md("""
## 4. Capacidad: cuánto se puede ocultar

Cada píxel (o cada color de un píxel) tiene un último bit que podemos usar. Por tanto la capacidad es fácil de calcular:

**bits disponibles = ancho × alto × canales × bits usados por canal**

Los **canales** son 1 para el gris y 3 para el color RGB. Dividiendo entre 8 se obtienen los **bytes**; un carácter de texto sencillo (una letra sin tilde) ocupa 1 byte. Las letras con tilde, en UTF-8, ocupan 2.
"""),
    code('''
BITS_POR_BYTE = 8
CANALES_GRIS, CANALES_RGB = 1, 3


# Capacidad: (ancho, alto, canales, bits usados por canal) -> número de bits que se pueden ocultar
def capacidad(ancho, alto, canales, bits_usados=1):
    return ancho * alto * canales * bits_usados


# La cuenta hecha a mano, para la imagen de 1024 x 768 en color que usan también Johnson y Jajodia en su artículo de 1998
bits_1024 = 1024 * 768 * 3
print(f"1024 x 768 = {1024 * 768:,} píxeles;  x 3 canales = {bits_1024:,} bits;  / 8 = {bits_1024 // BITS_POR_BYTE:,} bytes".replace(",", "."))
assert capacidad(1024, 768, CANALES_RGB) == 2_359_296
assert capacidad(1024, 768, CANALES_RGB) // BITS_POR_BYTE == 294_912

# La tabla para algunas dimensiones
DIMENSIONES = [(120, 80), (640, 480), (1024, 768), (1920, 1080)]
print()
print(f"{'dimensiones':>12} {'canales':>8} {'bits':>12} {'caracteres':>11}")
for ancho, alto in DIMENSIONES:
    for canales in (CANALES_GRIS, CANALES_RGB):
        bits = capacidad(ancho, alto, canales)
        # // es la división entera: cuántos bytes enteros caben en "bits" bits
        print(f"{ancho:>6} x {alto:<4} {canales:>8} {bits:>12,} {bits // BITS_POR_BYTE:>11,}".replace(",", "."))

# Usar 2 bits por canal duplica la capacidad, pero cambia los valores hasta en 3 (dos bits valen 2 y 1)
print()
print("1024 x 768 RGB, 1 bit por canal:", capacidad(1024, 768, CANALES_RGB, 1) // BITS_POR_BYTE, "bytes")
print("1024 x 768 RGB, 2 bits por canal:", capacidad(1024, 768, CANALES_RGB, 2) // BITS_POR_BYTE, "bytes (pero los valores cambian hasta en 3)")
'''),
    md("""
Una página de texto de unos 2000 caracteres cabe en una imagen pequeña; una imagen con 294 912 bytes disponibles contendría unas 147 de esas páginas. El precio es que **cada bit oculto cambia (quizá) un número**: si llenamos toda la capacidad cambiamos aproximadamente la mitad de los valores, y la estadística de la imagen cambia (lo veremos en el punto 7).
"""),
    md("""
## 5. Dibujar una palabra en el último plano

Primer experimento: en lugar de un texto, ocultamos un **dibujo**. Escribimos la palabra **FARO** como mapa de bits (una imagen de 0 y 1) y la colocamos, píxel a píxel, en el último bit de la imagen. Para dibujar las letras necesitamos una **tipografía de matriz 5×7**: cada letra es una cuadrícula de 5 columnas y 7 filas, `#` = bit 1, `.` = bit 0.

Para cambiar el último bit usaremos dos operaciones con bits:
- `valor & 0b11111110` **pone a cero** el último bit y deja intactos los otros siete (la *máscara*);
- `... | bit` **enciende** después el último bit si `bit` vale 1 (`|` es el OR).
"""),
    code('''
ESCALA = 3                                       # cada cuadrito de la letra se convierte en un bloque de 3 x 3 píxeles
ESPACIO_COLUMNAS = 1                             # columnas vacías entre una letra y otra (antes de la escala)
MASCARA_ALTOS = 0b11111110                       # conserva los siete bits altos y pone a cero el último
PALABRA = "FARO"                                 # la palabra que hay que dibujar

# La tipografía 5 x 7: una línea de texto por cada fila de la letra
FUENTE = {
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}


# Palabra en mapa de bits: (palabra, ancho, alto, escala) -> matriz 0/1 con la forma de la imagen, palabra en el centro
def palabra_en_mapa(palabra, ancho, alto, escala=ESCALA):
    filas_fuente = 7
    # para cada fila de la tipografía pegamos las filas de todas las letras, separadas por columnas vacías
    filas = []
    for r in range(filas_fuente):
        fila = ("." * ESPACIO_COLUMNAS).join(FUENTE[letra][r] for letra in palabra)
        filas.append([1 if c == "#" else 0 for c in fila])   # lista de 0/1: # pasa a 1, . pasa a 0
    pequena = np.array(filas, dtype=np.uint8)
    grande = np.kron(pequena, np.ones((escala, escala), dtype=np.uint8))   # kron amplía: cada bit se convierte en un bloque escala x escala
    mapa = np.zeros((alto, ancho), dtype=np.uint8)                          # fondo de ceros del tamaño de la imagen
    f0 = (alto - grande.shape[0]) // 2                                      # // = división entera: fila de partida para centrar
    c0 = (ancho - grande.shape[1]) // 2
    mapa[f0:f0 + grande.shape[0], c0:c0 + grande.shape[1]] = grande         # pega la palabra en el centro
    return mapa


# Escribe en el plano 0: (imagen, matriz de bits) -> imagen nueva con el último bit de cada píxel sustituido
def escribir_plano_0(imagen, bits):
    return (imagen & MASCARA_ALTOS) | bits       # & pone a cero el último bit, | coloca el nuevo


mapa_palabra = palabra_en_mapa(PALABRA, ANCHO, ALTO)
img_faro = escribir_plano_0(img, mapa_palabra)

# ¿Cuánto ha cambiado la imagen? Pasamos a int16 para poder restar sin "vueltas" por debajo de cero (uint8 no tiene signo)
diferencia = np.abs(img_faro.astype(np.int16) - img.astype(np.int16))
print("diferencia máxima:", diferencia.max(), "  píxeles cambiados:", int((diferencia > 0).sum()), "de", img.size)
assert diferencia.max() <= 1                    # un solo bit cambiado = como máximo 1 nivel de gris

fig, ejes = plt.subplots(1, 3, figsize=(12, 3.4))
ejes[0].imshow(img, cmap="gray", vmin=NEGRO, vmax=BLANCO); ejes[0].set_title("original")
ejes[1].imshow(img_faro, cmap="gray", vmin=NEGRO, vmax=BLANCO); ejes[1].set_title("con la palabra oculta")
ejes[2].imshow(plano(img_faro, BIT_MENOS_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); ejes[2].set_title("plano 0 de la imagen nueva")
for eje in ejes:
    eje.axis("off")
plt.tight_layout()
plt.show()
# la lectura: el plano 0 de la imagen nueva es exactamente el mapa de bits que habíamos escrito
assert np.array_equal(plano(img_faro, BIT_MENOS_SIGNIFICATIVO), mapa_palabra)
'''),
    md("""
A simple vista las dos primeras imágenes son iguales (la diferencia máxima es 1 sobre 255), pero el **plano 0** muestra la palabra. Este es el **ataque visual**: a quien sospecha le basta mirar el último plano. Aquí la palabra se ve porque hemos escrito todo el plano con ceros y unos **ordenados**; un mensaje de verdad, de bits repartidos y de aspecto aleatorio, no se vería así. Es lo que hacemos en el punto 6.
"""),
    md("""
## 6. Un texto oculto, con los bits repartidos

En la parte 2 los bits del mensaje iban en los primeros píxeles, uno detrás de otro. Aquí lo hacemos de otro modo: los bits van a sitios **repartidos**, en un orden aleatorio que depende de una **clave** (un número). Quien no tiene la clave no sabe dónde mirar, y el plano 0 ya no muestra formas.

El mensaje va precedido de una **cabecera** de 16 bits con su longitud en bytes, para que quien lee sepa cuándo parar. Quien escribe y quien lee generan la **misma permutación** (el mismo orden aleatorio) con la misma semilla.
"""),
    code('''
BITS_CABECERA = 16                               # 16 bits para escribir la longitud del texto (hasta 65535 bytes)
CLAVE = 31415                                    # la semilla secreta: misma semilla, misma permutación
MENSAJE = "El faro se enciende a las nueve."     # un mensaje de prueba (no es la solución de ningún rompecabezas)


# De texto a bits: cadena -> lista de 0/1 (UTF-8, 8 bits por byte, primero el bit más pesado)
def texto_a_bits(texto):
    datos = texto.encode("utf-8")                # cadena -> bytes
    return [(byte >> k) & 1 for byte in datos for k in range(N_BITS - 1, -1, -1)]   # de cada byte, sus 8 bits de izquierda a derecha


# De bits a texto: lista de 0/1 -> cadena (la operación inversa)
def bits_a_texto(bits):
    # cada grupo de 8 bits vuelve a ser un byte: el bit i-ésimo vale 2 elevado a (7 - i), así que se suma b << (7 - i)
    datos = bytes(sum(b << (N_BITS - 1 - i) for i, b in enumerate(bits[n:n + N_BITS])) for n in range(0, len(bits), N_BITS))
    return datos.decode("utf-8", errors="replace")   # "replace": si los bytes no son texto válido, pone el símbolo ? en su lugar


# Orden de los píxeles: (cuántos píxeles, clave) -> permutación aleatoria de los índices 0..n-1, igual para quien escribe y quien lee
def orden_pixeles(n_pixeles, clave):
    return np.random.default_rng(clave).permutation(n_pixeles)


# Ocultar: (imagen, texto, clave) -> imagen nueva con cabecera y texto repartidos en el último bit
def ocultar_repartido(imagen, texto, clave):
    bytes_texto = len(texto.encode("utf-8"))
    bits = [(bytes_texto >> k) & 1 for k in range(BITS_CABECERA - 1, -1, -1)] + texto_a_bits(texto)   # longitud + texto
    plana = imagen.ravel().copy()                # ravel: la matriz pasa a ser una sola fila de píxeles; copy: no tocamos el original
    assert len(bits) <= plana.size, "mensaje demasiado largo para esta imagen"
    sitios = orden_pixeles(plana.size, clave)[:len(bits)]         # los primeros len(bits) sitios del orden aleatorio
    plana[sitios] = (plana[sitios] & MASCARA_ALTOS) | np.array(bits, dtype=np.uint8)   # la misma máscara de antes, pero solo en esos sitios
    return plana.reshape(imagen.shape)


# Leer: (imagen, clave) -> texto leído en los mismos sitios
def leer_repartido(imagen, clave):
    plana = imagen.ravel()
    sitios = orden_pixeles(plana.size, clave)
    ultimos = (plana[sitios] & 1).tolist()       # & 1 se queda con el último bit de cada píxel, en el orden de la clave
    bytes_texto = sum(b << (BITS_CABECERA - 1 - i) for i, b in enumerate(ultimos[:BITS_CABECERA]))   # junto de nuevo los 16 bits
    fin = BITS_CABECERA + bytes_texto * N_BITS
    if fin > len(ultimos):
        return "(cabecera sin sentido: ¿la clave es incorrecta?)"
    return bits_a_texto(ultimos[BITS_CABECERA:fin])


img_repartida = ocultar_repartido(img, MENSAJE, CLAVE)
leido = leer_repartido(img_repartida, CLAVE)
print("leído con la clave correcta:", repr(leido))
assert leido == MENSAJE
print("leído con una clave incorrecta:", repr(leer_repartido(img_repartida, CLAVE + 1))[:70])

dif = np.abs(img_repartida.astype(np.int16) - img.astype(np.int16))
print("diferencia máxima:", dif.max(), " píxeles cambiados:", int((dif > 0).sum()), "de", img.size)
assert dif.max() <= 1

fig, ejes = plt.subplots(1, 2, figsize=(9, 3.4))
ejes[0].imshow(plano(img, BIT_MENOS_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); ejes[0].set_title("plano 0 original")
ejes[1].imshow(plano(img_repartida, BIT_MENOS_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1); ejes[1].set_title("plano 0 con el mensaje")
for eje in ejes:
    eje.axis("off")
plt.tight_layout()
plt.show()
'''),
    md("""
Los dos planos 0 parecen ruido: a simple vista no se distingue cuál contiene el mensaje. Y quien lee con la clave equivocada solo encuentra caracteres sin sentido. Ojo, sin embargo: **ocultar bien a la vista no significa ocultar a los cálculos**. Lo vemos ahora.
"""),
    md("""
## 7. Los pares de valores: una prueba estadística sencilla

En 1999 **Andreas Westfeld y Andreas Pfitzmann** (*Attacks on Steganographic Systems*) describieron un ataque estadístico al bit menos significativo. La idea parte de un hecho: cambiar el último bit mueve un valor **dentro de un par**, `2k` ↔ `2k+1` (por ejemplo 100 ↔ 101, nunca 101 ↔ 102). Así, al ocultar el mensaje se mezclan los dos números del par, y si los bits ocultos son aleatorios (50 % de ceros, 50 % de unos) al final **los dos valores de cada par aparecen casi el mismo número de veces**.

Una foto intacta, en cambio, suele tener pares desequilibrados. La prueba cuenta cuántos píxeles tienen cada valor y compara los dos miembros de cada par.

**Qué mide el chi cuadrado (χ²) que calculamos.** Para cada par con *a* píxeles de valor `2k` y *b* de valor `2k+1`, el término `(a − b)² / (a + b)` es pequeño si los dos recuentos son casi iguales y grande si son muy distintos. Sumamos los términos y dividimos entre el número de pares: esa es la **puntuación**. Con pares iguales "por casualidad" la puntuación queda cerca de **1**; muy por encima de 1 significa pares claramente desequilibrados, como en una imagen sin modificar de este tipo.

Para las pruebas hace falta una imagen más grande (320 × 240) y con todos los valores presentes. Usamos dos versiones: una **lisa** y otra **retocada** (oscurecida con un factor de 0,62 y redondeada, como ocurre al retocar una foto: los recuentos de los valores se vuelven irregulares).
"""),
    code('''
ANCHO_GRANDE, ALTO_GRANDE = 320, 240             # una imagen más grande: hacen falta muchos píxeles para tener estadísticas estables
SIGMA_GRANDE = 3.0                               # más grano, para que aparezcan todos los valores
FACTOR_OSCURO = 0.62                             # el "retoque": cada valor se multiplica por 0,62 y se redondea
UMBRAL_RECUENTO = 10                             # descartamos los pares con menos de 10 píxeles en total (recuentos demasiado pequeños)
SEMILLA_AZAR = 99                                # semilla de los bits aleatorios que ocultamos
CUOTAS = (0.0, 0.25, 0.5, 1.0)                   # qué parte de los píxeles usamos para los bits ocultos: 0 %, 25 %, 50 %, 100 %

cover_lisa = paisaje(ANCHO_GRANDE, ALTO_GRANDE, 5, sigma=SIGMA_GRANDE)
# retoque: multiplico, redondeo (rint), mantengo en 0..255 y vuelvo a uint8
cover_retocada = np.clip(np.rint(cover_lisa.astype(float) * FACTOR_OSCURO), NEGRO, BLANCO).astype(np.uint8)


# Recuentos: imagen -> vector de 256 números, cuántos píxeles tienen cada valor 0..255
def recuentos(imagen):
    return np.bincount(imagen.ravel(), minlength=BLANCO + 1)


# Puntuación de los pares: imagen -> chi cuadrado dividido entre el número de pares usados (alrededor de 1 = pares iguales por casualidad)
def puntuacion_pares(imagen):
    h = recuentos(imagen).astype(float)
    a, b = h[0::2], h[1::2]                      # h[0::2] = recuentos de 0,2,4,... ; h[1::2] = recuentos de 1,3,5,...
    total = a + b
    usables = total >= UMBRAL_RECUENTO           # solo los pares con suficientes píxeles
    terminos = (a - b) ** 2 / np.where(usables, total, 1)   # np.where evita divisiones entre cero en los pares descartados
    return terminos[usables].sum() / usables.sum()


# Ocultación aleatoria: (imagen, cuota de píxeles usados, semilla) -> imagen con bits aleatorios en el último bit de esa cuota de píxeles
def pegar_bits_aleatorios(imagen, cuota, semilla):
    rng = np.random.default_rng(semilla)
    plana = imagen.ravel().copy()
    n = int(cuota * plana.size)                  # cuántos píxeles cambiamos
    sitios = rng.permutation(plana.size)[:n]     # n sitios al azar
    plana[sitios] = (plana[sitios] & MASCARA_ALTOS) | rng.integers(0, 2, n).astype(np.uint8)   # bits aleatorios 0/1
    return plana.reshape(imagen.shape)


print(f"{'cuota usada':>12} {'lisa':>8} {'retocada':>10}")
for cuota in CUOTAS:
    p_lisa = puntuacion_pares(pegar_bits_aleatorios(cover_lisa, cuota, SEMILLA_AZAR))
    p_retoc = puntuacion_pares(pegar_bits_aleatorios(cover_retocada, cuota, SEMILLA_AZAR))
    print(f"{cuota:>11.0%} {p_lisa:>8.2f} {p_retoc:>10.2f}")

# Histograma de algunos pares, antes y después de ocultar al 100 % (imagen retocada)
stego_100 = pegar_bits_aleatorios(cover_retocada, 1.0, SEMILLA_AZAR)
PRIMER_VALOR, N_PARES_MOSTRADOS = 60, 6          # mostramos los valores 60..71, es decir, seis pares
valores = np.arange(PRIMER_VALOR, PRIMER_VALOR + 2 * N_PARES_MOSTRADOS)
fig, ejes = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
for eje, imagen, titulo in ((ejes[0], cover_retocada, "antes"), (ejes[1], stego_100, "después (100 % de bits aleatorios)")):
    h = recuentos(imagen)[valores]
    colores = ["#1f77b4" if v % 2 == 0 else "#ff7f0e" for v in valores]   # % 2: resto de dividir entre 2, 0 = par (azul), 1 = impar (naranja)
    eje.bar(valores, h, color=colores)
    eje.set_title(f"{titulo}: pares (azul) e impares (naranja)")
    eje.set_xticks(valores)
plt.tight_layout()
plt.show()

assert puntuacion_pares(cover_retocada) > 10 * puntuacion_pares(stego_100)    # aquí la diferencia es clara
'''),
    md("""
En la imagen retocada, **antes** las barras de cada par son muy distintas; **después** los dos colores de cada par se vuelven casi iguales y la puntuación baja hacia 1, de forma gradual al aumentar la cuota. En la imagen lisa la puntuación parte más baja y baja menos.

Lo que **no** hemos demostrado:
- esta es una prueba **sencilla**, para entender la idea. Si la imagen de partida ya tiene pares casi iguales, o si se oculta poco (la cuota es baja), la puntuación no basta;
- una puntuación por sí sola no dice "hay un mensaje", dice solo "esta imagen tiene una estadística parecida a la de una imagen con bits aleatorios dentro";
- los detectores de verdad, nacidos después del artículo de 1999, son **más refinados** y funcionan también con mensajes cortos. El objetivo de esta celda es mostrar que ocultar en el último bit **cambia la estadística**, aunque el ojo no vea nada.
"""),
    md("""
## 8. Qué rompe el mensaje

En una imagen PNG cada valor se queda como está. Pero muchas imágenes de internet son **JPEG**, un formato que reduce el espacio **tirando los detalles más finos**, justo los del último bit. Johnson y Jajodia (1998) advierten, de hecho, que los métodos del último bit no resisten la compresión con pérdida. Vamos a medirlo.

La prueba: escribimos bits aleatorios en todo el plano 0, sometemos la imagen a varios "daños" y contamos **cuántos bits leídos son distintos de los escritos**. Si el mensaje se salvara, el porcentaje sería 0 %. Un bit aleatorio, echado a suertes, falla el 50 % de las veces: ~50 % significa que el mensaje se ha perdido del todo.
"""),
    code('''
import io
from PIL import Image

CALIDADES_JPEG = (100, 95, 90, 75, 50)           # calidades JPEG que probar (100 = la mejor)
SEMILLA_MENSAJE = 7                              # semilla de los bits aleatorios de la prueba


# Porcentaje de bits erróneos: (bits escritos, imagen leída) -> % de últimos bits distintos de los escritos
def porcentaje_errores(bits_escritos, imagen_leida):
    return 100 * float(np.mean((imagen_leida & 1) != bits_escritos))   # != compara píxel a píxel; la media de True/False = la proporción de distintos


# Daño 1: cuantización a múltiplos de 4 (redondea cada valor al múltiplo de 4 más cercano por debajo)
def redondear_a_4(imagen):
    return (imagen // 4) * 4                     # // = división entera, luego otra vez x4: los dos últimos bits pasan a 0


# Daño 2: ruido de +-1 en la mitad de los píxeles
def ruido_mas_menos_1(imagen, semilla=SEMILLA_MENSAJE):
    rng = np.random.default_rng(semilla)
    paso = rng.integers(-1, 2, imagen.shape) * (rng.random(imagen.shape) < 0.5)   # -1, 0 o +1, pero solo en la mitad de los píxeles
    return np.clip(imagen.astype(np.int16) + paso, NEGRO, BLANCO).astype(np.uint8)


# Daño 3: desenfoque 3 x 3 (cada píxel pasa a ser la media de sí mismo y sus 8 vecinos)
def desenfoque_3x3(imagen):
    f = np.pad(imagen.astype(float), 1, mode="edge")   # pad: añade un marco de 1 píxel copiando el borde
    h, w = imagen.shape
    # suma las 9 versiones de la imagen desplazadas -1, 0, +1 en vertical y en horizontal, y divide entre 9
    suma = sum(f[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3))
    return np.rint(suma / 9).astype(np.uint8)


# Daño 4: JPEG en memoria (sin guardar archivos): (imagen, calidad) -> imagen tras comprimir y volver a abrir
def pasar_por_jpeg(imagen, calidad):
    buffer = io.BytesIO()                        # un "archivo" que vive solo en la memoria
    Image.fromarray(imagen, "L").save(buffer, format="JPEG", quality=calidad)   # "L" = gris de 8 bits
    buffer.seek(0)                               # volvemos al principio del archivo antes de releerlo
    return np.array(Image.open(buffer))


# Daño 0, como comparación: PNG en memoria (compresión sin pérdida)
def pasar_por_png(imagen):
    buffer = io.BytesIO()
    Image.fromarray(imagen, "L").save(buffer, format="PNG")
    buffer.seek(0)
    return np.array(Image.open(buffer))


bits_escritos = np.random.default_rng(SEMILLA_MENSAJE).integers(0, 2, img.shape).astype(np.uint8)   # un bit aleatorio por píxel
stego_llena = escribir_plano_0(img, bits_escritos)

resultados = {"PNG (sin pérdida)": porcentaje_errores(bits_escritos, pasar_por_png(stego_llena)),
              "redondeo a múltiplos de 4": porcentaje_errores(bits_escritos, redondear_a_4(stego_llena)),
              "ruido +-1 en la mitad de los píxeles": porcentaje_errores(bits_escritos, ruido_mas_menos_1(stego_llena)),
              "desenfoque 3x3": porcentaje_errores(bits_escritos, desenfoque_3x3(stego_llena))}
for q in CALIDADES_JPEG:
    resultados[f"JPEG calidad {q}"] = porcentaje_errores(bits_escritos, pasar_por_jpeg(stego_llena, q))

for nombre, errores in resultados.items():
    print(f"{nombre:>38}: {errores:5.1f} % de bits erróneos")

assert resultados["PNG (sin pérdida)"] == 0.0                               # el PNG conserva todos los bits
assert resultados["JPEG calidad 100"] > 0                                    # ni siquiera la calidad máxima conserva todos los bits
assert all(resultados[f"JPEG calidad {q}"] > 40 for q in CALIDADES_JPEG if q <= 95)   # de calidad 95 para abajo el mensaje se pierde

fig, eje = plt.subplots(figsize=(9, 3.6))
eje.barh(list(resultados.keys())[::-1], list(resultados.values())[::-1], color="#555555")   # [::-1] invierte el orden, para que el primero quede arriba
eje.axvline(50, color="#cc3333", linestyle="--")      # 50 % = bits echados a suertes
eje.set_xlabel("bits erróneos (%)  (la línea roja es el 50 %: mensaje perdido)")
plt.tight_layout()
plt.show()
'''),
    md("""
El PNG lo conserva todo (0 %). Redondear, desenfocar o comprimir con pérdida estropea los bits: con el redondeo a múltiplos de 4, el desenfoque y el JPEG de calidad 95 para abajo el error ronda el 50 %, es decir, el mensaje desaparece; el ruido de ±1 falla aproximadamente un tercio. Tampoco el JPEG de calidad 100 es exacto: en esta imagen los bits erróneos son pocos pero no cero, y en un mensaje un solo bit erróneo puede cambiar una letra. Quien quiera un mensaje que sobreviva a una recompresión debe usar otras técnicas (que trabajan con los coeficientes del JPEG, no con los píxeles) y corregir los errores. Este laboratorio termina aquí.
"""),
    md("""
## 9. Tres ejercicios para ti

Las soluciones no están: las encuentras ejecutando el código.

**Ejercicio 1: capacidad.** Una página de un libro tiene unos 2000 caracteres sin tildes. ¿Cuántas páginas ocultarías en una imagen de 640 × 480 en color usando 1 bit por canal? ¿Y con 2 bits? Usa la función `capacidad`.
"""),
    code('''
# Ejercicio 1: ¿cuántas páginas de 2000 caracteres (1 byte cada uno) caben en 640 x 480 RGB?
CARACTERES_POR_PAGINA = 2000
bits_usados_prueba = 1                           # prueba también con 2
bytes_disponibles = capacidad(640, 480, CANALES_RGB, bits_usados_prueba) // BITS_POR_BYTE
print("páginas:", bytes_disponibles // CARACTERES_POR_PAGINA)
'''),
    md("""
**Ejercicio 2: otra palabra.** La tipografía `FUENTE` contiene solo cuatro letras. Añade la **L** y la **B** (5 columnas, 7 filas, `#` y `.`) y dibuja la palabra "LOBO" (la O ya está) u otra que te guste, definiendo las letras que faltan. Después mira el plano 0.
"""),
    code('''
# Ejercicio 2: añade letras a FUENTE y cambia PALABRA_MIA
FUENTE["L"] = ["#....", "#....", "#....", "#....", "#....", "#....", "#####"]
FUENTE["B"] = ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."]
PALABRA_MIA = "LOBO"                             # cambia esta palabra (usa solo letras que estén en FUENTE)
img_mia = escribir_plano_0(img, palabra_en_mapa(PALABRA_MIA, ANCHO, ALTO))
plt.figure(figsize=(5, 3.4))
plt.imshow(plano(img_mia, BIT_MENOS_SIGNIFICATIVO), cmap="gray", vmin=0, vmax=1)
plt.axis("off")
plt.show()
'''),
    md("""
**Ejercicio 3: otro plano.** Si ocultamos el mapa de bits en el plano 3 en lugar de en el plano 0, ¿cuánto cambia la imagen (diferencia máxima) y en qué punto empieza el ojo a ver la palabra en la superficie? Prueba con los planos 0, 1, 2, 3, 4, 5.
"""),
    code('''
# Ejercicio 3: escribe el mapa de bits en el plano p (no solo en el plano 0)
PLANO_PRUEBA = 3                                 # cambia de 0 a 7 y vuelve a ejecutar


# Escribe en un plano cualquiera: (imagen, bits, posición) -> imagen con ese bit sustituido
def escribir_en_plano(imagen, bits, posicion):
    mascara = BLANCO ^ (1 << posicion)           # ^ = XOR: 255 con un solo bit apagado, el de la posición
    return (imagen & mascara) | (bits << posicion)   # pongo a cero ese bit y coloco el nuevo, desplazado a su sitio


img_plano = escribir_en_plano(img, mapa_palabra, PLANO_PRUEBA)
dif_plano = np.abs(img_plano.astype(np.int16) - img.astype(np.int16)).max()
print(f"plano {PLANO_PRUEBA}: diferencia máxima {dif_plano}")
plt.figure(figsize=(5, 3.4))
plt.imshow(img_plano, cmap="gray", vmin=NEGRO, vmax=BLANCO)
plt.axis("off")
plt.show()
'''),
    md(f"""
## Para seguir

- La técnica explicada paso a paso, el rompecabezas para resolver a mano y la breve historia (de la tinta invisible al micropunto) están en el **[artículo de la parte 9]({ART})**.
- Todas las entregas de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. El paisaje lo genera una fórmula; las palabras y los mensajes están inventados para este cuaderno. Fuentes citadas: N. F. Johnson y S. Jajodia, "Exploring Steganography: Seeing the Unseen", IEEE Computer, 1998; A. Westfeld y A. Pfitzmann, "Attacks on Steganographic Systems", Information Hiding, 1999.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("escrito", OUT, "celdas:", len(cells))

# Ejecuta una copia para validar cada celda (y cada assert); conserva el archivo limpio salvo con --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "--with", "pillow", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("la ejecución FALLÓ")
    print("ejecución OK")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
