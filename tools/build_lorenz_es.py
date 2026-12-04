"""Construye el cuaderno en español de 'Criptografía, parte 8' (la máquina Lorenz y Colossus) para el repositorio edu-lab.

Uso: python tools/build_lorenz_es.py [raíz-del-repo] [--keep-outputs]

El cuaderno se escribe limpio (sin salidas, como los demás). Después el constructor ejecuta una copia con
nbconvert para comprobar que cada celda y cada assert funcionan; con --keep-outputs la copia ejecutada
sustituye al archivo limpio.
"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/08-maquina-lorenz-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-8/?{UTM}"
ART5 = f"https://coinback.page/es/blog/edu/criptografia-parte-5/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"

# ---------------------------------------------------------------------------------------------
# Datos de los ejercicios, calculados aquí con semillas fijas (el cuaderno solo muestra los resultados).
# ---------------------------------------------------------------------------------------------
TAB = {  # ITA2 como en Tutte (impulso 1 a la izquierda, x = cruz = 1); la misma tabla que usa el cuaderno
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
INV = {v: k for k, v in TAB.items()}
INV.update({"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"})


def to_bits(ch):
    return [1 if c == "x" else 0 for c in TAB[ch]]


# Ejercicio 1: una ciudad española de seis letras, una clave de seis letras y el cifrado que debe descifrar el lector
EX1_PLAIN = "MADRID"
EX1_KEY = "KBJTZG"
EX1_CIPHER_SIGNS = [
    "".join("x" if (a ^ b) else "." for a, b in zip(to_bits(p), to_bits(k))) for p, k in zip(EX1_PLAIN, EX1_KEY)
]
EX1_CIPHER_LETTERS = "".join(INV.get(s, "?") for s in EX1_CIPHER_SIGNS)
assert "?" not in EX1_CIPHER_LETTERS, EX1_CIPHER_SIGNS

# Ejercicio 2: una cinta de juguete. Una rueda "chi" de EX2_P clavijas + ruido de una rueda más lenta que avanza solo a veces
EX2_P = 17
EX2_ROWS = 14
rng = random.Random(8128)
ex2_chi = [rng.randint(0, 1) for _ in range(EX2_P)]
ex2_noise_wheel = [1 if rng.random() < 0.3 else 0 for _ in range(19)]   # 19 clavijas, 30 % de cruces
ex2_motor = [rng.randint(0, 1) for _ in range(11)]
ex2_bits, c, n, m = [], 0, 0, 0
for _ in range(EX2_P * EX2_ROWS):
    ex2_bits.append(ex2_chi[c] ^ ex2_noise_wheel[n])
    if ex2_motor[m]:
        n = (n + 1) % 19
    m = (m + 1) % 11
    c = (c + 1) % EX2_P
EX2_BITS = "".join("x" if b else "." for b in ex2_bits)
EX2_PATTERN = "".join("x" if b else "." for b in ex2_chi)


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
# La máquina Lorenz en Python: el Vernam con ruedas y el método de las filas de Tutte

Este es el laboratorio de la **[parte 8 de la serie sobre criptografía]({ART})** de CoinBack Edu.
En el artículo están la historia de la máquina Lorenz (los británicos la llamaban *Tunny*), de William Tutte y de Colossus, y el rompecabezas para resolver a mano:
**resuélvelo primero allí**, aquí no está su solución. En este cuaderno hay ejercicios nuevos, con otros datos.

La Lorenz es el cifrado de Vernam de la [parte 5]({ART5}) con una sola diferencia: la clave no es una cinta aleatoria, la **produce una máquina** con doce ruedas. Una clave producida por una máquina se repite, aunque pase mucho tiempo, y tiene una estructura. Tutte la encontró mirando una sola fila de puntos y cruces.

Haremos seis cosas:

1. el **código de 5 bits** de los teletipos y la **XOR**;
2. una pequeña **máquina Lorenz** con doce ruedas de las medidas reales (41, 31, 29, 26, 23 / 43, 47, 51, 53, 59 / 61, 37);
3. la **profundidad**: dos mensajes casi iguales con la misma clave;
4. el **método de las filas**: hallar el periodo de una rueda escribiendo la clave en filas de distinto ancho;
5. el **recuento «1+2»**, para entender por qué hizo falta una máquina (Colossus);
6. ejercicios con datos nuevos.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no rompes nada.
"""),
    md("""
## 1. Cinco bits por letra, y la XOR

Un teletipo no transmite letras sino **cinco señales** de encendido/apagado, porque con 5 bits salen 2⁵ = 32 combinaciones: 26 letras y 6 signos especiales (espacio, salto de línea...). En una cinta de papel cada señal es un agujero (**cruz**, `x`, vale 1) o nada (**punto**, `.`, vale 0). Las cinco señales se llaman **impulsos** y se numeran de 1 a 5 **de izquierda a derecha**, como hacía Tutte: el impulso 1 es el de la izquierda.

Ojo: las tablas modernas de este código (ITA2) escriben los bits en el orden opuesto. Aquí usamos el orden de Tutte.

La suma entre señales es la **XOR**: cruz con cruz da punto, punto con punto da punto, cruz con punto (o punto con cruz) da cruz. Es una suma «sin acarreo»: `1 + 1 = 0`. El cifrado es el texto en claro más la clave, señal a señal. Como `(M + K) + K = M`, la **misma** operación cifra y descifra.
"""),
    code('''
import random

N_IMPULSOS = 5          # señales (impulsos) por cada letra del teletipo
PUNTO, CRUZ = ".", "x"   # cinta sin agujero (0) y con agujero (1), como en las hojas de Bletchley

# El código de 5 bits (ITA2) en el orden de Tutte: impulso 1 a la izquierda. El espacio entre palabras se escribe "9".
TABLA = {
    "E": "x....", "Z": "x...x", "D": "x..x.", "B": "x..xx", "S": "x.x..", "Y": "x.x.x", "F": "x.xx.",
    "X": "x.xxx", "A": "xx...", "W": "xx..x", "J": "xx.x.", "U": "xxx..", "Q": "xxx.x", "K": "xxxx.",
    "T": "....x", "O": "...xx", "H": "..x.x", "N": "..xx.", "M": "..xxx", "L": ".x..x", "R": ".x.x.",
    "G": ".x.xx", "I": ".xx..", "P": ".xx.x", "C": ".xxx.", "V": ".xxxx", "9": "..x..",
}
# Los otros cinco signos de 5 bits (retorno de carro, nueva línea, cambio de cifras/letras, todo puntos) son signos
# de servicio. Aquí les damos nombres de comodín para poder imprimir cualquier clave cifrada.
SIGNOS_DE_SERVICIO = {"...x.": "3", ".x...": "4", "xx.xx": "+", "xxxxx": "8", ".....": "/"}
DE_SIGNO_A_LETRA = {signo: letra for letra, signo in TABLA.items()}
DE_SIGNO_A_LETRA.update(SIGNOS_DE_SERVICIO)
assert len(DE_SIGNO_A_LETRA) == 2 ** N_IMPULSOS      # las 32 combinaciones tienen nombre
DE_LETRA_A_SIGNO = {letra: signo for signo, letra in DE_SIGNO_A_LETRA.items()}   # el sentido contrario

def a_bits(texto):
    """Convierte un texto (letras mayúsculas y 9 para el espacio) en una lista de grupos de 5 bits."""
    return [[1 if c == CRUZ else 0 for c in DE_LETRA_A_SIGNO[letra]] for letra in texto]

def a_texto(grupos):
    """Lo contrario de a_bits: de grupos de 5 bits a letras (los signos de servicio salen como 3 4 + 8 /)."""
    return "".join(DE_SIGNO_A_LETRA["".join(CRUZ if b else PUNTO for b in g)] for g in grupos)

def xor_textos(a, b):
    """Suma señal a señal (XOR) de dos listas de grupos de 5 bits de la misma longitud."""
    # zip empareja cada grupo de a con el grupo correspondiente de b; ^ es la XOR entre dos bits
    return [[x ^ y for x, y in zip(ga, gb)] for ga, gb in zip(a, b)]

def signos(grupos):
    """Escribe los grupos de 5 bits como puntos y cruces, separados por espacios (para leerlos bien)."""
    return " ".join("".join(CRUZ if b else PUNTO for b in g) for g in grupos)

# Un ejemplo con palabra y clave inventadas: cada letra del texto en claro se suma a una letra de la clave
claro = "TOLEDO"
clave = "KMQAWZ"
cifrado = xor_textos(a_bits(claro), a_bits(clave))
print("claro  :", signos(a_bits(claro)), "  ", claro)
print("clave  :", signos(a_bits(clave)), "  ", clave)
print("cifrado:", signos(cifrado), "  ", a_texto(cifrado))

# Sumando dos veces la misma clave se vuelve al texto en claro
de_vuelta = xor_textos(cifrado, a_bits(clave))
print("otra vez con la clave:", a_texto(de_vuelta))
assert a_texto(de_vuelta) == claro
'''),
    md("""
Fíjate en que el cifrado puede caer en un signo de servicio (`3`, `4`, `+`, `8`, `/`): los teletipos lo transmitían como cualquier otro. Por eso en los mensajes cifrados por la Lorenz aparecen también esos símbolos.

Si la clave fuera aleatoria y se usara una sola vez, estaríamos en el Vernam de la parte 5, que no se puede romper. Pero la Lorenz saca la clave de **doce ruedas** que giran: veamos cómo.

## 2. Una pequeña Lorenz

La máquina tiene doce ruedas, cada una con un cierto número de **clavijas** (*pins*) que pueden estar levantadas (cruz) o bajadas (punto). Todas tienen longitudes distintas, **primas entre sí** (ninguna pareja tiene divisores en común, así que la vuelta completa es larguísima):

- cinco ruedas **chi** (periodos 41, 31, 29, 26, 23), una por impulso, que avanzan un paso **con cada letra**;
- cinco ruedas **psi** (periodos 43, 47, 51, 53, 59), una por impulso, que avanzan **solo algunas veces**;
- dos ruedas **motoras** (61 y 37) que deciden cuándo: la rueda de 61 avanza con cada letra; la de 37 avanza cuando la de 61 muestra una cruz; las cinco psi avanzan cuando la de 37 muestra una cruz.

Para cada impulso el bit de la clave es el **chi más el psi** (XOR). Cinco bits de clave dan una letra de clave, que se suma a la letra del mensaje. En este cuaderno las clavijas las elegimos al azar (con una semilla fija, para obtener siempre los mismos resultados): en la máquina real cambiaban cada día. Un detalle que nos hará falta: las clavijas psi las hacemos con **pocas cruces** (15 %), porque Tutte observó que los alemanes las ajustaban con demasiadas secuencias de tres o más signos iguales seguidos: es un desequilibrio que nuestro modelo exagera, para que el efecto se vea.
"""),
    code('''
PERIODOS_CHI = (41, 31, 29, 26, 23)    # clavijas de las cinco ruedas chi (impulsos 1..5)
PERIODOS_PSI = (43, 47, 51, 53, 59)    # clavijas de las cinco ruedas psi (impulsos 1..5)
PERIODO_MOTORA_A = 61                  # rueda motora que gira con cada letra
PERIODO_MOTORA_B = 37                  # rueda motora que manda a las psi
PROB_CRUZ_CHI = 0.5                    # las ruedas chi tienen cruces y puntos a partes iguales
PROB_CRUZ_PSI = 0.15                   # las ruedas psi tienen pocas cruces (ver arriba)
PROB_CRUZ_MOTORA = 0.5                 # las motoras también: mitad cruces, mitad puntos

# Las doce ruedas tienen periodos primos dos a dos: lo comprobamos con el máximo común divisor
from math import gcd
TODOS_LOS_PERIODOS = PERIODOS_CHI + PERIODOS_PSI + (PERIODO_MOTORA_A, PERIODO_MOTORA_B)
assert len(TODOS_LOS_PERIODOS) == 12
assert all(gcd(a, b) == 1 for i, a in enumerate(TODOS_LOS_PERIODOS) for b in TODOS_LOS_PERIODOS[i + 1:])

def clavijas_al_azar(generador, longitud, prob_cruz):
    """Una rueda: lista de clavijas, 1 (cruz) con probabilidad prob_cruz, 0 (punto) en caso contrario."""
    return [1 if generador.random() < prob_cruz else 0 for _ in range(longitud)]

def construir_ruedas(semilla, prob_cruz_psi=PROB_CRUZ_PSI):
    """Elige al azar (con la semilla dada) las clavijas de las doce ruedas."""
    g = random.Random(semilla)          # generador con semilla: los mismos números en cada ejecución
    return {
        "chi": [clavijas_al_azar(g, p, PROB_CRUZ_CHI) for p in PERIODOS_CHI],
        "psi": [clavijas_al_azar(g, p, prob_cruz_psi) for p in PERIODOS_PSI],
        "motora_a": clavijas_al_azar(g, PERIODO_MOTORA_A, PROB_CRUZ_MOTORA),
        "motora_b": clavijas_al_azar(g, PERIODO_MOTORA_B, PROB_CRUZ_MOTORA),
    }

def posiciones_iniciales(semilla):
    """Las posiciones de partida de las doce ruedas (en la máquina real eran la parte 'secreta' de cada mensaje)."""
    g = random.Random(semilla)
    return {
        "chi": [g.randrange(p) for p in PERIODOS_CHI],
        "psi": [g.randrange(p) for p in PERIODOS_PSI],
        "motora_a": g.randrange(PERIODO_MOTORA_A),
        "motora_b": g.randrange(PERIODO_MOTORA_B),
    }

def flujo_de_clave(ruedas, longitud, inicio=None, psi_siempre=False):
    """Genera `longitud` letras de clave (grupos de 5 bits). Con psi_siempre=True las psi avanzan con cada letra."""
    chi = list(inicio["chi"]) if inicio else [0] * N_IMPULSOS      # posición de cada rueda chi
    psi = list(inicio["psi"]) if inicio else [0] * N_IMPULSOS      # posición de cada rueda psi
    a = inicio["motora_a"] if inicio else 0                        # posición de la motora de 61
    b = inicio["motora_b"] if inicio else 0                        # posición de la motora de 37
    clave = []
    for _ in range(longitud):
        # el bit de cada impulso es chi XOR psi, leídos en las posiciones actuales
        clave.append([ruedas["chi"][i][chi[i]] ^ ruedas["psi"][i][psi[i]] for i in range(N_IMPULSOS)])
        # las psi avanzan si la rueda motora de 37 muestra una cruz
        if psi_siempre or ruedas["motora_b"][b]:
            psi = [(psi[i] + 1) % PERIODOS_PSI[i] for i in range(N_IMPULSOS)]
        # la rueda de 37 avanza cuando la rueda de 61 muestra una cruz
        if ruedas["motora_a"][a]:
            b = (b + 1) % PERIODO_MOTORA_B
        a = (a + 1) % PERIODO_MOTORA_A                              # la rueda de 61 avanza siempre
        chi = [(chi[i] + 1) % PERIODOS_CHI[i] for i in range(N_IMPULSOS)]   # las chi avanzan siempre
    return clave

RUEDAS = construir_ruedas(semilla=42)
INICIO = posiciones_iniciales(semilla=7)
MENSAJE = "ATAQUE9AL9AMANECER9POR9EL9FLANCO9NORTE9DEL9PUERTO"
clave = flujo_de_clave(RUEDAS, len(MENSAJE), INICIO)
cifrado = a_texto(xor_textos(a_bits(MENSAJE), clave))
descifrado = a_texto(xor_textos(a_bits(cifrado), flujo_de_clave(RUEDAS, len(MENSAJE), INICIO)))

print("Mensaje   :", MENSAJE)
print("Cifrado   :", cifrado)
print("Descifrado:", descifrado)
assert descifrado == MENSAJE
'''),
    md("""
Quien recibe tiene una máquina igual, con las mismas clavijas y las mismas posiciones de partida: regenera la misma clave y suma otra vez. Quien no conoce los ajustes solo ve letras (y algún signo de servicio) sin sentido.

¿Cuántas vueltas hacen falta para que la clave **se repita**? Para las ruedas chi solas (que avanzan siempre) es el producto de los periodos, y la cuenta la hace Python:
"""),
    code('''
from math import prod

VUELTA_CHI = prod(PERIODOS_CHI)        # tras tantas letras las cinco chi vuelven todas a la posición inicial
VUELTA_PSI = prod(PERIODOS_PSI)        # lo mismo para las cinco psi, si se movieran con cada letra
print(f"Chi: {VUELTA_CHI:,} letras antes de repetirse".replace(",", "."))
print(f"Psi (si avanzaran siempre): {VUELTA_PSI:,} letras".replace(",", "."))
assert VUELTA_CHI == 41 * 31 * 29 * 26 * 23
'''),
    md("""
Más de 22 millones de letras solo para las chi: para la época, y para aquellos mensajes, prácticamente una clave que no se repite nunca. Y sin embargo se rompió. El motivo está en la parte siguiente.

## 3. Profundidad: dos mensajes, la misma clave

Si dos mensajes se cifran con **la misma clave** (el mismo ajuste de las ruedas), se dice que están «en profundidad». Es el error de reutilizar la cinta que vimos en la [parte 5]({ART5}): al sumar los dos cifrados **la clave desaparece**, porque `(M1 + K) + (M2 + K) = M1 + M2`.

Aquí lo vemos con dos versiones casi iguales de un mismo parte: en la segunda cambian dos palabras. Donde los dos textos son iguales la suma da «todo puntos» (el signo `/`).
""".replace("{ART5}", ART5)),
    code('''
M1 = "FLOTA9SALE9DE9CARTAGENA9A9LAS9CUATRO9RUMBO9NORTE9SIN9CONTACTO9ENEMIGO"
M2 = "FLOTA9SALE9DE9CARTAGENA9A9LAS9CUATRO9RUMBO9OESTE9SIN9CONTACTO9COSTERO"
assert len(M1) == len(M2)

# El mismo ajuste de las ruedas (la misma clave) para ambos: ese es el error
clave_profundidad = flujo_de_clave(RUEDAS, len(M1), INICIO)
C1 = xor_textos(a_bits(M1), clave_profundidad)
C2 = xor_textos(a_bits(M2), clave_profundidad)

suma = xor_textos(C1, C2)               # = M1 + M2: la clave ha desaparecido
print("C1 + C2 :", a_texto(suma))
assert suma == xor_textos(a_bits(M1), a_bits(M2))
'''),
    md("""
Los signos `/` son los puntos donde los dos mensajes coinciden; los demás signos revelan **dónde** difieren. Un criptoanalista adivina ahora una palabra del primer mensaje, aquí `NORTE`, y la suma le devuelve la palabra correspondiente del segundo. De `C1` y de la palabra saca también trozos de clave: es el truco de la parte 5.
"""),
    code('''
POSICION = M1.index("NORTE")            # dónde empieza la palabra (la encontraría probando todas las posiciones)
ADIVINADA = "NORTE"
trozo_suma = suma[POSICION:POSICION + len(ADIVINADA)]
# M2 = (C1 + C2) + M1 : sumamos a la suma la palabra adivinada
M2_trozo = a_texto(xor_textos(trozo_suma, a_bits(ADIVINADA)))
# la clave en ese punto = cifrado 1 + palabra adivinada
clave_trozo = xor_textos(C1[POSICION:POSICION + len(ADIVINADA)], a_bits(ADIVINADA))
print("Si la palabra del primero es", ADIVINADA, "entonces en el segundo hay", M2_trozo)
print("Trozo de clave recuperado:", signos(clave_trozo))
assert M2_trozo == "OESTE"
assert clave_trozo == clave_profundidad[POSICION:POSICION + len(ADIVINADA)]
'''),
    md("""
Con unos cuantos trozos de clave en la mano se puede buscar la estructura de la máquina. En agosto de 1941 los británicos tuvieron exactamente eso: un operador alemán había enviado dos veces casi el mismo mensaje, con el mismo ajuste, y de la comparación se sacaron unas 4000 letras de clave. El paso siguiente, el de Tutte, está en la parte siguiente.

## 4. El método de las filas: la clave tiene un periodo oculto

Tomemos **solo el impulso 1** de una clave larga: es una sola fila de puntos y cruces, `chi1 + psi1`. El bit `chi1` se repite cada 41 letras (la rueda tiene 41 clavijas). El bit `psi1` se mueve solo de vez en cuando y tiene pocas clavijas en cruz. Escribimos la fila **en filas de ancho `w`** una debajo de otra: si `w` vale 41 (o un múltiplo suyo) cada columna ve siempre la misma clavija chi, y las columnas se vuelven casi iguales de arriba abajo. Con los anchos equivocados las columnas son una mezcla.

Para medirlo contamos, para cada ancho `w`, dos cosas:

- el **acuerdo a distancia** `w`: la fracción de posiciones `i` en las que el bit `i` y el bit `i + w` son iguales (con una clave aleatoria: 50 %);
- la **cuota de la mayoría**: en cada columna tomamos el signo más frecuente y contamos cuántos bits lo comparten (con columnas aleatorias es cerca del 50 %, y algo más cuando hay pocas filas).
"""),
    code('''
import time

LONGITUD_CLAVE = 4000                   # letras de clave conocidas (Tutte tuvo unas 4000)
ANCHOS = range(2, 61)                   # anchos de fila que probar
SEMILLA_FLUJO = 1                       # semilla de las clavijas de este experimento

ruedas_flujo = construir_ruedas(SEMILLA_FLUJO)
clave_larga = flujo_de_clave(ruedas_flujo, LONGITUD_CLAVE)
# impulso 1 = primera posición de cada grupo de 5 bits: una sola fila de 4000 bits
impulso1 = [grupo[0] for grupo in clave_larga]

def acuerdo_a_distancia(bits, d):
    """Fracción de posiciones i en las que bits[i] es igual a bits[i + d] (autocorrelación con salto d)."""
    iguales = sum(1 for i in range(len(bits) - d) if bits[i] == bits[i + d])
    return iguales / (len(bits) - d)

def cuota_mayoria(bits, w):
    """Escribe los bits en filas de ancho w; para cada columna cuenta los bits iguales al signo más frecuente."""
    filas_completas = len(bits) // w                 # descartamos la última fila si está incompleta
    columnas = [bits[c:filas_completas * w:w] for c in range(w)]    # la columna c: bits c, c+w, c+2w...
    # en cada columna, el signo ganador tiene tantos bits como max(cruces, puntos)
    iguales = sum(max(sum(col), len(col) - sum(col)) for col in columnas)
    return iguales / (filas_completas * w)

acuerdos = {w: acuerdo_a_distancia(impulso1, w) for w in ANCHOS}
cuotas = {w: cuota_mayoria(impulso1, w) for w in ANCHOS}
mejores = sorted(ANCHOS, key=acuerdos.get, reverse=True)[:5]
print("Anchos con más acuerdo (w, acuerdo, cuota de la mayoría):")
for w in mejores:
    print(f"  w={w:2d}  acuerdo {acuerdos[w]:.3f}  cuota {cuotas[w]:.3f}")
otros = [acuerdos[w] for w in ANCHOS if w != 41]
print(f"Media del acuerdo en los demás anchos: {sum(otros) / len(otros):.3f}   (máximo: {max(otros):.3f})")
assert mejores[0] == 41                 # 41 es el periodo de la rueda chi del impulso 1
assert acuerdos[41] > max(otros) + 0.1  # y se separa claramente de todos los demás
'''),
    code('''
import matplotlib.pyplot as plt

fig, ejes = plt.subplots(1, 2, figsize=(11, 3.4))
for eje, datos, titulo in ((ejes[0], acuerdos, "Acuerdo a distancia w"), (ejes[1], cuotas, "Cuota de la mayoría")):
    eje.bar(list(datos), list(datos.values()), color=["#c8a24a" if w == 41 else "#888888" for w in datos])
    eje.axhline(0.5, color="black", linewidth=0.6)
    eje.set_xlabel("ancho de fila w")
    eje.set_title(titulo)
    eje.set_ylim(0.4, 1.0)
plt.tight_layout()
plt.show()
'''),
    md("""
El pico está en 41, **la** periodicidad de la rueda chi del impulso 1. La clave no se repite exactamente (el psi la perturba) pero sí «más a menudo que por azar», y eso le bastaba a Tutte.

Miremos también las filas, como las habría visto él: las primeras 8 vueltas de 41 signos. Las columnas de las clavijas chi en cruz o en punto quedan alineadas:
"""),
    code('''
ANCHO_TUTTE = 41
for numero in range(8):
    fila = impulso1[numero * ANCHO_TUTTE:(numero + 1) * ANCHO_TUTTE]
    print("".join(CRUZ if b else PUNTO for b in fila))
'''),
    md("""
En el relato de Tutte, sin embargo, la primera prueba fue con filas de **575** signos (23 × 25), que mostraban repeticiones *en diagonal*; la diagonal sugirió 574, y 574 = 2 × 7 × 41. Nuestro programa lo confirma: el salto 574 es múltiplo de 41 y el acuerdo es alto, mientras que 575 y 573 (que desfasan una posición en cada fila) quedan cerca del azar:
"""),
    code('''
for d in (573, 574, 575, 82, 123):       # 82 = 2 x 41, 123 = 3 x 41
    nota = "múltiplo de 41" if d % 41 == 0 else "no múltiplo de 41"
    print(f"salto {d:3d}: acuerdo {acuerdo_a_distancia(impulso1, d):.3f}   ({nota})")
assert 574 % 41 == 0 and 575 % 41 != 0
assert acuerdo_a_distancia(impulso1, 574) > acuerdo_a_distancia(impulso1, 575) + 0.1
'''),
    md("""
Así que **los múltiplos del periodo** (82, 123, 574...) sirven tanto como el periodo mismo, y el periodo verdadero es **el más pequeño** que funciona.

Una advertencia honesta. Nuestro experimento funciona bien porque hemos elegido las clavijas psi con pocas cruces (en la máquina real, escribió Tutte, había demasiadas secuencias de clavijas iguales: un desequilibrio que se ve en los datos). En el ejercicio 3 verás qué pasa con clavijas psi equilibradas.

## 5. El recuento «1+2» y por qué hizo falta Colossus

El método de las filas necesita una clave **ya conocida**. Con un mensaje nuevo solo se tiene el cifrado `Z = M + chi + psi`. Para quitar las ruedas chi hay que probar todas sus posiciones iniciales. Tutte encontró un modo de hacerlo incluso solo con los impulsos 1 y 2:

1. de la secuencia de cada impulso se hace la **diferencia entre letras vecinas** (`Δ`: el bit `i` más el bit `i + 1`); las diferencias de las ruedas psi son casi siempre puntos, porque la rueda a menudo se queda quieta;
2. se suma `Δ` del impulso 1 con `Δ` del impulso 2: ΔZ₁ + ΔZ₂ = (Δχ₁ + Δχ₂) + (Δψ₁ + Δψ₂) + (ΔM₁ + ΔM₂);
3. se prueba cada posición de partida de la rueda chi 1 (41) y de la chi 2 (31): **41 × 31 = 1271 combinaciones**. Para cada una se calcula Δχ₁ + Δχ₂ y se cuenta en cuántas letras coincide con ΔZ₁ + ΔZ₂. La combinación correcta coincide algo **más** de la mitad de las veces, las demás cerca de la mitad.

Ese «algo» depende del texto y de los psi. En el tráfico real el texto en claro tenía muchos signos repetidos (espacios, retornos de carro, cifras), así que ΔM₁ + ΔM₂ es sobre todo puntos. Nosotros lo reproducimos con un texto **de letras dobles** (`RRAADDIIOO`, como en los telegramas con signos repetidos por seguridad): es una elección de nuestro modelo, sirve para que la señal se vea. Después probaremos con un texto normal.
"""),
    code('''
import numpy as np

LETRAS_UNO_MAS_DOS = 3000               # longitud del mensaje que analizar
PALABRAS = "LA FLOTA SALE DE CARTAGENA CON BUEN TIEMPO Y SIN CONTACTO ENEMIGO INFORME DE LA MANANA BUQUE PUERTO OESTE".split()

def texto_al_azar(semilla, longitud, dobles):
    """Un texto español hecho de palabras al azar, de `longitud` signos; con dobles=True cada signo se repite."""
    g = random.Random(semilla)
    signos_texto = []
    while len(signos_texto) < longitud:
        palabra = g.choice(PALABRAS) + "9"
        # en modo dobles cada signo se escribe dos veces (RADIO se convierte en RRAADDIIOO)
        signos_texto += [c for s in palabra for c in (s, s)] if dobles else list(palabra)
    return "".join(signos_texto[:longitud])

def delta_suma(bits1, bits2):
    """ΔZ1 + ΔZ2: para cada pareja de letras vecinas, (b1[i] ^ b1[i+1]) ^ (b2[i] ^ b2[i+1])."""
    return (bits1[:-1] ^ bits1[1:]) ^ (bits2[:-1] ^ bits2[1:])

def cuenta_1_mas_2(texto):
    """Cifra el texto con nuestras ruedas y prueba las 41 x 31 posiciones de las ruedas chi 1 y chi 2."""
    clave_texto = flujo_de_clave(RUEDAS, len(texto))          # las ruedas parten de cero en este experimento
    cifrado_bits = np.array(xor_textos(a_bits(texto), clave_texto))
    dz = delta_suma(cifrado_bits[:, 0], cifrado_bits[:, 1])   # ΔZ1 + ΔZ2 del cifrado
    chi1, chi2 = np.array(RUEDAS["chi"][0]), np.array(RUEDAS["chi"][1])
    posiciones = np.arange(len(texto))
    puntuaciones = {}
    for a in range(PERIODOS_CHI[0]):                          # todas las posiciones de partida de la chi 1
        x1 = chi1[(a + posiciones) % PERIODOS_CHI[0]]
        for b in range(PERIODOS_CHI[1]):                      # y de la chi 2
            x2 = chi2[(b + posiciones) % PERIODOS_CHI[1]]
            puntuaciones[(a, b)] = float((delta_suma(x1, x2) == dz).mean())   # fracción de coincidencias
    return puntuaciones

inicio_cuenta = time.perf_counter()
puntuaciones = cuenta_1_mas_2(texto_al_azar(3, LETRAS_UNO_MAS_DOS, dobles=True))
segundos = time.perf_counter() - inicio_cuenta

COMBINACIONES = PERIODOS_CHI[0] * PERIODOS_CHI[1]
assert len(puntuaciones) == COMBINACIONES == 1271
clasificacion = sorted(puntuaciones, key=puntuaciones.get, reverse=True)
media = sum(puntuaciones.values()) / COMBINACIONES
print(f"Combinaciones probadas: {COMBINACIONES} (= 41 x 31), sobre {LETRAS_UNO_MAS_DOS} letras, en {segundos:.2f} segundos")
print("Las tres primeras:", [(k, round(puntuaciones[k], 3)) for k in clasificacion[:3]], f"  media: {media:.3f}")
assert clasificacion[0] == (0, 0)       # la posición verdadera (las ruedas parten de cero)
assert puntuaciones[clasificacion[0]] > puntuaciones[clasificacion[1]] + 0.05
'''),
    md("""
La posición correcta `(0, 0)` emerge entre 1271. Con un texto normal, sin letras dobles, la ventaja casi desaparece (la diferencia sobre la suma de las dos Δ del texto es cerca del 50 %), y por eso la fuerza del ataque dependía de cómo se escribían los mensajes:
"""),
    code('''
puntuaciones_normales = cuenta_1_mas_2(texto_al_azar(3, LETRAS_UNO_MAS_DOS, dobles=False))
clasificacion_normal = sorted(puntuaciones_normales, key=puntuaciones_normales.get, reverse=True)
print("Texto normal: puntuación de la posición verdadera", round(puntuaciones_normales[(0, 0)], 3),
      "- mejor puntuación", round(puntuaciones_normales[clasificacion_normal[0]], 3),
      "- puesto de la verdadera en la clasificación:", clasificacion_normal.index((0, 0)) + 1)
'''),
    md("""
**Por qué Colossus.** Hemos probado solo los 1271 casos de los dos primeros impulsos, sobre un mensaje de 3000 letras, y el ordenador ha tardado una fracción de segundo. Pero con **las diez** ruedas chi y psi, y las dos motoras, y para mensajes que cambiaban de ajuste cada día, los casos se vuelven millones, cada uno por contar sobre miles de letras. Hecho a mano o con relés era demasiado lento: Colossus lo hacía con **válvulas electrónicas**, leyendo la cinta cifrada a 5000 caracteres por segundo, e imprimía solo las mejores puntuaciones. No era más listo: era **rapidísimo contando**.

Para dar una idea del trabajo a mano: contar un solo caso sobre 3000 letras a una letra por segundo llevaría unos 50 minutos. Para 1271 casos serían más de 44 días (cálculo aquí abajo).
"""),
    code('''
SEGUNDOS_POR_LETRA_A_MANO = 1           # hipótesis: una letra por segundo (generosa)
segundos_a_mano = COMBINACIONES * LETRAS_UNO_MAS_DOS * SEGUNDOS_POR_LETRA_A_MANO
print(f"A mano: {segundos_a_mano / 3600:.0f} horas, es decir {segundos_a_mano / 86400:.1f} días de trabajo sin pausas".replace(".", ","))
print(f"Nuestro programa: {segundos:.2f} segundos ({segundos_a_mano / segundos:,.0f} veces más rápido)".replace(",", "."))
assert COMBINACIONES * LETRAS_UNO_MAS_DOS == 3_813_000
'''),
    md(f"""
## 6. Ejercicios

Los datos de abajo son **nuevos**: no son los del rompecabezas del [artículo]({ART}).

### Ejercicio 1: descifra con la XOR

El mensaje cifrado (seis letras) es `{EX1_CIPHER_LETTERS}`. La clave, seis letras en el mismo código, es `{EX1_KEY}`. Es una ciudad española. Usa las funciones de la sección 1.
"""),
    code(f'''
CIFRADO_EJ1 = "{EX1_CIPHER_LETTERS}"
CLAVE_EJ1 = "{EX1_KEY}"

# Escribe aquí el descifrado (pista: xor_textos, a_bits, a_texto)
mi_respuesta = ""

print("¡Correcto!" if mi_respuesta == a_texto(xor_textos(a_bits(CIFRADO_EJ1), a_bits(CLAVE_EJ1))) else "Todavía no: inténtalo otra vez.")
'''),
    md(f"""
### Ejercicio 2: encuentra el periodo y lee las clavijas

Una cinta de **{len(EX2_BITS)} signos** producida por un juguete: **una** rueda chi con un cierto número de clavijas, más una perturbación de una segunda rueda que avanza solo de vez en cuando, como el psi. Las columnas coinciden por tanto **casi** siempre, no siempre. Con las funciones de la sección 4 encuentra:

a) el periodo (el ancho **más pequeño** al que las columnas se alinean);
b) el dibujo de las clavijas de la rueda: para cada columna, el signo que gana.
"""),
    code(f'''
CINTA_EJ2 = "{EX2_BITS}"
bits_ej2 = [1 if c == CRUZ else 0 for c in CINTA_EJ2]

# Pista: calcula cuota_mayoria(bits_ej2, w) y acuerdo_a_distancia(bits_ej2, w) para w de 2 a 40
# y mira el gráfico, o imprime las filas como en la sección 4.
mi_periodo = None                        # escribe aquí el ancho que has encontrado
mi_dibujo = ""                           # las clavijas de la rueda, por ejemplo "x...x." (x = cruz, . = punto)

print("¡Periodo correcto!" if mi_periodo == {EX2_P} else "Periodo: todavía no.")
print("¡Clavijas correctas!" if mi_dibujo == "{EX2_PATTERN}" else "Clavijas: todavía no.")
'''),
    md("""
### Ejercicio 3: ¿y si las clavijas psi estuvieran equilibradas?

Repite el experimento de la sección 4 con `prob_cruz_psi=0.5` (tantas clavijas en cruz como en punto) y mira si el pico de 41 se mantiene. Prueba varios valores de `SEMILLA_FLUJO` (1, 2, 3...). ¿Qué concluyes sobre el error de los alemanes que aprovechó Tutte?
"""),
    code('''
# Ejercicio 3: clavijas psi equilibradas
PROB_PSI_PRUEBA = 0.5                   # cambia este valor (por ejemplo 0.15 o 0.5) y vuelve a ejecutar
for semilla in (1, 2, 3):
    ruedas_prueba = construir_ruedas(semilla, prob_cruz_psi=PROB_PSI_PRUEBA)
    bits_prueba = [g[0] for g in flujo_de_clave(ruedas_prueba, LONGITUD_CLAVE)]
    acu = {w: acuerdo_a_distancia(bits_prueba, w) for w in ANCHOS}
    primero = max(acu, key=acu.get)
    print(f"semilla {semilla}: ancho con más acuerdo {primero}, acuerdo en 41 = {acu[41]:.3f}, en {primero} = {acu[primero]:.3f}")
'''),
    md("""
## 7. Soluciones de los ejercicios 2 y 3

**Spoiler.** Abre esto solo al final.

<details>
<summary>Soluciones (abrir solo al final)</summary>

Ejercicio 1: la ciudad es Madrid; con la clave `KBJTZG` el descifrado es la suma, letra a letra. La celda de abajo lo calcula.
Ejercicio 2: la celda calcula el periodo y las clavijas a partir de la cinta y los compara con los verdaderos.
Ejercicio 3: con clavijas psi equilibradas el pico de 41 normalmente **desaparece** o queda débil (según la semilla). Si el psi está equilibrado, su perturbación es tan fuerte como la señal de la chi y a distancia 41 el acuerdo queda cerca de 0,5; es el desequilibrio de las clavijas psi (demasiadas secuencias de signos iguales) lo que deja un residuo. Tutte lo señaló como uno de los dos errores alemanes, el otro la profundidad de dos mensajes.
</details>
"""),
    code(f'''
# Solución 1
print("Ejercicio 1:", a_texto(xor_textos(a_bits(CIFRADO_EJ1), a_bits(CLAVE_EJ1))))
assert a_texto(xor_textos(a_bits(CIFRADO_EJ1), a_bits(CLAVE_EJ1))) == "{EX1_PLAIN}"

# Solución 2: el ancho (más pequeño) con la cuota de mayoría más alta, y luego el signo ganador de cada columna
cuotas_ej2 = {{w: cuota_mayoria(bits_ej2, w) for w in range(2, 41)}}
maximo = max(cuotas_ej2.values())
# el periodo es el ancho más pequeño que llega cerca del máximo (los múltiplos lo alcanzan igual)
periodo_ej2 = min(w for w, q in cuotas_ej2.items() if q >= maximo - 0.02)
columnas_ej2 = [bits_ej2[c::periodo_ej2] for c in range(periodo_ej2)]
dibujo_ej2 = "".join(CRUZ if 2 * sum(col) > len(col) else PUNTO for col in columnas_ej2)
print("Ejercicio 2: periodo", periodo_ej2, "clavijas", dibujo_ej2)
assert periodo_ej2 == {EX2_P}
assert dibujo_ej2 == "{EX2_PATTERN}"
'''),
    md(f"""
## Para seguir

- La historia de la Lorenz, de Tutte y de Colossus, y el rompecabezas para resolver a mano están en el **[artículo de la parte 8]({ART})**.
- Para repasar: la **[parte 5]({ART5})** (el cifrado de Vernam y la reutilización de la clave).
- Todas las entregas de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Los periodos de las doce ruedas y las reglas de movimiento son los de la Lorenz SZ42 descritos por Tutte; las clavijas y los mensajes de este cuaderno son inventados y elegidos para que los efectos se vean.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("escrito", OUT)

# Ejecuta una copia para validar que cada celda (y cada assert) funciona; conserva el archivo limpio salvo con --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=600", str(copy)]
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
