# CBA e IPC de Chile: evolución y ranking de productos

**Autor:** Alejandro Henríquez  
**Contacto:** [alejandro.henriquezr@hotmail.com](mailto:alejandro.henriquezr@hotmail.com)  
**Perfil profesional:** [LinkedIn](https://www.linkedin.com/in/alejandrohenriquezrodriguez/)  
**Versión:** 1.0.0

## Objetivo y alcance

Analizar la evolución del costo de la **Canasta Básica de Alimentos (CBA, metodología 2024)** y la variación de precios del **IPC, base anual 2023=100**, identificando qué categorías de consumo explican los mayores cambios. El problema estadístico es integrar cifras monetarias, índices, incidencias y correspondencias entre clasificaciones sin confundir medidas oficiales con aproximaciones propias.

[Consulta el sitio interactivo](https://alejandrohenriquezr.github.io/IPC_Y_CBA_Chile/) · [Metodología](docs/METODOLOGIA.md) · [Correspondencias](docs/CORRESPONDENCIAS.md) · [Estado de actualización](data/estado_actualizacion.json)

| Datos | Fuente y tratamiento |
|---|---|
| CBA oficial | [Observatorio Social del Ministerio de Desarrollo Social y Familia](https://observatorio.ministeriodesarrollosocial.gob.cl/nueva-serie-cba-2026); montos del Cuadro 1 de los informes mensuales de la metodología 2024. |
| IPC | [INE, series base anual 2023=100](https://www.ine.gob.cl/docs/default-source/%C3%ADndice-de-precios-al-consumidor/cuadros-estadisticos/base-anual-2023_100/series-de-tiempo/ipc-xls.xlsx); índices, ponderaciones e incidencias por código jerárquico. |
| Composición CBA | Anexo 6.2 de la metodología ministerial; correspondencias analíticas con productos IPC, documentadas por separado. |

**Flujo de procesamiento:** descarga y extracción de fuentes → actualización del Excel único → cálculo de variaciones, incidencias y contribuciones → HTML estático interactivo → validación → publicación en GitHub Pages.

**Controles de calidad:** unicidad de códigos, cobertura de series e incidencias, referencia enero de 2024 igual a cero, cierre de incidencias calculadas por nivel frente al IPC general (tolerancia 0,01 p.p.), procedencia ministerial por mes y separación de tramos oficiales/estimados. La ejecución usa staging y evita promover datos que no superen las comprobaciones.

**Auditoría estadística:** [informe de controles](site/auditoria/auditoria.html) · [reglas y procedimiento](docs/AUDITORIA.md). Cada ejecución registra los hashes de insumos y salidas, el resultado de cada control y la versión del código; los errores críticos impiden publicar los datos rechazados. La ejecución del [24-12-2026](https://github.com/alejandrohenriquezr/IPC_Y_CBA_Chile/actions/runs/51601625012) aprobó 27 pruebas y 15 controles sobre 613 categorías y 35 meses, con 19 archivos registrados. La mayor diferencia de cierre fue 0,00737285 p.p., inferior a 0,01 p.p. Otra prueba alteró deliberadamente el JSON y un hash de fuente; ambas comprobaciones bloquearon la publicación del candidato.

**Evidencia de ejecución:** el [workflow del 23-12-2026](https://github.com/alejandrohenriquezr/IPC_Y_CBA_Chile/actions/runs/51420907977) registró éxito en pruebas de fórmulas, descarga/procesamiento/validación, verificación final y despliegue. El [estado versionado](data/estado_actualizacion.json) de esa edición registra 613 categorías IPC, enero de 2024 a noviembre de 2026, 11 meses oficiales de CBA y 24 meses estimados. Para conocer la edición vigente, consultar ese archivo, no extrapolar el último mes.

**Competencias demostradas:** integración de fuentes estadísticas oficiales, clasificación y gobernanza de datos, trazabilidad y auditoría de transformaciones, análisis de precios y costos, automatización con Python y control de calidad previo a publicación, comunicación mediante visualizaciones interactivas.

Proyecto independiente de análisis y visualización; no constituye una publicación oficial del INE o del Ministerio.

## Abrir las visualizaciones

- [Visualización publicada en GitHub Pages](https://alejandrohenriquezr.github.io/IPC_Y_CBA_Chile/) ([archivo HTML](site/index.html)).
- [Libro analítico actualizado](data/ipc_cba_actualizado.xlsx).
- [Composición y correspondencias](data/ipc_cba_actualizado.xlsx), hojas `CBA 2024` y `Correspondencias`.

La vista monetaria distingue **valores monetarios oficiales CBA** (desde enero de 2026 hasta el último mes oficial registrado en el [estado de actualización](data/estado_actualizacion.json)) y **estimación retrospectiva experimental** (enero 2024–diciembre 2025). La segunda presenta el ranking por variación acumulada desde enero de 2024 de los productos IPC vinculados analíticamente a la CBA. No se suman los índices por producto para construir el valor oficial.

**Advertencia metodológica:** la estimación retrospectiva inicial usa solamente el IPC de la división 1, debido a que no se ha incorporado la serie y ponderadores operativos del deflactor oficial compuesto, que además incluye alimentos consumidos fuera del hogar. **No es una serie oficial ni una aplicación íntegra de la metodología del Ministerio.** Véase [metodología](docs/METODOLOGIA.md).

## Estructura

| Ruta | Función |
|---|---|
| `site/index.html` | Web estática autónoma; GitHub Pages publica esta carpeta |
| `data/ipc_cba_actualizado.xlsx` | Excel de análisis con composición y dos tramos de serie |
| `data/cba_series.json` | Serie monetaria, procedencia y separación oficial/estimada |
| `data/ipc_fuente.xlsx` | Archivo IPC oficial descargado y verificado |
| `scripts/00_orquestador.py` | Coordina descarga, actualización de Excel, HTML y validación |
| `scripts/04_validar.py` | Verificación de datos y controles antes de publicar |
| `.github/workflows/actualizar-publicar.yml` | Action de actualización y Pages |
| `docs/METODOLOGIA.md` | Fórmulas, límites y fuentes |
| `docs/CORRESPONDENCIAS.md` | Regla de emparejamiento CBA–IPC |
| `docs/OPERACION.md` | Instalación, configuración, errores y publicación |

## Puesta en marcha

Con Python 3.12, desde la raíz del repositorio (sin descargar nuevamente las fuentes):

```bash
python -m pip install -r requirements-actions.txt
python -m unittest discover -s tests -v
python scripts/00_orquestador.py
python scripts/04_validar.py
```

Para consultar fuentes actuales, ejecutar `python scripts/00_orquestador.py --actualizar`.

1. Mantener el contenido del repositorio, incluidos `.github/workflows` y la carpeta `site`.
2. En **Settings > Pages > Build and deployment**, seleccionar **Source: GitHub Actions**.
3. En **Settings > Actions > General**, autorizar al workflow para escribir en el repositorio si corresponde y permitir la publicación Pages.
4. Ejecutar **Actions > Validar y publicar CBA–IPC > Run workflow**. Si cambia el formato de los PDF oficiales, el proceso se detiene y se aplica el procedimiento de contingencia descrito en [operación](docs/OPERACION.md).
5. Verificar `https://alejandrohenriquezr.github.io/IPC_Y_CBA_Chile/` y comparar contra la tabla `data/cba_series.json`.

La publicación requiere verificar los datos y la extracción de los informes mensuales. Ante fallas de extracción, se conserva la última versión validada.

## Fuentes y atribución

La visualización monetaria identifica los informes de la CBA del Ministerio de Desarrollo Social y Familia y, para el tramo estimado, las series del IPC del Instituto Nacional de Estadísticas. El ranking por productos utiliza los índices del INE y la composición CBA publicada por el Ministerio. Las notas de cada gráfico detallan la fuente aplicable; las referencias documentales completas se encuentran en [Metodología](docs/METODOLOGIA.md).

## Integridad de datos

- Los datos oficiales monetarios están distinguidos de los estimados.
- Las correspondencias CBA–IPC son analíticas, no una homologación oficial exhaustiva.
- Los artefactos publicados se someten a controles automáticos y contrastes con los informes en PDF.
- No corresponde describir la retroproyección mediante IPC división 1 como «deflactor oficial».

## Licencias y atribución

El [archivo LICENSE](LICENSE) contiene Apache License 2.0, aplicable al código y documentación de elaboración propia según el [NOTICE](NOTICE). Los datos y publicaciones de terceros mantienen sus condiciones de uso; ver [licencias de datos](docs/LICENCIAS_DATOS.md).

## Visualización CBA en pesos y variaciones

La vista CBA dispone de selector **Valor ($) / Variación acumulada (%)** y período de referencia: enero de 2024, enero del año seleccionado o últimos 12 meses. Las variaciones se calculan a partir de valores monetarios del libro, y no de la suma de variaciones individuales de productos. El tramo histórico estimado utiliza IPC de alimentos como proxy, no el deflactor compuesto oficial. La comprobación `python scripts/04_validar.py` verifica que los controles se conservan después de regenerar la página.

## Secuencia de ejecución y fuente única de datos

`python scripts/00_orquestador.py` utiliza los archivos locales. Con `--actualizar` descarga el Excel oficial del IPC. El orden es: `01_descargar_fuentes.py`, `02_actualizar_excel.py`, `02b_actualizar_incidencias.py`, `03_generar_html.py`, `04_validar.py`. El sitio `site/index.html` se regenera desde `site/plantilla.html` y las hojas **IPC series** y **CBA valores** del libro `data/ipc_cba_actualizado.xlsx`. No se editan datos directamente en el HTML ni en archivos JSON.

La hoja **CBA valores** contiene las cifras oficiales contrastadas con sus documentos de origen y el tramo experimental calculado. Los importes oficiales nuevos se recuperan y contrastan desde los PDF ministeriales mediante el extractor. Si la comprobación no es inequívoca, se detiene la actualización. Se detiene ante fallas de estructura o series incompletas. `data/cba_series.json` es un resultado derivado, no una segunda fuente de verdad. La hoja **IPC series** conserva la asignación `CBA=1` para los productos homologados; se revisa ante modificaciones de clasificación.

## Actualización automatizada de la CBA oficial

La ejecución `python scripts/00_orquestador.py --actualizar` comprueba la fuente IPC y consulta el catálogo del [Observatorio Social](https://observatorio.ministeriodesarrollosocial.gob.cl/nueva-serie-cba-2026). Los informes identificados se descargan y validan como documentos de la metodología 2024. Se extrae exclusivamente la fila `CBA` del Cuadro 1 (página impresa 5, quinta página del PDF) y se contrasta el período y el monto cuando exista repetición narrativa. El valor se registra en `CBA valores`, con URL del informe; los PDF y su manifiesto se conservan como respaldo.

Si el informe cambia de estructura, hay discrepancia con el histórico, el IPC aún no cubre el mes de la CBA o falla una fuente, **el orquestador interrumpe la actualización**. El workflow puede publicar el corte anterior únicamente si supera una nueva validación final y deja constancia de que la actualización no se realizó. Los datos oficiales existentes no se reemplazan por estimaciones. El modo sin `--actualizar` utiliza los datos y fuentes locales sin efectuar consultas externas.

La comprobación de la extracción debe realizarse al incorporar un nuevo formato de informe; la detección automatizada no constituye verificación editorial independiente.

### Ranking de variaciones del IPC

La vista de productos ofrece un selector para las variaciones **mensual**, **12 meses**, **acumulada anual** (respecto de diciembre anterior) y **desde enero de 2024** (respecto de enero de 2024). Los botones **▲ Mayores** y **▼ Menores** invierten el orden del ranking. «Menores» incluye variaciones negativas si existen; si todas son positivas, identifica los menores aumentos.

Las series de la hoja `IPC series` contienen variaciones porcentuales relativas a enero de 2024. El gráfico recupera matemáticamente las variaciones entre fechas usando la razón `(100 + variación_t) / (100 + variación_referencia) - 1`. No se completan referencias faltantes: enero de 2024 no dispone de diciembre de 2023 para la variación acumulada anual y los primeros doce meses no disponen del mismo mes anterior para la variación interanual.

El modo «Productos vinculados a la CBA» fija el nivel Producto y oculta los controles de nivel y división, manteniendo los filtros de variación, sentido y número de barras. La exportación CSV y la animación utilizan la variación seleccionada.

## Versión 1.0: validación y publicación

El orquestador usa una copia temporal; si descarga, extracción, transformación o validación falla, no promueve nuevos archivos locales. Las series IPC se identifican por sus códigos jerárquicos oficiales, no por glosas. La publicación Pages se ejecuta en un trabajo separado, solo tras superar la construcción y las pruebas. El workflow se activa manualmente y según el horario entre lunes y viernes definido en el YAML. Consultar [validación de la versión 1.0](docs/VALIDACION_1_0.md).

### Cobertura y estado de actualización

La cobertura vigente y fecha de generación se almacenan en [`data/estado_actualizacion.json`](data/estado_actualizacion.json). Este archivo se genera desde el Excel en cada ejecución válida, evitando mantener fechas de corte manualmente en el README.

### Navegación jerárquica del IPC

En el universo **IPC completo**, cada barra permite consultar las categorías del nivel inferior siguiendo los códigos oficiales de clasificación: División → Grupo → Clase → Subclase → Producto. La ruta seleccionada se presenta como una miga de pan; cada uno de sus enlaces permite regresar a un nivel anterior. Los filtros de período, sentido de ordenamiento y cantidad de categorías se conservan durante la navegación. Al cambiar de universo, división o nivel inicial, la ruta se restablece.

La navegación utiliza los códigos jerárquicos contenidos en `data/ipc_cba_actualizado.xlsx` y se genera mediante `scripts/03_generar_html.py` a partir de `site/plantilla.html`. El universo **Productos vinculados a la CBA** está definido directamente a nivel Producto y no presenta categorías descendientes.

## Incidencias y contribuciones

El ranking permite consultar **variaciones (%)** o **incidencias/contribuciones
(puntos porcentuales)**. En el universo IPC completo se usan las incidencias
publicadas por el INE para el mes, el acumulado anual y doce meses. La
incidencia desde enero de 2024 es un cálculo propio, no una serie oficial publicada directamente por el INE.

En el universo de productos CBA se representa una **contribución experimental
al cambio de costo del subtotal de componentes homologados**. No corresponde
a una incidencia de la serie monetaria oficial de la CBA. El Excel contiene
las hojas `IPC incidencias` y `CBA incidencias estimadas`. El script
`scripts/02b_actualizar_incidencias.py` se ejecuta después de actualizar el
IPC y antes de generar el HTML.

Las fórmulas, fuentes, restricciones y reglas de trazabilidad se describen en
[Metodología](docs/METODOLOGIA.md) y [Correspondencias](docs/CORRESPONDENCIAS.md).

### Incidencia acumulada desde enero de 2024

La vista del IPC completo incorpora «Desde enero de 2024» en el selector de
incidencias. Esta opción utiliza índices y ponderaciones oficiales del INE,
calcula las contribuciones en puntos porcentuales y verifica su suma contra
la variación del IPC general en cada mes y nivel de clasificación. Los otros
horizontes de incidencia corresponden a valores publicados por el INE.
El procedimiento reproducible se documenta en
[Metodología](docs/METODOLOGIA.md). El título de la pestaña del sitio es
«IPC y CBA».

### Configuración inicial y controles de la visualización

La interfaz abre por defecto la vista **Variaciones del IPC**, con universo **IPC**.
La vista monetaria de la CBA ofrece referencias desde enero de 2024, desde enero
del último año con al menos tres meses disponibles hasta el período seleccionado,
y durante los últimos doce meses. La referencia anual y su etiqueta se actualizan
según el período disponible; las series históricas conservan la distinción entre
valores oficiales y estimaciones experimentales.

### Velocidad de reproducción del ranking

La animación utiliza una velocidad inicial de 1× (1,6 segundos por mes) y
permite 0,75×, 1×, 1,25× y 1,5×. Las exportaciones GIF y video mantienen
la velocidad de referencia 1×, independiente del control interactivo.

### Escala temporal del ranking

Las barras mantienen una escala horizontal fija mientras se reproduce la serie.
El dominio se calcula con todas las categorías elegibles de la selección y
con todos los meses disponibles, incluidos valores negativos, con margen del
10 % y cero invariable. Al cambiar universo, nivel, división, indicador,
período o ruta jerárquica se recalcula el dominio. Los videos y GIF usan la
misma escala que la interfaz.

### Etiquetas de valores y comienzo de la animación

El ranking muestra el valor en el extremo exterior de cada barra, con signo y unidad
según el indicador seleccionado (% para variaciones; p.p. para incidencias). La
reproducción y las exportaciones comienzan en el primer mes con referencia válida,
evitan los períodos sin observación comparable y conservan la escala fija para toda
la secuencia seleccionada. Los controles y reglas temporales se describen en
[Operación](docs/OPERACION.md).


## Navegación y páginas de documentación

La publicación estática en `site/` incluye un menú de navegación accesible desde `index.html` y las páginas HTML en `site/documentacion/`: guía de lectura, metodología, canasta básica, fuentes y datos, y acerca del proyecto. Los recursos compartidos están en `site/assets/`. Las páginas HTML operan como archivos estáticos y no requieren backend ni servicios externos.

El Excel y el estado de actualización se distribuyen también en `site/datos/`, de forma que las descargas funcionan dentro del artefacto publicado por GitHub Pages. `scripts/03_generar_html.py` regenera esas copias a partir de `data/` y el orquestador promueve ambos resultados tras la validación. Las páginas de documentación se mantienen como archivos HTML versionados; al actualizar textos metodológicos en `docs/` deben actualizarse sus equivalentes de lectura en `site/documentacion/` cuando corresponda.
