## La pregunta experimental

En 1914, James Franck y Gustav Hertz midieron la corriente de un tubo con vapor de mercurio mientras variaban el potencial acelerador. En el régimen de choques esencialmente elásticos, cada electrón cede al átomo pesado una fracción muy pequeña de su energía. Con suficientes electrones capaces de superar el frenado, se espera una corriente creciente. Las caídas repetidas revelaron una escala característica de pérdida de energía. Los autores interpretaron inicialmente esa escala como ionización. La relación con la línea ultravioleta del mercurio sustentó su interpretación como excitación. [Relato histórico de James Franck](https://www.nobelprize.org/uploads/2018/06/franck-lecture.pdf)

## Transporte y lectura

El modelo representa el espacio cátodo–rejilla por un intervalo de longitud $d=10$ mm con campo uniforme. La rejilla está a $V_a$ y el colector a $V_a-V_r$, tomando el cátodo como referencia. En la dinámica incluimos una diferencia de potencial de contacto efectiva de **1,25 V**. La temperatura del horno controla la densidad del vapor. El cátodo tiene su propia temperatura de emisión.

- **Vapor de Hg.** En equilibrio con el mercurio condensado, $n=p/(k_BT)$. Usamos la correlación de Antoine $\log_{10}(p/\mathrm{bar})=4.85767-3007.129/(T/\mathrm{K}-10.001)$ y convertimos a Pa. El intervalo operativo de 30 a 200 °C cae dentro del intervalo publicado. [NIST Chemistry WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C7439976&Mask=4)
- **Emisión y transporte.** La energía cinética axial inicial sigue una exponencial con escala de 0,16 eV, apropiada para el flujo térmico normal emitido. Entre colisiones la energía axial, en eV, gana $(V_a-V_c)\Delta x/d$. El motor calcula primero dónde se alcanza el umbral de excitación. Desde allí sortea un camino libre exponencial de media $1/(n\sigma)$, con sección eficaz efectiva constante de $4\times10^{-20}\,\mathrm{m^2}$. Si el choque ocurre antes de la rejilla, se resta el cuanto de excitación y se repite el transporte. La aproximación conserva un canal resonante dominante. Las secciones eficaces reales dependen de la energía. [Guía experimental de la Universidad Carlos III de Madrid](https://laboratoriofisica.uc3m.es/guiones_ing/qp/Franck-Hertz_guide_english.pdf)
- **Colector.** Un electrón contribuye cuando su energía axial al llegar a la rejilla supera $eV_r$. La fracción transmitida multiplica la envolvente empírica de inyección $135[1-\exp(-V_a/22\,\mathrm V)]$ pA. Se usan 1.024 trayectorias cuasialeatorias Sobol compartidas entre voltajes. En el esquema, los rombos señalan las excitaciones de una sola trayectoria ilustrativa.
- **Picoamperímetro.** Sumamos un cero instrumental fijo por sesión y ruido térmico gaussiano con $\sigma_I=\sqrt{4k_BT_e B/R}$, $T_e=295$ K, $R=1$ MΩ y $B=1/(2\tau)$ para el promedio de duración $\tau$. La lectura se recorta a ±200 pA, se cuantiza a 0,1 pA y luego se resta el cero medido. Aumentar la integración reduce la dispersión. Cada adquisición usa una semilla nueva y conserva su registro.

### Cómo interpretar la medida

Para mínimos de la misma familia, $V_n=b+n\Delta V$. La pendiente estima el espaciamiento y el intercepto absorbe un desplazamiento común. La energía característica se obtiene mediante $\Delta E=e\Delta V$. La caída de corriente es especialmente pronunciada si la última excitación ocurre cerca de la rejilla y el electrón llega con energía insuficiente para superar el frenado.

El cuaderno ajusta la recta por mínimos cuadrados ponderados. Combina la incertidumbre estándar de localización asignada por el operador con la resolución del barrido, $u_i^2=u_{\mathrm{loc},i}^2+\delta V^2/12$. Los pesos son $1/u_i^2$ y la incertidumbre estándar de la pendiente procede de la matriz de covarianza del ajuste. La estimación presupone errores de localización independientes. Repite barridos y examina los residuos para detectar desviaciones sistemáticas.

## Cómo operar el banco

1. En **Mesa experimental**, mide el cero. El instrumento interrumpe la emisión, promedia 32 lecturas de fondo y restablece la fuente. La corrección se aplica a las adquisiciones posteriores.
2. Lleva el horno a **45 °C**, fija el frenado en **1,5 V** y el acelerador en **30 V**. Adquiere el barrido de control. Repite a **165 °C** con los demás ajustes iguales. Usa *Superponer* para comparar corridas sobre la misma escala.
3. En el barrido caliente, amplía la región de un mínimo arrastrando sobre el gráfico. Elige A como cursor activo y haz clic en un punto, o escribe su tensión en el control numérico. La lectura se ajusta a la muestra adquirida más cercana. El doble clic restablece el zoom.
4. En **Cuaderno**, registra la posición con su orden e incertidumbre de localización. Repite para al menos tres mínimos. Si omites uno, conserva su lugar en la numeración. Examina el ajuste y los residuos. Repite la adquisición para evaluar la dispersión entre corridas.
5. A **165 °C**, extiende el barrido a **60 V**. Identifica la descarga y el recorte de la lectura. Descarga el CSV para conservar tanto los puntos utilizables como los saturados.

## Regímenes y límites

**Tubo frío.** Al bajar la presión crece el camino libre medio. Cuando supera ampliamente la longitud del tubo, muy pocos electrones excitan átomos de Hg y las oscilaciones dejan de resolverse.

**Descarga.** Para representar el límite de este instrumento virtual se usa el umbral fenomenológico $V_d=[43+6500/(p/\mathrm{Pa})]$ V. Al superarlo, se agrega una corriente de descarga de $230+12(V_a-V_d)/\mathrm V$ pA antes del recorte. Las cruces señalan los puntos fuera de escala. Esta parametrización marca la pérdida del régimen de medición. La dinámica del plasma y la ley de Paschen quedan fuera del modelo.

**Alcance.** El instrumento supone un vapor homogéneo en equilibrio, transporte axial y un solo canal efectivo de excitación de 4,89 eV. Omite la dispersión angular elástica, las distribuciones espaciales de carga, otros estados excitados y la dinámica térmica transitoria del horno. Los valores absolutos de corriente y de inicio de descarga son parámetros del tubo virtual. El espaciamiento, el contraste y la repetibilidad son los observables que conviene contrastar.
