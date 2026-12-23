# Puente por dominio y arreglos de organización (S1 a S5)

Status: ready-for-agent

Origen: hallazgos S1 a S5 de `code:screaming-audit` (22/12/2026). La línea de prueba se decidió con el usuario: un QObject por dominio, expuesto por Puente igual que `puente.catalogo`.

## Problema

Quien mantiene Pelis cambia una regla de actualización o de reproducción y termina tocando `Puente`, un QObject de casi mil líneas con 61 métodos de 11 dominios que importa 22 módulos. Es el archivo que más cambia del proyecto (39 commits en tres meses). Aparece en todos los commits de actualización y en el 35 al 50% de los de catálogo, capturas y reproductor. Para probar una regla de esos dominios hay que armar un Puente entero, con base, discos y preferencias, aunque la regla no use nada de eso.

Además hay cuatro problemas chicos de organización:

- El cliente de TMDb aplica una regla de dominio, los nombres de país, que ya aplica Metadatos.
- El error de red de OMDb también lo lanza TMDb, y la actualización define otro con el mismo nombre.
- Edición importa cosas que no usa.
- Detalle y Editar definen cada uno su propio rótulo, casi igual.

## Solución

Puente deja de cargar las reglas de actualización y de reproducción. Cada dominio pasa a un QObject propio que Puente crea y expone como propiedad, así QML lo usa como `puente.actualizacion.*` y `puente.reproduccion.*`, igual que hoy usa `puente.catalogo.*`. Cada QObject se prueba solo, sin Puente. Puente queda como el lugar donde se conectan las señales de un dominio con otro: que empezar una película cierre la Recomendada y que salir del reproductor recargue el catálogo.

Los cuatro problemas chicos se corrigen en el módulo dueño de cada regla.

Para el espectador y el dueño de la biblioteca nada cambia: la app se ve y se comporta igual.

## Historias de usuario

1. Como espectador, quiero que la app busque actualizaciones al abrir sin mostrar nada si no hay red, para que un corte de internet no me interrumpa.
2. Como espectador, quiero ver en el catálogo la marca de que hay una versión nueva, para enterarme sin buscarla.
3. Como espectador, quiero buscar una actualización a mano y ver si estoy al día, si hay una nueva o si falló la consulta, para saber qué pasó.
4. Como espectador, quiero que una búsqueda manual no se corte porque justo terminó el chequeo silencioso del arranque, para no ver un diálogo colgado.
5. Como espectador, quiero bajar la versión nueva con su avance a la vista y poder cancelarla, para no quedar atado a una descarga larga.
6. Como espectador, quiero un mensaje claro si la descarga se corta o el paquete no se puede verificar, para saber si reintentar.
7. Como espectador con la app portable, quiero que la actualización reemplace la carpeta del programa y reinicie, para seguir sin reinstalar.
8. Como espectador con la app instalada, quiero que la actualización corra el instalador nuevo y reinicie, para no hacerlo a mano.
9. Como espectador, quiero ver la versión actual en el diálogo de actualización, para saber qué tengo.
10. Como espectador, quiero que fuera de un build no se ofrezca actualizar, para que en desarrollo no aparezca un botón que no hace nada.
11. Como espectador, quiero abrir una película y que arranque desde su Progreso, para retomarla donde quedó.
12. Como espectador, quiero que una Visita arranque pausada en la posición pedida y no cambie el Progreso ni la marque Vista, para mirar una escena sin perder el hilo.
13. Como espectador, quiero que la app elija sola el audio y el subtítulo según mis idiomas preferidos, para no configurarlo en cada película.
14. Como espectador, quiero elegir un subtítulo externo de la carpeta o ninguno y ver un error legible si no se puede leer, para saber por qué no aparece.
15. Como espectador, quiero que el subtítulo externo muestre el texto justo en cada instante, aunque una línea dure más que las que empiezan después, para no perder diálogo.
16. Como espectador, quiero que se recuerden el volumen, el silencio, el tamaño y el color de los subtítulos entre películas, para no ajustarlos cada vez.
17. Como espectador, quiero tomar una Captura con la tecla `.` y que se guarde en la carpeta de la película sin trabar la reproducción, para guardar un cuadro sin cortes.
18. Como espectador, quiero un aviso cuando la Captura falla, para no creer que se guardó.
19. Como espectador de una película de un disco en solo lectura, quiero que no se intente guardar Progreso ni Capturas, para no ver errores de escritura.
20. Como espectador, quiero que empezar la Recomendada la cierre, para que no me la vuelva a ofrecer.
21. Como espectador, quiero que la duración medida al cargar una película actualice la Recomendada si es la misma, para ver a qué hora termina.
22. Como espectador, quiero que terminar una película la marque Vista y el catálogo lo muestre, para saber qué ya vi.
23. Como espectador, quiero que al salir del reproductor el catálogo se recargue una sola vez con el Progreso guardado, para ver la tarjeta al día sin parpadeos.
24. Como espectador, quiero que la app vuelva a buscar discos un rato después de salir del reproductor, para que un disco enchufado mientras miraba aparezca.
25. Como espectador, quiero que el país de una película se muestre igual venga de OMDb, de TMDb o de una carga a mano (por ejemplo «Hong Kong» y no «Hong Kong SAR China»), con su bandera y un solo filtro.
26. Como dueño de la biblioteca, quiero que un escaneo con TMDb caído siga con la sinopsis en inglés y el país de OMDb y me avise, para no perder el escaneo.
27. Como dueño de la biblioteca, quiero que un error de red de OMDb, TMDb o GitHub llegue con el mismo tipo de aviso, para que la app reaccione igual ante cualquier corte.
28. Como dueño de la biblioteca, quiero que los rótulos del detalle y de la edición se vean iguales, para que la app sea coherente.
29. Como quien mantiene Pelis, quiero cambiar una regla de actualización sin abrir Puente, para que el cambio quede en un solo lugar.
30. Como quien mantiene Pelis, quiero probar las reglas de actualización y de reproducción sin armar un Puente con base y discos, para que los tests sean rápidos y digan qué regla se rompió.
31. Como quien mantiene Pelis, quiero que el cliente de TMDb solo traiga datos y que las reglas de nombres de país vivan en Metadatos, para cambiarlas en un lugar.
32. Como quien mantiene Pelis, quiero un solo error de red compartido por los clientes externos, para no confundir dos clases con el mismo nombre.
33. Como quien mantiene Pelis, quiero que Puente solo conecte dominios, para leerlo entero y saber qué afecta a qué.

## Decisiones de implementación

### S1, Puente por dominio

- **Actualizador**: un QObject nuevo con todo lo de actualización que hoy vive en Puente.
  - Propiedades: `version`, `puedeActualizar`, `buscandoActualizacion`, `hayActualizacion` y `actualizando`.
  - Slots: `buscarActualizacionAlAbrir`, `buscarActualizacion`, `actualizar`, `cancelarActualizacion` y `reiniciarParaActualizar`.
  - Señales: `actualizacionRespondio`, `descargaProgreso` y `descargaTerminada`.
  - Recibe la configuración (portable o instalada), si se buscan prereleases y, para los tests, una forma de reemplazar la red y la instalación actual.
  - Su estado es una máquina chica con estos estados: buscando, nueva o ninguna, actualizando y descargado. Conserva las reglas de hoy: el chequeo silencioso no toca el estado de una búsqueda manual en curso, la cancelación no avisa error y fuera de un build no hace nada.
  - Los hilos de búsqueda y descarga siguen dentro del Actualizador y responden por señales internas en el hilo de la UI, como hoy.
  - Salir de la app (`QCoreApplication.quit`) queda detrás de un parámetro, para que los tests no cierren nada.
- **Reproduccion**: un QObject nuevo con la película en curso.
  - Slots: `abrir`, `capturar`, `eleccionInicial`, `reproduccionCargo`, `reproduccionPauso`, `reproduccionReanudo`, `reproduccionTermino`, `reproduccionSalio`, `salioDelReproductor`, `cargarExterno`, `textoEn` e `idiomaDe`.
  - Propiedades: `volumen`, `silenciado`, `subsTamano` y `subsColor`.
  - Usa `Sesion`, `Linea`, la elección de pistas de subtítulos y `capturas` tal como existen.
  - Para abrir una película recibe de Puente cómo resolver un id de la UI a su Fuente, con la conexión, la biblioteca y si es escribible, y no conoce los discos.
  - Recibe las preferencias (QSettings) desde afuera, igual que hoy las recibe Puente.
  - Avisa a Puente por señales y no llama al catálogo ni a la Recomendada:
    - `empezo(id_ui)` cuando la Sesion devuelve un resultado.
    - `duracionMedida(id_ui, ms)` cuando carga con una duración mayor que 0.
    - `vista()` cuando el resultado es «vista».
    - `salio()` cuando se cierra el reproductor.
  - Expone si hay una película en curso, porque Puente lo usa para no buscar discos durante la reproducción.
- **Puente**:
  - Crea los dos QObjects, los expone como propiedades constantes `actualizacion` y `reproduccion` y los cierra en `cerrar`.
  - Conecta `empezo` y `duracionMedida` con la Recomendada, y `vista` y `salio` con la recarga del catálogo.
  - Al recibir `salio` programa el sondeo de discos 10 segundos después.
  - Borra los slots, las propiedades y las señales que se fueron. No quedan reenvíos, porque QML pasa a llamar a `puente.actualizacion.*` y `puente.reproduccion.*`.
- **QML**: el reproductor, el visor, el diálogo de actualización y el catálogo cambian `puente.X` por `puente.actualizacion.X` o `puente.reproduccion.X`, sin cambiar lo que hacen.
- Los nombres en camelCase que ve QML se conservan para que el cambio en QML sea solo el prefijo.

### S2, nombres de país solo en Metadatos

- El cliente de TMDb devuelve el país de origen con el nombre en inglés tal como lo da TMDb y deja de importar Metadatos.
- Metadatos aplica la normalización de nombres de país también al país que llega de TMDb, como ya hace con el de OMDb. La regla «Hong Kong SAR China se llama Hong Kong» queda en un solo módulo.

### S3, un solo error de red

- Un módulo nuevo y chico define el único error de red que comparten los clientes externos.
- OMDb, TMDb y la actualización lo lanzan. Los que hoy importan el error desde OMDb o desde la actualización lo importan desde el módulo nuevo.
- OMDb y la actualización lo siguen exponiendo con su nombre de hoy (mismo objeto) mientras haya llamadores, para que el cambio no obligue a tocar todo junto. Al terminar no queda ninguna importación por el camino viejo y se borra ese alias.

### S4, imports sin usar en Edición

- Se borran los imports sin usar del módulo de Edición.

### S5, un rótulo común en QML

- Un componente QML nuevo, `Rotulo`, con la tipografía, el tamaño, el peso y el color que hoy repiten Detalle y Editar.
- Detalle le agrega en el lugar de uso la alineación arriba y el margen superior que solo él necesita.
- Se registra en el `qmldir` del módulo QML y se borran los dos componentes inline.

## Decisiones de prueba

- Un buen test describe una regla que ve el usuario o un dominio vecino, como qué se emite, qué estado queda o qué se guarda. No se mete en cómo está hecho por dentro, ni en atributos privados, ni en el orden de llamadas internas, ni en mocks de módulos propios.
- **Actualizador**: tests nuevos que lo arman solo, sin Puente, con la búsqueda y la descarga reemplazadas por funciones falsas. Los hilos se esperan procesando eventos, como hoy en los tests de Puente.
  - Casos:
    - El chequeo silencioso marca `hayActualizacion` sin responder.
    - El chequeo silencioso no corta una búsqueda manual.
    - Un error de red responde con el mensaje de conexión.
    - Cancelar no avisa error.
    - Fuera de un build no hace nada.
    - La app instalada usa el instalador y la portable el reemplazo de la carpeta.
  - Los tests de actualización que hoy están en los de Puente se mudan acá.
  - Antecedente: `tests/test_puente.py` en `test_hay_actualizacion_se_marca_con_el_resultado_de_la_busqueda` y la elección entre instalador y portable.
- **Reproduccion**: tests nuevos que lo arman con una base en memoria, una Fuente de prueba y QSettings en una carpeta temporal.
  - Casos:
    - Abrir devuelve la URL, el título y los externos.
    - Una Visita arranca pausada y no guarda Progreso.
    - Pausar después de 3 minutos emite `empezo`.
    - Terminar emite `vista`.
    - Salir emite `salio`.
    - Cargar un externo ilegible devuelve el error y deja la línea vacía.
    - El volumen y el estilo de los subtítulos se recuerdan entre instancias.
    - En solo lectura no se captura.
  - Antecedentes: `tests/test_reproduccion.py` para la Sesion y `tests/test_discos.py` para las Fuentes de prueba.
- **Puente**: quedan solo los tests de la conexión entre dominios.
  - Empezar la Recomendada la cierra.
  - Salir del reproductor recarga el catálogo una sola vez.
  - La duración medida llega a la Recomendada.
  - Antecedente: `test_salir_del_reproductor_recarga_el_catalogo`.
- **Metadatos y TMDb**: un test de Metadatos donde TMDb devuelve «Hong Kong SAR China» y queda «Hong Kong». El test de TMDb pasa a esperar el nombre crudo. Antecedentes: `tests/test_metadatos.py` y `tests/test_tmdb.py`.
- **Error de red**: los tests de OMDb, TMDb, escaneo y actualización siguen pasando y el error es el mismo tipo para los tres clientes. No hace falta un test propio del módulo nuevo.
- **QML**: sin tests automáticos de QML en el proyecto. Se verifica abriendo la app:
  - Buscar una actualización.
  - Reproducir con un subtítulo externo.
  - Cambiar el volumen y reabrir.
  - Tomar una Captura.
  - Salir del reproductor y ver la tarjeta al día.
  - Comparar los rótulos de Detalle y Editar.
- La suite completa pasa antes y después de cada hallazgo, y el grafo de imports no suma ciclos (hoy hay 0).

## Fuera de alcance

- Sacar de Puente los otros dominios (discos, biblioteca, vistas, portadas, edición e IMDb, claves, faltantes, escaneo). Queda para después, con el mismo patrón, si este resulta bien.
- Mover módulos a carpetas por entidad. Es el plan de *capas con carpeta por entidad* de la auditoría, que el usuario todavía no aprobó.
- Unificar los dos `Rotulo` con otros textos parecidos (`Titulo`, `Nota`, `Meta`).
- Cambiar textos, mensajes o comportamiento visibles.
- Tests automáticos de QML.

## Notas

- El patrón ya existe en el repo: `.scratch/catalogo-fuera-de-puente` sacó el catálogo y la Recomendada de Puente y dejó a `ModeloCatalogo` expuesto como `puente.catalogo`. Este spec repite esa forma.
- Orden sugerido, de lo más barato a lo más grande: S4, S3, S2, S5, el Actualizador y por último Reproduccion. La actualización va antes porque está aislada y aparece en todos sus commits. Reproduccion es la que más toca QML, unas 34 referencias en el reproductor.
- El `Rotulo` lleva `letterSpacing` de 0.3. Al crear el componente común conviene revisar que no sea un espaciado pensado para mayúsculas, que las reglas de UI del usuario no permiten.
- Después de aplicar, `docs/arquitectura.md` (paso 9 de la auditoría) debería registrar la nueva cantidad de métodos e imports de Puente.
