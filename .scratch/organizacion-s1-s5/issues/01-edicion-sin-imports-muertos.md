# 01: Edición sin imports muertos (S4)

**Qué construye:** El módulo de Edición queda con solo los imports que usa, sin cambiar el comportamiento de edición, fusión ni reescritura de `pelis.json`.

**Bloqueado por:** Ninguno (puede empezar de inmediato)

Status: done

- [x] Se borran los imports sin usar de Edición (`Path` y `ErrorRed`).
- [x] La suite existente pasa sin cambios.
- [x] El grafo de imports no suma ciclos.
