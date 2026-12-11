"""Construye el cuaderno en español de 'Criptografía, parte 10' (intercambio de claves: Diffie-Hellman, RSA, longitud de las claves).

Usage: python tools/build_scambio_chiavi_es.py [repo-root] [--keep-outputs]

The notebook is written clean (no outputs). The builder then executes a copy of it with nbconvert to check
that every cell and every assert runs; with --keep-outputs the executed copy (with plots) replaces the clean file.
Numbers deliberately differ from the article (its puzzle, its worked example and its 3 x 5 example).
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
KEEP_OUTPUTS = "--keep-outputs" in sys.argv
ROOT = Path(ARGS[0]) if ARGS else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/10-intercambio-de-claves-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART = f"https://coinback.page/es/blog/edu/criptografia-parte-10/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"

# Numbers of the exercises, solved here so that the hidden solutions in the markdown are computed, never typed by hand.
EX1_BASE, EX1_ESP, EX1_MOD = 7, 222, 19
EX1_RIS = pow(EX1_BASE, EX1_ESP, EX1_MOD)
EX2_P, EX2_Q, EX2_E, EX2_MSG = 31, 37, 7, 500
EX2_N, EX2_PHI = EX2_P * EX2_Q, (EX2_P - 1) * (EX2_Q - 1)
assert math.gcd(EX2_E, EX2_PHI) == 1 and EX2_MSG < EX2_N
EX2_D = pow(EX2_E, -1, EX2_PHI)
EX2_CIF = pow(EX2_MSG, EX2_E, EX2_N)
EX3_P, EX3_G, EX3_SEGRETO_A, EX3_SEGRETO_B = 101, 2, 37, 64
EX3_A, EX3_B = pow(EX3_G, EX3_SEGRETO_A, EX3_P), pow(EX3_G, EX3_SEGRETO_B, EX3_P)
EX3_K = pow(EX3_B, EX3_SEGRETO_A, EX3_P)
assert EX3_K == pow(EX3_A, EX3_SEGRETO_B, EX3_P)
# the three exercises must not reuse the article's numbers
assert EX3_P not in (13, 53) and EX2_N != 15 and EX3_A not in (7, 12)
assert len(str(2 ** 2048)) == 617   # a 2048-bit number has 617 decimal digits (used in the text)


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
# Intercambio de claves en Python: Diffie-Hellman, RSA y la longitud de las claves

Este es el laboratorio de la **[parte 10 de la serie sobre criptografía]({ART})** de CoinBack Edu.
En el artículo están la historia y el rompecabezas para resolver a mano: **resuélvelo primero allí**, aquí no está su solución. En este cuaderno usamos otros números.

Trabajamos en seis pasos:

1. la **aritmética del reloj** (resto y potencias), a mano y con `pow()`;
2. el **intercambio de claves de Diffie-Hellman** con números pequeños, con los secretos que elijas tú;
3. **Eva**, que oye la línea pública, prueba todos los exponentes: cuánto tiempo hace falta al crecer p, y por qué los números reales tienen unas 617 cifras;
4. un **RSA en miniatura**: generar las claves con primos pequeños, cifrar y descifrar;
5. la **factorización** por división y cómo crece el tiempo con el número de cifras;
6. tres **ejercicios** para ti, con las soluciones ocultas.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Ejecuta las celdas en orden. Puedes cambiar cualquier línea, no rompes nada. Todo el cuaderno se ejecuta en menos de medio minuto.
"""),
    md("""
## 1. La aritmética del reloj

El **resto** de una división es lo que sobra: 47 entre 5 da 9 y sobran 2, porque 47 = 9 × 5 + 2. En Python el resto se escribe con `%`: `47 % 5` vale 2.

Un reloj funciona así: si son las 9 y sumas 5 horas, la esfera marca 2, no 14. El **módulo** es el número de horas de la esfera (aquí 12): tras cada vuelta completa se vuelve a empezar desde 0.

Un **exponente** dice cuántas veces se multiplica un número (la **base**) por sí mismo: 2^4 = 2 × 2 × 2 × 2 = 16. En Python la potencia se escribe `**`.

Un **número primo** es un número mayor que 1 divisible solo entre 1 y entre sí mismo (7, 23, 101). La esfera del intercambio de claves tiene un número primo de horas, que llamamos **p**.
"""),
    code('''
# Resto y reloj de 12 horas
DIVIDENDO, DIVISOR = 47, 5
print(f"{DIVIDENDO} = {DIVIDENDO // DIVISOR} x {DIVISOR} + {DIVIDENDO % DIVISOR}")   # // = cociente entero, % = resto

HORAS_ESFERA = 12
HORA_DE_PARTIDA, HORAS_A_SUMAR = 9, 5
print("hora en la esfera:", (HORA_DE_PARTIDA + HORAS_A_SUMAR) % HORAS_ESFERA)


# Potencia modular "a mano": (base, exponente, módulo) -> base^exponente mod módulo, multiplicando paso a paso
def potencia_mod_a_mano(base, exponente, modulo):
    resultado = 1
    for _ in range(exponente):                      # _ = no necesitamos el contador, solo la repetición
        resultado = (resultado * base) % modulo     # se toma el resto en cada paso: los números siguen siendo pequeños
    return resultado


# Las potencias de una base en una esfera de P_EJEMPLO horas: salen "mezcladas", sin un orden evidente
P_EJEMPLO, BASE_EJEMPLO = 23, 5
potencias = [potencia_mod_a_mano(BASE_EJEMPLO, e, P_EJEMPLO) for e in range(1, P_EJEMPLO)]   # exponentes de 1 a 22
print(f"potencias de {BASE_EJEMPLO} en una esfera de {P_EJEMPLO} horas:", potencias)
assert sorted(potencias) == list(range(1, P_EJEMPLO))   # las 22 potencias son todos los números de 1 a 22, cada uno una vez

# Python tiene una función ya hecha y mucho más rápida: pow(base, exponente, módulo)
assert all(potencia_mod_a_mano(BASE_EJEMPLO, e, P_EJEMPLO) == pow(BASE_EJEMPLO, e, P_EJEMPLO) for e in range(1, 200))
print("pow() da los mismos resultados")

# Con 3 argumentos pow() nunca calcula el número enorme: lo resuelve en unas decenas de pasos aunque el exponente tenga 100 cifras
EXPONENTE_ENORME = 10 ** 100
print("pow con exponente de 101 cifras:", pow(BASE_EJEMPLO, EXPONENTE_ENORME, P_EJEMPLO))
'''),
    md("""
Hacer la potencia **es fácil y rápido** (`pow`, incluso con números gigantes). Volver atrás, es decir, pasar del resultado al exponente, no tiene atajo: es el **logaritmo discreto**, y la seguridad del intercambio de claves se apoya en esa dificultad.

Fíjate también en que en la esfera de 23 horas las potencias de 5 pasan por **todos** los números de 1 a 22. La base 5 está "bien elegida". No todas las bases lo logran: prueba a cambiar `BASE_EJEMPLO` por 2 o por 22 y vuelve a ejecutar (el `assert` se detiene y te dice dónde).
"""),
    md("""
## 2. Diffie-Hellman con números pequeños

Alice y Bob quieren acordar una **clave** (un número secreto) hablando por una línea que Eva puede oír. Proceden así:

1. Hacen públicos el módulo **p** y la base **g**.
2. Alice elige un número secreto **a** y envía **A = g^a mod p**. Bob elige **b** y envía **B = g^b mod p**.
3. Alice calcula **B^a mod p** y Bob calcula **A^b mod p**. El resultado es el mismo, porque los dos obtienen g^(a·b) mod p: es la **clave compartida K**.

Eva conoce p, g, A y B, pero ni a ni b.
"""),
    code('''
P_DH, G_DH = 23, 5              # públicos: módulo (primo) y base
SECRETO_ALICE = 9               # el secreto de Alice: cámbialo (un número de 2 a 21)
SECRETO_BOB = 14                # el secreto de Bob: cambia también este


# Número público: (base, secreto, módulo) -> base^secreto mod módulo, lo que se puede decir en voz alta
def numero_publico(g, secreto, p):
    return pow(g, secreto, p)


A = numero_publico(G_DH, SECRETO_ALICE, P_DH)    # Alice envía A
B = numero_publico(G_DH, SECRETO_BOB, P_DH)      # Bob envía B
print(f"Eva oye: p = {P_DH}, g = {G_DH}, A = {A}, B = {B}")

clave_alice = pow(B, SECRETO_ALICE, P_DH)        # Alice usa el número de Bob y su propio secreto
clave_bob = pow(A, SECRETO_BOB, P_DH)            # Bob usa el número de Alice y su propio secreto
print("clave de Alice:", clave_alice)
print("clave de Bob:  ", clave_bob)
assert clave_alice == clave_bob                  # la misma clave, sin que ningún secreto se haya dicho nunca

# La clave se usa con un cifrado ordinario: aquí el desplazamiento de César (parte 1 de la serie).
ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"          # 26 letras, sin la Ñ ni acentos
LONGITUD_ALFABETO = len(ALFABETO)


# César: (texto, desplazamiento) -> texto con cada letra desplazada hacia delante tantos lugares (hacia atrás si es negativo)
def cesar(texto, desplazamiento):
    return "".join(ALFABETO[(ALFABETO.index(c) + desplazamiento) % LONGITUD_ALFABETO] for c in texto)


PALABRA = "ATARDECER"
desplazamiento = clave_alice % LONGITUD_ALFABETO
assert desplazamiento != 0, "con desplazamiento 0 la palabra no cambiaría: elige otros secretos"
cifrada = cesar(PALABRA, desplazamiento)         # Alice cifra con la clave compartida
print(f"Alice cifra {PALABRA} con desplazamiento {desplazamiento}: {cifrada}")
print("Bob descifra:", cesar(cifrada, -clave_bob % LONGITUD_ALFABETO))   # -K mod 26 = desplazarse hacia atrás K lugares
assert cesar(cifrada, -clave_bob % LONGITUD_ALFABETO) == PALABRA
'''),
    md("""
Diffie-Hellman **no cifra el mensaje**: solo sirve para que Alice y Bob acuerden una clave, que después usan con un cifrado cualquiera.

Prueba a cambiar los dos secretos y vuelve a ejecutar. Prueba también con un módulo mayor: **p = 101** y **g = 2** (también aquí las potencias de 2 pasan por todos los números de 1 a 100).
"""),
    md("""
## 3. Eva prueba todos los exponentes

Eva quiere hallar a a partir de A: busca el exponente que da A. Como no conoce atajos, **prueba 1, 2, 3, ...** hasta que `g^exponente mod p` vale A. El número de intentos es como máximo p − 1.

Con un módulo pequeño basta un instante. Midamos cuánto tiempo hace falta **al crecer p**. Elegimos primos de 3, 4, 5, 6 y 7 cifras y, para medir el peor caso, un secreto cercano al final de la vuelta (el peor caso: Eva debe probar casi todos).
"""),
    code('''
import math
import time
import numpy as np
import matplotlib.pyplot as plt


# Primalidad por división: n es primo si ningún número de 2 a la raíz de n lo divide
def es_primo(n):
    if n < 2:
        return False
    divisor = 2
    while divisor * divisor <= n:           # basta llegar a la raíz de n
        if n % divisor == 0:
            return False
        divisor += 1
    return True


# Primo siguiente: (n) -> el menor primo mayor o igual que n
def primo_desde(n):
    while not es_primo(n):
        n += 1
    return n


# Divisores primos de un número (sin repeticiones): sirven para reconocer una base "bien elegida"
def divisores_primos(n):
    primos, d = set(), 2
    while d * d <= n:
        while n % d == 0:
            primos.add(d)
            n //= d
        d += 1
    if n > 1:
        primos.add(n)
    return primos


# Base bien elegida: la menor g cuyas potencias pasan por todos los números de 1 a p-1
def hallar_base(p):
    for g in range(2, p):
        # g sirve si g^((p-1)/q) mod p no es 1 para ningún divisor primo q de p-1
        if all(pow(g, (p - 1) // q, p) != 1 for q in divisores_primos(p - 1)):
            return g


# Ataque de Eva: (g, A, p) -> (exponente hallado, número de intentos), probando 1, 2, 3, ... uno a uno
def logaritmo_discreto(g, A, p):
    valor = 1
    for exponente in range(1, p):
        valor = (valor * g) % p             # g^exponente mod p, un paso cada vez
        if valor == A:
            return exponente, exponente


CIFRAS_A_PROBAR = [3, 4, 5, 6, 7]           # cuántas cifras tiene p (cada fila tiene una más: 10 veces mayor)
DISTANCIA_AL_FINAL = 2                      # el secreto es p - 2: casi el último exponente posible
filas = []                                  # (cifras, p, intentos, segundos)
for cifras in CIFRAS_A_PROBAR:
    p = primo_desde(10 ** (cifras - 1))     # el menor primo con ese número de cifras
    g = hallar_base(p)
    secreto = p - DISTANCIA_AL_FINAL
    A_prueba = pow(g, secreto, p)
    t0 = time.perf_counter()                # reloj de alta resolución
    hallado, intentos = logaritmo_discreto(g, A_prueba, p)
    segundos = time.perf_counter() - t0
    assert pow(g, hallado, p) == A_prueba   # Eva ha hallado un exponente que funciona
    filas.append((cifras, p, intentos, segundos))
    print(f"p con {cifras} cifras ({p:>8}): {intentos:>8} intentos, {segundos:8.4f} segundos")

cifras_v, p_v, intentos_v, seg_v = zip(*filas)   # zip(*...) separa las columnas de la tabla
fig, eje = plt.subplots(figsize=(6, 3.8))
eje.loglog(p_v, intentos_v, "o-", color="#555555")   # escala logarítmica en ambos ejes: 10 veces p = unas 10 veces los intentos
eje.set_xlabel("p (escala logarítmica)")
eje.set_ylabel("intentos de Eva (escala logarítmica)")
eje.set_title("Probar todos los exponentes")
plt.tight_layout()
plt.show()
'''),
    md("""
Cada cifra más en p multiplica los intentos (y el tiempo) por unos **10**. El tiempo crece como p, es decir, de forma **exponencial respecto al número de cifras**. Hagamos la cuenta para un p real.

Un número de **2048 bits** tiene **617 cifras decimales**. ¿Cuánto tardaría Eva con el mismo método, suponiendo además un ordenador mucho más rápido que el nuestro?
"""),
    code('''
CIFRAS_P_REAL = 617                         # cifras decimales de un número de 2048 bits
SEGUNDOS_ANIO = 365 * 24 * 3600
EDAD_UNIVERSO_ANIOS = 13.8e9                # unos 13 800 millones de años
FACTOR_VELOCIDAD = 10 ** 9                  # hipótesis generosa: mil millones de veces más rápido que nuestro código

segundos_por_intento = seg_v[-1] / intentos_v[-1]               # medido en la última fila
log10_intentos = CIFRAS_P_REAL - 1                              # unos 10^616 intentos
log10_anios = (log10_intentos + math.log10(segundos_por_intento / FACTOR_VELOCIDAD)
               - math.log10(SEGUNDOS_ANIO))                     # logaritmos: los números son demasiado grandes para un float
print(f"intentos: unos 10^{log10_intentos}")
print(f"años: unos 10^{log10_anios:.0f}")
print(f"edad del universo: unos 10^{math.log10(EDAD_UNIVERSO_ANIOS):.0f} años")
assert log10_anios > 500
'''),
    md("""
Conclusión: probar todos los exponentes no es una opción. Con p de 7 cifras un portátil lo resuelve en una fracción de segundo; con 617 cifras el tiempo supera en cientos de órdenes de magnitud la edad del universo.

Una precisión honesta: probarlo todo es el método **peor**. Para los números reales existen algoritmos mucho más astutos, que exigen menos trabajo. Por eso los tamaños reales se eligen mucho mayores de lo que bastaría contra la sola prueba de todos los exponentes, y por eso organismos de normalización como el NIST indican 2048 bits como mínimo.
"""),
    md("""
## 4. RSA en miniatura

RSA (de las iniciales de Rivest, Shamir y Adleman) es otro sistema de clave pública: dos claves distintas, una para **cifrar** (pública) y otra para **descifrar** (privada). Se genera así:

1. Elige dos números primos **p** y **q** y calcula **n = p × q**.
2. Calcula **φ = (p − 1) × (q − 1)**. Es el número secreto de "vueltas" que sirve para construir la clave privada.
3. Elige un exponente público **e** que no tenga divisores en común con φ.
4. Calcula el exponente privado **d** tal que **e × d** deje resto 1 al dividir entre φ (`pow(e, -1, phi)` lo hace).

La clave pública es la pareja (n, e). Para cifrar un número **m** menor que n: **c = m^e mod n**. Para descifrar: **m = c^d mod n**.
"""),
    code('''
P_RSA, Q_RSA = 47, 59           # los dos primos secretos (pequeñísimos: es un juguete)
E_RSA = 17                      # exponente público
NUMERO_A_CIFRAR = 1234          # debe ser menor que n

assert es_primo(P_RSA) and es_primo(Q_RSA) and P_RSA != Q_RSA
n = P_RSA * Q_RSA                                   # parte pública de la clave
phi = (P_RSA - 1) * (Q_RSA - 1)                     # se mantiene en secreto
assert math.gcd(E_RSA, phi) == 1                    # gcd = máximo común divisor: e y phi no deben tener ninguno
d = pow(E_RSA, -1, phi)                             # exponente privado (inverso de e módulo phi)
print(f"clave pública: n = {n}, e = {E_RSA}")
print(f"clave privada: d = {d}   (phi = {phi} sigue en secreto)")
assert (E_RSA * d) % phi == 1

assert NUMERO_A_CIFRAR < n
cifrado = pow(NUMERO_A_CIFRAR, E_RSA, n)            # cifra con la clave PÚBLICA
descifrado = pow(cifrado, d, n)                     # descifra con la clave PRIVADA
print(f"{NUMERO_A_CIFRAR} -> {cifrado} -> {descifrado}")
assert descifrado == NUMERO_A_CIFRAR

# Un texto corto: cada letra se convierte en un número (A = 1, ..., Z = 26) y se cifra sola
PALABRA_RSA = "ABUELA"
numeros = [ALFABETO.index(c) + 1 for c in PALABRA_RSA]      # +1 porque el 0 se cifraría como 0
cifrados = [pow(m, E_RSA, n) for m in numeros]
print(PALABRA_RSA, "->", numeros, "->", cifrados)
vuelta = "".join(ALFABETO[pow(c, d, n) - 1] for c in cifrados)
assert vuelta == PALABRA_RSA
print("descifrada:", vuelta)
'''),
    md("""
Atención: la A aparece dos veces en "ABUELA" y **da las dos veces el mismo número cifrado**. Cifrar letra por letra es un cifrado de sustitución, y las frecuencias de las letras (parte 4 de la serie) lo rompen en un momento. El RSA real cifra bloques grandes, con precauciones adicionales. Aquí interesa el mecanismo.

La seguridad está aquí: quien conoce solo (n, e) puede obtener d si logra **factorizar n**, es decir, volver a encontrar p y q. Con n = 2773 es fácil. Veamos cómo crece el esfuerzo.
"""),
    md("""
## 5. Factorizar por división

El método más sencillo es la **división de prueba**: se intenta dividir n entre 2, 3, 4, ... hasta que una división sea exacta. Basta llegar a la raíz cuadrada de n. Con números de muchas cifras el trabajo crece deprisa. Medimos con n = p × q, donde p y q tienen 3, 4, 5, 6 y 7 cifras (peor caso: los dos factores son parecidos).
"""),
    code('''
# Factorización por división: (n) -> (primer factor hallado, divisiones probadas); divisores impares después del 2
def factorizar(n):
    if n % 2 == 0:
        return 2, 1
    probados = 1
    divisor = 3
    while divisor * divisor <= n:           # más allá de la raíz de n no puede haber un factor menor
        probados += 1
        if n % divisor == 0:
            return divisor, probados
        divisor += 2                        # solo números impares
    return n, probados                      # ningún divisor: n es primo


# Eva contra el RSA en miniatura de la sección anterior: recupera p y q a partir de n y luego la clave privada
factor, _ = factorizar(n)
assert factor in (P_RSA, Q_RSA)
phi_de_eva = (factor - 1) * (n // factor - 1)
d_de_eva = pow(E_RSA, -1, phi_de_eva)
print(f"Eva ha factorizado {n} = {factor} x {n // factor} y ha obtenido d = {d_de_eva}")
assert d_de_eva == d

# Cuánto crece el trabajo con las cifras
filas_f = []                                # (cifras de n, divisiones probadas, segundos)
for cifras in [3, 4, 5, 6, 7]:
    primo_p = primo_desde(10 ** (cifras - 1))   # factor menor: el primo con "cifras" cifras
    primo_q = primo_desde(primo_p + 1)          # el primo siguiente: los dos factores están cerca
    numero = primo_p * primo_q
    t0 = time.perf_counter()
    hallado, probados = factorizar(numero)
    segundos = time.perf_counter() - t0
    assert hallado == primo_p
    filas_f.append((len(str(numero)), probados, segundos))
    print(f"n con {len(str(numero)):>2} cifras: {probados:>8} divisiones, {segundos:8.4f} segundos")

cifras_n, divisiones, segundos_f = zip(*filas_f)
fig, eje = plt.subplots(figsize=(6, 3.8))
eje.semilogy(cifras_n, divisiones, "o-", color="#555555")   # escala logarítmica en vertical: una recta = crecimiento exponencial
eje.set_xlabel("cifras de n")
eje.set_ylabel("divisiones probadas (escala logarítmica)")
eje.set_title("Factorizar por división")
plt.tight_layout()
plt.show()

razon = divisiones[-1] / divisiones[-2]     # cuántas veces aumenta el trabajo al pasar a un n con 2 cifras más
print(f"con 2 cifras más en n el trabajo es unas {razon:.0f} veces mayor")
assert 5 < razon < 20                       # unas 10 veces cada 2 cifras: el trabajo crece como la raíz de n
'''),
    md("""
Cada **dos** cifras más en n el trabajo por división crece unas **10 veces**: crece como la raíz cuadrada de n. Para un n de 617 cifras harían falta unas 10^308 divisiones. También aquí existen métodos mucho más astutos que la división de prueba, que los investigadores han usado para factorizar números de cientos de cifras; pero ningún método conocido hace fácil un n bien elegido de 617 cifras. Por eso la clave RSA se alarga con los años en lugar de quedarse como está.
"""),
    md(f"""
## 6. Tres ejercicios para ti

Primero inténtalo tú; después abre la solución.

**Ejercicio 1: potencia en la esfera.** ¿Cuánto es {EX1_BASE}^{EX1_ESP} mod {EX1_MOD}? Calcúlalo con `pow` y después, si quieres, con `potencia_mod_a_mano`.
"""),
    code(f'''
# Ejercicio 1
print(pow({EX1_BASE}, {EX1_ESP}, {EX1_MOD}))   # después prueba a cambiar los números
'''),
    md(f"""
<details>
<summary>Solución del ejercicio 1</summary>

El resultado es **{EX1_RIS}**. El código `pow({EX1_BASE}, {EX1_ESP}, {EX1_MOD})` lo calcula directamente. Si pruebas las potencias de {EX1_BASE} en la esfera de {EX1_MOD} horas con `potencia_mod_a_mano`, verás que se repiten por vueltas: por eso incluso un exponente enorme da un número pequeño.
</details>
"""),
    md(f"""
**Ejercicio 2: un RSA tuyo.** Con p = {EX2_P}, q = {EX2_Q} y e = {EX2_E}, halla n, φ y d; después cifra el número {EX2_MSG} y comprueba que al descifrar vuelve a salir {EX2_MSG}.
"""),
    code(f'''
# Ejercicio 2: escribe tú el código, usando las variables de la sección 4 como modelo
P_EJ, Q_EJ, E_EJ, MSG_EJ = {EX2_P}, {EX2_Q}, {EX2_E}, {EX2_MSG}
# n = ...
# phi = ...
# d = pow(E_EJ, -1, phi)
# cifrado = ...
'''),
    md(f"""
<details>
<summary>Solución del ejercicio 2</summary>

n = {EX2_P} × {EX2_Q} = **{EX2_N}**, φ = {EX2_P - 1} × {EX2_Q - 1} = **{EX2_PHI}**, d = **{EX2_D}** (en efecto, {EX2_E} × {EX2_D} = {EX2_E * EX2_D} deja resto 1 al dividir entre {EX2_PHI}).
El número {EX2_MSG} se cifra como **{EX2_CIF}**, y al descifrar con d vuelve a salir {EX2_MSG}.
</details>
"""),
    md(f"""
**Ejercicio 3: eres Eva.** En una línea pública oyes p = {EX3_P}, g = {EX3_G}, A = {EX3_A} (Alice) y B = {EX3_B} (Bob). Halla el secreto de Alice con `logaritmo_discreto` y después calcula la clave compartida.
"""),
    code(f'''
# Ejercicio 3: usa logaritmo_discreto(g, A, p) de la sección 3 y después pow(B, a, p)
P_EVA, G_EVA, A_EVA, B_EVA = {EX3_P}, {EX3_G}, {EX3_A}, {EX3_B}
'''),
    md(f"""
<details>
<summary>Solución del ejercicio 3</summary>

`logaritmo_discreto({EX3_G}, {EX3_A}, {EX3_P})` halla a = **{EX3_SEGRETO_A}**. La clave es `pow({EX3_B}, {EX3_SEGRETO_A}, {EX3_P})` = **{EX3_K}**. Se puede comprobar desde el otro lado: el secreto de Bob es {EX3_SEGRETO_B} y `pow({EX3_A}, {EX3_SEGRETO_B}, {EX3_P})` da el mismo {EX3_K}.
</details>
"""),
    md(f"""
## Para seguir

- La historia y el rompecabezas para resolver a mano están en el **[artículo de la parte 10]({ART})**.
- Todos los capítulos de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Los números y las palabras están inventados para este cuaderno. Fuentes citadas: W. Diffie y M. E. Hellman, "New Directions in Cryptography", IEEE Transactions on Information Theory, 1976; R. L. Rivest, A. Shamir y L. Adleman, "A Method for Obtaining Digital Signatures and Public-Key Cryptosystems", Communications of the ACM, 1978; NIST SP 800-57 Part 1 Rev. 5, 2020.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT, "cells:", len(cells))

# Execute a copy to validate every cell (and every assert) runs; keep the clean file unless --keep-outputs.
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / OUT.name
    shutil.copy(OUT, copy)
    cmd = ["uv", "run", "--quiet", "--with", "nbconvert", "--with", "ipykernel", "--with", "matplotlib", "--with", "numpy",
           "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
           "--ExecutePreprocessor.timeout=600", str(copy)]
    t0 = time.time()
    done = subprocess.run(cmd)
    if done.returncode != 0:
        sys.exit("execution FAILED")
    print(f"execution OK ({time.time() - t0:.1f} s including startup)")
    executed = json.loads(copy.read_text(encoding="utf-8"))
    for cell in executed["cells"]:
        if cell["cell_type"] == "code":
            for o in cell.get("outputs", []):
                if o.get("output_type") == "stream":
                    print("".join(o["text"]), end="")
    if KEEP_OUTPUTS:
        shutil.copy(copy, OUT)
