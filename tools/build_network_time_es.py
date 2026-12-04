"""Build and execute the Spanish notebook for the Edu article '¿Qué hora es en una red cripto?' (relojes, mediana, orden).

Usage: python tools/build_network_time_es.py [repo-root]
The code cells are shared with the other languages (tools/nt_core.py); this file holds the Spanish text.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_core
from nt_core import UTM

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/redes/01-tiempo-en-las-redes-python.ipynb"
ART = f"https://coinback.page/es/blog/edu/tiempo-en-las-redes-cripto/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"

L = {
    "lang": "es",
    "check": ["4.88", "0.0864", "4.3200", "15.75", "True", "14.4 ms", "2.6 ms", "-40.8 ms", "1542.879", "3599.963", "19 de 55"],

    "md_intro": f"""
# ¿Qué hora es en una red? Relojes, mediana y orden: el laboratorio

Este es el laboratorio del artículo **[«¿Qué hora es en una red cripto?»]({ART})** de CoinBack Edu.
El artículo explica que una red no necesita saber *qué hora es*, sino ponerse de acuerdo en *qué va antes*, y cuenta la mediana de los tiempos en Hedera y la idea de Lamport de 1978.
Aquí no repetimos las explicaciones: **las ponemos a prueba con pequeñas simulaciones**, con números nuevos, y el trabajo lo hace el ordenador.

Un pequeño mapa de términos (los verás definidos sobre la marcha):

- **deriva** (en inglés *drift*): un reloj que adelanta o atrasa un poco. Se mide en **ppm** (*partes por millón*): 1 ppm significa 1 segundo de error por cada millón de segundos;
- **desfase** (*offset*): cuánto adelanta o atrasa un reloj respecto a la hora verdadera en un momento dado;
- **mediana**: el valor que queda en el medio cuando se ordenan los números de menor a mayor;
- **reloj lógico**: un simple contador que no mide el tiempo, sino que cuenta *eventos* y respeta el orden antes/después.

Haremos cuatro experimentos:

1. cinco relojes que nadie corrige, y cuánto se separan en un día;
2. cómo dos ordenadores, que intercambian mensajes que viajan a velocidades impredecibles, estiman cuánto difieren sus relojes;
3. por qué la **mediana** resiste a unos pocos relojes erróneos o mentirosos, y la media no;
4. cómo poner en orden una conversación **sin reloj**, con los relojes lógicos de Lamport.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier número, no rompes nada.
""",
    "md_s0": """
## 0. Preparación

Importamos dos bibliotecas: **numpy** (cálculos con listas de números) y **matplotlib** (gráficos). La **semilla** (*seed*) hace que los números «aleatorios» sean siempre los mismos: quien vuelva a ejecutar el cuaderno verá los mismos resultados.
""",
    "md_s1": """
## 1. Los relojes de una red no se mantienen de acuerdo

Cada ordenador tiene un reloj de cuarzo, y ningún cuarzo es perfecto. De cada reloj importan dos números:

- el **desfase** inicial: cuántos segundos adelanta o atrasa al empezar;
- la **deriva**: por cada millón de segundos verdaderos, un reloj a +20 ppm marca 1 000 020. En un día gana cerca de 1,7 segundos.

Simulamos cinco relojes con desfases y derivas sacados al azar (pero siempre los mismos, gracias a la semilla) y miramos cómo se alejan en 24 horas. El **error** de un reloj es lo que marca menos la hora verdadera; la **separación** entre relojes (en inglés *spread*) es la diferencia entre el que más adelanta y el que más atrasa.
""",
    "md_s1b": """
Nadie ha tocado los relojes, y sin embargo en un día la separación entre el que más adelanta y el que más atrasa ha pasado de menos de medio segundo a casi cinco. El gráfico de la derecha es casi una recta: la deriva es un error que **se acumula**.

¿Cuánto es 1 ppm? Hagamos la cuenta, y veamos al cabo de cuántas horas la red tiene dos relojes que difieren más de 3 segundos.
""",
    "md_s1c": """
Con 50 ppm un reloj se equivoca 4,32 segundos al día: no es mucho, pero basta para que dos ordenadores discutan sobre quién pagó primero si cada uno se fiara de su propio reloj. Por eso las redes necesitan un método para **medir y comparar** los relojes (experimento 2) y una forma de **no fiarse demasiado de ninguno** (experimento 3).
""",
    "md_s2": """
## 2. ¿Cuánto adelanta tu reloj? Cuatro marcas de tiempo y un mensaje

¿Cómo estima un ordenador (el *cliente*) cuánto difiere su reloj del de otro (el *servidor*)? Intercambia con él un mensaje y apunta **cuatro instantes**:

- **T1**: la hora en el cliente cuando sale la petición;
- **T2**: la hora en el servidor cuando llega la petición;
- **T3**: la hora en el servidor cuando sale la respuesta;
- **T4**: la hora en el cliente cuando llega la respuesta.

Ahora bien, T2 − T1 mezcla dos cosas: cuánto adelanta el servidor *y* lo que dura el viaje. T3 − T4 también las mezcla, pero con el viaje de signo opuesto. Al hacer la media de las dos cantidades, el viaje se cancela (si la ida y la vuelta duran lo mismo) y queda el desfase. La fórmula es la del protocolo **NTP** (*Network Time Protocol*, RFC 5905, sección 8):

- desfase estimado = ((T2 − T1) + (T3 − T4)) / 2;
- retardo de ida y vuelta = (T4 − T1) − (T3 − T2): el tiempo total menos lo que tardó el servidor en responder.

Simulamos 200 intercambios en los que el servidor adelanta exactamente 0,250 segundos al cliente, y en los que la ida y la vuelta duran tiempos aleatorios distintos (de 10 a 150 milisegundos).
""",
    "md_s2b": """
La estimación suele quedar cerca de 0,250, pero nunca es perfecta: se equivoca en la mitad de la diferencia entre la ida y la vuelta. Por eso el error nunca supera **la mitad del retardo de ida y vuelta**, y los puntos del gráfico se quedan dentro del «embudo» rojo. De ahí que los intercambios con poco retardo sean los más fiables: el intercambio más rápido se equivocó 2,6 ms, el primero 14,4 ms.

Hacer la media de muchos intercambios funciona (aquí el error medio es solo de 0,3 ms), porque los retardos aleatorios son «justos» de media. Pero ¿y si el camino de vuelta fuera siempre más lento que el de ida, por ejemplo 80 milisegundos? Probémoslo.
""",
    "md_s2c": """
Ahora el error **ya no se cancela**: todas las estimaciones quedan desviadas unos −40 ms (la mitad de los 80 ms de más), y ni la media ni el intercambio más rápido lo corrigen. La fórmula suponía que la ida y la vuelta duran lo mismo de media: si no es cierto, ningún cálculo con esos cuatro números puede descubrirlo. Es un límite real para quien mide el tiempo desde dentro de una red, y una razón más para no fiarse de un único reloj.
""",
    "md_s3": """
## 3. La mediana: unos pocos relojes mentirosos no la mueven

En el artículo, Hedera decide la hora oficial de un evento tomando la **mediana** de los instantes en que los ordenadores de la red dicen haberlo recibido; la documentación de Hedera indica que, aunque algunos relojes estén desajustados o algunos nodos den horas muy lejanas, la marca de tiempo de consenso apenas se ve afectada. Aquí lo vemos con números, en una versión muy simplificada (la red real tiene un algoritmo de consenso que no simulamos). También difiere el umbral: la documentación de Hedera pide que más de dos tercios de los nodos sean honestos y tengan relojes fiables, mientras que aquí, mirando solo la mediana, el límite que encontraremos es «menos de la mitad».

Siete ordenadores registran el instante en que recibieron el mismo evento. Los honestos se equivocan por unas centésimas de segundo. Luego hacemos que mientan (o se caigan) 0, 1, 2, … 6 ordenadores, todos en el mismo sentido, por **una hora** (3600 segundos), que es el peor caso para la mediana. Comparamos el error de la **media** (la suma dividida entre su número) con el de la **mediana**.
""",
    "md_s3b": """
Hasta 3 relojes mentirosos de 7, la mediana se equivoca unas centésimas de segundo (el error de los honestos), mientras que la media ya falla en más de 1500 segundos. Con el cuarto mentiroso, es decir, cuando los mentirosos son la **mayoría**, la mediana también acaba de su lado: se equivoca en 3599,963 segundos. La regla es sencilla: **la mediana se queda entre dos valores honestos mientras los mentirosos sean menos de la mitad**.

Bitcoin usa la mediana de otra manera, para las marcas de tiempo de los bloques. Según el Bitcoin Wiki (la página *Block timestamp*, citada en el artículo), la marca de tiempo de un bloque es válida si es mayor que la **mediana de las marcas de los 11 bloques anteriores**. Para no confundirse: aquí la marca la escribe el minero que crea el bloque, y la mediana da un suelo por debajo del cual las marcas de los bloques nuevos no pueden bajar. Simulamos una cadena de 30 bloques, uno cada 10 minutos más o menos, con un poco de «ruido» (las marcas reales no son precisas). Luego, en la ventana de los 11 últimos, alteramos las marcas de 0, 1, … 6 bloques, adelantándolas dos horas.
""",
    "md_s3c": """
Con hasta 5 marcas manipuladas de 11, la mediana se mueve (las manipuladas ocupan los puestos altos de la clasificación y la mediana se desliza un poco hacia arriba), pero se queda **dentro del intervalo de las marcas honestas**. Con 6, la mayoría, sale de ese intervalo. Es el mismo esquema de antes, con otra medida.

Las tres últimas líneas muestran la regla propiamente dicha: un bloque nuevo cuya marca sea igual o inferior a la mediana se rechaza, y solo pasa una marca **estrictamente mayor**. El Bitcoin Wiki precisa que las marcas de tiempo de los bloques no son exactas ni necesitan serlo: bastan para dar el orden, con una precisión de una o dos horas.
""",
    "md_s4": """
## 4. Poner en orden sin reloj: Lamport

El artículo recuerda que en 1978 Leslie Lamport mostró que en un sistema distribuido no hay un tiempo único para todos, sino una relación «**ocurrió antes que**». Aquí la construimos sobre una conversación inventada entre tres ordenadores. Las reglas de Lamport para el **reloj lógico** son dos, y cada ordenador tiene un contador que empieza en 0:

- por cada evento (incluso uno puramente «interno», como hacer un cálculo), el ordenador sube su contador en 1;
- cuando un ordenador envía un mensaje, le adjunta su contador; el que lo recibe pone el suyo en **uno más que el mayor** de los dos, el suyo y el del mensaje.

Un evento *a* es «**anterior**» a *b* si están en el mismo ordenador y *a* va primero, o si *a* es el envío de un mensaje y *b* su recepción, o por una cadena de esos dos casos. Dos eventos que ninguna cadena une son **concurrentes**: ninguno de los dos puede haber influido en el otro.

Más abajo hay 11 eventos, escritos en el orden en que ocurrieron de verdad; los numeramos con las reglas de Lamport y comprobamos que respetan la cadena.
""",
    "md_s4b": """
La comprobación da `True`: si *x* es anterior a *y*, el número de *x* es siempre menor que el de *y*. El recíproco, en cambio, **no** se cumple: hay eventos concurrentes (19 pares de 55) y en algunos de ellos los números difieren igualmente, porque los contadores se limitan a contar. Los números de Lamport solos no bastan, pues, para reconocer a los concurrentes: sirven para dar un orden, no para decir quién está relacionado con quién.

Pongamos ahora relojes de verdad en la historia. Supongamos que cada evento ocurre un segundo después del anterior, pero que los relojes de los tres ordenadores están desincronizados: el segundo atrasa 5 segundos, el tercero adelanta 2.
""",
    "md_s4c": """
Para el reloj de pared, el mensaje **m1 llegó 3 segundos antes de ser enviado**, y m3 también llega «antes» de su envío. Los números de Lamport, en cambio, colocan siempre la recepción después del envío, como en el relato del artículo («si yo te escribo y tú respondes, la respuesta llega después del mensaje, digan lo que digan nuestros relojes»).

Si ordenamos por número de Lamport y, en caso de empate, por ordenador, obtenemos un **orden total** en el que todos los ordenadores pueden ponerse de acuerdo sin reloj: los eventos concurrentes se colocan de forma arbitraria pero idéntica para todos, y los eventos relacionados quedan en el orden correcto. Dibujemos la conversación: una línea por ordenador, las flechas rojas son los mensajes, y junto a cada evento su número de Lamport.
""",
    "md_s4d": """
### Qué nos llevamos

| Pregunta | Herramienta | Lo que hemos visto |
|---|---|---|
| ¿Los relojes de una red siguen de acuerdo por sí solos? | deriva y desfase | no: el error se acumula (experimento 1) |
| ¿Cómo estimar la diferencia entre dos relojes? | cuatro marcas de tiempo (NTP) | el retardo de la red limita la precisión, un camino asimétrico la arruina (experimento 2) |
| ¿Cómo protegerse de relojes erróneos? | la mediana | aguanta mientras los mentirosos sean menos de la mitad (experimento 3) |
| ¿Cómo ordenar sin reloj? | reloj lógico de Lamport | el orden «antes/después» puede existir sin hora (experimento 4) |

### Ahora te toca a ti

- En el experimento 1, pon `N_CLOCKS = 20`: ¿crece la separación entre relojes o se queda parecida?
- En el experimento 2, cambia `EXTRA_BACK_DELAY` a `0.0`: ¿desaparece el error?
- En el experimento 3, cambia `LIE` a `10.0` (diez segundos): con 4 mentirosos, ¿cuánto se equivoca la mediana?
- En el experimento 4, cambia `WALL_OFFSETS`: ¿qué mensajes parecen llegar antes de salir? ¿Cambian los números de Lamport?
""",
    "md_end": f"""
## Para ir más lejos

- La explicación completa (la cola de Correos, la cadena de bloques como reloj, el DAG de Hedera y la marca de tiempo de consenso) está en el **[artículo]({ART})**.
- Todas las entregas de Edu: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Todos los datos de este cuaderno son simulados, con semillas fijas. Fuentes: fórmulas de las cuatro marcas de tiempo, RFC 5905, «Network Time Protocol Version 4» (IETF, 2010), sección 8; Leslie Lamport, «Time, Clocks, and the Ordering of Events in a Distributed System», Communications of the ACM 21(7), 1978; Bitcoin Wiki, página «Block timestamp» (mediana de los 11 bloques anteriores); documentación de Hedera, «Hashgraph consensus algorithms» (marca de tiempo de consenso como mediana de los tiempos de recepción).*
""",

    "c_seed": "la semilla: los mismos números «aleatorios» en cada ejecución",
    "c_sph": "segundos en una hora",
    "c_ppm": "1 ppm = 1 parte por millón = 0,000001",
    "c_nclocks": "cuántos relojes simulamos",
    "d_clock_reading": "Hora verdadera (segundos) -> hora que marca un reloj con desfase y deriva dados.",
    "c_clock_reading": "un reloj con deriva +20 ppm marca 1,000020 segundos por cada segundo verdadero; el desfase es el error que ya tenía en el instante cero",
    "c_rng": "generador de números aleatorios: la semilla + 1 lo hace independiente de los otros experimentos",
    "c_offsets": "desfase inicial de cada reloj: un número al azar entre -0,5 y +0,5 segundos",
    "c_drifts": "deriva de cada reloj: un número al azar entre -50 y +50 ppm",
    "c_time_axis": "una muestra cada 15 minutos (4 por hora), de 0 a 24 horas, en segundos",
    "c_errors": "una fila por reloj: lo que marca menos la hora verdadera (zip empareja desfase y deriva del mismo reloj)",
    "c_spread": "para cada instante: el reloj que más adelanta menos el que más atrasa (axis=0 = comparar entre las filas)",
    "l_clock": "Reloj", "l_offset": "desfase", "l_drift": "deriva", "l_after": "tras", "l_hours": "horas",
    "l_spread": "separación entre relojes",
    "l_x_hours": "horas transcurridas", "l_y_error": "error del reloj (s)", "l_t_errors": "Error de cada reloj",
    "l_y_spread": "el que más adelanta - el que más atrasa (s)", "l_t_spread": "Separación entre relojes",
    "c_perday": "1 ppm = 1 segundo por un millón de segundos, así que en un día (86 400 segundos)",
    "l_s_per_day": "segundos al día",
    "c_threshold": "el umbral: dos relojes que difieren más de 3 segundos",
    "c_over": "una lista de verdadero/falso: para cada instante, ¿la separación supera el umbral?",
    "c_argmax": "argmax sobre verdadero/falso da la posición del primer «verdadero»",
    "l_over_1": "La separación entre el primer y el último reloj supera", "l_over_2": "tras", "l_never": "La separación nunca supera",

    "c_true_offset": "el servidor adelanta 0,250 segundos: es lo que el cliente quiere descubrir",
    "c_delays": "el viaje de un mensaje dura entre 10 y 150 milisegundos (en segundos)",
    "c_processing": "el servidor tarda 2 milisegundos en responder",
    "c_start": "una hora cualquiera que marca el reloj del cliente al empezar",
    "d_exchange": "Una petición y una respuesta -> los cuatro instantes (T1, T2, T3, T4).",
    "c_out": "duración del viaje de ida (cliente -> servidor), al azar",
    "c_back": "duración del viaje de vuelta, al azar (más un posible retardo extra)",
    "c_t1": "reloj del cliente al salir",
    "c_t2": "reloj del servidor a la llegada: el viaje, más lo que adelanta el servidor",
    "c_t3": "reloj del servidor al salir la respuesta",
    "c_t4": "reloj del cliente a la llegada: solo el cliente, así que aquí no hay desfase",
    "d_estimate": "Los cuatro instantes -> (desfase estimado, retardo de ida y vuelta), en segundos.",
    "c_offset_formula": "la media de los dos desfases «contaminados por el viaje»: el viaje se cancela si ida = vuelta",
    "c_delay_formula": "tiempo total menos el tiempo pasado en el servidor",
    "c_nex": "número de intercambios simulados",
    "c_results": "un par (desfase estimado, retardo) por cada intercambio",
    "c_estimates": "de una lista de pares a dos vectores numpy: las estimaciones y los retardos",
    "c_error": "error = estimación menos valor verdadero; con numpy la resta se hace sobre todos los valores a la vez",
    "l_header_ntp": "n.º  desfase estimado (s)  retardo (s)  error (ms)",
    "c_bound": "comprobación: ¿el error se queda siempre dentro de ± la mitad del retardo?",
    "l_bound": "¿Error siempre dentro de la mitad del retardo?",
    "c_tol": "la pequeña tolerancia evita falsos «no» por el redondeo de los decimales",
    "c_argmin": "posición del intercambio con el retardo más pequeño",
    "l_mean": "Error medio de todos los intercambios:",
    "l_single": "Error del primer intercambio:",
    "l_best": "Error del intercambio más rápido (retardo",
    "l_worst": "Peor error:",
    "c_grid": "una rejilla de valores para trazar las dos líneas del embudo",
    "c_envelope": "el límite teórico: error = ± retardo / 2 (×1000 para los milisegundos, /2 = ×500)",
    "l_x_delay": "retardo de ida y vuelta (ms)", "l_y_error_ms": "error de la estimación (ms)",
    "l_t_ntp": "Cuanto más lento es el viaje, más incierta es la estimación",
    "c_extra": "el camino de vuelta es siempre 80 milisegundos más lento",
    "c_biased": "otra tanda de intercambios (con otra semilla), pero con la vuelta siempre más lenta",
    "c_expected": "el error esperado: la mitad de la diferencia entre ida y vuelta, con signo menos",
    "l_b_expected": "Error previsto:", "l_b_mean": "Error medio:", "l_b_best": "Error del intercambio más rápido:",

    "c_rows": "cuántas filas de la tabla mostramos",
    "c_maxbad": "como mucho 6 bloques manipulados (probamos de 0 a 6)",
    "c_noise_block": "ruido máximo de una marca de tiempo honesta: ±120 segundos",
    "c_faultrange": "de 0 a 6 mentirosos: range(7) da 0, 1, … 6",
    "c_nnodes": "siete ordenadores en la red",
    "c_event_time": "el instante verdadero en que ocurre el evento (segundos)",
    "c_noise": "los honestos se equivocan unos 50 milisegundos (desviación típica)",
    "c_lie": "cuánto mienten los mentirosos: una hora",
    "c_honest_noise": "el error de cada ordenador, el mismo en todas las pruebas (rng.normal: valores en campana)",
    "l_header_median": "mentirosos  error de la MEDIA (s)  error de la MEDIANA (s)",
    "c_reported": "la hora declarada por cada ordenador: verdadera + pequeño error",
    "c_faulty": "los primeros «faulty» ordenadores mienten todos en el mismo sentido (el peor caso)",
    "c_median": "np.median: el valor del medio una vez ordenados los números",
    "c_semilogy": "escala logarítmica en el eje vertical: así se ven tanto los errores minúsculos como los enormes",
    "l_mean_name": "media", "l_median_name": "mediana",
    "c_half": "pasada esta línea los mentirosos son la mayoría (4 de 7)",
    "l_x_faulty": "ordenadores mentirosos de 7", "l_y_abs_error": "error absoluto (s, escala logarítmica)",
    "l_t_median": "Media y mediana con relojes mentirosos",

    "c_interval": "un bloque cada 600 segundos (10 minutos), de media",
    "c_window": "la ventana de la regla de Bitcoin: los 11 últimos bloques",
    "c_nblocks": "bloques de la cadena simulada",
    "c_two_hours": "cuánto se adelantan los bloques manipulados: dos horas (7200 segundos)",
    "d_mtp": "Lista de marcas de tiempo -> mediana de las 11 últimas (la «mediana del pasado»).",
    "c_mtp": "timestamps[-11:] = las 11 últimas; np.median toma el valor del medio",
    "c_chain": "un bloque cada 10 minutos, con un poco de ruido (de -120 a +120 segundos): las marcas reales no son precisas",
    "l_clean_mtp": "Mediana de la cadena honesta (s):",
    "l_header_mtp": "manipulados  mediana (s)  desplazamiento (s)  ¿dentro del intervalo honesto?",
    "c_wstart": "dónde empieza la ventana de los 11 últimos bloques",
    "c_copy": "copia de la cadena honesta: cada prueba parte así de cero",
    "c_bad": "el bloque manipulado marca dos horas más",
    "c_inside": "¿está la mediana entre la menor y la mayor de las marcas honestas?",
    "l_candidate": "Bloque nuevo con marca de tiempo",
    "c_strict": "la regla: válido solo si es ESTRICTAMENTE mayor que la mediana",

    "l_procs": '"Paco", "Marcos", "Julia"',
    "c_procs": "los tres ordenadores (o personas) de la conversación",
    "c_events": "cada evento: (nombre, quién lo hace, tipo, mensaje). Están en el orden en que ocurren de verdad",
    "d_lamport": "Lista de eventos -> número de Lamport de cada evento.",
    "c_counters": "un contador por ordenador, todos a 0",
    "c_sent": "para cada mensaje, el contador con el que salió",
    "c_rule_receive": "recepción: uno más que el mayor entre mi contador y el adjunto al mensaje",
    "c_rule_local": "cualquier otro evento: el contador sube 1",
    "c_attach": "al enviar, el mensaje se lleva el contador consigo",
    "d_past": "Lista de eventos -> para cada uno, el conjunto de eventos que realmente lo preceden («antes»).",
    "c_past": "evento -> conjunto de eventos que lo preceden",
    "c_last_on": "el último evento visto en cada ordenador",
    "c_send_of": "el evento de envío de cada mensaje",
    "c_prev": "primer vínculo: el evento anterior en el mismo ordenador (con todo su pasado)",
    "c_recv_link": "segundo vínculo: el envío del mensaje que se recibe (con todo su pasado)",
    "c_causal_pairs": "todos los pares (x, y) con x antes de y",
    "c_concurrent": "pares sin vínculo en ningún sentido: eventos concurrentes",
    "l_header_lamport": "evento  ordenador  tipo       Lamport",
    "l_causal_ok": "Si x es anterior a y, ¿el número de x es menor?",
    "c_all": "all() es verdadero solo si la comprobación vale para cada par",
    "l_n_concurrent": "Pares de eventos concurrentes:", "l_of": "de",
    "c_example_conc": "un ejemplo de par concurrente con números distintos (next toma el primero que cumple la condición)",
    "l_example_1": "Ejemplo:", "l_example_2": "y", "l_example_3": "son concurrentes, pero sus números difieren",

    "c_wall_offsets": "desfase de cada reloj de pared: Paco exacto, Marcos 5 segundos atrasado, Julia 2 segundos adelantada",
    "c_true_time": "cada evento ocurre un segundo después del anterior (1, 2, 3, ...)",
    "c_pairs": "los tres mensajes: (nombre, evento de envío, evento de recepción)",
    "l_header_wall": "mensaje  hora de envío  hora de recepción  ¿recepción antes del envío?  Lamport",
    "c_flag": "para el reloj de pared, ¿la recepción es anterior al envío?",
    "c_total_order": "orden total: por número de Lamport y, en caso de empate, por ordenador (el índice en el evento)",
    "l_order": "Orden acordado:",

    "c_position": "posición de cada evento en el dibujo: (instante verdadero, línea del ordenador)",
    "c_lines": "una línea horizontal por ordenador",
    "c_arrows": "una flecha del envío a la recepción",
    "c_label": "nombre del evento y número de Lamport, encima del punto",
    "l_x_true": "tiempo verdadero (un evento por segundo)", "l_t_lamport": "Una conversación entre tres ordenadores y los números de Lamport",
}

if __name__ == "__main__":
    nt_core.CODE_NTP = nt_core.CODE_NTP.replace('label="± delay / 2"', 'label="± retardo / 2"')
    nt_core.build(L, OUT)
