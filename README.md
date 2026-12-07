# Franck–Hertz

Laboratorio de Física Fundamental V en Streamlit. La mesa permite adquirir barridos de corriente en un tubo de Hg, calibrar el picoamperímetro, comparar corridas, medir con dos cursores y ajustar las posiciones de mínimos elegidos por el operador.

## Ejecutar

Desde la carpeta del proyecto, con Python 3.12 y un entorno virtual activo:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El navegador abre el laboratorio en [localhost:8501](http://localhost:8501). El barrido inicial es un ejemplo. Los nuevos barridos pertenecen a la sesión abierta y se pueden exportar a CSV desde el cuaderno.

## Publicar en Streamlit Community Cloud

En la cuenta del grupo, selecciona el repositorio de GitHub que contiene estos archivos, la rama correspondiente y `app.py` como archivo de entrada. En los ajustes avanzados elige Python 3.12. Las dependencias están fijadas en `requirements.txt`. [Guía oficial de despliegue](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Modelo y operación

El [documento de soporte](fundamentos.md) reúne el contexto histórico, las ecuaciones de transporte y ruido, la miniguía y los límites de validez. También está disponible en la pestaña **Fundamentos**.

`physics.py` contiene el transporte y el instrumento. `instrument.py` dibuja el tubo y la gráfica. `app.py` gestiona la adquisición, el cuaderno y la exportación.

Para verificar el modelo y el recorrido de adquisición:

```sh
python -m unittest discover -s tests -v
```
