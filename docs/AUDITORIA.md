# Auditoría estadística: IPC y CBA

El proceso registra las comprobaciones que se realizan sobre el libro analítico, los archivos de origen y las series incluidas en la visualización. El registro permite revisar la cobertura de una edición sin leer los mensajes completos de ejecución ni recalcular la serie.

## Ejecutar con archivos existentes

Desde la raíz, con Python 3.12:

```bash
python -m unittest discover -s tests -v
python scripts/04_validar.py --modo datos_versionados
```

El informe se genera en `site/auditoria/`. No descarga archivos ni altera las series. El comando devuelve 1 si existe un error crítico y 0 si los controles críticos se aprueban.

| Archivo | Contenido |
| --- | --- |
| `auditoria.html` | Cobertura, resultados de reglas, evidencia |
| `auditoria.json` | Registro completo de la ejecución, metadatos y hashes |
| `auditoria.csv` | Una fila por regla, resultado y explicación |

## Controles

| Familia | Verificación |
| --- | --- |
| EST | Lectura del libro y hojas necesarias. |
| IPC | Continuidad mensual, códigos únicos, correspondencias, valores finitos, cobertura de incidencias y cierre por nivel (0,01 p.p.). |
| CBA | Tramos oficiales y experimentales sin solapamiento, hashes de PDF, concordancia de montos y URLs con el manifiesto, clasificación de incidencias experimentales. |
| PUB | Contrato de presentación, igualdad de valores IPC y CBA del HTML con el libro, consistencia de las copias publicadas. |
| TRZ | SHA-256, procedencia y tamaño de los archivos de entrada y salida. |
| OP | Circunstancia de actualización de fuentes. Una actualización fallida genera advertencia cuando se validan los datos previamente conservados. |

Las reglas críticas se aplican también al directorio temporal que usa `00_orquestador.py`. Si una regla falla, las salidas de staging no se promueven. Antes del despliegue se vuelve a ejecutar el control sobre la versión estable; ante una falla en esa verificación no se guarda el sitio para publicación. El informe se conserva como artefacto de Actions incluso si la comprobación final falla. Los intentos fallidos en staging se conservan en `auditoria-intentos/`, fuera del sitio y del historial Git, y se incluyen en el artefacto del workflow. Si una etapa se detiene antes de llegar a los controles, el registro identifica la etapa y su código de salida. El modo de ejecución distingue una actualización procesada, una verificación en staging, una comprobación de datos ya existentes y una actualización fallida que conserva la última edición válida.

Cada informe identifica la ejecución con UUID, fecha UTC y SHA del código. Los hashes se calculan sobre bytes, no a partir del nombre o de la URL. Los hashes de los PDF se comparan con el manifiesto producido al descargar y validar los informes. Se conservan los identificadores de regla, severidad, resultado y detalle. Si una lectura necesaria falla, las reglas dependientes también quedan registradas como errores; en conjunto bloquean la publicación.

## Alcance y limitaciones

Las comprobaciones se refieren a la edición disponible, no a la verificación externa de la vigencia de los informes. El hash vuelve identificable cada archivo, pero no prueba por sí solo su origen. Los PDF ya obtenidos se contrastan aquí con el manifiesto generado por la extracción; el análisis de texto de los informes sigue siendo responsabilidad del proceso de actualización. El cierre de incidencias se comprueba contra el IPC general por nivel y mes, con una tolerancia absoluta de 0,01 puntos porcentuales. La CBA histórica experimental se distingue de los montos oficiales; la auditoría no convierte esa serie en una estimación del Ministerio.

Se trata de un mecanismo de control reproducible del proyecto, no de una auditoría externa ni de una certificación de las estadísticas oficiales.

Fuentes técnicas: [metodología y fuentes](METODOLOGIA.md), [operación](OPERACION.md), [series IPC del INE](https://www.ine.gob.cl/docs/default-source/%C3%ADndice-de-precios-al-consumidor/cuadros-estadisticos/base-anual-2023_100/series-de-tiempo/ipc-xls.xlsx), [informes CBA del Observatorio Social](https://observatorio.ministeriodesarrollosocial.gob.cl/nueva-serie-cba-2026).
