"""Construye y ejecuta el cuaderno en español de «Criptografía, parte 2» (esteganografía).

Uso: python tools/build_stego_es.py [raíz-del-repositorio]
Las celdas de código y el ejecutor están en tools/stego_engine.py; este archivo contiene los textos en español.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stego_engine

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-crypto"
ART2 = f"https://coinback.page/es/blog/edu/criptografia-parte-2/?{UTM}"
ART3 = f"https://coinback.page/es/blog/edu/criptografia-parte-3/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"
NB = "https://colab.research.google.com/github/Coinback-page/edu-lab/blob/main/es/criptografia/"
NB1 = NB + "01-cifrado-de-cesar-python.ipynb"
NB5 = NB + "05-libreta-de-un-solo-uso-python.ipynb"

LINES = [
    "Te escribo desde el pueblo, donde todo sigue igual que cuando te fuiste.",
    "Resulta que ayer el panadero estuvo cantando desafinado toda la mañana.",
    "Imagínate la plaza un día de mercado, con todo el mundo hablando de la lluvia.",
    "Gracias por la postal: la he colgado en la nevera de la cocina.",
    "Oye, ¿qué tal el invierno por ahí?",
]

IDS = {
    "BITS_PER_BYTE": "BITS_POR_BYTE",
    "WIDTH": "ANCHO",
    "HEIGHT": "ALTO",
    "SUN_X": "SOL_X",
    "SUN_Y": "SOL_Y",
    "SUN_R": "SOL_RADIO",
    "LENGTH_BYTES": "BYTES_LONGITUD",
    "JPEG_QUALITY": "CALIDAD_JPEG",
    "ZOOM_ROWS": "FILAS_AMPLIADAS",
    "SEED": "SEMILLA",
    "BYTE_VALUES": "VALORES_DEL_BYTE",
    "LINES": "LINEAS", "hide_acr": "ocultar_acrostico", "secret": "secreto", "lines": "lineas", "used": "elegidas",
    "letter": "letra", "cands": "candidatas", "read_acr": "leer_acrostico", "text": "texto",
    "ACR_SECRET": "PALABRA_SECRETA", "note": "nota", "acr_words": "palabras_nota",
    "ZERO": "CERO", "ONE": "UNO", "text_to_bits": "texto_a_bits", "bits_to_text": "bits_a_texto",
    "bits": "secuencia", "bit": "cifra", "data": "datos", "hide_inv": "ocultar_invisible", "invisible": "invisibles",
    "first": "primera", "space": "espacio", "rest": "resto", "cover": "cubierta", "reveal_inv": "leer_invisible",
    "COVER": "CUBIERTA", "ZW_SECRET": "SECRETO_INVISIBLE", "stego_text": "con_secreto",
    "extra_chars": "caracteres_de_mas", "shown": "visible", "suspects": "sospechosos",
    "red": "rojo", "green": "verde", "blue": "azul", "original": "original", "sun": "sol",
    "CLEAR_LSB": "BORRA_ULTIMO_BIT", "HEADER_BITS": "BITS_CABECERA", "hide_img": "ocultar_en_imagen",
    "pixels": "pixeles", "payload": "carga", "flat": "en_fila", "reveal_img": "leer_de_imagen",
    "length": "longitud", "end": "fin", "IMG_SECRET": "MENSAJE", "stego": "con_mensaje",
    "difference": "diferencia", "max_diff": "diferencia_maxima", "changed": "valores_cambiados",
    "total": "valores_totales", "payload_bits": "bits_mensaje", "through": "pasar_por", "fmt": "formato_imagen",
    "options": "opciones", "buffer": "memoria", "png_back": "desde_png", "jpg_back": "desde_jpeg",
    "wrong": "bits_erroneos",
    "lsb_plane": "plano_ultimo_bit", "roughness": "irregularidad", "row": "fila", "values": "valores",
    "rough_orig": "irreg_original", "rough_stego": "irreg_con_mensaje",
    "normalize": "normalizar", "decomposed": "descompuesto", "ORD_A": "ORD_A",
    "letter_to_number": "letra_a_numero", "number": "numero", "number_to_letter": "numero_a_letra", "caesar": "cesar",
    "shift": "desplazamiento", "SHIFT": "DESPLAZAMIENTO", "CAE_MESSAGE": "MENSAJE_CESAR", "clean": "limpio",
    "encrypted": "cifrado", "stego2": "con_cifrado", "found": "encontrado", "LONG_TEXT": "TEXTO_LARGO",
    "ones_per_bit": "unos_por_bit", "plain": "en_claro", "caesar_bytes": "bytes_cesar", "rng": "generador",
    "key": "clave", "xor_bytes": "bytes_xor", "fractions": "proporciones", "name": "nombre",
}

TEXTS = {
    "c_bits_per_byte": "un byte = 8 bits (8 cifras binarias, cada una 0 o 1)",
    "c_sun_const": "posición del centro del sol (x, y, de 0 a 1) y su radio",
    "c_length_bytes": "cuántos bytes usamos para escribir la longitud del mensaje",
    "c_jpeg_quality": "calidad JPEG de 1 a 100: 95 es muy alta, casi sin pérdida visible",
    "c_zoom_rows": "cuántas filas de arriba miramos",
    "c_byte_values": "un byte puede valer de 0 a 255: son 256 valores",
    "c_acr_bank": "líneas de una carta inventada a una amiga: cada una empieza por una letra distinta",
    "acr_lines": "\n".join(f'    "{l}",' for l in LINES),
    "d_hide_acr": "Palabra secreta + líneas de texto → carta en la que las iniciales de las líneas forman la palabra.",
    "c_used": "las líneas elegidas, en orden",
    "c_candidates": "líneas que empiezan por la letra buscada y que aún no se han usado (l[0] es la primera letra de una línea)",
    "e_no_line": "Falta una línea que empiece por la letra",
    "c_first": "cogemos la primera línea disponible",
    "c_join": "\"\\n\" es el salto de línea: las líneas quedan una debajo de otra",
    "d_read_acr": "Carta → la primera letra de cada línea, una detrás de otra.",
    "c_read_acr": "splitlines() corta el texto línea a línea; strip() quita los espacios, así que se saltan las líneas vacías",
    "acr_secret": "TRIGO",
    "o_read": "Iniciales de las líneas:",
    "o_stats1": "La carta tiene", "o_stats2": "palabras y esconde", "o_stats3": "letras.",

    "c_zero": "espacio de anchura cero (U+200B): está ahí, pero no ocupa sitio en la pantalla. Será el bit 0",
    "c_one": "separador de anchura cero (U+200C, «zero-width non-joiner»): tampoco se ve. Será el bit 1",
    "d_text_to_bits": "Texto → cadena de 0 y 1 (8 cifras por byte).",
    "c_text_to_bits": "encode(\"utf-8\") convierte el texto en bytes (números de 0 a 255); format(byte, \"08b\") escribe cada byte en binario con 8 cifras",
    "d_bits_to_text": "Cadena de 0 y 1 → texto (lo contrario de texto_a_bits).",
    "c_bits_to_text": "leemos las cifras en grupos de 8 (range con paso 8); int(grupo, 2) convierte un grupo binario en número; bytes(...) junta los bytes",
    "d_hide_inv": "Frase de cubierta + secreto → la frase con el secreto escondido tras la primera palabra.",
    "c_invisible": "cada cifra del secreto se convierte en un carácter invisible: 1 → UNO, 0 → CERO",
    "c_partition": "partition(\" \") corta en el primer espacio: primera palabra, el espacio y el resto de la frase",
    "d_reveal_inv": "Frase con caracteres invisibles → secreto.",
    "c_reveal_inv": "solo nos quedamos con los dos caracteres invisibles (los demás no cuentan) y cada uno vuelve a ser una cifra",
    "bits_demo": "Ok",
    "c_bits_demo": "cada letra es un byte, es decir 8 cifras: \"O\" = 01001111",
    "zw_cover": "Nos vemos mañana a las cinco delante de la biblioteca.",
    "zw_secret": "a las seis",
    "o_cover": "Cubierta:      ", "o_stego": "Con secreto:   ",
    "o_equal": "¿Son iguales las dos frases para Python?",
    "c_equal": "== compara carácter a carácter, y los invisibles cuentan",
    "o_len_cover": "Longitud de la cubierta:     ", "o_len_stego": "Longitud con el secreto:     ",
    "o_extra": "Caracteres de más:", "o_extra2": "= 8 por cada uno de los", "o_extra3": "bytes del secreto",
    "o_revealed": "Secreto leído:",
    "c_show": "para ver los invisibles, los sustituimos por signos visibles",
    "c_category": "la categoría Unicode \"Cf\" (formato) reúne los caracteres que no se ven: basta una línea de código para cazarlos",
    "o_suspects": "Caracteres invisibles encontrados:",
    "c_name": "%04X escribe el código Unicode en hexadecimal; unicodedata.name da su nombre",

    "c_size": "ancho y alto en píxeles (los puntos de la imagen): una miniatura, para que las cuentas sean pequeñas",
    "c_meshgrid": "meshgrid crea dos tablas con la posición de cada píxel: x (horizontal) e y (vertical), ambas de 0 a 1",
    "c_channels": "cada color es un número de 0 a 255; aquí varía suavemente de un píxel a otro, como un cielo al atardecer",
    "c_stack": "stack apila los tres colores: tabla alto × ancho × 3 (rojo, verde, azul); astype(np.uint8) los convierte en enteros de 0 a 255",
    "c_sun": "un disco amarillo: la máscara es verdadera donde el píxel cae dentro del círculo",
    "o_shape": "Forma:", "o_shape2": "(alto, ancho, colores)",
    "o_dtype": "Tipo de números:", "o_range": "valores de",
    "o_first": "Primer píxel (rojo, verde, azul):",
    "c_first_pixel": "tres números de 0 a 255",
    "o_binary": "Rojo del primer píxel en binario:",
    "c_binary": "la cifra de más a la derecha es el último bit: pesa 1 de 255, cambiarlo mueve el color una sola unidad",

    "c_clear": "en binario: siete 1 y un 0 al final; con & borramos el último bit y dejamos intactos los otros siete",
    "c_header": "los 16 primeros bits dicen cuántos bytes tiene el mensaje",
    "d_hide_img": "Imagen (tabla de píxeles) + mensaje → imagen nueva con el mensaje en el último bit de los valores.",
    "c_payload": "2 bytes para la longitud (to_bytes), y después los bytes del mensaje",
    "c_unpack": "frombuffer ve los bytes como una tabla de números; unpackbits separa cada byte en 8 valores 0/1",
    "c_flatten": "flatten() pone todos los valores en fila (rojo, verde, azul del primer píxel, luego del segundo...) y hace una copia: la original no cambia",
    "e_too_long": "Mensaje demasiado largo para esta imagen",
    "c_write": "& borra el último bit, | pone el bit del mensaje: solo cambian los primeros valores, uno por cada bit",
    "d_reveal_img": "Imagen con mensaje → mensaje escondido.",
    "c_read_header": "& 1 se queda solo con el último bit; packbits junta 8 bits en un byte: así recuperamos la longitud",
    "c_read_message": "los últimos bits de los valores siguientes: son los del mensaje",
    "img_secret": "Nos vemos en el viejo molino, a las seis.",
    "c_astype_int": "astype(int): con números de 0 a 255, \"0 - 1\" daría 255 (se vuelve a empezar desde 0); con enteros normales la diferencia sale bien",
    "o_secret": "Mensaje:", "o_bits": "Bits que hay que esconder:",
    "o_max": "Mayor diferencia entre un valor y su original:",
    "o_changed": "Valores cambiados:", "o_of": "de",
    "o_capacity": "Capacidad de la imagen, aproximadamente:", "o_bytes": "bytes",
    "o_recovered": "Mensaje recuperado:",
    "c_plot": "tres cuadros: la original, la imagen con el mensaje y la diferencia entre las dos",
    "t_original": "Original", "t_stego": "Con el mensaje", "t_diff": "Diferencia (blanco = cambiado)",
    "c_no_ticks": "sin números en los ejes: solo dejamos el cuadro",
    "c_red_only": "[:6, :, 0] = las 6 primeras filas, todas las columnas, solo el canal rojo (el número 0)",
    "c_diff_plot": "max(axis=2) toma el mayor cambio entre los tres colores; × 255 lo vuelve blanco",

    "d_through": "Imagen → guardada en memoria en el formato elegido y vuelta a leer (como si se la enviáramos a alguien).",
    "c_buffer": "un archivo falso en memoria",
    "c_seek": "devuelve el archivo falso al principio, para poder leerlo de nuevo",
    "o_png": "Tras guardarla como PNG, ¿se sigue leyendo el mensaje?",
    "c_jpg_compare": "comparamos los últimos bits de los primeros valores, los del mensaje: != da verdadero donde difieren, sum los cuenta",
    "o_jpg1": "Tras el JPEG, bits del mensaje cambiados:", "o_jpg2": "de", "o_jpg3": "",

    "d_lsb_plane": "Imagen → imagen en la que cada valor es 0 (último bit 0) o 255 (último bit 1): solo se ve el último bit.",
    "c_lsb_plane": "& 1 se queda solo con el último bit; × 255 lo vuelve negro o blanco",
    "d_roughness": "Fila de píxeles → proporción de valores cuyo último bit difiere del que tiene el valor anterior (0 = ordenado, 0.5 = como el azar).",
    "c_row_lsb": "el último bit de cada valor de la fila: una tabla píxeles × 3 colores",
    "c_neighbours": "compara cada píxel con el anterior, color a color (!= da verdadero o falso); mean es la proporción de \"verdaderos\"",
    "o_head": "  fila   original   con mensaje",
    "c_zoom": "ampliamos las 6 primeras filas, donde está el mensaje",
    "t_plane_orig": "Último bit del rojo, original (6 primeras filas)", "t_plane_stego": "Último bit del rojo, con el mensaje (6 primeras filas)",

    "d_normalize": "Texto → solo letras A-Z mayúsculas, sin tildes, espacios ni signos.",
    "c_nfd": "NFD separa la letra de su tilde (\"é\" pasa a ser \"e\" + tilde; la \"ñ\" pasa a ser \"n\" + virgulilla)",
    "c_keep": "nos quedamos solo con las letras entre A y Z: la tilde desaparece junto con los espacios y los signos, y la Ñ queda como N",
    "c_ord_a": "en Unicode ord(\"A\") = 65, ord(\"B\") = 66, ... ord(\"Z\") = 90",
    "d_l2n": "A = 0, B = 1, ... Z = 25.",
    "d_n2l": "0 = A, 1 = B, ... 25 = Z. El % 26 hace volver a la A después de la Z.",
    "d_caesar": "Texto (solo A-Z) y desplazamiento → cada letra desplazada esos puestos.",
    "c_caesar": "para cada letra: número + desplazamiento, y otra vez letra",
    "o_shift": "desplazada",

    "c_shift": "la clave del César: cuántos puestos se desplazan las letras",
    "cae_message": "Quedamos junto al puente viejo",
    "o_clean": "Mensaje limpio:         ", "o_encrypted": "Cifrado con César:      ",
    "c_hide_encrypted": "escondemos el texto cifrado en la misma imagen, con la misma función",
    "o_found": "Extraído de la imagen:",
    "c_brute": "quien lo extrae solo tiene 26 desplazamientos posibles: los prueba todos",
    "o_brute": "Desplazamiento y texto que sale:",

    "long_text": "Mañana por la mañana el mercado del pueblo se llenará de puestos: fruta, quesos, telas y libros viejos. "
                 "Daremos una vuelta sin prisa entre las mesas y luego nos sentaremos en el café de la plaza a tomar algo. "
                 "Si el tiempo aguanta, por la tarde subiremos hasta el viejo molino, junto al arroyo, para ver la puesta de sol.",
    "d_ones": "Bytes → para cada una de las 8 posiciones de bit (la primera es la más alta) la proporción de bytes que tienen un 1.",
    "c_unpack_rows": "unpackbits da 8 valores 0/1 por byte; reshape(-1, 8) los ordena en filas de 8: una fila = un byte",
    "c_mean": "la media de cada columna es la proporción de unos en esa posición",
    "c_seed": "semilla fija: cada ejecución da el mismo resultado. Para un secreto de verdad se usaría secrets, como en la parte 5",
    "c_key": "una clave aleatoria tan larga como el mensaje, como en la libreta de un solo uso",
    "c_xor": "^ es el XOR: cifra byte a byte con la clave",
    "o_stat_head": "Proporción de unos en cada posición del byte (primera columna = bit más alto, última = el más bajo)",
    "n_plain": "texto en claro", "n_caesar": "cifrado con César", "n_xor": "cifrado con clave aleatoria",
}

MD = {}
MD["intro"] = """
# Esteganografía en Python: esconder un mensaje en un texto y en una imagen

Este es el laboratorio de la **[parte 2 de la serie sobre criptografía]({ART2})** de CoinBack Edu.
El artículo cuenta la historia de Histieo y el esclavo con el mensaje en la cabeza rapada, y propone dos enigmas que se resuelven mirando imágenes:
**resuélvelos primero allí**, sus soluciones no están aquí. En este cuaderno vas a encontrar tres formas nuevas de esconder un mensaje, y quien trabaja es el ordenador.

Dos palabras que conviene tener presentes (se irán explicando sobre la marcha):

- **esteganografía**: esconder *que* existe un mensaje; la criptografía, en cambio, esconde su *contenido*;
- **cubierta**: el texto o la imagen «inocentes» en los que se esconde el mensaje.

Haremos cinco cosas:

1. esconder una palabra en las **iniciales de las líneas** de una carta corriente (un *acróstico*);
2. esconder un mensaje en una frase con **caracteres invisibles**, y comprobar que la frase parece idéntica sin serlo;
3. esconder un mensaje en una **imagen**, cambiando el color de unos pocos puntos en *una sola unidad* de 255;
4. ver cómo **descubrir** el truco, aunque el ojo no note nada;
5. **cifrar y luego esconder** (con el cifrado César de la parte 1) y entender por qué la esteganografía sola no basta.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier línea, no vas a romper nada.
"""
MD["s1"] = """
## 1. Un mensaje en las iniciales de las líneas

El truco más sencillo no necesita ordenador: una carta que parece una carta cualquiera, en la que **la primera letra de cada línea** forma una palabra. Se llama **acróstico**.
Quien la lee por encima ve un saludo entre amigas; quien sabe dónde mirar lee la palabra.

A continuación hay una pequeña reserva de líneas y dos funciones: una elige las líneas adecuadas para la palabra secreta y la otra lee las iniciales.
"""
MD["s1b"] = """
La carta se lee como una carta: nadie sospecharía nada. Pero tiene un precio: para esconder cinco letras hacen falta cinco líneas, es decir, **una línea por cada letra secreta** ({acr_words} palabras para cinco letras).
Un mensaje largo exige una carta larguísima, y una carta larguísima y un poco rara despierta sospechas. Quien esconde un mensaje siempre tiene que elegir entre **cuánto** esconder y **cuánto** llamar la atención.

*Te toca:* cambia `PALABRA_SECRETA` por otra palabra de cinco letras que se pueda formar con las líneas de la reserva (por ejemplo con las letras G, R, I, T, O), o añade líneas a la reserva.
"""
MD["s2"] = """
## 2. Los caracteres invisibles

Un texto, en un ordenador, es una sucesión de **caracteres**, y no todos los caracteres se ven. La norma Unicode, que da un código a cada carácter de cada idioma, incluye unos cuantos **de anchura cero**: están ahí, pero en la pantalla no ocupan ningún sitio.

Usamos dos y con ellos formamos un alfabeto de dos símbolos, como las cifras 0 y 1 del sistema binario:

- carácter invisible n.º 1 → cifra **0**;
- carácter invisible n.º 2 → cifra **1**.

Un mensaje se convierte en una sucesión de 0 y 1 (cada letra ocupa un **byte**, es decir, 8 cifras), la sucesión se convierte en una sucesión de caracteres invisibles, y se cuela en una frase cualquiera.
"""
MD["s2b"] = """
Las dos frases, una vez en pantalla, **parecen idénticas**. Para Python no lo son: la segunda es {extra_chars} caracteres más larga, exactamente 8 por cada byte del secreto.
El secreto está dentro, después de la primera palabra, y un lector no ve nada. Incluso al copiar y pegar la frase, los caracteres invisibles suelen ir con ella.

Reverso de la moneda: **no resisten a quien los busca**. Una comprobación de una línea los encuentra todos. Veamos cómo.
"""
MD["s3"] = """
## 3. Un mensaje en una imagen

Una imagen, en un ordenador, es una **tabla de píxeles** (los puntos). Cada píxel tiene tres números de 0 a 255: cuánto rojo, cuánto verde, cuánto azul. El número 255 se escribe en binario `11111111`, el 254 `11111110`.
Entre 254 y 255 solo cambia el **último bit**, el de más a la derecha: la diferencia es de una sola unidad sobre 255, un cambio que ningún ojo nota. El último bit de cada número es, por tanto, un lugar donde **esconder una cifra**.

El método se llama **LSB** (del inglés *least significant bit*, «bit menos significativo»): se sustituye el último bit de cada valor por un bit del mensaje.

Para no descargar nada, dibujamos la imagen nosotros mismos: un cielo al atardecer con un sol, de 64 × 48 píxeles.
"""
MD["s3b"] = """
El mensaje está dentro y se lee, y la imagen con el mensaje es **imposible de distinguir de la original a simple vista**: ningún valor se ha movido más de {max_diff}.
De {total} valores, solo han cambiado {changed}: el mensaje tiene {payload_bits} bits y aproximadamente la mitad coincidía por casualidad con el último bit que ya había, así que esa mitad no necesitaba ningún cambio.
En el cuadro de la derecha, los píxeles cambiados son los pocos puntos blancos de las primeras filas, arriba.

**Ojo con el formato.** El PNG conserva cada valor tal cual (es «sin pérdida»), así que el mensaje sobrevive. El JPEG, en cambio, ahorra espacio **aproximando** los colores: cambia justo esos detalles diminutos donde se esconde el mensaje. Tras el JPEG, aproximadamente la mitad de los bits del mensaje son erróneos: es como tirar una moneda al aire, y el mensaje se pierde.
"""
MD["s4"] = """
## 4. Descubrir el truco

El ojo no ve nada, pero el ordenador sí: basta mirar **solo el último bit** de cada valor. En una imagen dibujada por ordenador, como la nuestra, el último bit cambia suavemente, por zonas, igual que los colores. Un mensaje, en cambio, lo revuelve: sus cifras no siguen el dibujo. (En una foto de verdad, el ruido del sensor ya vuelve irregular el último bit: hacen falta entonces pruebas estadísticas, pero la idea es la misma.)

Dos formas de verlo: **dibujar** el «plano del último bit» (negro donde el bit vale 0, blanco donde vale 1; aquí miramos solo el canal rojo) y **medir** su irregularidad, fila a fila. Esta disciplina se llama **esteganálisis**: la caza de mensajes escondidos.
"""
MD["s5"] = """
## 5. Cifrar y luego esconder

Quien encuentra un mensaje escondido en claro, lo lee. Por eso se usan juntas la esteganografía y la criptografía: primero se **cifra** el mensaje y después se esconde. Si alguien lo descubre, solo encuentra letras sin sentido.

Usamos el cifrado César de la parte 1: cada letra se desplaza un número fijo de puestos en el alfabeto. Primero las herramientas: las letras se convierten en números (A = 0, B = 1, … Z = 25) y, después de la Z, se vuelve a empezar por la A (el «módulo 26»). Como en los demás cuadernos de la serie, usamos el alfabeto de 26 letras, sin tildes y con la Ñ escrita como N.
Probemos los casos extremos, aquellos en los que se «da la vuelta» al alfabeto, también hacia atrás.
"""
MD["s5b"] = """
Con `% 26`, en Python, el número vuelve siempre a estar entre 0 y 25, incluso si se parte de un número negativo: la A desplazada 3 puestos hacia atrás se convierte en X.

Ahora el mensaje: lo limpiamos (solo mayúsculas), lo ciframos, lo escondemos en la misma imagen y lo sacamos de nuevo, como haría quien lo descubriera.
No sabe cuántos puestos se han desplazado las letras, pero solo hay 26 desplazamientos posibles: los prueba todos.
"""
MD["s5c"] = """
Se lee de un vistazo: la línea 7 es la única que tiene sentido (el mensaje se había desplazado 7 puestos hacia delante, y aquí volvemos 7 hacia atrás). Con el César, el secreto sigue escondido mientras nadie sospeche nada, pero **en cuanto alguien lo encuentra, cae en un instante**: el mismo límite que cuenta el artículo con Histieo.

Una última cosa. El artículo dice que un texto bien cifrado «parece aleatorio» y por eso se confunde con el ruido de un archivo. Vamos a medirlo: en cada byte contamos, posición por posición, la proporción de bits iguales a 1.
El texto normal y el texto cifrado con César dejan **huellas**: por ejemplo, las tres primeras columnas del texto César son siempre 0.00, 1.00, 0.00, porque las mayúsculas empiezan todas por las mismas cifras binarias. Un texto cifrado con una clave aleatoria (el principio de la libreta de un solo uso, parte 5) tiene todas las posiciones alrededor de 0.50, como el azar: ninguna huella.
Ojo: cifrar quita al mensaje sus huellas *propias*, no el rastro de haberlo metido: en nuestra imagen lisa, el plano del último bit seguiría siendo irregular, como en la sección 4.
"""
MD["summary"] = """
### Qué hay que recordar

| Técnica | Dónde se esconde | Cómo se descubre |
|---|---|---|
| acróstico | en las iniciales de las líneas | leer las iniciales (pero hay que saber que están ahí) |
| caracteres invisibles | en una frase, después de la primera palabra | la longitud no cuadra; la categoría Unicode «Cf» los delata |
| LSB en una imagen | en el último bit de cada valor | el plano del último bit es irregular; un JPEG lo destruye |
| cifrar y luego esconder | como arriba, pero con un texto sin sentido | un cifrado débil como el César cae en 26 intentos |

La esteganografía esconde **que** existe un mensaje, la criptografía esconde **lo que** dice: cada una por separado tiene un punto débil, juntas se cubren la una a la otra.
Cifrar con una clave de verdad aleatoria, como en la parte 5, es lo que hace que los bits del mensaje no se distingan del ruido.
"""
MD["links"] = """
## Para seguir

- La historia de Histieo, el origen de la palabra «esteganografía» con Trithemius y los dos enigmas visuales están en el **[artículo de la parte 2]({ART2})**.
- En la **[parte 3]({ART3})**: el cifrado de Vigenère, en el que la clave pasa a ser una palabra.
- Para repasar el César: [el cuaderno de la parte 1]({NB1}). Para la clave aleatoria: [el cuaderno de la parte 5]({NB5}).
- Todos los episodios de la serie: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Los mensajes, las frases y la imagen de este cuaderno son inventados: la imagen la genera el código, no se descarga nada.*
"""

stego_engine.build({
    "lang": "es",
    "out": ROOT / "es/criptografia/02-esteganografia-python.ipynb",
    "ids": IDS, "texts": TEXTS, "md": MD,
    "md_extra": {"ART2": ART2, "ART3": ART3, "NB1": NB1, "NB5": NB5, "SERIES": SERIES},
})
