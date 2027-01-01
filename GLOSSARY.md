# Glosario

**Tarjeta**: los datos de una película tal como se muestran en una grilla (catálogo o filmografía de una persona): id, título, año, póster, fracción de progreso y si está vista. Se arma en `catalogo.tarjeta`.

**Incompleta**: película sin datos de IMDb (`omdb_estado` distinto de `encontrada`) o sin un póster que exista en el disco.

**Pendiente** / **No encontrada**: estados de los datos de IMDb. Pendiente: no se pudo consultar (sin internet o sin clave); el próximo escaneo con red la reintenta. No encontrada: OMDb respondió que no la tiene; hace falta buscarla o cargarla a mano.

**Recomendada**: una película al azar, activa, no vista y sin empezar, que se ofrece cuando el usuario toca «Recomendación». Se puede pedir una vez por apertura y se cierra cuando el usuario la descarta, la empieza o la marca vista.

**Metadatos**: los datos de IMDb/OMDb de una película: título, año, IMDb ID, sinopsis y su idioma, país, género, directores, elenco, URL del póster y origen (`omdb`, `manual`). No incluyen vista, progreso ni duración. Se guardan solo a través de `metadatos.aplicar`.

**pelis.json**: copia portátil de los metadatos dentro de la carpeta de cada película. Se lee solo si la base no tiene datos; si no coincide, gana la base (ADR 0001).

**Captura**: imagen PNG de un cuadro de la película, en resolución original y sin subtítulos, tomada con la tecla `.` en el reproductor. Se guarda en `capturas/` dentro de la carpeta de la película, con la posición como nombre (`01-23-45.png`). Se elimina desde el visor, que borra el archivo del disco tras confirmar; en un disco de solo lectura no se puede.

**Visita**: reproducción que arranca pausada en una posición dada (por ejemplo, «Ir a» desde el visor de capturas). No cambia el progreso guardado ni marca la película vista, aunque llegue al final.

**Progreso**: la posición desde la que sigue una película al volver a reproducirla. Queda en 0 si no se llegó a ver 3 minutos o si se llegó al final.

**Vista**: la película se vio hasta el final, o el usuario la marcó así. Marcarla vista no borra el progreso.

**Calidad**: Alta o Baja, según la resolución del archivo de video: Alta si el ancho es 1280 o más, o la altura 720 o más; Baja en cualquier otro caso. Es técnica, no una valoración. Se mide junto con la duración y se muestra en el detalle.
