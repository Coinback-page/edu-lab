"""Construye el cuaderno en español de 'Criptografía, parte 7' (la máquina Enigma) para el repositorio edu-lab.

Uso: python tools/build_enigma_es.py [raíz-del-repo] [--keep-outputs]

El cuaderno se escribe limpio (sin salidas, como los demás). Después el constructor ejecuta una copia con
nbconvert para comprobar que cada celda y cada assert funcionan; con --keep-outputs la copia ejecutada
sustituye al archivo limpio.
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
OUT = ROOT / "es/criptografia/07-maquina-enigma-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-7/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"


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
# La máquina Enigma en Python: hacer girar los rotores y aprovechar su defecto

Este es el laboratorio de la **[parte 7 de la serie sobre criptografía]({ART})** de CoinBack Edu.
En el artículo están la historia de las máquinas de rotores, de Enigma y de los criptógrafos que la leyeron, y el rompecabezas para resolver a mano:
**resuélvelo primero allí**, aquí no está su solución. En este cuaderno encontrarás ejercicios nuevos, con otros mensajes y otras claves.

La idea de Enigma es que el alfabeto de sustitución **cambia con cada letra**, así que las frecuencias se aplanan (las partes 3 y 4 mostraban cómo se rompe un cifrado que las conserva). Pero la máquina tiene un defecto de construcción: **una letra nunca se cifra como ella misma**. En eso se basaba el trabajo de quienes la descifraban.

Haremos cuatro cosas:

1. construir una pequeña Enigma I (rotores, reflector, anillos, clavijas, avance de los rotores) y comprobarla con resultados conocidos;
2. hacer experimentos: pulsar la misma tecla muchas veces, cifrar y descifrar con la misma máquina, contar letras;
3. escribir la búsqueda de la **palabra probable** (en inglés *crib*) y usarla con un mensaje nuevo;
4. (opcional) probar las 17.576 posiciones iniciales de los rotores y ver cuánto tarda un ordenador.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no rompes nada.
"""),
    md("""
## 1. Las piezas de la máquina

Enigma I (la versión del ejército alemán) tiene:

- un **teclado** y un **tablero de clavijas** (*Steckerbrett*), que intercambia por parejas algunas letras antes y después de los rotores;
- **tres rotores** elegidos entre cinco (I, II, III, IV, V). Cada rotor es un disco con 26 contactos por delante y 26 por detrás, unidos por cables en un orden revuelto: es una sustitución fija de las 26 letras;
- un **reflector** (aquí el modelo B), que devuelve la corriente hacia atrás por los mismos tres rotores, pero por otro camino. Une las letras **por parejas**;
- el **anillo** (*Ringstellung*) de cada rotor, que desplaza el cableado respecto a las letras impresas, y la **posición inicial** que se ve en las tres ventanillas.

Cada rotor tiene una **muesca**: cuando pasa por la letra de la muesca, hace avanzar un puesto al rotor de su izquierda. Los cableados son los históricos y son públicos: la seguridad estaba en la clave del día (orden de los rotores, anillos, posiciones, clavijas), no en el secreto de la máquina.

Empecemos por los datos. Para no tener números "mágicos" en el código, damos nombre a las constantes: `ORD_A` es el código numérico de la letra A y `N_LETRAS` el número de letras del alfabeto.
"""),
    code('''
import unicodedata

ORD_A = ord("A")      # código numérico de "A": al restarlo, A pasa a ser 0, B pasa a ser 1, ... Z pasa a ser 25
N_LETRAS = 26         # letras del alfabeto que usa Enigma (sin tildes, sin espacios)
N_ROTORES = 3         # rotores en la máquina: izquierdo, central, derecho
IZQUIERDO, CENTRAL, DERECHO = 0, 1, 2   # índices de los tres rotores en las listas

# Cableados históricos de los rotores I-V de Enigma I: la letra en la posición k es aquella en la que termina la k-ésima letra
CABLEADOS = {
    "I":   "EKMFLGDQVZNTOWYHXUSPAIBRCJ",
    "II":  "AJDKSIRUXBLHWTMCQGZNPYFVOE",
    "III": "BDFHJLCPRTXVZNYEIWGAKMUSQO",
    "IV":  "ESOVPZJAYQUIRHXLNFTGKDCMWB",
    "V":   "VZBRGITYUPSDNHLXAWMJQOFECK",
}
# Letra de la ventanilla en la que el rotor hace avanzar al de su izquierda
MUESCAS = {"I": "Q", "II": "E", "III": "V", "IV": "J", "V": "Z"}
# Reflector B: 13 parejas de letras, cada letra está siempre unida a otra distinta
REFLECTOR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"

# Para el regreso de la corriente hace falta el cableado al revés: en qué posición está una letra dada
CABLEADOS_INVERSOS = {
    nombre: [cableado.index(chr(ORD_A + k)) for k in range(N_LETRAS)]
    for nombre, cableado in CABLEADOS.items()
}

def normaliza(texto):
    """Solo letras A-Z mayúsculas: sin tildes, espacios ni puntuación (como se hacía de verdad)."""
    # NFD separa la letra de su tilde ("é" pasa a ser "e" + tilde; la "ñ" pasa a ser "n" + tilde)...
    descompuesto = unicodedata.normalize("NFD", texto)
    # ...así, al quedarnos solo con las letras entre A y Z, la tilde desaparece junto con espacios y puntuación
    return "".join(c for c in descompuesto.upper() if "A" <= c <= "Z")

def en_grupos(texto, tamano=5):
    """Escribe el texto en grupos de cinco letras, como en los mensajes de radio."""
    # range con paso `tamano` salta de cinco en cinco: cada salto es el inicio de un grupo
    return " ".join(texto[i:i + tamano] for i in range(0, len(texto), tamano))

print("Rotores disponibles:", ", ".join(CABLEADOS))
print("El reflector B une la A con", REFLECTOR_B[0], "y la", REFLECTOR_B[0], "con", REFLECTOR_B[ord(REFLECTOR_B[0]) - ORD_A])
'''),
    md("""
## 2. El avance de los rotores

Antes de cifrar **cada** letra, los rotores avanzan. La regla es como la del cuentakilómetros de un coche, con una rareza:

- el rotor **derecho** avanza siempre;
- el **central** avanza si el derecho está dejando su muesca, **o** si él mismo está sobre su propia muesca;
- el **izquierdo** avanza solo si el central está sobre su propia muesca.

La última condición produce el **doble paso** (*double stepping*): cuando el rotor central llega a la muesca, con la tecla siguiente arrastra al izquierdo y **avanza junto con él**, de modo que el central se mueve en dos teclas seguidas. Es un defecto mecánico, pero la máquina histórica lo tenía, y si no lo reproducimos no obtenemos los mismos textos cifrados.
"""),
    code('''
def avanza(posiciones, rotores):
    """Hace avanzar los rotores un paso y devuelve las nuevas posiciones (lista de tres números 0-25)."""
    izquierdo, central, derecho = posiciones
    # números de las muescas de los rotores central y derecho (A = 0, ..., Z = 25)
    muesca_central = ord(MUESCAS[rotores[CENTRAL]]) - ORD_A
    muesca_derecha = ord(MUESCAS[rotores[DERECHO]]) - ORD_A
    central_en_muesca = (central == muesca_central)
    # el central avanza si lo arrastra el derecho o si él mismo está sobre la muesca (doble paso)
    avanza_central = (derecho == muesca_derecha) or central_en_muesca
    # el izquierdo solo lo arrastra el central cuando está sobre la muesca
    avanza_izquierdo = central_en_muesca
    return [
        (izquierdo + avanza_izquierdo) % N_LETRAS,
        (central + avanza_central) % N_LETRAS,
        (derecho + 1) % N_LETRAS,              # el derecho avanza siempre
    ]

def ventanillas(posiciones):
    """Convierte [0, 3, 14] en lo que se lee en las tres ventanillas: 'ADO'."""
    return "".join(chr(ORD_A + p) for p in posiciones)

def numeros(letras):
    """Convierte 'ADO' en la lista [0, 3, 14]."""
    return [ord(c) - ORD_A for c in letras]
'''),
    md("""
## 3. El recorrido de la señal y la función `enigma`

Para cada letra:

1. los rotores avanzan;
2. la letra pasa por el tablero de clavijas (si está conectada, se intercambia);
3. atraviesa los tres rotores de derecha a izquierda;
4. entra en el reflector, que la cambia por otra;
5. recorre de nuevo los tres rotores, de izquierda a derecha, por el camino inverso;
6. pasa otra vez por el tablero de clavijas y se enciende la lámpara.

El anillo desplaza el cableado respecto a la letra que muestra la ventanilla: si un rotor está en la posición `p` con anillo `a`, el cableado está girado `p - a`. Se ve en la función `pasa_rotor`.
"""),
    code('''
def pasa_rotor(letra, rotor, posicion, anillo, ida):
    """Hace pasar un número 0-25 por un rotor, a la ida (hacia el reflector) o a la vuelta."""
    desplazamiento = posicion - anillo     # cuánto está girado el cableado respecto a la entrada fija
    # se entra en el cableado con la letra desplazada...
    entrada = (letra + desplazamiento) % N_LETRAS
    if ida:
        salida = ord(CABLEADOS[rotor][entrada]) - ORD_A       # a la ida se lee el cableado
    else:
        salida = CABLEADOS_INVERSOS[rotor][entrada]           # a la vuelta se lee el cableado al revés
    # ...y a la salida se quita el desplazamiento
    return (salida - desplazamiento) % N_LETRAS

def tabla_clavijas(clavijas):
    """De 'OZ XA PU' a un diccionario de intercambios {'O':'Z', 'Z':'O', ...}; las letras sin clavija quedan como están."""
    cambios = {}
    for pareja in clavijas.split():       # split() separa las parejas escritas con espacios
        a, b = pareja
        cambios[a], cambios[b] = b, a     # el intercambio vale en los dos sentidos
    return cambios

def enigma(texto, rotores, anillos, posiciones, clavijas=""):
    """Cifra (o descifra: es la misma operación) un texto con una Enigma I.

    rotores:    orden de izquierda a derecha, por ejemplo ("I", "II", "III")
    anillos:    letras de los anillos de izquierda a derecha, por ejemplo "AAA"
    posiciones: letras iniciales de las ventanillas, por ejemplo "AAA"
    clavijas:   parejas de letras intercambiadas, por ejemplo "AB CD EF"
    """
    cambios = tabla_clavijas(clavijas)
    anillos_num = numeros(anillos)        # los anillos como números 0-25
    pos = numeros(posiciones)             # las posiciones actuales como números 0-25
    resultado = []
    for letra in normaliza(texto):
        pos = avanza(pos, rotores)                        # 1. primero avanzan los rotores, luego pasa la corriente
        letra = cambios.get(letra, letra)                 # 2. tablero de clavijas (a la ida)
        n = ord(letra) - ORD_A
        for i in (DERECHO, CENTRAL, IZQUIERDO):           # 3. ida: de derecha a izquierda
            n = pasa_rotor(n, rotores[i], pos[i], anillos_num[i], ida=True)
        n = ord(REFLECTOR_B[n]) - ORD_A                   # 4. reflector
        for i in (IZQUIERDO, CENTRAL, DERECHO):           # 5. vuelta: de izquierda a derecha
            n = pasa_rotor(n, rotores[i], pos[i], anillos_num[i], ida=False)
        letra = chr(ORD_A + n)
        resultado.append(cambios.get(letra, letra))       # 6. tablero de clavijas (a la vuelta)
    return "".join(resultado)

print(enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA"))
'''),
    md("""
### Comprobemos que es de verdad Enigma

No basta con que "funcione": una máquina equivocada en un solo cable da textos distintos del original. Comparamos con resultados publicados, que tratamos como **pruebas**: si uno solo no sale, `assert` detiene la celda con un error.

- con rotores I-II-III, anillos `AAA`, posición `AAA`, cinco pulsaciones de la tecla A dan `BDZGO`;
- con los anillos `BBB` dan `EWTYX`;
- la secuencia de las ventanillas (rotores III-II-I, partiendo de `ADO`) muestra el doble paso: `ADP ADQ AER BFS BFT BFU`. Fíjate en el salto de `ADQ` a `AER`, y luego de `AER` a `BFS`, donde el central se mueve dos veces seguidas.
"""),
    code('''
# Pruebas 1 y 2: los dos resultados conocidos, con los anillos AAA y BBB
assert enigma("AAAAA", ("I", "II", "III"), "AAA", "AAA") == "BDZGO"
assert enigma("AAAAA", ("I", "II", "III"), "BBB", "AAA") == "EWTYX"

# Prueba 3: la secuencia de las ventanillas con el doble paso
rotores_prueba = ("III", "II", "I")         # izquierdo III, central II, derecho I
pos = numeros("ADO")                         # partimos de ADO y pulsamos seis teclas
secuencia = []
for _ in range(6):
    pos = avanza(pos, rotores_prueba)        # una tecla = un paso
    secuencia.append(ventanillas(pos))
print("Ventanillas:", " ".join(secuencia))
assert secuencia == ["ADP", "ADQ", "AER", "BFS", "BFT", "BFU"]

print("Todas las pruebas se han superado.")
'''),
    md("""
## 4. Experimentos

### 4.1 La misma tecla pulsada muchas veces

En una sustitución simple (César, parte 1) la misma letra da siempre la misma letra. Aquí no: con cada pulsación cambia el alfabeto. Pulsamos 10.000 veces la tecla `A` y contamos qué se enciende.
"""),
    code('''
from collections import Counter

PULSACIONES = 10_000                # cuántas veces pulsamos la misma tecla
clave = dict(rotores=("II", "I", "V"), anillos="FQM", posiciones="DKT", clavijas="AB CD")

# la misma tecla "A" repetida: "A" * PULSACIONES es una cadena de PULSACIONES letras A
salidas = enigma("A" * PULSACIONES, **clave)
conteo = Counter(salidas)           # cuántas veces ha salido cada letra

print("Letras distintas que han salido:", len(conteo))
print("Cuántas veces ha salido la A:", conteo["A"])
print("Menos frecuente / más frecuente:", min(conteo.values()), "/", max(conteo.values()))
print("Si todas fueran iguales saldrían unas", PULSACIONES // (N_LETRAS - 1), "de cada una (las otras 25 letras)")
assert conteo["A"] == 0              # la A nunca sale: la letra no se cifra como ella misma
'''),
    code('''
import matplotlib.pyplot as plt

# un histograma con las 26 letras: la barra de la A mide cero, las demás tienen casi la misma altura
letras = [chr(ORD_A + k) for k in range(N_LETRAS)]
plt.figure(figsize=(9, 3))
plt.bar(letras, [conteo[c] for c in letras], color="#888")
plt.title(f"Qué se enciende al pulsar {PULSACIONES} veces la tecla A")
plt.ylabel("veces")
plt.show()
'''),
    md("""
Las otras 25 letras salen con frecuencias casi iguales: **las frecuencias están aplanadas**, y el análisis de frecuencias (partes 1, 3 y 4) aquí no sirve. Pero una barra está a cero: la `A`.

### 4.2 Cifrar y descifrar: la misma máquina

El reflector hace que la máquina sea **recíproca**: si con un ajuste dado la letra `X` se convierte en `Y`, con el mismo ajuste `Y` se convierte en `X`. Por eso, para descifrar basta con volver a poner los mismos ajustes y escribir el texto cifrado.
"""),
    code('''
mensaje = "Parte de la mañana: todo tranquilo, sin ningún movimiento"
clave = dict(rotores=("V", "III", "II"), anillos="KAW", posiciones="MEZ", clavijas="AF BG CS DX EK")

cifrado = enigma(mensaje, **clave)
descifrado = enigma(cifrado, **clave)           # misma máquina, misma clave, se escribe el cifrado

print("Mensaje:   ", en_grupos(normaliza(mensaje)))
print("Cifrado:   ", en_grupos(cifrado))
print("Descifrado:", en_grupos(descifrado))
assert descifrado == normaliza(mensaje)         # recuperamos el mensaje
'''),
    md("""
### 4.3 Nunca ella misma, con 10.000 letras al azar

Para estar seguros de que no es casualidad de esa clave: elegimos **claves al azar** (orden de los rotores, anillos, posiciones y 10 clavijas) y letras al azar, y contamos cuántas veces la letra cifrada coincide con la de partida. El generador tiene una semilla fija, así que el resultado es siempre el mismo.
"""),
    code('''
import random

generador = random.Random(2026)      # semilla fija: los mismos números aleatorios en cada ejecución
N_CLAVIJAS = 10                      # las instrucciones alemanas preveían 10 cables
ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def clave_aleatoria():
    """Una clave de Enigma I al azar: rotores, anillos, posiciones y 10 clavijas."""
    barajado = list(ALFABETO)
    generador.shuffle(barajado)      # alfabeto en orden aleatorio: lo usaremos para formar las parejas
    # tomamos las primeras 20 letras (10 parejas) de la baraja
    parejas = [barajado[2 * k] + barajado[2 * k + 1] for k in range(N_CLAVIJAS)]
    return dict(
        rotores=tuple(generador.sample(list(CABLEADOS), N_ROTORES)),       # 3 rotores de 5, en orden
        anillos="".join(generador.choice(ALFABETO) for _ in range(N_ROTORES)),
        posiciones="".join(generador.choice(ALFABETO) for _ in range(N_ROTORES)),
        clavijas=" ".join(parejas),
    )

LETRAS_TOTALES = 10_000
TROZOS = 100                         # 100 claves distintas con 100 letras cada una
coincidencias = 0
for _ in range(TROZOS):
    clave = clave_aleatoria()
    # texto de 100 letras al azar (join une las letras elegidas una a una)
    texto = "".join(generador.choice(ALFABETO) for _ in range(LETRAS_TOTALES // TROZOS))
    cifrado = enigma(texto, **clave)
    # zip empareja letra clara y letra cifrada: contamos los casos en que son iguales
    coincidencias += sum(1 for clara, cifrada in zip(texto, cifrado) if clara == cifrada)

print(f"Letras cifradas: {LETRAS_TOTALES}; letras cifradas como ellas mismas: {coincidencias}")
print(f"Con un cifrado al azar habrían salido unas {LETRAS_TOTALES // N_LETRAS}")
assert coincidencias == 0
'''),
    md("""
Cero de 10.000, frente a las unas 385 que esperaríamos si la máquina eligiera al azar. No es suerte: en el reflector y en el tablero de clavijas las letras están unidas **por parejas** (A con Y, B con R...), y una letra no puede estar unida a sí misma. En cada tecla, la máquina entera es un conjunto de 13 intercambios entre letras distintas.

### Ejercicio 1: las clavijas no cambian la regla

El resultado de arriba era con clavijas. ¿Funciona también **sin** ellas (como la máquina de la marina italiana, que no tenía tablero) y con **13** clavijas (el máximo: conectan las 26 letras)? Escribe dos pruebas en las que cambies `clavijas` y cuenta las coincidencias.
"""),
    md("""
<details>
<summary>Pista</summary>

Copia la celda anterior y sustituye `clave["clavijas"]` después de generarla: para "ninguna clavija" vale la cadena vacía `""`; para 13 parejas, baraja el alfabeto y toma las parejas con `range(13)`. El resultado debe seguir siendo cero.
</details>
"""),
    code('''
# Ejercicio 1: prueba aquí, por ejemplo con clavijas vacías
clave = clave_aleatoria()
clave["clavijas"] = ""              # cambia esta línea para probar otros tableros de clavijas
texto = "".join(generador.choice(ALFABETO) for _ in range(1000))
cifrado = enigma(texto, **clave)
print("Coincidencias:", sum(1 for clara, cifrada in zip(texto, cifrado) if clara == cifrada))
'''),
    md("""
## 5. La palabra probable (*crib*) y el defecto de Enigma

Un mensaje militar suele tener un comienzo o una fórmula previsibles ("nada que informar", un parte del tiempo, una firma). Si imaginamos que una **palabra probable** está en algún lugar del mensaje, podemos probar a colocarla bajo el texto cifrado en cada posición posible:

```
C: ...  Z J V B R O X L D O E W A A ...      texto cifrado
K:         N A D A Q ...                       palabra probable, desplazada una letra cada vez
```

Si en una columna la letra de la palabra es **igual** a la cifrada que hay encima, esa posición es **imposible**: Enigma nunca cifra una letra como ella misma. Llamamos a ese caso **coincidencia**. El trabajo consiste en descartar las posiciones con al menos una coincidencia; las que quedan son las candidatas. La posición es el número de la letra del cifrado bajo la que empieza la palabra, contando desde 1.
"""),
    code('''
def coincidencias_en(cifrado, palabra, posicion):
    """Cuántas columnas tienen la misma letra arriba y abajo, si la palabra empieza en la `posicion` (desde 1)."""
    inicio = posicion - 1                                # en Python se cuenta desde 0
    segmento = cifrado[inicio:inicio + len(palabra)]     # las letras del cifrado que quedan sobre la palabra
    # zip empareja letra cifrada y letra de la palabra: contamos las columnas con la misma letra
    return sum(1 for arriba, abajo in zip(segmento, palabra) if arriba == abajo)

def posiciones_sin_coincidencias(cifrado, palabra):
    """Todas las posiciones (desde 1) en las que la palabra probable no tiene ninguna coincidencia."""
    ultima = len(cifrado) - len(palabra) + 1             # más allá de esta posición la palabra se saldría del mensaje
    return [p for p in range(1, ultima + 1) if coincidencias_en(cifrado, palabra, p) == 0]

def muestra_deslizamiento(cifrado, palabra):
    """Imprime, para cada posición, el número de coincidencias."""
    ultima = len(cifrado) - len(palabra) + 1
    for p in range(1, ultima + 1):
        n = coincidencias_en(cifrado, palabra, p)
        print(f"posición {p:2d}: {n} coincidencias" + ("   <-- posible" if n == 0 else ""))
'''),
    md("""
Probemos con un ejemplo **construido aquí**, con una clave elegida al azar: ciframos un parte y suponemos que acertamos la palabra `RADIOAVERIADA`. La función descarta una parte de las posiciones equivocadas, pero **nunca** la verdadera (en la verdadera la palabra está de verdad cifrada, y por eso no tiene coincidencias).
"""),
    code('''
parte = "ZONA OESTE RADIO AVERIADA REPARACION EN CURSO SIN CONTACTO"
palabra = "RADIOAVERIADA"
clave = clave_aleatoria()
cifrado_ej = enigma(parte, **clave)

posicion_real = normaliza(parte).index(palabra) + 1    # index dice dónde empieza, desde 0: sumamos 1
print("Cifrado:", en_grupos(cifrado_ej))
print("La palabra está de verdad en la posición", posicion_real)
muestra_deslizamiento(cifrado_ej, palabra)
assert posicion_real in posiciones_sin_coincidencias(cifrado_ej, palabra)   # la posición real nunca tiene coincidencias
'''),
    md("""
Nota: **la posición verdadera nunca puede descartarse**, pero una posición equivocada puede sobrevivir por suerte. La prueba elimina, no encuentra: lo veremos más adelante con números.

### Ejercicio 2: ¿dónde está la palabra probable?

Un mensaje nuevo, cifrado con una clave que aquí **no** te decimos, y una palabra probable que sabemos que está en el texto (como un "sin movimientos" al final de un parte): `SINMOVIMIENTOS`.
El texto cifrado es este (33 letras):

```
KGOST FVXIR RFMEM MFPOE NINFM OJFXR TCS
```

Usa las funciones de arriba para encontrar dónde está la palabra. Luego escribe el número en `mi_posicion` y ejecuta la celda: solo te dice si has acertado.
"""),
    md("""
<details>
<summary>Pista</summary>

Llama a `muestra_deslizamiento(CIFRADO_EJ2, CRIB_EJ2)` y mira qué posiciones tienen cero coincidencias. Si solo queda una, es esa; si quedan dos o más, comprueba que no se te haya escapado nada (basta **una** coincidencia para descartar una posición).
</details>
"""),
    code('''
CIFRADO_EJ2 = normaliza("KGOST FVXIR RFMEM MFPOE NINFM OJFXR TCS")
CRIB_EJ2 = "SINMOVIMIENTOS"

# Prueba aquí: por ejemplo muestra_deslizamiento(CIFRADO_EJ2, CRIB_EJ2)

mi_posicion = None                  # escribe aquí el número de la posición (desde 1)

def verifica(posicion):
    """Dice solo si la posición es la correcta, sin revelar nada más."""
    correctas = posiciones_sin_coincidencias(CIFRADO_EJ2, CRIB_EJ2)
    if posicion is None:
        print("Escribe en mi_posicion el número que has encontrado.")
    elif posicion in correctas and len(correctas) == 1:
        print("Correcto: es la única posición sin coincidencias.")
    else:
        print("No es esta: revisa las coincidencias.")

verifica(mi_posicion)
'''),
    md("""
Si quieres seguir: la clave del mensaje del ejercicio 2 y su descifrado están en la celda final, al fondo del cuaderno, después de la estadística y del bonus.

### ¿Qué tan fuerte es la prueba? Una estadística

La prueba de las coincidencias es útil, pero no es mágica. Con una palabra probable de `L` letras, una posición **equivocada** al azar sobrevive cuando en las `L` columnas las dos letras son distintas. Si las letras fueran aleatorias, cada una es distinta con probabilidad 25/26, así que sobrevive con probabilidad `(25/26)^L`.

Para `L = 16` esto vale aproximadamente 0,53: **más de la mitad de las posiciones equivocadas sobrevive**. Midámoslo con la máquina: ciframos muchos textos aleatorios de 40 letras con una clave aleatoria, ponemos una palabra probable (tomada del propio texto) en una posición aleatoria y vemos cuántas de las posiciones **equivocadas** superan la prueba.
"""),
    code('''
LONGITUD_MENSAJE = 40               # letras por mensaje
PRUEBAS = 1000                      # cuántos mensajes simulamos para cada longitud de la palabra
LONGITUDES_PALABRA = [4, 8, 12, 16, 20]

def fraccion_supervivientes(longitud_palabra):
    """Entre las posiciones equivocadas, ¿qué fracción no tiene ninguna coincidencia? (palabra y texto aleatorios)"""
    supervivientes = totales = 0
    for _ in range(PRUEBAS):
        clave = clave_aleatoria()
        # texto claro aleatorio: letras elegidas una a una
        claro = "".join(generador.choice(ALFABETO) for _ in range(LONGITUD_MENSAJE))
        ultima = LONGITUD_MENSAJE - longitud_palabra + 1          # posiciones posibles, de 1 a `ultima`
        real = generador.randint(1, ultima)                       # dónde "escondemos" la palabra probable
        palabra = claro[real - 1:real - 1 + longitud_palabra]
        cifrado = enigma(claro, **clave)
        assert real in posiciones_sin_coincidencias(cifrado, palabra)   # la posición real nunca se descarta
        # entre las demás posiciones contamos cuántas quedan sin coincidencias
        equivocadas = [p for p in range(1, ultima + 1) if p != real]
        totales += len(equivocadas)
        supervivientes += sum(1 for p in equivocadas if coincidencias_en(cifrado, palabra, p) == 0)
    return supervivientes / totales

print("longitud palabra | equivocadas que sobreviven | previsión (25/26)^L")
for L in LONGITUDES_PALABRA:
    medida = fraccion_supervivientes(L)
    prevision = (N_LETRAS - 1) / N_LETRAS
    print(f"{L:16d} | {medida:26.1%} | {prevision ** L:.1%}")
'''),
    md("""
La medida sigue a la previsión. La prueba **reduce** el número de posiciones posibles, pero con una palabra de 16 letras no basta para dejar una sola: en el rompecabezas del ejercicio 2 el mensaje se eligió a propósito para que quede una única posición. En la realidad quedaban muchas, y comprobar cada una con todas las claves posibles era trabajo de máquina. La **bombe** de Turing (la máquina de Bletchley Park) se construyó para automatizar justo este paso: para cada posición candidata, descartar los ajustes de la máquina que llevan a una contradicción.

### Ejercicio 3: palabras cortas y palabras largas

Con la tabla de arriba responde: ¿qué longitud debería tener una palabra probable para que sobreviva menos de una posición equivocada de cada diez? (Con textos aleatorios la respuesta sorprende.) Cambia `LONGITUDES_PALABRA` (y prueba también a reducir `PRUEBAS` si va lento).
"""),
    md("""
<details>
<summary>Pista</summary>

Busca la `L` para la que `(25/26)^L` baja de 0,10: resuélvelo con un logaritmo, `L > log(0,10) / log(25/26)`. Luego compruébalo con la función.
</details>
"""),
    code('''
# Ejercicio 3: prueba aquí
import math

# longitud mínima L para la que (25/26)^L queda por debajo del umbral: se resuelve la desigualdad con logaritmos
UMBRAL = 0.10
print("La fórmula sugiere L >=", math.ceil(math.log(UMBRAL) / math.log((N_LETRAS - 1) / N_LETRAS)))
'''),
    md("""
## 6. Bonus: probar todas las posiciones iniciales

Supongamos que conocemos el orden de los rotores y los anillos, que **no hay** tablero de clavijas (como en la máquina de la marina italiana) y que sabemos dónde está una palabra probable. Falta descubrir la **posición inicial**: 26 × 26 × 26 = 17.576 posibilidades. Un ordenador las prueba todas: descifra el mensaje con cada una y comprueba si en el sitio correcto aparece la palabra.

Construimos un ejemplo nuevo y vemos cuánto tiempo hace falta.
"""),
    code('''
import itertools
import time

# Un mensaje nuevo, con una clave elegida aquí (quien investiga no la conoce, salvo rotores y anillos)
ROTORES_BONUS = ("IV", "I", "III")
ANILLOS_BONUS = "DKM"
POSICION_SECRETA = "QXB"
MENSAJE_BONUS = "Parte de la tarde sin novedades en el frente norte"
PALABRA_BONUS = "SINNOVEDADES"

claro = normaliza(MENSAJE_BONUS)
cifrado_bonus = enigma(claro, ROTORES_BONUS, ANILLOS_BONUS, POSICION_SECRETA)   # sin clavijas
posicion_palabra = claro.index(PALABRA_BONUS)                                   # dónde está la palabra (desde 0)
print("Cifrado:", en_grupos(cifrado_bonus))

def prueba_todas_las_posiciones(cifrado, palabra, inicio, rotores, anillos):
    """Prueba las 26^3 posiciones iniciales y devuelve las que hacen aparecer la palabra en el sitio correcto."""
    fin = inicio + len(palabra)
    encontradas = []
    # product prueba todas las ternas de letras AAA, AAB, ..., ZZZ
    for terna in itertools.product(ALFABETO, repeat=3):
        posiciones = "".join(terna)
        # basta con descifrar hasta el final de la palabra: las letras posteriores no hacen falta
        if enigma(cifrado[:fin], rotores, anillos, posiciones)[inicio:] == palabra:
            encontradas.append(posiciones)
    return encontradas

inicio_cronometro = time.perf_counter()
encontradas = prueba_todas_las_posiciones(cifrado_bonus, PALABRA_BONUS, posicion_palabra, ROTORES_BONUS, ANILLOS_BONUS)
segundos = time.perf_counter() - inicio_cronometro

print(f"Posiciones probadas: {N_LETRAS ** N_ROTORES}; tiempo: {segundos:.1f} segundos")
print("Posiciones iniciales que hacen aparecer la palabra:", encontradas)
assert POSICION_SECRETA in encontradas
'''),
    md("""
Unos pocos segundos (en Colab depende de la máquina). Pero **este es el caso fácil**: orden de los rotores y anillos conocidos, ninguna clavija.

¿Qué pasa si quitamos las simplificaciones? Multiplicando por lo que no sabemos:

- anillos desconocidos: ×17.576 (aunque el anillo izquierdo cuenta poco: el número real es más bajo);
- orden de los rotores desconocido: ×60;
- con 10 clavijas: ×150 billones aproximadamente (150.738.274.937.250).

El mismo programa tardaría tiempos irreales.
"""),
    code('''
CLAVIJAS_10_CABLES = 150_738_274_937_250   # formas de conectar 10 parejas de letras (valor teórico)
ORDENES_ROTORES = 60                        # 5 x 4 x 3: tres rotores elegidos entre cinco, en orden
COMBINACIONES_ANILLOS = N_LETRAS ** (N_ROTORES - 1)   # el anillo izquierdo no cambia nada: 26 x 26 = 676

probadas_por_segundo = N_LETRAS ** N_ROTORES / segundos      # velocidad medida aquí
todo = (N_LETRAS ** N_ROTORES) * COMBINACIONES_ANILLOS * ORDENES_ROTORES * CLAVIJAS_10_CABLES
SEGUNDOS_ANIO = 365 * 24 * 3600
print(f"Claves totales por probar: {todo:.2e}")
print(f"A esta velocidad ({probadas_por_segundo:,.0f} por segundo) harían falta {todo / probadas_por_segundo / SEGUNDOS_ANIO:.1e} años")
'''),
    md("""
Por eso la fuerza bruta no bastaba, ni siquiera con los ordenadores de hoy. Hacían falta el defecto "nunca ella misma", la palabra probable y máquinas como la bombe, que trabajaban con **restricciones**, sin probar las claves una a una.

## 7. Solución del ejercicio 2

Si lo has resuelto, o si quieres comprobarlo, abre aquí. **Spoiler del ejercicio 2.**

<details>
<summary>Solución (abre solo al final)</summary>

El mensaje del ejercicio 2 se cifró con rotores V, I, II (de izquierda a derecha), anillos `YQN`, posición inicial `VQC`, sin clavijas. La celda de abajo lo descifra con esa clave y muestra que la palabra probable empieza en la posición que has encontrado.
</details>
"""),
    code('''
# Solución del ejercicio 2: misma máquina, misma clave, se escribe el cifrado
clave_ej2 = dict(rotores=("V", "I", "II"), anillos="YQN", posiciones="VQC")
descifrado = enigma(CIFRADO_EJ2, **clave_ej2)
print("Descifrado:", descifrado)
print("Posiciones sin coincidencias:", posiciones_sin_coincidencias(CIFRADO_EJ2, CRIB_EJ2))
print("La palabra empieza en la posición", descifrado.index(CRIB_EJ2) + 1)
assert descifrado.index(CRIB_EJ2) + 1 == 17
'''),
    md(f"""
## Para seguir

- La historia de Enigma, de las otras máquinas de rotores y el rompecabezas para resolver a mano están en el **[artículo de la parte 7]({ART})**.
- Todos los capítulos de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Cableados de los rotores y del reflector: los históricos de Enigma I (fuente: Crypto Museum). Los mensajes de este cuaderno son inventados.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)

# Ejecuta una copia para validar que cada celda (y cada assert) funciona; se conserva el archivo limpio salvo con --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace", "--ExecutePreprocessor.timeout=600", str(copy)]
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print("execution OK")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
