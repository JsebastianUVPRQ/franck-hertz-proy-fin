# Franck–Hertz · laboratorio virtual

Aplicación interactiva en español para explorar el experimento de Franck–Hertz con mercurio. Está hecha con Streamlit y Plotly y se puede ejecutar localmente o desplegar en Streamlit Community Cloud.

## Qué permite hacer

- Ajustar temperatura del horno, potencial de frenado, barrido del acelerador, calibración y parámetros del instrumento.
- Calcular el transporte de forma determinista mediante una distribución discreta de probabilidades de excitación a lo largo del espacio acelerador.
- Adquirir una corrida repetible con semilla registrada y descargar los datos medidos junto con los parámetros que permiten reproducirla.
- Introducir manualmente dos lecturas de mínimos o estimar varios mínimos con un detector estadístico, comparar separaciones y descargar candidatos.
- Observar ruido, resolución finita, saturación y una proxy declarada de descarga.

La curva no es una fórmula empírica presentada como Monte Carlo. El núcleo no sortea colisiones: propaga pesos de probabilidad en una cuadratura fija de energía de emisión y espacio. La semilla se usa únicamente para el ruido de adquisición.

## Guía rápida de operación

1. Ajusta la temperatura del horno y el potencial de frenado en el panel lateral.
2. Define el voltaje final y el paso del barrido. La cuadrícula incluye el punto final seleccionado.
3. Si quieres explorar degradación instrumental, cambia el error de cero, el ruido o el rango del amperímetro.
4. Pulsa **Adquirir barrido**. La curva queda congelada hasta la próxima adquisición; la semilla y los parámetros se guardan con los datos.
5. Lee los valles en la gráfica con el cursor y registra manualmente dos voltajes, o contrasta los candidatos de la búsqueda estadística.
6. Descarga el CSV crudo. Para observar ruptura del régimen, prueba una temperatura baja y luego un barrido que alcance la proxy de descarga.

Los controles activos pueden cambiar después de una corrida. Si aparece el aviso de configuración desfasada, adquiere de nuevo antes de comparar el esquema del tubo con los datos.

## Estructura

```text
app.py                    Interfaz Streamlit y flujo de adquisición
fh_simulator/models.py    Parámetros tipados del experimento e instrumento
fh_simulator/physics.py   Presión de vapor y transporte reducido
fh_simulator/acquisition.py Ruido, digitalización, saturación y CSV reproducible
fh_simulator/analysis.py  Localización de mínimos y estadística de separaciones
fh_simulator/visuals.py   Figuras Plotly
tests/test_simulator.py   Pruebas unitarias básicas
requirements.txt
```

## Ejecutar localmente

Requiere Python 3.11 o posterior.

```bash
python -m venv .venv
```

Activa el entorno virtual y luego instala dependencias e inicia la aplicación:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

En Windows PowerShell, la activación del entorno es:

```powershell
.venv\Scripts\Activate.ps1
```

La aplicación estará disponible en la dirección local que muestre Streamlit, normalmente `http://localhost:8501`.

## Desplegar en Streamlit Community Cloud

1. Sube este proyecto a un repositorio GitHub.
2. En Streamlit Community Cloud, crea una aplicación desde ese repositorio.
3. Selecciona `app.py` como archivo principal.
4. Conserva `requirements.txt` en la raíz del repositorio.

No se requieren secretos, servicios externos ni archivos de datos. La configuración visual se encuentra en `.streamlit/config.toml`.

## Modelo implementado

### Vapor de mercurio

La presión de vapor se obtiene con la correlación Antoine de NIST:

\[
\log_{10}(P/\mathrm{bar}) = 4.85767 - \frac{3007.129}{T[\mathrm{K}] - 10.001}
\]

La interfaz limita la temperatura a 25–220 °C, dentro del intervalo publicado por NIST (298.14–749.99 K). Se usa gas ideal para calcular \(n=P/(k_B T)\). El modelo supone que el vapor está saturado a la temperatura del control y que no hay gradiente térmico ni un punto frío distinto.

### Transporte de electrones

La región aceleradora se divide en tramos iguales. El campo uniforme aporta \(e\,\Delta V\) a la energía cinética en cada tramo. Para la densidad numérica \(n\), sección eficaz efectiva \(\sigma_{\rm eff}\) y longitud de tramo \(\Delta z\), la probabilidad de colisión es:

\[
p_{\rm col}=1-\exp(-n\sigma_{\rm eff}\Delta z).
\]

Una colisión excitadora se habilita cuando la energía alcanza un umbral efectivo y resta \(\Delta E_{\rm exc}=4.9\,\mathrm{eV}\). La aplicación propaga probabilidades para 0, 1, 2, … excitaciones. La corriente base se obtiene ponderando la fracción de la distribución que supera el potencial de frenado.

La energía de emisión inicial se representa mediante una cuadratura determinista de una distribución exponencial con escala \(k_B T_c\), truncada a \(9k_B T_c\). Se fija una temperatura de cátodo efectiva de 2000 K para el ancho inicial; no se modelan la función de trabajo, el campo extractor ni el detalle completo de la emisión termoiónica.

La primera excitación efectiva de 4.9 eV es un parámetro reducido para producir una sola periodicidad legible. En el mercurio real hay varios estados excitados cercanos (por ejemplo, aproximadamente 4.64, 4.86 y 5.43 eV en el esquema del laboratorio de la Universidad de Washington). Por eso el umbral único no equivale a una identificación espectroscópica de un estado particular.

### Ruido e instrumento

Para cada lectura se genera ruido normal con desviación RMS:

\[
\sigma_I=\sqrt{\sigma_{\rm piso}^2+2qIB},
\]

donde \(B\) es el ancho de banda configurado, \(q\) la carga elemental e \(I\) la corriente esperada. Luego se cuantiza la señal con la resolución de lectura y se recorta a ±rango. La semilla y la configuración quedan repetidas en cada fila del CSV para facilitar una repetición exacta.

Por encima de un voltaje de inicio, una corriente exponencial representa la **proxy de descarga**. Es una regla fenomenológica para mostrar exceso de corriente y saturación; no resuelve ionización, avalancha de Townsend ni plasma. El usuario puede mover su voltaje de inicio para explorar el fallo instrumental.

## Supuestos y límites

- El voltaje acelera electrones en un campo uniforme y un solo intervalo geométrico.
- Se usa vapor de Hg ideal y en equilibrio de saturación con el horno. Un tubo real puede estar gobernado por su punto frío y tener gradientes.
- La sección eficaz de excitación es constante después del umbral. El valor inicial \(1.0\times10^{-21}\,\mathrm{m^2}\) es un **parámetro ajustable del modelo reducido**, no una medida de Hg ni una cifra experimental atribuida a una fuente.
- Se agrupan niveles excitados en una transición efectiva; se omiten colisiones elásticas, dispersión angular, carga espacial, potenciales de contacto distribuidos y dinámica detallada de los electrodos.
- La temperatura del horno determina la presión del gas; la distribución energética de emisión usa por separado una temperatura efectiva fija del cátodo.
- La descarga es una proxy declarada. Sus resultados solo ilustran saturación por sobreescala, no predicen el umbral real de ruptura de un tubo.
- La búsqueda automática de mínimos usa suavizado local y prominencia para proponer candidatos. Las lecturas experimentales se hacen sobre los datos adquiridos y deben revisarse visualmente.

La aplicación está pensada para explorar dependencias cualitativas y practicar análisis de datos. No sustituye la calibración de un tubo real ni debe usarse para reportar una sección eficaz o nivel atómico con precisión metrológica.

## Pruebas

Desde la raíz del proyecto:

```bash
python -m unittest discover -s tests -v
```

Las pruebas cubren el intervalo de la correlación de presión, tendencias de temperatura, probabilidades acotadas, repetibilidad de semilla, recorte instrumental y análisis de mínimos.

## Referencias técnicas

- NIST Chemistry WebBook, *Mercury*: correlación Antoine y rango de temperatura publicados. [Consulta NIST](https://webbook.nist.gov/cgi/cbook.cgi?ID=C7439976&Mask=17).
- University of Washington, laboratorio de física moderna, *Franck–Hertz experiment*: esquema, retarding potential y niveles de excitación de Hg usados para explicar el carácter reducido del umbral único. [Guía de laboratorio (PDF)](https://courses.washington.edu/phys432/franck-hertz/franck-hertz_complete.pdf).
- Universidad del Valle, *Lineamientos del proyecto final* y *Rúbrica de evaluación* (documentos entregados para este proyecto): motivan adquisición y medición genuinas, representación del montaje, ruido, calibración y análisis de validez.

