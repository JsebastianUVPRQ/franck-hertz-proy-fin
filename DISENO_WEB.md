# Franck–Hertz, 1914 · La historia de una caída de corriente

**Berlín, 1914.** James Franck y Gustav Hertz hacen pasar electrones por vapor de mercurio. Quieren averiguar qué ocurre cuando un electrón choca con un átomo. Desde fuera del tubo pueden variar un voltaje y leer una corriente. Tú vas a reconstruir cómo esas dos lecturas permitieron investigar el interior del átomo.

El giro de la crónica aparece al señalar una caída en la propia curva. El estudiante decide dónde comienza, dónde termina y si supera las fluctuaciones de su equipo. La calibración digital, la comparación de corridas y las anotaciones con cursores pertenecen a la reconstrucción actual. [Conferencia de Franck](https://www.nobelprize.org/uploads/2018/06/franck-lecture.pdf) · [Reconstrucción histórica de la APS](https://meetings-archive.aps.org/apr/2013/t15/3)

## Recorrido de acceso libre

Desde **Recorrido** el estudiante puede saltar al problema de 1914, al modelo del tubo, a la predicción, al banco de medición, a la estimación de energía o al contraste de los límites. El modelo enlaza la aceleración eléctrica con la excitación del átomo y la selección en el colector. El cuaderno acompaña al estudiante durante la visita. Puede consultar el modelo y volver a la muestra y a los cursores que estaba usando. Cerrar, recargar o confirmar **Reiniciar práctica** devuelve el laboratorio a su estado inicial.

## Secuencia experimental sugerida

| Escena y pregunta | Operación | Evidencia que lleva a la siguiente decisión |
| --- | --- | --- |
| **1. Berlín, 1914.** Si aceleras más los electrones, ¿esperas que lleguen más al colector en todo el recorrido? | En Exploración, observa el tubo y los ejes vacíos. Escribe tu predicción y elige **Poner a prueba mi predicción**. | La predicción queda en el cuaderno y reaparece junto a la primera curva. |
| **2. Antes de confiar en una caída.** ¿Qué marca el instrumento cuando la entrada es cero? | En el picoamperímetro, desconecta el colector, toma doce lecturas, corrige el cero y mide otra serie. | Los dos promedios y sus dispersiones dan una escala con la que juzgar si una caída merece investigación. |
| **3. Cómo se construye una curva.** ¿Qué pudo pasar entre dos lecturas? | Conecta el colector. Toca la fuente aceleradora y registra la corriente a dos voltajes distintos, conservando horno, frenado y corrección. | Cada par de valores ocupa un punto en los ejes. **Recorrer el voltaje** investiga el espacio entre puntos. |
| **4. La corriente cae.** ¿Qué ocurrió dentro del tubo? | Adquiere a 175 °C y 1,6 V de frenado, de 0 a 30 V en pasos de 0,2 V. Señala dos muestras que delimiten una caída. | Las lecturas acotan el descenso. Consulta la rejilla para explicar por qué un electrón podría quedar frenado y vuelve a la misma muestra. |
| **5. La distancia entre las caídas.** ¿Fue un descenso aislado? | Elige tres valles consecutivos y anota dos separaciones con un valle compartido. Si alguno resulta ilegible, indica dónde y por qué. | Estima $\Delta E\approx e\,\Delta V$ y su incertidumbre. Decide si una pérdida característica explica ambos intervalos. |
| **6. Los límites de la evidencia.** ¿Hasta dónde sostienes tu explicación? | Repite la referencia, enfría a 35 °C y, de vuelta a 175 °C, extiende hasta 55 V. Compara las curvas con la referencia y cita el tramo útil y el ilegible. | Escribe tu interpretación y elige **Contrastar con la historia**. El umbral, su primera interpretación como ionización y la pista ultravioleta permiten discutir qué aporta una segunda observación. |

## Del tubo al cuaderno

**Exploración** presenta la pregunta histórica y ofrece una entrada directa a la experimentación libre. **Simulador** destaca una operación en función de las medidas que ya existen. El montaje reúne el horno, las dos fuentes y el picoamperímetro. Cada pieza abre su mando debajo del esquema. En escritorio la curva queda al lado y en móvil a continuación, con un acceso directo desde la acción de adquirir.

Los rombos representan lecturas puntuales. El trazo continuo corresponde a la corrida activa y el discontinuo, a la comparación. La selección por puntero, teclado, deslizador o tabla opera sobre las mismas muestras. El estudiante coloca las marcas. Puede revisar un intervalo, recuperar sus cursores y justificar un valle ilegible. Una primera corrida fría o recortada queda disponible al preparar una referencia.

**Cuaderno** reúne la predicción, las dos series de cero, los puntos, la caída señalada, las separaciones, las condiciones, la incertidumbre y la conclusión. **Guía y modelo** abre la operación en curso y permite volver al control consultado. Allí se encuentra el visor opcional de un electrón. El soporte descargado conserva los cuatro apartados y sus ecuaciones para la sustentación.

## Guía y modelo · Documento de soporte

La guía enlaza las decisiones del estudiante con las ecuaciones y los parámetros que usa el código. El mismo contenido se puede descargar y consultar sin conexión.

| Apartado del soporte | Contenido que deberá poder contrastarse con el simulador |
| --- | --- |
| **Contexto histórico y relevancia** | Situar el experimento de Franck y Hertz, formular la expectativa clásica y explicar por qué las caídas periódicas aportaron evidencia de niveles de excitación discretos. Retomar la predicción inicial y una medición concreta. |
| **Modelo físico y matemático** | Documentar el campo acelerador, la energía ganada entre colisiones, el umbral de excitación y la condición de llegada al colector. Relacionar la temperatura con la presión de vapor y la probabilidad de colisión. Dar las ecuaciones, parámetros, unidades y rangos usados en el código, incluida la respuesta del instrumento. |
| **Manual y miniguía** | Describir los tres mandos, el picoamperímetro, los cursores y la tabla. Llevar al usuario desde la verificación del cero hasta la medida de dos intervalos y la comparación con una corrida fría. Publicar los ajustes de partida con los que se resuelvan, como mínimo, tres valles en la referencia. |
| **Supuestos y límites de validez** | Declarar las aproximaciones del transporte y las condiciones en las que los mínimos se resuelven. Mostrar un tramo medible, una corrida fría y un tramo saturado. Explicar por separado la pérdida física de contraste en el gas y la pérdida de información al recortar una lectura. |

**Modelo implementado para la señal.** En un tramo donde el electrón atraviesa una diferencia de potencial aceleradora ΔU, su energía cinética aumenta en *e·ΔU*. Una colisión excitadora puede ocurrir al superar el umbral y resta una energía de excitación. La densidad del vapor se estima con $n=P_{\mathrm{vap}}(T)/(k_{\mathrm B}T)$, donde $T$ es la temperatura absoluta, $P_{\mathrm{vap}}$ la presión de vapor de equilibrio y $k_{\mathrm B}$ la constante de Boltzmann. La probabilidad de colisión excitadora en una distancia Δx puede representarse por *1 − exp(−nσΔx)* con una sección eficaz σ dependiente de la energía y nula bajo el umbral. La corriente es proporcional a la fracción de electrones cuya energía cinética en la dirección del colector supera la barrera de frenado.

**Modelo implementado para el instrumento.** A la corriente colectada se suma la contribución de descarga en el régimen de alto voltaje, el desplazamiento de cero residual y una fluctuación térmica de media nula. La lectura se redondea a la resolución y se recorta al rango del picoamperímetro. Para representar el ruido térmico de una resistencia equivalente $R$ del circuito de lectura, se muestrea una fluctuación gaussiana con desviación $\sigma_I=\sqrt{4k_{\mathrm B}T_{\mathrm{el}}B/R}$ en amperios. Aquí $B$ es el ancho de banda y $T_{\mathrm{el}}$ la temperatura absoluta de la electrónica. El horno gobierna la densidad del vapor. El instrumento redondea a 0,1 pA y limita la lectura a ±200 pA. Por encima de 38 V, la contribución fenomenológica de descarga puede llevar el medidor a su tope. La tabla y el CSV identifican cada muestra recortada.

## Verificación y sustentación

La rúbrica asigna **50 % al simulador, 25 % al documento de soporte y 25 % a la sustentación oral de 40 minutos**. Durante la demostración, el grupo puede partir de los ejes vacíos, medir la dispersión del cero y defender una estimación con dos intervalos propios. Las corridas fría y de alto voltaje permiten mostrar dos razones distintas para perder información.

| Bloque exigido | Uso de la web durante la exposición |
| --- | --- |
| 1. Contexto y problema físico | Abrir la pregunta inicial y formular la predicción clásica que se pondrá a prueba. |
| 2. Modelo físico-matemático | Usar el tubo y las ecuaciones del soporte para seguir la cadena desde la aceleración de un electrón hasta una lectura ruidosa. |
| 3. Demostración y ruptura de supuestos | Calibrar en directo, adquirir una corrida, leer los mínimos y contrastar los dos regímenes extremos en los mismos ejes. |
| 4. Preguntas y defensa técnica | Usar las marcas, la dispersión y el CSV para que los integrantes justifiquen la inferencia, sus incertidumbres y las decisiones del modelo. |

**Documentos del curso consultados.** *Lineamientos*, p. 1, para el instrumento y el soporte. *Listado de experimentos*, p. 1, ficha 1, para el montaje de Franck–Hertz y sus dificultades. *Rúbrica del proyecto*, pp. 1–4, para los criterios de evaluación y la sustentación.
