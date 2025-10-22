# POST-BESS
Se debe procesar las baterías para descontar la operación de los SSCC.

## Proceso
1. Leer la carga / descarga de cada batería principal
2. Leer la descarga / carga de cada batería auxiliar
3. Restar la descargar de la batería auxiliar en la carga de la batería principal
3.1 pasar por cada nodo de bateria principal -> si existe bateria auxilar
4. escribir en accdb la carga / descarga corregida de batería principal
5. escribir 0 en descarga / carga de batería auxiliar

## Cambios
1. Don Benji pide que los datos de batería auxiliar pasen a ser guardados en nueva tabla, bess_aux_sscc??

## Instalación
1. Asegura que el equipo tenga algún intérprete Python 3 (por ejemplo 3.8 o superior) para poder ejecutar los comandos `py`/`python`; `uv` descargará internamente la versión 3.13 requerida por la aplicación.
2. Ejecuta `python -m pip install --upgrade pip` seguido de `python -m pip install --upgrade uv` (o usa el lanzador `py` si es el que tienes disponible, por ejemplo `py -m pip ...`) para disponer de la CLI.
3. Instala/interpreta Python 3.13 y las dependencias dentro del entorno gestionado por uv con `python -m uv python install 3.13 --native-tls` y `python -m uv pip install --python 3.13 -r requirements.txt`. (Análogamente, usa `py -m uv ...` si tu equipo expone el intérprete como `py`.)
4. Luego puedes utilizar los scripts existentes (`install.bat`, `test.bat`, etc.), que ahora detectan automáticamente si deben ejecutar `py` o `python` antes de llamar a `uv`. El script de pruebas ejecuta `python -m post_bess` dentro de `uv run` para evitar que Windows resuelva rutas UNC (lo que puede bloquear la carga de `pyodbc` en unidades de red).
