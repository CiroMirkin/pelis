# 02: Un solo error de red compartido (S3)

**Qué construye:** Un módulo nuevo y chico define el único error de red que comparten los clientes externos. OMDb, TMDb y la actualización lo lanzan, y todos los consumidores lo importan desde ahí. Al terminar el ticket, OMDb y actualización ya no exponen su alias viejo.

**Bloqueado por:** Ninguno (puede empezar de inmediato)

Status: done

- [x] El módulo nuevo define el error de red compartido.
- [x] OMDb, TMDb y la actualización lanzan el mismo tipo ante un corte de red.
- [x] Claves, escaneo, metadatos, Puente y los tests importan el error desde el módulo nuevo; no queda ninguna importación por los caminos viejos.
- [x] Mientras haya llamadores durante la migración, OMDb y la actualización exponen el mismo objeto con su nombre de hoy; al terminar, esos alias se borran.
- [x] Los tests de OMDb, TMDb, escaneo, actualización, instalador, metadatos, Puente y claves siguen pasando.
- [x] El grafo de imports no suma ciclos.
