"""Construye y ejecuta el cuaderno en español de 'Criptografía, parte 4' (cómo cayó Vigenère: Kasiski, índice de coincidencia, columnas).

Uso: python tools/build_kasiski_es.py [raíz-del-repo]
El constructor ejecuta él mismo todas las celdas de código (no hace falta Jupyter) y guarda las salidas en el .ipynb.
El código común a todos los idiomas está en tools/kasiski_core.py; aquí está todo lo que va escrito en español.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kasiski_core as K

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/criptografia/04-metodo-kasiski-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART4 = f"https://coinback.page/es/blog/edu/criptografia-parte-4/?{UTM}"
ART5 = f"https://coinback.page/es/blog/edu/criptografia-parte-5/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"
NB1 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/es/criptografia/01-cifrado-de-cesar-python.ipynb"
NB3 = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/es/criptografia/03-cifrado-de-vigenere-python.ipynb"

# Frecuencias de las letras en español: las mismas que los widgets del sitio (tabla de Wikipedia, Ñ sumada a N)
# y las que usa el cuaderno de la parte 1 (tools/letter_frequencies.json, clave "es").
FREQ = json.loads((ROOT / "tools/letter_frequencies.json").read_text(encoding="utf-8"))["es"]["freq"]

# Texto original escrito para este cuaderno (una carta inventada), sin relación con los enigmas del artículo.
TEXTO = ("Querida Inés: te escribo desde el puerto de Cádiz, donde el barco llegó anoche con dos días de retraso. "
         "La ciudad huele a sal y a pescado frito, y desde la ventana de la pensión veo las gaviotas dando vueltas "
         "sobre el muelle. Esta mañana fui a ver al capitán, que me recibió en su camarote entre mapas y relojes de "
         "bolsillo. Me dijo que el viaje de vuelta saldrá el jueves si el viento acompaña, y que la carga de naranjas "
         "ya está en la bodega. Yo le pregunté por las naranjas de la huerta de tu tío, y se echó a reír: dijo que "
         "las mejores naranjas del puerto siempre llegan en el último barco. Por la tarde recorrí la ciudad con el "
         "cuaderno en la mano, sin prisa, y me senté un rato en la plaza a mirar a la gente. Cuando salga el barco "
         "te escribiré otra vez desde el puerto de Málaga.")

V = {
    # --- herramientas
    "c_ord_a": 'en Unicode ord("A") = 65, ord("B") = 66, ... ord("Z") = 90',
    "c_n_letters": "las letras del alfabeto que usamos, de la A a la Z (la Ñ cuenta como N)",
    "c_group": "el texto cifrado se escribe en grupos de 5 letras, como en los mensajes de antes",
    "f_normalize": "normaliza", "a_text": "texto", "a_letter": "letra", "a_number": "numero",
    "d_normalize": "Texto cualquiera -> solo letras A-Z mayúsculas, sin tildes, espacios ni puntuación (la Ñ pasa a N).",
    "normalize_body": (
        "    # NFD separa la letra de su tilde (\"é\" pasa a ser \"e\" + tilde)...\n"
        "    descompuesto = unicodedata.normalize(\"NFD\", texto.upper())\n"
        "    # ...así, al quedarnos solo con los caracteres entre A y Z, la tilde (y la de la Ñ) desaparece junto con espacios y puntuación\n"
        "    return \"\".join(c for c in descompuesto if \"A\" <= c <= \"Z\")"),
    "f_to_num": "letra_a_numero", "d_to_num": "A = 0, B = 1, ... Z = 25.",
    "f_to_letter": "numero_a_letra",
    "d_to_letter": "0 = A, 1 = B, ... 25 = Z. El % 26 hace que, después de la Z, se vuelva a empezar por la A.",
    "c_mod": "el resto de dividir entre 26 deja siempre el número entre 0 y 25, incluso si es negativo",
    "f_encrypt": "cifra", "a_key": "clave", "a_shift": "desplazamiento",
    "d_encrypt": "Texto en claro + clave -> texto cifrado (Vigenère): cada letra se desplaza tantas posiciones como vale la letra de la clave.",
    "c_enumerate": "enumerate da la posición i junto con la letra",
    "c_key_cycle": "el % hace que la clave vuelva a empezar por su primera letra cuando se acaba",
    "f_decrypt": "descifra",
    "d_decrypt": "Texto cifrado + clave -> texto en claro: la misma cuenta, pero con resta.",
    "c_minus": "quitar el desplazamiento deshace el que se hizo al cifrar",
    "f_groups": "en_grupos",
    "d_groups": "Texto -> el mismo texto dividido en grupos de 5 letras, para leerlo mejor.",
    "c_groups": "range(0, len, 5) da las posiciones 0, 5, 10, ...: desde cada una se corta un trozo de 5 letras",
    "c_smoke": "prueba rápida: ABC con la clave BCD da BDF, y al revés se vuelve a ABC",
    # --- mensaje
    "c_source": "# Carta inventada para este cuaderno (texto original de CoinBack Edu, sin relación con los enigmas del artículo).",
    "v_text": "texto", "v_plain": "en_claro", "v_cipher": "cifrado",
    "text": TEXTO, "key": "VELERO",
    "c_key": "6 letras, una palabra que el lector no conoce",
    "w_letters": "letras", "preview": "96",
    "c_roundtrip": "si el cifrado está bien hecho, descifrar devuelve el texto de partida (si no, Python se detiene)",
    # --- Kasiski
    "c_min_seq": "buscamos secuencias de al menos 3 letras",
    "c_max_key": "probamos longitudes de clave de 2 a 12",
    "long_seq": "5", "c_long_seq": "una repetición de 5 letras casi nunca ocurre por casualidad",
    "c_shown": "mostramos como máximo 5",
    "w_long_found": "repeticiones de 5 letras (mostramos como máximo 5)",
    "c_list_slice": "list(...)[:5] toma solo los 5 primeros elementos",
    "w_right_letters": "Letras de clave acertadas:",
    "c_right_short": "cuántas letras de la clave encontrada coinciden con las verdaderas",
    "f_repeated": "secuencias_repetidas",
    "d_repeated": "Texto -> diccionario {secuencia: posiciones} de las secuencias que aparecen al menos dos veces (posiciones contadas desde 1).",
    "c_defaultdict": "diccionario que crea solo una lista vacía para cada secuencia nueva",
    "c_window": "una ventana que se desliza de letra en letra a lo largo del texto",
    "c_pos1": "se cuenta desde 1, como en el artículo",
    "c_keep2": "nos quedamos solo con las secuencias vistas al menos dos veces",
    "f_distances": "distancias", "a_repeated": "repetidas",
    "d_distances": "Diccionario de repeticiones -> lista de todas las distancias entre dos apariciones de la misma secuencia.",
    "c_pairs": "todas las parejas de apariciones: si una secuencia sale 3 veces, hay 3 parejas",
    "f_multiples": "multiplos", "a_dists": "dist",
    "d_multiples": "Lista de distancias -> {L: cuántas distancias son múltiplos de L}, para L de 2 a 12.",
    "c_multiples": "d % L == 0 significa que d se divide entre L sin resto; sum(1 for ...) cuenta cuántas veces ocurre",
    "v_repeated": "repetidas", "v_dists": "dist",
    "w_seq3": "secuencias de 3 letras repetidas", "w_dists": "distancias",
    "c_long_repeats": "Las repeticiones largas casi nunca salen por casualidad: miramos primero esas.",
    "v_long": "largas", "w_positions": "posiciones", "w_distances": "distancias", "c_one_seq": "distancias entre todas las parejas de esta única secuencia",
    "v_counts": "recuentos",
    "f_estimate": "longitud_kasiski",
    "d_estimate": "Lista de distancias -> la longitud que divide más distancias de las que dividiría el azar.",
    "c_excess": "una distancia al azar es múltiplo de L con probabilidad 1/L: por casualidad dividen len/L distancias. Cuenta el exceso sobre el azar.",
    "c_max_key_fn": "max con key= elige la L con el exceso más alto",
    "c_chance": "cuántas distancias esperaríamos divisibles entre L si fueran números al azar",
    "w_header": "longitud | divisibles | por azar | exceso",
    "c_bar": "una barra de # tan larga como el exceso",
    "w_estimate": "Longitud estimada con Kasiski:",
    # --- IC
    "f_ic": "indice_coincidencia",
    "d_ic": "Texto -> probabilidad de que dos letras tomadas al azar (sin devolver la primera) sean iguales.",
    "c_counter": "Counter cuenta cuántas veces aparece cada letra",
    "c_ic_formula": "por cada letra: c parejas ordenadas (c * (c - 1)); se divide entre todas las parejas posibles, n * (n - 1)",
    "f_mean_ic": "indice_medio",
    "d_mean_ic": "Texto y longitud L -> media del índice de coincidencia de las L columnas.",
    "c_columns": "texto[i::L] toma una letra de cada L, empezando por la i-ésima: es la columna i",
    "v_freq": "ESPANOL",
    "c_total_freq": "los porcentajes de la tabla suman casi 100: dividimos entre el total para tenerlos como probabilidades",
    "c_lang_ic": "suma de los cuadrados de las probabilidades: dos letras iguales en un texto en español",
    "c_random_ic": "si las 26 letras tuvieran la misma probabilidad",
    "w_lang_ic": "Índice del español:", "w_random_ic": "letras al azar:",
    "c_zip": "zip empareja cada longitud con su valor",
    "c_bar_ic": "una barra más larga para un índice más alto",
    "c_line": "línea discontinua: el índice de un texto español de verdad",
    "w_lang_line": "español", "w_random_line": "letras al azar",
    "w_x_label": "longitud de clave probada", "w_y_label": "índice de coincidencia medio",
    "c_close": "\"cerca del máximo\" significa al menos el 90 % del valor más alto",
    "c_highest": "el índice más alto encontrado entre todas las longitudes probadas",
    "c_next": "next toma la primera longitud (la más corta) cuyo índice está cerca del máximo",
    "w_first_high": "Primera longitud con índice cerca del máximo:",
    # --- chi cuadrado
    "f_chi": "distancia_chi", "a_column": "columna",
    "d_chi": "Columna y desplazamiento -> distancia al español (chi cuadrado): cuanto más pequeña, más se parece al español la columna desplazada hacia atrás.",
    "c_observed": "cuántas veces aparece en la columna la letra que, desplazada hacia atrás, sería plain_letter",
    "c_expected": "cuántas veces esperaríamos plain_letter en una columna española de esta longitud",
    "c_chi_term": "cada letra aporta (observadas - esperadas)^2 / esperadas: muchas diferencias grandes = poco español",
    "f_best_shift": "mejor_desplazamiento",
    "d_best_shift": "Columna -> (mejor desplazamiento, las dos distancias más pequeñas).",
    "c_all_shifts": "probamos los 26 desplazamientos posibles",
    "c_index_min": "index encuentra la posición del valor más pequeño; sorted(...)[:2] se queda con los dos mejores",
    "f_find_key": "hallar_clave",
    "d_find_key": "Texto cifrado y longitud L -> la clave de L letras (una letra por columna).",
    "c_column_i": "la columna i está formada por las letras cifradas con la i-ésima letra de la clave",
    "v_estimate": "longitud",
    "w_column": "columna", "w_letter_key": "letra de la clave", "w_distance_best": "mejor distancia",
    "w_distance_second": "segunda",
    "v_found": "clave_hallada", "w_found_key": "Clave hallada:", "w_real_key": "clave verdadera:",
    "read_len": "120", "w_all_good": "¿El texto descifrado es idéntico al original?",
    # --- fallos
    "c_short_len": "36 letras = solo 6 letras por columna",
    "w_rep_short": "Secuencias repetidas encontradas:",
    "c_rep_short": "con tan poco texto no hay ninguna: Kasiski no tiene material",
    "c_tell_length": "Ayudamos al método: le decimos nosotros la longitud correcta. Aun así, las columnas son demasiado cortas.",
    "c_long_key": "# Ahora cambiamos la clave: un verso entero (el primero del soneto XXIII de Garcilaso de la Vega), es decir, una clave larga.",
    "long_key": "ENTANTOQUEDEROSAYAZUCENA", "w_letters_key": "letras de clave",
    "f_best_ic_length": "longitud_con_indice",
    "d_best_ic": "Texto -> la longitud (de 2 a 40) con el índice de coincidencia medio más alto.",
    "c_best_ic": "max con key= elige la L para la que indice_medio es mayor",
    "c_sizes": "el mismo texto, pero cortado a longitudes distintas: cada vez menos letras por columna",
    "c_kasiski_best": "la longitud que divide más distancias (\"--\" si no hay repeticiones)",
    "c_right": "cuántas letras de la clave encontrada coinciden con las verdaderas",
    "w_kasiski_says": "Kasiski dice", "w_ic_says": "el índice dice", "w_key_letters_ok": "letras de clave acertadas",
    "c_given_length": "damos al método la longitud correcta, 24",
    "c_bar_scale": "cada # vale 0.0025 de índice (índice × 400): así las barras caben en una línea",
    "c_max_tried": "probamos longitudes hasta 40: con una clave larga la longitud correcta no es pequeña",
    "freq_table": K.freq_literal(FREQ, "ESPANOL"),
}


def build():
    tools = K.render(K.TOOLS, V)
    cells = [
        K.md(f"""
# El método de Kasiski en Python: cómo cae el cifrado de Vigenère

Este es el laboratorio de la **[parte 4 de la serie sobre criptografía]({ART4})** de CoinBack Edu.
En el artículo aparecen Babbage, Kasiski y dos enigmas para resolver con las herramientas interactivas: **resuélvelos primero allí**, aquí no están sus mensajes ni sus claves.
En este cuaderno hay un mensaje nuevo, cifrado con una clave nueva, y el trabajo lo hace el ordenador: tú miras cómo avanza.

Un pequeño mapa de términos (cada uno se irá definiendo por el camino):

- **texto en claro** y **texto cifrado**: el mensaje antes y después de cifrarlo;
- **clave**: la palabra que decide cuánto se desplaza cada letra; se repite una y otra vez, así que tiene una **longitud**;
- **columna**: las letras del cifrado que se cifraron con la *misma* letra de la clave (forman un cifrado de César);
- **secuencia repetida** y **distancia**: un trozo del cifrado que reaparece, y cuántas letras hay entre las dos apariciones.

Haremos cuatro cosas:

1. **Kasiski en automático**: el ordenador busca las secuencias repetidas, mide las distancias y propone la longitud de la clave;
2. **índice de coincidencia**: una segunda medida, independiente, para confirmar la longitud;
3. **columnas y chi cuadrado**: se divide el texto en columnas, una por cada letra de la clave, y cada columna se rompe como un César: la clave y el texto salen solos;
4. **cuando el método pierde el agarre**: un mensaje demasiado corto, una clave demasiado larga.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no rompes nada.
"""),
        K.md("""
## 0. Las herramientas: letras como números

Como en la parte 3, cada letra es un número: A = 0, B = 1, … Z = 25. Cifrar con la clave significa **sumar** letra a letra el mensaje y la clave (la clave se repite);
si se pasa de 25 se vuelve a empezar desde 0 (se dice «módulo 26»). Descifrar significa **restar**.
Las funciones de abajo hacen eso y se llaman `cifra` y `descifra`. Las demás funciones del cuaderno las iremos construyendo sobre la marcha.
El alfabeto es el de 26 letras sin tildes, y la Ñ cuenta como N, igual que en las herramientas del artículo.
"""),
        K.code(tools),
        K.md("""
### La cuenta, paso a paso

Python conoce las letras como códigos numéricos (Unicode): `ord("A")` vale 65, `ord("B")` 66 y así hasta `ord("Z")` = 90. Nosotros queremos A = 0, así que restamos `ORD_A`.
El `% 26` («resto de dividir entre 26») hace que después de la Z se vuelva a la A. Probemos los casos extremos: dos A, dos Z (la suma pasa de 25 y tiene que «dar la vuelta») y A menos Z, que baja de cero:
en Python el `%` da siempre un resultado de 0 a 25, incluso con un número negativo.
"""),
        K.code(K.render(K.EXTREMES, V)),
        K.md("""
Dos Z suman 50, y 50 % 26 = 24, es decir, Y. A menos Z da −25, y −25 % 26 = 1, es decir, B: cifrar es una suma que da vueltas en círculo.
"""),
        K.md("""
## 1. Un mensaje nuevo

El texto que vamos a cifrar es una carta inventada para este cuaderno, escrita desde un puerto: 614 letras una vez limpia.
La clave tiene seis letras y es nueva (no es ninguna de las del artículo). La guardamos en una constante `KEY` solo para cifrar: **a partir de aquí el ordenador debe comportarse como un enemigo** que tiene en la mano únicamente `cifrado`, sin saber ni el texto ni la clave.
El texto verdadero solo nos hace falta al final, para comprobar si hemos acertado.
"""),
        K.code(K.render(K.MESSAGE, V)),
        K.md("""
## 2. Kasiski, en automático

La idea del artículo, en una línea: si la misma secuencia de letras del texto en claro cae dos veces en la misma fase de la clave, se cifra igual, y en el cifrado reaparece idéntica.
La **distancia** entre las dos apariciones es entonces un **múltiplo de la longitud de la clave**. Aquí el ordenador busca *todas* las secuencias de 3 letras que se repiten, calcula todas las distancias y cuenta, para cada longitud de 2 a 12, cuántas distancias la tienen como divisor.

Dos advertencias. Una secuencia de 3 letras también puede repetirse por pura casualidad: son «distancias ruido» y se dividen al azar. Y las longitudes pequeñas (2, 3) dividen muchas distancias solo por ser pequeñas.
Las repeticiones de 5 letras, en cambio, casi siempre son verdaderas: las mostramos aparte. Una misma repetición larga aparece varias veces, desplazada una letra cada vez (`HZIDG`, `ZIDGI`, `IDGIW`…): es el mismo trozo contado en ventanas que se solapan.
"""),
        K.code(K.render(K.KASISKI, V)),
        K.code(K.render(K.KASISKI_RANK, V)),
        K.md("""
El ordenador ha encontrado 67 secuencias de 3 letras que se repiten, con 95 distancias en total, y 19 repeticiones de 5 letras. La primera, `HZIDG`, está en las posiciones 12 y 576, con distancia 564 = 6 × 94; la segunda, `PVVNS` (posiciones 48 y 462), tiene distancia 414 = 6 × 69.

Cómo se lee la tabla: «divisibles» es cuántas de las 95 distancias son múltiplos de esa longitud; «por azar» cuántas esperaríamos si las distancias fueran números cualesquiera (95 dividido entre la longitud); «exceso» es la diferencia, es decir, cuánto explica esa longitud *más allá del azar*.
El 2 divide `86` distancias, más que el 6 (`79`), pero para números cualesquiera habríamos visto `47.5`: el exceso es `38.5`. El 6 divide `79` contra las `15.8` del azar: exceso `63.2`, el más alto. También el 3 (divisor de 6) y el 12 (múltiplo de 6) tienen excesos altos, `51.3` y `29.1`: es el mismo fenómeno por el que en el artículo el 4 gana al 2. La longitud estimada es 6.
"""),
        K.md("""
## 3. El índice de coincidencia: una segunda opinión

Kasiski mira las *repeticiones*. Hay otra medida que mira las *frecuencias*: el **índice de coincidencia** (William Friedman, 1922). Es una probabilidad: si saco al azar dos letras del mismo texto, ¿qué probabilidad hay de que sean iguales?

- En un texto **español** algunas letras son mucho más comunes que otras (E, A, O, S), así que a menudo salen dos letras iguales: el índice es alto.
- En un texto **cifrado con varios alfabetos** las letras están mezcladas y son todas más o menos igual de probables: el índice se acerca a 1/26, el de unas letras al azar.

Si dividimos el cifrado en columnas con la **longitud correcta**, cada columna es un único cifrado de César: vuelve a tener la forma del español, y el índice de la columna vuelve a ser alto. Con una longitud equivocada cada columna mezcla desplazamientos distintos y el índice se queda bajo.
Calculamos entonces la media del índice sobre las columnas, para cada longitud probada, y lo miramos en un gráfico. Como referencia del «español» usamos la misma tabla de frecuencias que el cuaderno de la parte 1.
"""),
        K.code(K.render(K.IC, V)),
        K.md("""
Cómo se lee: el español tiene un índice de `0.075`, las letras al azar `0.038`. Con la longitud 6 el índice medio de las columnas sube a `0.081`, por encima del español; lo mismo ocurre con el 12 (`0.084`), que es múltiplo de 6: dividir las columnas en dos no las mezcla con desplazamientos distintos.
Las longitudes 2 y 3, que para Kasiski tenían un exceso alto, aquí se quedan bajas, `0.057` y `0.064`: cada una de sus columnas aún mezcla varios desplazamientos. La regla «la primera longitud cuyo índice es al menos el 90 % del máximo» da 6.
Kasiski y el índice de coincidencia son dos medidas independientes, una mira las repeticiones y la otra las frecuencias, y aquí coinciden: la clave tiene 6 letras.
"""),
        K.md("""
## 4. Columnas y chi cuadrado: la clave sale sola

Con la longitud en la mano, cada columna es un cifrado de César y de ella se ocupa el análisis de frecuencias, como en la parte 1, hecho ahora por el ordenador.
Para cada desplazamiento posible (26) comparamos la columna, desplazada hacia atrás, con las frecuencias del español. La comparación se llama **chi cuadrado** (χ²): para cada letra se toma la diferencia entre las veces que aparece y las veces que *esperaríamos* verla en un texto español de esa longitud,
se eleva al cuadrado (así las diferencias por exceso y por defecto cuentan igual y las grandes pesan mucho) y se divide entre las veces esperadas (así el mismo error pesa más en una letra rara que en una frecuente). Se suman las 26 letras. **Cuanto más pequeño es el total, más se parece la columna al español.** El desplazamiento con el total más pequeño da la letra de la clave. En el programa llamamos a este total «distancia» al español: no es la distancia entre dos repeticiones de antes.
"""),
        K.code(K.render(K.CHI, V)),
        K.md("""
Para cada columna el mejor desplazamiento tiene una distancia pequeña (de `22.8` a `68.0`), mientras que el segundo mejor está mucho más lejos (al menos `266.2`): no hay duda. La clave hallada es `VELERO`, igual que la verdadera, y el texto descifrado empieza por `QUERIDAINESTEESCRIBODESDEELPUERTODECADIZ`: «querida Inés, te escribo desde el puerto de Cádiz», sin espacios porque los habíamos quitado.
El ordenador ha roto el cifrado de Vigenère en cuatro pasos (repeticiones, índice, columnas, chi cuadrado) sin conocer ni la clave ni el idioma más allá de la tabla de frecuencias.
"""),
        K.md("""
## 5. Cuando el método pierde el agarre

Hasta ahora todo va bien porque el mensaje es bastante largo y la clave bastante corta. Probemos a quitarnos las dos comodidades, una por una.

**Mensaje demasiado corto.** Nos quedamos solo con las 36 primeras letras del cifrado.
"""),
        K.code(K.render(K.FAIL_SHORT, V)),
        K.md("""
Con 36 letras el ordenador no encuentra ninguna secuencia repetida: Kasiski no tiene nada que medir. Aunque le regalemos la longitud correcta, las columnas tienen 6 letras y el chi cuadrado elige casi al azar: la clave hallada es `IELERD`, y de seis letras solo cuatro son correctas (E, L, E, R). El texto que sale no se lee bien.
"""),
        K.md("""
**Clave demasiado larga.** Ahora la clave no es una palabra sino un verso entero, 24 letras, y el texto (614 letras) es el mismo de antes.
Para ver cómo se pierde el agarre, cortamos el mensaje a longitudes distintas y cada vez preguntamos a Kasiski, al índice de coincidencia (que esta vez probamos hasta 40) y al chi cuadrado qué opinan.
"""),
        K.code(K.render(K.FAIL_LONG, V)),
        K.md("""
Leamos las columnas. **Kasiski** da respuestas distintas en cada corte (2, 3, 8, 12) y nunca acierta 24: con una clave de 24 letras la vuelta se repite una vez cada 24 letras, en 614 letras caben menos de 26, y casi todas las repeticiones que encuentra son casuales.
El **índice de coincidencia**, probado hasta 40, dice 24 en todos los cortes: mirar las frecuencias de todas las columnas a la vez es más robusto que buscar repeticiones. Pero saber la longitud no basta: el **chi cuadrado** necesita columnas con suficientes letras. Con 150 letras (unas 6 por columna) las letras de clave acertadas son `13/24`, con 300 son `21/24`, con 450 son `23/24` y con todo el texto `24/24`.
"""),
        K.code(K.render(K.FAIL_LONG_SHOW, V)),
        K.md("""
La primera línea es lo que lee el ordenador con 300 letras y la longitud correcta, la segunda es el texto verdadero. Se reconoce el español (`QUEIIDAINEATEES…` en lugar de `QUERIDAINESTEES…`), pero cada letra equivocada en la clave estropea una letra de cada 24: el texto está lleno de errores.
Para romper una clave larga hacen falta más letras de mensaje, o una frase probable que se adivina a mano (la palabra probable de la parte 5).
"""),
        K.md("""
### Qué llevarse a casa

| Paso | Qué mide | Cuándo aguanta | Cuándo cede |
|---|---|---|---|
| Kasiski | distancias entre secuencias repetidas | texto largo, clave corta | texto corto, clave larga: pocas repeticiones verdaderas |
| Índice de coincidencia | cuánto se parece una columna al idioma | incluso con columnas cortas, si se prueba un intervalo amplio de longitudes | columnas de una o dos letras: los valores se vuelven demasiado inestables |
| Chi cuadrado | el desplazamiento que hace «española» a la columna | unas 15-20 letras por columna o más | menos letras por columna: la letra de la clave es una apuesta |

En una línea: el cifrado de Vigenère resiste mientras el texto es corto *en relación con la clave*. Para no tener ninguna repetición basta una clave tan larga como el mensaje: es la parte 5.
"""),
        K.md(f"""
## Para seguir

- La historia de Babbage y Kasiski, las herramientas y los dos enigmas están en el **[artículo de la parte 4]({ART4})**.
- En la **[parte 5]({ART5})**: qué ocurre cuando la clave es tan larga como el mensaje y nunca se repite (clave de libro, libreta de un solo uso).
- Para repasar César y el análisis de frecuencias: [el cuaderno de la parte 1]({NB1}); para el cifrado de Vigenère paso a paso: [el cuaderno de la parte 3]({NB3}).
- Todas las entregas de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. El mensaje de ejemplo es una carta inventada para este cuaderno; la clave larga es el primer verso del soneto XXIII de Garcilaso de la Vega (siglo XVI, dominio público). Las frecuencias de las letras españolas son valores aproximados, redondeados, los mismos de la parte 1.*
"""),
    ]
    return cells


if __name__ == "__main__":
    cells = build()
    nb = K.notebook(cells, "es")
    CHECKS = ["67 secuencias", "95 distancias", "19 repeticiones", "HZIDG: posiciones [12, 576], distancias [564]",
              "PVVNS: posiciones [48, 462], distancias [414]", " 86 ", "47.5", "38.5", " 79 ", "15.8", "63.2", "51.3", "29.1",
              "Longitud estimada con Kasiski: 6", "0.075", "0.038", "0.081", "0.084", "0.057", "0.064",
              "Primera longitud con índice cerca del máximo: 6", "22.8", "68.0", "266.2", "Clave hallada: VELERO",
              "QUERIDAINESTEESCRIBODESDEELPUERTODECADIZ", "True", "Secuencias repetidas encontradas: 0", "Clave hallada: IELERD",
              "Letras de clave acertadas: 4 / 6",
              "150 letras | Kasiski dice  2 | el índice dice 24 | letras de clave acertadas 13/24",
              "300 letras | Kasiski dice  3 | el índice dice 24 | letras de clave acertadas 21/24",
              "450 letras | Kasiski dice  8 | el índice dice 24 | letras de clave acertadas 23/24",
              "614 letras | Kasiski dice 12 | el índice dice 24 | letras de clave acertadas 24/24",
              "QUEIIDAINEATEES"]
    K.finish(nb, OUT, CHECKS)
