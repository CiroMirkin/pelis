# 05: Actualizador como QObject propio (S1, actualización)

**Qué construye:** Un QObject nuevo con toda la regla de actualización que hoy vive en Puente, expuesto por Puente como `puente.actualizacion` igual que `puente.catalogo`, para que QML lo use como `puente.actualizacion.*`. Las reglas de actualización se pueden probar solas, sin armar un Puente con base y discos.

**Bloqueado por:** 02 — Un solo error de red compartido

Status: done

- [x] El Actualizador expone las propiedades `version`, `puedeActualizar`, `buscandoActualizacion`, `hayActualizacion` y `actualizando`; los slots `buscarActualizacionAlAbrir`, `buscarActualizacion`, `actualizar`, `cancelarActualizacion` y `reiniciarParaActualizar`; y las señales `actualizacionRespondio`, `descargaProgreso` y `descargaTerminada`.
- [x] Recibe la configuración (portable o instalada), si se buscan prereleases y, para los tests, una forma de reemplazar la red y la instalación actual.
- [x] Su estado sigue la máquina: buscando, nueva o ninguna, actualizando y descargado. Conserva las reglas actuales: el chequeo silencioso marca `hayActualizacion` sin responder y no corta una búsqueda manual; cancelar no avisa error; fuera de un build no hace nada; la app instalada usa el instalador y la portable reemplaza la carpeta; un error de red responde con el mensaje de conexión.
- [x] Los hilos de búsqueda y descarga siguen dentro del Actualizador y responden por señales internas en el hilo de la UI. Salir de la app (`QCoreApplication.quit`) queda detrás de un parámetro para que los tests no cierren nada.
- [x] Puente crea el Actualizador, lo expone como propiedad constante `actualizacion` y lo cierra en `cerrar`. Se borran los slots, propiedades y señales de actualización que vivían en Puente, sin reenvíos.
- [x] El QML del catálogo y del diálogo de actualización pasa a `puente.actualizacion.*`, conservando los nombres camelCase. Verificado en la app: buscar una actualización a mano, ver la versión actual, ver si hay una nueva o si falló la consulta, descargar con avance, cancelar y reiniciar para actualizar.
- [x] Tests nuevos del Actualizador armándolo solo, sin Puente, con búsqueda y descarga reemplazadas por funciones falsas y procesando eventos como hoy. Cubren el chequeo silencioso, que no corte una búsqueda manual, el error de red, cancelar sin aviso, fuera de build, instalador vs portable y el estado de la descarga.
- [x] Los tests de actualización que hoy están en los de Puente se mudan a los del Actualizador y se borran de Puente.
- [x] La suite completa pasa y el grafo de imports no suma ciclos.
