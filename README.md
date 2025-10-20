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
