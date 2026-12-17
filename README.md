# Franck–Hertz · Laboratorio virtual

Aplicación Streamlit en español para estudiar las colisiones de electrones con vapor de mercurio. La práctica autónoma propone seis etapas de acceso libre: problema histórico, montaje y modelo, predicción, medición, inferencia y contraste.

## Ejecutar

Con Python 3.10 o posterior, desde la raíz del proyecto:

```shell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Abre la dirección local que indica Streamlit. Python calcula el transporte electrónico, la calibración y las lecturas. El componente web dibuja el tubo y los gráficos, responde a los cursores y mantiene el cuaderno en memoria mientras navegas entre etapas. Cerrar o recargar inicia una práctica vacía. «Reiniciar práctica» permite hacerlo en cualquier momento con confirmación. Para conservar resultados, descarga el cuaderno y el CSV antes de salir. Las fuentes, el material visual y la guía se sirven con la aplicación.

## Primera medición

1. Escribe tu predicción en Exploración. En el tubo, desconecta el colector, toma doce lecturas de cero, corrige el promedio y verifica el ajuste con otra serie.
2. Conecta el colector y toca la fuente aceleradora. Mide a dos voltajes para situar los dos primeros puntos.
3. Recorre de 0 a 30 V a 175 °C, con frenado de 1,6 V y paso de 0,2 V. Delimita una caída en tu curva y consulta la rejilla.
4. Marca tres mínimos vecinos para medir dos intervalos. En el cuaderno, selecciona las separaciones que usarás, elige una de ellas o su media para estimar la energía y escoge la cota de incertidumbre que justifiquen tus marcas. Puedes excluir un tramo y anotar por qué resulta ilegible.
5. Repite la referencia, enfría a 35 °C y luego explora hasta 55 V a 175 °C. En el cuaderno, explica qué respalda tu conclusión y dónde deja de sostenerse.
6. Contrasta tu interpretación con la historia y descarga las muestras en CSV y el cuaderno de campo.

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

