# 03: País de TMDb normalizado solo en Metadatos (S2)

**Qué construye:** El cliente de TMDb devuelve el país de origen con el nombre en inglés tal como lo da TMDb y deja de importar Metadatos. Metadatos aplica la normalización de nombres de país también al país que llega de TMDb, como ya hace con el de OMDb. La regla «Hong Kong SAR China se llama Hong Kong» queda en un solo módulo. El país se ve igual venga de OMDb, TMDb o de una carga manual, con su bandera y un solo filtro.

**Bloqueado por:** Ninguno (puede empezar de inmediato)

Status: done

- [x] TMDb devuelve el nombre crudo de TMDb y no importa Metadatos.
- [x] Metadatos normaliza el país que llega de TMDb además del de OMDb y la carga manual.
- [x] El test de TMDb pasa a esperar el nombre crudo.
- [x] Un test de Metadatos cubre a TMDb devolviendo «Hong Kong SAR China» y obtiene «Hong Kong».
- [x] El país se muestra con su bandera y un solo filtro sin importar el origen.
- [x] La suite existente pasa y el grafo de imports no suma ciclos.
