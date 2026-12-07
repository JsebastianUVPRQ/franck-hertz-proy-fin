# Franck–Hertz · Laboratorio virtual

Aplicación Streamlit en español para estudiar las colisiones de electrones con vapor de mercurio. El recorrido parte de la hipótesis histórica, pasa por la calibración del picoamperímetro y termina con una estimación de energía obtenida de corridas propias.

## Ejecutar

Con Python 3.10 o posterior, desde la raíz del proyecto:

```shell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abre la dirección local que indica Streamlit. Python calcula el transporte electrónico, la calibración y las lecturas. El componente web dibuja el tubo y los gráficos, responde a los cursores y conserva el cuaderno en la pestaña. Las fuentes, el material visual y la guía se sirven con la aplicación.

## Primera medición

1. Escribe tu predicción y abre el simulador.
2. Toma una serie con entrada nula, ajusta la corrección en pA y comprueba el cero con otra serie.
3. Adquiere un barrido de 0 a 30 V a 175 °C, con frenado de 1,6 V y paso de 0,2 V.
4. Coloca A y B en dos mínimos vecinos. Anota otro intervalo, estima su incertidumbre y contrasta las corridas a 35 °C y hasta 55 V.
5. Descarga las muestras en CSV y tu cuaderno de campo antes de cerrar la pestaña.

El [documento de soporte](static/soporte.html) reúne el contexto histórico, las ecuaciones implementadas, la miniguía y los límites de validez. También se puede consultar y descargar desde **Guía y modelo**. El [diseño de la experiencia](DISENO_WEB.md) recoge los criterios de los tres documentos del curso.

Las expresiones se escriben en LaTeX y se componen con KaTeX 0.19.1, incluido en la aplicación. La guía descargada conserva las ecuaciones en MathML y se puede leer sin conexión.

## Verificar el modelo

```shell
python -m unittest discover -s tests -v
```

Las pruebas cubren la separación entre mínimos, el control frío, la saturación, la corrección de cero, la lectura puntual y la reproducibilidad con semilla.

Para verificar el desplazamiento con rueda, teclado y gesto táctil, inicia Streamlit y ejecuta las pruebas de navegador. En PowerShell:

```powershell
python -m pip install playwright
python -m playwright install chromium
$env:FH_BROWSER_TEST_URL = "http://localhost:8501"
python -m unittest discover -s tests -p test_responsive.py -v
```

Ajusta la URL al puerto de tu instancia. Si ya tienes Google Chrome, puedes usarlo definiendo `FH_BROWSER_CHANNEL` como `chrome`.

