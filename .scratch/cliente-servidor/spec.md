# Pelis cliente-servidor

Status: ready-for-agent

Escrita el 2027-01-01. Reemplaza la nota «Migración a Raspberry Pi con acceso remoto» de `.scratch/biblioteca-multimedia/spec.md`.

## Problem Statement

Hoy Pelis solo sirve en la computadora que tiene las películas en su disco. No puedo mirar en el televisor ni en otra computadora y seguir donde había quedado, y la PC tiene que tener el disco conectado.

Además, hay videos que la app no reproduce: «The Call» (2020), en AV1, queda en negro en Linux y en Windows, sin ningún aviso. Y la app está en Python porque era una prueba: nunca fue la opción para la versión definitiva.

## Solution

Las películas quedan en una Raspberry Pi, que corre el **Servidor** de Pelis. La app pasa a ser un **Cliente**, con la misma interfaz en tres lugares:

- **PC (Windows y Linux)**: una app instalada que reproduce todos los formatos de la biblioteca.
- **Televisor LG**: una app instalada que se maneja con el control remoto.
- **Navegador**: la misma interfaz, sin instalar nada.

El catálogo, el Progreso y las Vistas son uno solo: lo que dejo por la mitad en la PC lo sigo en el televisor.

## User Stories

### Conectarse
1. Como espectador, quiero que la app de PC encuentre el Servidor en la red de mi casa, para no escribir una dirección.
2. Como espectador, quiero poder escribir la dirección a mano, para conectarme cuando no lo encuentra.
3. Como espectador, quiero vincular un dispositivo una sola vez con un código corto, para no crear cuentas ni escribir contraseñas con el control remoto.
4. Como espectador, quiero que el dispositivo recuerde la vinculación, para entrar directo al catálogo.
5. Como dueño de la biblioteca, quiero ver los dispositivos vinculados y quitar uno, para que deje de tener acceso.
6. Como espectador, quiero un mensaje claro y un botón para reintentar cuando el Servidor no responde, para saber que mis películas no se perdieron.
7. Como espectador, quiero que la app me avise si su versión no es compatible con la del Servidor, para saber cuál actualizar.

### Elegir
8. Como espectador, quiero ver el catálogo con pósters, título y año en el orden actual (a medias, sin ver, vistas), para retomar rápido.
9. Como espectador, quiero buscar por título, director o reparto sin que importen los acentos, para encontrar una película.
10. Como espectador, quiero filtrar por vistas, época y duración, para decidir qué ver.
11. Como espectador, quiero pedir una Recomendada, para no tener que elegir.
12. Como espectador, quiero ver el detalle con sinopsis, género, país, dirección, elenco, Calidad y hora de fin, para saber si me interesa.
13. Como espectador, quiero abrir las demás películas de un director o actor, para explorar la colección.
14. Como espectador, quiero marcar o desmarcar una película como Vista desde cualquier Cliente, para tener un solo registro.
15. Como espectador, quiero que los pósters carguen rápido y en un tamaño acorde a la pantalla, para recorrer la grilla sin trabas.

### Mirar
16. Como espectador, quiero que la app de PC reproduzca todos los videos de mi biblioteca (H.264, HEVC de 8 y 10 bits, AV1, MPEG-4, AAC, AC-3, E-AC-3, Opus, MP3, en MKV, MP4 y AVI), para no depender de otro reproductor.
17. Como espectador, quiero retomar en un Cliente lo que empecé en otro, para cambiar de pantalla.
18. Como espectador, quiero que el Progreso se guarde también mientras miro, para no perderlo si apago el televisor o se corta la red.
19. Como espectador, quiero que la película quede Vista al llegar al final, para no marcarla a mano.
20. Como espectador, quiero pausar, saltar 10 segundos o 1 minuto e ir a cualquier momento sin esperar la descarga del archivo entero, para moverme por la película.
21. Como espectador, quiero que el audio y los subtítulos ya vengan elegidos en mi idioma, para empezar a mirar sin configurar.
22. Como espectador, quiero cambiar la pista de audio y los subtítulos mientras miro, para corregir la elección.
23. Como espectador, quiero ver bien los subtítulos sueltos en UTF-8 y Windows-1252, para leer acentos y eñes.
24. Como espectador, quiero usar los subtítulos de texto incluidos en el video en todos los Clientes, para no depender de la PC.
25. Como espectador, quiero cambiar el tamaño y el color de los subtítulos, y que cada dispositivo los recuerde, para leer bien a cada distancia.
26. Como espectador, quiero que la pantalla siga encendida mientras miro, para que no se apague sola.
27. Como espectador, quiero saber por qué no se puede reproducir una película en este dispositivo y dónde sí, para no quedarme ante una pantalla negra.
28. Como espectador, quiero que la reproducción se recupere después de un corte breve de red, para no volver a empezar.
29. Como espectador, quiero mirar mientras otra persona mira otra película, para no turnarnos.

### Televisor
30. Como espectador, quiero manejar todo con flechas, OK y Volver, para no usar el puntero.
31. Como espectador, quiero ver siempre qué elemento está enfocado, para no perderme.
32. Como espectador, quiero usar Play, Pausa, Adelantar y Retroceder del control, para manejar la película como en otras apps.
33. Como espectador, quiero textos y controles legibles desde el sillón, para no acercarme.
34. Como espectador, quiero que la app del televisor tome los cambios de la interfaz sin reinstalarla, para no repetir la instalación.

### Navegador
35. Como espectador, quiero abrir Pelis en un navegador, para mirar en un equipo donde no la instalé.
36. Como dueño de la biblioteca, quiero preparar una Copia compatible de las películas que el navegador o el televisor no reproducen, para verlas ahí también.
37. Como dueño de la biblioteca, quiero ver qué películas necesitan una Copia compatible y cuánto ocupan las que ya hice, para decidir cuáles preparar.

### Cuidar la biblioteca
38. Como dueño de la biblioteca, quiero seguir agregando una película con una carpeta y un video, para no cambiar mi forma de trabajar.
39. Como dueño de la biblioteca, quiero escanear y ver el avance y el informe desde un Cliente, para no entrar a la Raspberry.
40. Como dueño de la biblioteca, quiero corregir Metadatos, pósters y Faltantes desde la PC, para mantener la colección.
41. Como dueño de la biblioteca, quiero que `pelis.json` siga viajando con cada carpeta, para poder copiar películas entre bibliotecas.
42. Como dueño de la biblioteca, quiero que desconectar el disco no borre ni oculte películas, para no perder historial.
43. Como dueño de la biblioteca, quiero pasar mi base actual al Servidor, para conservar Progreso, Vistas, Metadatos y pósters.
44. Como dueño de la biblioteca, quiero volver a la app actual con una copia de la base anterior, para tener salida si la migración sale mal.
45. Como espectador, quiero tomar, ver y eliminar Capturas desde la PC, para no perder lo que ya hace la app.
46. Como dueño de la biblioteca, quiero que el catálogo y la reproducción anden en mi red sin internet, para mirar aunque se corte el servicio.
47. Como dueño de la biblioteca, quiero que el Servidor arranque solo con la Raspberry, para no iniciarlo a mano.

### Fuera de casa
48. Como espectador, quiero mirar mis películas desde una red distinta a la de la Raspberry, para verlas de viaje o en otra casa.
49. Como espectador, quiero que la app de PC se conecte sola esté donde esté, para no cambiar la dirección al salir de casa.
50. Como espectador, quiero que la película guarde varios minutos por adelantado, para que una baja momentánea de internet no la corte.
51. Como espectador, quiero que la app me diga si la conexión no alcanza para una película, para entender por qué se pausa.
52. Como espectador, quiero abrir Pelis en la computadora o el televisor de un amigo sin instalar nada, para mirar una película cuando nos juntamos.
53. Como dueño de la biblioteca, quiero dar un acceso de invitado que venza solo, para no dejar mi biblioteca abierta en un equipo ajeno.
54. Como dueño de la biblioteca, quiero que un invitado pueda mirar pero no editar ni eliminar nada, para prestar el acceso tranquilo.

## Implementation Decisions

### Partes
- **Servidor en Rust**: un solo ejecutable. Es el único que lee la biblioteca y escribe la base, `pelis.json`, los pósters y las Capturas. Consulta OMDb y TMDb, y sirve la interfaz web.
- **Interfaz en TypeScript**: una sola para los tres Clientes. No conoce rutas del disco, solo ids y URLs del Servidor.
- **Cliente de PC en Tauri (Rust) con libmpv**: trae la interfaz incluida y reproduce con libmpv, que recibe la URL del video.
- **App del televisor**: un envoltorio mínimo de webOS que abre la interfaz servida por el Servidor. Así un cambio de interfaz no pide reinstalarla.
- No se usa Electron: Chromium no cubre HEVC y AC-3/E-AC-3 de forma confiable, y la interfaz web ya permite llegar al navegador.
- La app en Python sigue en uso hasta que la nueva cubra sus casos de uso. No recibe funciones nuevas de este spec.

### Contrato del reproductor
- La interfaz usa un único contrato con dos implementaciones: libmpv en la PC y el elemento de video de HTML en el televisor y el navegador.
- Comandos: cargar, reproducir, pausar, ir a una posición, elegir audio, volumen y cerrar.
- Avisos: cargó (con duración y pistas), posición, pausó, reanudó, esperando datos, terminó y error.
- Si pasan unos segundos de reproducción sin que llegue ningún cuadro, se trata como error y se informa el motivo. QtMultimedia no avisa nada cuando le falta el decodificador.
- libmpv se distribuye con decodificación de AV1 por software (dav1d), para no depender de la placa de video.
- Cada implementación declara qué contenedores, códecs y resolución admite.
- Los subtítulos de texto los dibuja la interfaz en todos los Clientes, con el mismo tamaño y color. Los de imagen (PGS) solo se ofrecen en la PC y los dibuja libmpv.

### API del Servidor
- HTTP con JSON, bajo un prefijo de versión. Los cambios de catálogo y el avance del escaneo se avisan por un canal de eventos del servidor.
- Recursos: estado y versión, vinculación, dispositivos, catálogo, película, personas, Recomendada, reproducción, subtítulos, pósters, Capturas, escaneo, edición de Metadatos, Faltantes y Copias compatibles.
- El video se entrega con soporte de `Range`, sin cargarlo entero en memoria.
- Al abrir una reproducción, el Cliente manda lo que admite. El Servidor responde con el original, una Copia compatible o «no disponible» con el motivo, más las pistas elegidas y la posición de arranque.
- Nunca acepta ni devuelve rutas del disco. Un archivo se pide por id y el Servidor comprueba que esté dentro de la biblioteca.

### Progreso, Vista y Visita
- Las reglas viven en el Servidor y son las actuales: Progreso desde los 3 minutos, 15 segundos de retroceso al retomar, Progreso en 0 y Vista al llegar al final, y la Visita no cambia nada.
- El Cliente informa carga, pausa, final y salida, y suma un aviso de posición cada 10 segundos. Ese aviso es nuevo: un televisor apagado no llega a avisar la salida.
- Cada reproducción tiene un id. Un aviso posterior al final o a la salida se ignora.
- Si dos Clientes miran la misma película, queda el último aviso recibido. En esta spec todos los dispositivos comparten Progreso y Vistas. Los perfiles por persona van en una spec aparte, así que la API no debe dar por hecho que siempre habrá un solo Progreso por película.

### Subtítulos
- El Servidor lee los externos (`.srt`, `.ass`, `.vtt`, en UTF-8 o Windows-1252) y extrae los de texto embebidos. Entrega un único formato: inicio, fin y texto.
- Los embebidos se extraen una vez y se guardan en los datos del Servidor, porque extraerlos obliga a recorrer el archivo.
- La elección inicial de audio y subtítulos mantiene las reglas actuales.

### Copias compatibles
- No hay conversión en vivo. Una Copia compatible se prepara antes, a pedido, y de a una.
- Formato: MP4 con H.264 de 8 bits, hasta 1080p, y AAC. Lo que ya es compatible se copia sin recodificar.
- Se guardan en los datos del Servidor, fuera de la carpeta de la película: dos videos en una carpeta la vuelven una «carpeta con problemas». El original no se toca.
- Preparar copias es un comando del mismo ejecutable y se puede correr en la PC contra la biblioteca, porque en la Raspberry puede ser muy lento.
- Una copia deja de valer si cambian el tamaño o la fecha del original.

### Datos y migración
- SQLite con el esquema actual. Las rutas ya son relativas a la raíz de la biblioteca, así que la base se puede mover de máquina.
- Se agregan tablas para dispositivos vinculados, Copias compatibles y subtítulos extraídos.
- El Servidor copia la base antes de migrarla. La app en Python y el Servidor no usan la misma base a la vez.
- Se respeta el ADR 0001: la base manda y `pelis.json` es su copia portátil.
- El Servidor corre en una Raspberry Pi 4 de 64 bits con dos discos conectados. Se mantienen las bibliotecas por disco: el catálogo las muestra juntas y, si falta un disco, el otro sigue andando.
- Preferencias compartidas: idioma y claves. Preferencias de cada dispositivo: volumen, y tamaño y color de subtítulos.

### Acceso y seguridad
- No hay cuentas. El primer dispositivo se vincula con un código que muestra el Servidor en su consola; los siguientes, con un código que muestra un dispositivo ya vinculado.
- El código vence a los 5 minutos, sirve una vez y tiene límite de intentos. Cada dispositivo recibe su propio token, que el Servidor guarda como hash.
- Las URLs de video, subtítulos e imágenes llevan un permiso temporal, porque el elemento de video no manda encabezados propios.
- Las claves de OMDb y TMDb nunca salen del Servidor.
- **Ver desde afuera de la casa es un requisito de la primera versión para los tres Clientes** (PC, televisor y navegador). Quien mira no instala una VPN ni otro programa. El caso principal es mirar en lo de un amigo.
- El Servidor se publica en una dirección HTTPS propia. Cómo llega el tráfico se resuelve una vez en la Raspberry y no cambia a los Clientes:
  1. **Conexión directa**, la preferida: dominio, certificado automático y un puerto abierto en el router. Pide que el proveedor de internet dé una IP pública.
  2. **Servidor propio alquilado que reenvía el tráfico** (por ejemplo con Pangolin), si no hay IP pública. Todo el video pasa por él. Tailscale Funnel queda como alternativa: está en beta y su límite de velocidad no se puede cambiar.
- Se descarta una conexión directa entre equipos dentro de Pelis (iroh): necesita código nativo, así que no cubre el navegador ni el televisor.
- **Acceso de invitado**: un dispositivo vinculado genera un código o enlace, el equipo ajeno entra por el navegador y el acceso vence a las 24 horas o cuando el dueño lo quita. Solo permite ver el catálogo y mirar, y no cambia el Progreso ni las Vistas. Qué se guarda de cada amigo se define en la spec de perfiles.
- En un equipo ajeno se usa el navegador, así que las películas que no admite necesitan su Copia compatible.
- Cloudflare Tunnel queda descartado para el video: sus términos piden un servicio pago (como Stream) para servir video por su red si no se es cliente Enterprise, y pueden limitar o cortar el acceso.
- Como queda expuesto a internet: todo pedido sin token se rechaza, salvo el estado mínimo y la vinculación; los intentos se limitan en total y por dirección; solo se publica el puerto de Pelis; y desde afuera nunca se usa HTTP sin cifrar.
- El Cliente guarda la dirección local y la pública, y usa la que responda, con preferencia por la local. Antes de mandar su token comprueba que sea el mismo Servidor. La búsqueda automática solo funciona en la red de la casa.
- Desde afuera se entrega el mismo archivo, sin bajar la calidad. El límite es la velocidad de subida de internet de la casa. El Cliente de PC adelanta varios minutos de video para absorber cortes.
- El televisor también puede usar la dirección pública desde otra casa. Falta comprobar que su motor viejo acepte el certificado: se suma al prototipo 2.

### Televisor
- Equipo de referencia: LG 32LM620BPSA, webOS 4. Su motor web es muy viejo, así que la interfaz se compila para esa versión y no puede depender de funciones modernas sin alternativa.
- Dune (4K) necesita una Copia compatible de 1080p en ese televisor.
- Se instala en modo desarrollador. La sesión dura 1000 horas; si vence, el televisor borra la app.
- Edición, Faltantes y Capturas no se ofrecen en el televisor.

### Orden de trabajo
1. **Prototipo de PC**: Tauri con libmpv en Linux y Windows, con la interfaz por encima del video. Probar Dune (HEVC 10 bits, 4K, E-AC-3), un HEVC 1080p, «The Call» (AV1 y Opus), un AVI y subtítulos. Tiene que verse con fluidez en la PC actual, que no decodifica AV1 por hardware.
2. **Prototipo de televisor**: una página instalada que reproduzca un MKV HEVC con E-AC-3 por HTTP, salte de posición, cambie de audio y dibuje subtítulos.
3. **Servidor**: lectura y reproducción primero; después escaneo, edición y el resto. Corre en la PC antes de pasar a la Raspberry.
4. **Interfaz**: conectar, catálogo, detalle y reproductor; después lo demás.
5. **Reemplazo**: migrar la base y retirar la app en Python.

Lo primero, antes que cualquier otra cosa, es comprobar que la reproducción sea fluida en la PC. Los pasos 1 y 2 son código descartable y deciden si se sigue. Si falla el 1, se revisa la tecnología del Cliente de PC; Servidor e interfaz no cambian. Si falla el 2, el televisor pasa a usar Copias compatibles o DLNA.

## Testing Decisions

- Un buen test comprueba lo que ve un Cliente (respuesta, archivo entregado, estado que queda) y no cómo está organizado el código por dentro.
- **Punto de prueba principal: la API HTTP del Servidor.** Cada test levanta el Servidor con una biblioteca temporal, una base temporal y OMDb/TMDb simulados, y habla solo por HTTP. Cubre catálogo, escaneo, Metadatos, `pelis.json`, Progreso, Vista, Visita, subtítulos, `Range`, vinculación, permisos y migración.
- **Segundo punto: el contrato del reproductor.** La interfaz se prueba en un navegador con un reproductor simulado: retomar, elegir pistas, errores, corte de red y manejo completo con flechas.
- Los casos de los tests actuales en Python (sesión, escaneo, nombres, Metadatos, edición, subtítulos, idioma, catálogo, recomendación, discos y Capturas) son el antecedente. Se pasan sus reglas, no su estructura.
- La migración se prueba con una base creada por la app actual: no cambian Progreso, Vistas, Metadatos ni pósters.
- Seguridad: probar códigos hasta pasar el límite, pedir sin token, con un token quitado, con un permiso vencido y con rutas que intentan salir de la biblioteca.
- La decodificación real se comprueba a mano, con videos cortos de cada formato y la biblioteca completa, en Linux, Windows, el televisor y un navegador. Se mira imagen, sonido, fluidez, salto y subtítulos. Un test sin pantalla no alcanza.

## Out of Scope

- Conversión de video en vivo.
- Perfiles por persona, con su Progreso y sus Vistas: van a existir, en una spec aparte.
- Cuentas con contraseña.
- Acceso público sin vincular el dispositivo.
- Publicar en la tienda de LG, y apps para otros televisores, Android o iOS.
- Descargar películas para verlas sin conexión con el Servidor.
- Series, música y fotos.
- Subir películas desde un Cliente: se copian a la carpeta como hoy.
- Arreglar en la app en Python los videos que no reproduce.
- Usar Jellyfin o Plex como servidor.

## Further Notes

- **Causa de la pantalla negra, reproducida el 2027-01-01 en Linux**: el FFmpeg que trae PySide6 no pudo decodificar una muestra AV1 porque la placa (Intel UHD 600) no lo hace por hardware y no usó un decodificador por software. Entregó 0 cuadros y no emitió error; la misma muestra en H.264 anduvo. En Windows el síntoma es el mismo, pero la causa no se comprobó ahí. «The Call» figura como Faltante y su archivo no está en esta PC: hay que volver a tenerlo para la prueba real.
- Las 34 películas locales entregaron imagen con el motor actual, en una prueba corta y sin ventana. Ninguna usa AV1.
- De esas 34, 13 usan HEVC, AC-3/E-AC-3 o AVI: son las candidatas a Copia compatible para el navegador. AV1 depende del dispositivo: el televisor de referencia no lo declara.
- **Confirmado por el usuario el 2027-01-01**: Raspberry Pi 4 de 64 bits con dos discos conectados, y los dos puntos de prueba.
- Sin verificar en el televisor: cambio de pista de audio desde una app web y rendimiento de la grilla. Los resuelve el prototipo 2.
- **Contradice `PRODUCT.md`**, que define a Pelis «sin servidor y sin cuentas» y deja el televisor para más adelante. Hay que actualizarlo, junto con `docs/casos-de-uso.md`, cuando se apruebe el paso 3. Se mantiene «sin cuentas» y que ande sin internet.
- Términos nuevos para `GLOSSARY.md`: Servidor, Cliente y Copia compatible.
- La arquitectura cliente-servidor y el reemplazo de Python merecen un ADR al terminar los prototipos.
- El trabajo es grande: conviene dividirlo en issues por paso y no escribir los del Servidor hasta cerrar los prototipos.
- **Fluidez medida en la PC el 2027-01-01** (Intel UHD 600, pantalla de 1366x768, libmpv de Linux, servida por HTTP desde la misma PC): Dune en 4K HDR perdía unos 80 cuadros cada 5 segundos con las opciones normales de mpv y casi ninguno con `profile=fast`. El Cliente de PC tiene que usar ese perfil en equipos modestos. HEVC y H.264 de 1080p no perdieron cuadros, y una muestra AV1 de 1080p y 10 bits de 5 segundos tampoco.
- **Falta medir con la Raspberry real**: `prototipo/servir.py` corre en ella y `prototipo/medir.py` en la PC. Se mide en la red de la casa y también desde otra red. `servir.py` no pide contraseña, así que no se publica en internet: para esa medición hace falta un acceso protegido. Es la condición para seguir con el resto.
