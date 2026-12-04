"""Construye el cuaderno en español de «Modelos factoriales dinámicos» (serie Mercados) en el repo edu-lab.

Uso: python tools/build_factor_models_es.py [repo-root]
Luego ejecutar: uv run --with numpy --with pandas --with matplotlib python tools/run_notebook_de.py es/mercados/01-modelos-factoriales-dinamicos-python.ipynb
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_models_core import (md, code, notebook, SETUP, PLOT1, MEMORY, CORR, PCA, LOADS, REGIMES, LAG)

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
OUT = ROOT / "es/mercados/01-modelos-factoriales-dinamicos-python.ipynb"
UTM = "utm_source=colab&utm_medium=notebook&utm_campaign=edu-factor-models"
ART = f"https://coinback.page/es/blog/edu/modelos-factoriales-dinamicos-cripto/?{UTM}"
SERIES = f"https://coinback.page/es/blog/edu/?{UTM}"

T = dict(
    k_scen_seed="la misma semilla para los tres mercados: solo se diferencian en los parámetros",
    k_scen_mean="correlación media de los pares, sin la diagonal (como en la sección 2)",
    k_scen_mem="último valor: la memoria a un día de cada cripto y después la media",
    colon=":",
    c_seed="semilla fija: cada ejecución da los mismos números",
    c_days="número de días simulados",
    c_coins="número de criptomonedas simuladas",
    c_burn="primeros días descartados: el factor arranca en cero y primero tiene que llegar a su régimen normal",
    c_spec="intensidad de las noticias propias de cada cripto (parte específica)",
    c_phi="memoria del factor: cuánto depende el de hoy del de ayer (entre 0 y 1)",
    d_factor="Genera el factor de mercado día a día: m de hoy = phi x m de ayer + un golpe aleatorio.",
    k_shock="el golpe tiene intensidad sqrt(1 - phi^2): así el factor tiene siempre varianza 1, sea cual sea phi",
    k_ar="la parte «dinámica»: el valor de hoy se acuerda del de ayer",
    k_burn="se tira el arranque",
    d_coins="Rentabilidad de cada cripto = peso x factor + parte específica. Devuelve una tabla días x criptos.",
    k_specific="un golpe independiente para cada cripto y cada día: su «historia propia»",
    k_outer="np.outer multiplica cada valor del factor por cada peso: sale una tabla días x criptos",
    k_rng="el generador de números aleatorios, arrancado con la semilla: misma semilla, mismos números",
    k_loads="un peso por cripto, entre 0,4 (poco sensible) y 1,6 (muy sensible)",
    k_names="nombres inventados: sim01, sim02... (son criptos simuladas, no existen)",
    k_display="muestra todas las columnas de la tabla, sin puntos suspensivos en medio",
    p_simulated="DATOS SIMULADOS: ninguna cripto real, ningún dato de mercado.",
    p_shape="(días, criptos)",
    t_factor="El factor de mercado oculto (simulado)",
    l_load="peso",
    t_two_coins="Dos criptos simuladas: la más sensible y la menos sensible al factor",
    x_day="día",
    k_pick="argmax/argmin: la posición del peso más alto y del más bajo",
    d_lag1="Correlación entre la serie de hoy y la de ayer (memoria a un día).",
    k_lag1="x[:-1] son los días 0 a n-2 y x[1:] los días 1 a n-1: cada valor queda emparejado con el siguiente",
    k_sameseed="misma semilla en cada vuelta: solo cambia phi, así que la comparación es justa",
    p_memory="correlación entre hoy y ayer",
    k_zip="zip empareja cada gráfico (ax) con su valor de phi",
    k_corr="la tabla de correlaciones entre todos los pares de criptos (de -1 a +1)",
    k_offdiag="la diagonal es la correlación de una cripto consigo misma (siempre 1): ~np.eye la deja fuera",
    k_nofactor="el mismo experimento con el factor apagado (todo a cero): solo quedan las historias propias",
    p_mean_corr="Correlación media entre dos criptos, con el factor",
    p_mean_corr_nofactor="Correlación media entre dos criptos, sin el factor",
    t_with="Con el factor común",
    t_without="Sin factor (solo historias propias)",
    k_vminmax="la escala de colores va siempre de -1 a +1, para que los dos gráficos sean comparables",
    l_corr="correlación",
    d_pca="Recupera, solo a partir de las rentabilidades, las direcciones de movimiento común (componentes principales).",
    k_standardise="cada cripto se lleva a media 0 y desviación 1, para que ninguna pese más solo por oscilar más",
    k_cov="matriz de covarianza: cómo varían juntas las criptos (tras estandarizar, coincide con las correlaciones)",
    k_eigh="valores propios y vectores propios: los vectores son las direcciones y los valores dicen cuánta variación explica cada una",
    k_order="np.argsort ordena de menor a mayor; [::-1] le da la vuelta: primero la componente más importante",
    k_scores="proyectar los datos sobre una dirección da una serie temporal: el factor estimado",
    p_shares="Parte de la variación que explican las primeras componentes",
    p_component="componente",
    k_sign="el signo de una componente es arbitrario (+ o - indican la misma dirección): se alinea con el factor verdadero, solo para comparar",
    p_recovered="Correlación entre factor estimado y factor verdadero",
    t_scree="Qué parte de la variación explica cada componente",
    x_component="componente",
    y_share="% de variación",
    k_lambda="una mini función: lleva una serie a media 0 y desviación 1",
    l_true="verdadero",
    l_estimated="estimado",
    t_compare="Factor verdadero y factor estimado (primeros 120 días)",
    d_loads="Estima el peso de cada cripto: cuánto se mueve, de media, cuando el factor se mueve 1.",
    k_unit="el factor estimado tiene una escala arbitraria: se lleva a desviación 1",
    k_slope="pendiente de la recta de regresión = covarianza(cripto, factor) / varianza(factor)",
    k_scale="los pesos estimados están en la escala del factor estimado (desviación 1): para comparar, se multiplican los verdaderos por la desviación del factor verdadero",
    h_true="peso verdadero",
    h_estimated="peso estimado",
    p_corr_loads="Correlación entre pesos verdaderos y pesos estimados",
    k_share="parte de la variación de cada cripto debida al factor: peso^2 / (peso^2 + parte específica^2)",
    p_most="Cripto más «de mercado»",
    p_least="Cripto más «a su aire»",
    k_diagonal="la diagonal: con una estimación perfecta, todos los puntos caerían sobre esta línea",
    t_loads="Pesos estimados y pesos verdaderos",
    d_scenario="Simula un mercado con memoria phi y pesos multiplicados por load_scale; devuelve cuatro medidas.",
    k_scen="tres mercados simulados: tranquilo, bajo estrés (más memoria y pesos más fuertes) y solo más memoria",
    s_calm="tranquilo",
    s_stress="estrés",
    s_stress_phi="solo más memoria",
    p_scale="escala de los pesos",
    p_corr="correlación media",
    p_pc1="comp. 1",
    p_ac="memoria media",
    c_phi_lag="memoria baja del factor: así el pico en el desfase correcto se ve mejor",
    c_load_min="peso mínimo (poco sensible)",
    c_load_max="peso máximo (muy sensible)",
    c_lag_load="peso con el que la cripto rezagada sigue al factor",
    c_max_lag="desfases que se prueban: de -MAX_LAG a +MAX_LAG días",
    c_delay="días de retraso con los que la cripto reacciona al factor",
    k_newseed="otra semilla, para no reutilizar los números de antes",
    k_delayed="la cripto de hoy reacciona al factor de hace DELAY días (se quitan al factor los últimos DELAY días)",
    k_today="el factor, alineado con los días de la cripto",
    d_cross="Correlación entre x e y cuando y se desplaza «lag» días (lag positivo: y llega después de x).",
    k_shift="se acortan las dos series para comparar los días correctos",
    p_lag="desfase",
    k_best="max con key: el desfase que da la correlación más alta",
    p_best="Desfase con la correlación más alta",
    x_lag="desfase (días)",
    t_cross="Correlación entre factor y cripto para cada desfase",
)

cells = [
    md(f"""
# Modelos factoriales dinámicos en Python: sacar a la luz el factor oculto

Este es el laboratorio del **[artículo sobre los modelos factoriales dinámicos]({ART})** de CoinBack Edu. El artículo explica la idea (pocos factores ocultos que mueven muchas series), su historia, un ejemplo resuelto y dos enigmas para hacer con papel y lápiz: **léelo primero, aquí no se repiten sus números ni sus soluciones**. En este cuaderno hacemos experimentos nuevos.

**Todos los datos de este cuaderno son simulados**: los genera el ordenador con una semilla fija. No hay ninguna criptomoneda real ni ningún dato de mercado, y nada de lo que veas dice algo sobre la evolución de un precio. Sirve solo para ver un mecanismo por dentro: en un experimento simulado **conocemos la verdad** (el factor y los pesos) y podemos comprobar si los métodos la recuperan.

Haremos cinco cosas:

1. simular un factor de mercado con memoria y doce criptomonedas que lo siguen;
2. mirar la tabla de correlaciones y entender por qué «todo se mueve a la vez»;
3. recuperar el factor oculto usando **solo** las rentabilidades de las criptos;
4. estimar la sensibilidad de cada cripto al factor y compararla con los pesos verdaderos;
5. cambiar las condiciones (mercado tranquilo, mercado bajo estrés, reacciones con retraso) y ver qué cambia.

Para ejecutar una celda: haz clic en ella y pulsa **Mayús + Intro**. Puedes cambiar cualquier número sin romper nada.

*Este laboratorio es educativo: describe un método estadístico y no da consejo financiero ni predicciones de precios.*
"""),
    md("""
## 1. Un factor con memoria y doce criptos simuladas

Partimos de la idea: la rentabilidad de una cripto en un día dado es

**rentabilidad = peso × factor + parte específica**

El **factor** *m* es el estado del mercado, que no observamos. El **peso** dice cuánto lo nota la cripto. La **parte específica** es su historia propia, independiente de las demás.

Aquí entra la palabra «dinámico»: el factor no es una tirada de dado independiente cada día, sino que tiene **memoria**. Usamos la regla más sencilla:

**m de hoy = φ × m de ayer + un golpe aleatorio**

con φ (la letra griega *phi*) entre 0 y 1. Con φ cerca de 0, el factor se olvida de ayer; con φ cerca de 1, arrastra el pasado durante mucho tiempo. En el código las criptos se llaman `sim01`, `sim02`... y son inventadas.
"""),
    code(SETUP, T),
    md("""
Cada fila de la tabla es un día y cada columna una cripto simulada: son números como las «rentabilidades diarias en %» del artículo, pero producidos por el programa. Dibujamos el factor (que en la realidad no veríamos) y dos criptos: la de peso más alto y la de peso más bajo.
"""),
    code(PLOT1, T),
    md("""
La cripto de peso alto sigue la forma del factor, con mucho «ruido» encima: es su parte específica. La de peso bajo lo sigue mucho menos. Ninguna de las dos es idéntica al factor.

### La memoria, medida

El valor de φ se lee en una medida sencilla: la **correlación entre hoy y ayer** de la serie (la *autocorrelación* a un día). Si es cercana a 0, ayer no dice nada de hoy; si es cercana a 1, hoy es casi igual que ayer. Probemos tres valores de φ, con todo lo demás igual.
"""),
    code(MEMORY, T),
    md("""
Con esta regla, la correlación entre hoy y ayer queda cerca de φ (no idéntica: solo tenemos 500 días y una muestra finita fluctúa). Con φ = 0 el gráfico es una nube de puntos sin relación; con φ = 0,9 tiene largas olas lentas. **El factor es el mismo tipo de objeto; solo cambia su capacidad de recordar.**

## 2. Por qué todo se mueve a la vez: la tabla de correlaciones

La **correlación** entre dos series va de -1 (van en sentidos opuestos) a +1 (siempre en el mismo sentido). Con 12 criptos hay 66 pares: los ponemos en una tabla de colores (rojo = correlación positiva, azul = negativa). Al lado, el mismo experimento con el factor apagado.
"""),
    code(CORR, T),
    md("""
Las criptos están construidas con partes específicas **independientes**: no hay ningún vínculo directo entre ellas. Y sin embargo, con el factor encendido casi todos los pares tienen correlación positiva: lo único que comparten es el factor. Con el factor apagado, la tabla está casi vacía: los pequeños valores que quedan son puro azar de una muestra finita.

Es la respuesta a la pregunta con la que abre el artículo: **para ver «todo en rojo a la vez» no hacen falta 12 causas; basta una sola, oculta.**

## 3. Recuperar el factor a partir de las rentabilidades

En la vida real no tenemos el factor: solo tenemos la tabla de rentabilidades. ¿Se puede remontar hasta el factor? El artículo menciona el método de los **componentes principales** (Stock y Watson). La idea: buscar la combinación de series que más varía; si existe un factor común, esa combinación se le parece.

El cálculo, en resumen: se estandariza cada serie, se calcula la matriz de covarianza y se buscan sus direcciones principales con `np.linalg.eigh`. No hace falta seguir el álgebra: lo que hay que ver es que funciona.
"""),
    code(PCA, T),
    md("""
Dos cosas que notar. Primero: la primera componente explica por sí sola una parte mucho mayor que las demás, que son todas parecidas entre sí (es el «ruido» de las historias propias). Segundo: el factor estimado se parece muchísimo al factor verdadero, **aunque el método nunca lo ha visto**. El signo es lo único que hemos alineado a mano, porque +factor y −factor describen la misma dirección.

Con datos reales la verdad no está disponible: por eso, antes de fiarse de un factor, se miran gráficos de barras como este («¿cuántos factores hay?») y se comparan varios métodos, como dice el artículo en sus límites.

## 4. Estimar los pesos: cuánto «de mercado» es cada cripto

Ahora que tenemos un factor estimado, podemos hacer para cada cripto una **regresión**: buscar la recta que une su rentabilidad con el factor. La pendiente de la recta es la estimación de su peso. Aquí lo comparamos con los pesos verdaderos, que en el mundo simulado conocemos.
"""),
    code(LOADS, T),
    md("""
Los pesos estimados se acercan a los verdaderos (los puntos quedan cerca de la diagonal). Fíjate en la palabra «escala»: a un factor oculto se le puede multiplicar por 2 y dividir los pesos entre 2 sin cambiar nada observable, así que **su escala es una convención**: la hemos fijado en desviación 1.

La tabla impresa y las dos últimas líneas (la cripto con más parte común y la que tiene menos) son la separación del artículo en versión estadística: para cada cripto, qué parte de la variación viene del mercado y qué parte es propia. Una cripto de peso alto es «más de mercado»; una de peso bajo va más por libre. **Esto describe el pasado de esta muestra, no lo que va a pasar.**

## 5. Qué cambia cuando cambian las condiciones

Dos mandos, dos efectos distintos:

- los **pesos** (cuánto notan las criptos el factor) deciden su correlación entre ellas;
- la **memoria** φ decide cuánto se parece cada serie a sí misma el día anterior.

Simulamos tres mercados ficticios: uno «tranquilo» (memoria baja, pesos bajos), uno «bajo estrés» (memoria alta y pesos altos: todas las criptos reaccionan con fuerza al factor) y uno con más memoria pero los mismos pesos bajos del primero. El artículo dice, en sus límites, que bajo estrés las correlaciones suelen aumentar: aquí lo construimos a mano.
"""),
    code(REGIMES, T),
    md("""
Compara las tres líneas. Entre «tranquilo» y «solo más memoria», la correlación media entre criptos **casi no cambia** (solo cambia la memoria media de cada serie). Lo que hace subir la correlación y la parte de la primera componente son los **pesos**: cuando todas las criptos notan más el factor, la tabla se pone casi toda roja. Es la versión simulada de «bajo estrés, todo se mueve a la vez».

## 6. El lado más «dinámico»: la reacción con retraso

Hasta ahora cada cripto reaccionaba al factor el mismo día. El modelo dinámico del artículo admite también reacciones con retraso. Para que el efecto resalte, usamos un factor de memoria baja. Construimos una cripto que reacciona al factor **con dos días de retraso** y medimos la correlación entre factor y cripto deslizando una serie respecto a la otra (la **correlación cruzada**).
"""),
    code(LAG, T),
    md("""
Si miramos solo «el mismo día» (desfase 0), la correlación es débil: un observador ingenuo diría que la cripto no tiene nada que ver con el factor. En cambio aparece con mucha claridad en el desfase correcto. **Si no buscas el retraso, no ves el vínculo**: ese es el sentido de «dinámico» en el artículo.

Una precaución: aquí hemos construido el retraso nosotros y lo conocemos exactamente. En datos reales los retrasos no son fijos y cambian con el tiempo, y nada de esto dice qué hará un precio: sirve para describir un vínculo ya observado, no para producir una señal con la que operar.

## Ahora te toca a ti

- En la primera celda, cambia `PHI` a 0.1 y luego a 0.95 y vuelve a ejecutarlo todo: ¿qué cambia en el gráfico del factor? ¿Y en las correlaciones entre criptos?
- Pon `N_COINS` en 3 y luego en 100: ¿el factor estimado sale más preciso o menos? (Con más series, el ruido de las historias propias se promedia.)
- En la sección 6, cambia `DELAY` a 0 y luego a 4: ¿dónde está el pico?
- Pon `SIGMA_SPEC` en 3: las historias propias se vuelven mucho más fuertes. ¿Qué pasa con la parte de la primera componente?
"""),
    md(f"""
## Para seguir

- La idea, la historia (de la psicología al *nowcasting*), el ejemplo resuelto y los dos enigmas están en el **[artículo]({ART})**.
- Otros artículos y laboratorios: **[CoinBack Edu]({SERIES})**.

*Texto y código: CoinBack Edu. Código con licencia MIT, textos CC BY 4.0. Todos los datos son simulados con un generador de números aleatorios de semilla fija; nada de este cuaderno es un dato de mercado ni un consejo de inversión.*
"""),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(notebook(cells, "es"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", OUT)
