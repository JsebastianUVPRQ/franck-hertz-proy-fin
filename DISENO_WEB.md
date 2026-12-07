# Franck–Hertz · Diseño del laboratorio virtual

**¿Qué puede decirnos una caída de corriente sobre la energía de un átomo?** El estudiante parte de una predicción, calibra un picoamperímetro y toma datos en un tubo con vapor de mercurio. La gráfica comienza vacía. Al terminar, podrá señalar dos mínimos de su propia corrida, estimar la energía de excitación y explicar por qué otra corrida, tomada con el mismo equipo, podría resultar ilegible.

Se elige **mercurio** entre los dos gases admitidos por el catálogo. El voltaje de aceleración, el voltaje de frenado y la temperatura del horno gobiernan el experimento. La lectura primaria es la corriente del colector en picoamperios (pA).

## Estructura de la página

La cabecera enlaza **Pregunta inicial**, **Banco experimental** y **Cuaderno**. Una entrada adicional, **Guía y modelo**, permite consultar el manual y volver al mismo punto del experimento. El banco ocupa el centro de la página. Calibrar, adquirir y comparar son operaciones sobre ese mismo banco, de modo que el estudiante puede repetir una medida sin perder de vista la anterior.

```text
Franck–Hertz     Pregunta inicial · Banco experimental · Cuaderno       Guía y modelo

Banco experimental                     Corrida seleccionada A
┌─────────────────────────────┬────────────────────────────────────────────────┐
│ MANDOS                      │ TUBO DE MERCURIO EN EL HORNO                   │
│ Temperatura del horno  [°C] │ Cátodo → aceleración → rejilla → colector      │
│ Voltaje de frenado      [V] │                                     │          │
│ Voltaje de aceleración  [V] │                              Picoamperímetro   │
│ Inicio · fin · paso     [V] │                                  lectura [pA]  │
│                             ├────────────────────────────────────────────────┤
│ [Calibrar cero]             │ Corriente [pA]                                 │
│ [Adquirir barrido]          │     retícula y muestras de la corrida          │
│                             │                     Voltaje de aceleración [V] │
└─────────────────────────────┴────────────────────────────────────────────────┘
[Colocar cursor]   [Ver tabla de muestras]   [Comparar corridas]   [Exportar CSV]
```

En escritorio, los mandos ocupan aproximadamente un tercio del ancho. El tubo y la lectura digital quedan encima de la curva para seguir con la vista el trayecto del electrón hasta el instrumento. En móvil, los mandos se agrupan en un panel plegable y el orden de lectura es tubo, amperímetro, gráfica y tabla. Las marcas se pueden colocar con puntero, flechas del teclado o selección de una fila. La curva seleccionada se dibuja en azul continuo sobre una retícula tenue. La de comparación lleva trazo discontinuo y cada corrida conserva su letra. Los datos saturados llevan además un símbolo de sobreescala. Con movimiento reducido, el tubo muestra posiciones sucesivas y conserva las mismas lecturas.

## Recorrido experimental

### 1. Predecir qué hará la corriente

La primera pantalla muestra el tubo, una pregunta y unos ejes vacíos. *«Si aceleras más los electrones, ¿esperas que la corriente siga creciendo? Dibuja o describe tu predicción».* Una frase sitúa el problema de 1914. La teoría cinética clásica de colisiones admite una transferencia continua de energía. Para este montaje, la hipótesis clásica del catálogo anticipa una corriente que crece de forma monótona. El botón **Ir al banco** conserva la predicción en el cuaderno para contrastarla al final. [Contexto físico e histórico, Georgia State University](https://hyperphysics.phy-astr.gsu.edu/hbase/FrHz.html)

### 2. Calibrar y reconocer el ruido

**Calibrar cero** conecta el medidor a una entrada de corriente nula. El estudiante toma varias lecturas, observa cómo fluctúan, ajusta el cero del instrumento y comprueba el ajuste con otra serie. El cuaderno guarda la corrección aplicada y las lecturas de verificación. El visor plantea dos preguntas que se responden con esas lecturas. *¿El promedio está cerca de cero? ¿Qué dispersión queda después del ajuste?* Al volver a **Medir corriente**, el colector queda conectado al picoamperímetro.

### 3. Adquirir una curva y mirar dentro del tubo

El estudiante fija la temperatura del horno y el frenado, elige el inicio, fin y paso del voltaje de aceleración y pulsa **Adquirir barrido**. Una muestra aparece en la gráfica por cada lectura del instrumento. La tabla conserva los mismos pares de voltaje y corriente con la resolución del equipo. Al terminar, la corrida guarda sus ajustes y su calibración. Cambiar un mando prepara otra adquisición y mantiene identificables los datos ya tomados.

| Mando | Qué cambia en el esquema | Qué puede observarse en los datos |
| --- | --- | --- |
| Aceleración, en V | Una flecha entre cátodo y rejilla indica el campo acelerador. La trayectoria ilustrativa muestra dónde un electrón puede excitar un átomo. | Durante el barrido, la corriente puede caer aunque aumente el voltaje. Una colisión inelástica cerca de la rejilla deja a parte de los electrones con energía insuficiente para alcanzar el colector. |
| Frenado, en V | Entre rejilla y colector se muestra el campo opuesto al avance. | A igual aceleración, un frenado mayor exige más energía para alcanzar el colector y modifica la corriente recogida. |
| Horno, en °C | La densidad de puntos dentro del tubo representa la densidad del vapor. | Al enfriar el horno baja la presión de vapor, se reducen las colisiones y los mínimos pierden contraste. |

Al seleccionar una muestra, el cursor sitúa el punto en la curva y el esquema recupera las condiciones de esa lectura. La trayectoria ilustra un electrón posible. El amperímetro mide el efecto del conjunto.

### 4. Medir el intervalo y defender la inferencia

El gráfico se amplía con **Colocar cursor**. El estudiante identifica dos mínimos vecinos, coloca A y B sobre muestras adquiridas y lee sus coordenadas. Puede mover cada marca un paso para ver cuánto cambia su elección. El cuaderno registra los voltajes y ofrece espacio para que calcule **ΔV = |V(B) − V(A)|**, repita la lectura en otro par de mínimos y estime la energía mediante **ΔE ≈ e · ΔV**, donde *e* es la magnitud de la carga del electrón. El estudiante introduce su estimación, la unidad y la justificación. Los cursores permanecen bajo su control, incluso cuando un valle es ambiguo.

Junto a la conclusión quedan la predicción inicial, el paso del barrido y los intervalos anotados. La pregunta de cierre es «¿Se repite la separación dentro de lo que permiten leer el paso y el ruido?». Si el fondo de un valle ocupa varias muestras, el estudiante puede anotar los voltajes extremos que considera plausibles y comprobar cuánto cambia el intervalo al mover una marca. Esa variación da una escala de incertidumbre a su conclusión. Puede dejar un tramo como **ilegible** y señalar por qué.

### 5. Poner a prueba los límites

**Comparar corridas** conserva la primera curva como referencia. El estudiante cambia una sola condición por vez. Las curvas usan los mismos ejes y la leyenda muestra los ajustes de cada una.

| Prueba | Operación desde el banco | Evidencia que debe quedar visible |
| --- | --- | --- |
| Repetibilidad | Repetir el barrido con los mismos ajustes y una nueva realización del ruido térmico. | Las muestras fluctúan entre corridas. Se puede comparar cuánto varía la posición leída de un mínimo. |
| Horno frío | Bajar mucho la temperatura y repetir el barrido de referencia. | La caída de presión reduce tanto las colisiones que los picos periódicos dejan de distinguirse. La tabla sigue registrando corriente. |
| Descarga | Recuperar la temperatura de referencia y extender el barrido a voltajes altos. | La avalancha aumenta la corriente hasta saturar el picoamperímetro. El trazo alcanza el fondo de escala y las muestras recortadas se identifican también en la tabla y el CSV. |

**Exportar CSV** entrega las muestras con el identificador de corrida, voltaje en V, corriente leída en pA, temperatura, frenado, paso, corrección de cero, rango y estado de saturación. Así se puede reconstruir la comparación y justificar qué tramo se utilizó para medir.

## Guía y modelo · Documento de soporte

Los lineamientos piden entregar el código funcional del simulador junto con un documento de soporte conciso. **Guía y modelo** dará acceso a los cuatro apartados del documento. Las formulaciones de abajo son propuestas de diseño. En la entrega, el soporte describirá las ecuaciones y los parámetros que efectivamente use el código.

| Apartado del soporte | Contenido que deberá poder contrastarse con el banco |
| --- | --- |
| **Contexto histórico y relevancia** | Situar el experimento de Franck y Hertz, formular la expectativa clásica y explicar por qué las caídas periódicas aportaron evidencia de niveles de excitación discretos. Retomar la predicción inicial y una medición concreta. |
| **Modelo físico y matemático** | Documentar el campo acelerador, la energía ganada entre colisiones, el umbral de excitación y la condición de llegada al colector. Relacionar la temperatura con la presión de vapor y la probabilidad de colisión. Dar las ecuaciones, parámetros, unidades y rangos usados en el código, incluida la respuesta del instrumento. |
| **Manual y miniguía** | Describir los tres mandos, el picoamperímetro, los cursores y la tabla. Llevar al usuario desde la verificación del cero hasta la medida de dos intervalos y la comparación con una corrida fría. Publicar los ajustes de partida con los que se resuelvan, como mínimo, tres valles en el banco entregado. |
| **Supuestos y límites de validez** | Declarar las aproximaciones del transporte y las condiciones en las que los mínimos se resuelven. Mostrar un tramo medible, una corrida fría y un tramo saturado. Explicar por separado la pérdida física de contraste en el gas y la pérdida de información al recortar una lectura. |

**Modelo propuesto para la señal.** En un tramo donde el electrón atraviesa una diferencia de potencial aceleradora ΔU, su energía cinética aumenta en *e·ΔU*. Una colisión excitadora puede ocurrir al superar el umbral y resta una energía de excitación. La densidad del vapor se estima con $n=P_{\mathrm{vap}}(T)/(k_{\mathrm B}T)$, donde $T$ es la temperatura absoluta, $P_{\mathrm{vap}}$ la presión de vapor de equilibrio y $k_{\mathrm B}$ la constante de Boltzmann. La probabilidad de colisión excitadora en una distancia Δx puede representarse por *1 − exp(−nσΔx)* con una sección eficaz σ dependiente de la energía y nula bajo el umbral. La corriente es proporcional a la fracción de electrones cuya energía cinética en la dirección del colector supera la barrera de frenado.

**Modelo propuesto para el instrumento.** A la corriente colectada se suma la contribución de descarga en el régimen de alto voltaje, el desplazamiento de cero residual y una fluctuación térmica de media nula. La lectura se redondea a la resolución y se recorta al rango del picoamperímetro. Para representar el ruido térmico de una resistencia equivalente $R$ del circuito de lectura, se propone muestrear una fluctuación gaussiana con desviación $\sigma_I=\sqrt{4k_{\mathrm B}T_{\mathrm{el}}B/R}$ en amperios. Aquí $B$ es el ancho de banda y $T_{\mathrm{el}}$ la temperatura absoluta de la electrónica. El horno gobierna la densidad del vapor. El soporte dará el rango, la resolución y la ley de crecimiento elegida para la descarga. La descarga puede representarse con una aproximación fenomenológica cuyo alcance sea reproducir la pérdida de la medición por saturación.

## Verificación y sustentación

La rúbrica asigna **50 % al simulador, 25 % al documento de soporte y 25 % a la sustentación oral de 40 minutos**. El banco debe permitir demostrar en vivo, desde los ejes vacíos, que el ajuste de cero cambia la lectura, que cada mando afecta al montaje, que se pueden obtener intervalos con datos crudos y que el frío y la descarga degradan la señal de maneras reconocibles.

| Bloque exigido | Uso de la web durante la exposición |
| --- | --- |
| 1. Contexto y problema físico | Abrir la pregunta inicial y formular la predicción clásica que se pondrá a prueba. |
| 2. Modelo físico-matemático | Usar el tubo y las ecuaciones del soporte para seguir la cadena desde la aceleración de un electrón hasta una lectura ruidosa. |
| 3. Demostración y ruptura de supuestos | Calibrar en directo, adquirir una corrida, leer los mínimos y contrastar los dos regímenes extremos en los mismos ejes. |
| 4. Preguntas y defensa técnica | Usar las marcas, la dispersión y el CSV para que los integrantes justifiquen la inferencia, sus incertidumbres y las decisiones del modelo. |

**Documentos del curso consultados.** *Lineamientos*, p. 1, para el instrumento y el soporte. *Listado de experimentos*, p. 1, ficha 1, para el montaje de Franck–Hertz y sus dificultades. *Rúbrica del proyecto*, pp. 1–4, para los criterios de evaluación y la sustentación.
