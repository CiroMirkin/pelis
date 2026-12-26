# Arquitectura

Modo: **screaming**. Cada capacidad del negocio tiene su carpeta en `src/pelis/features/`, y la organización se sostiene en el grafo de imports, que controla `tests/test_arquitectura.py`.

## Niveles

`app` conoce a las features y las features conocen a `shared`, nunca al revés.

- **app**: `__main__.py` (arranque), `puente.py` y `qml/`. `Puente` es el lugar donde se conectan los dominios: crea el QObject de cada feature, lo expone a QML y une sus señales. Por ejemplo, empezar una película cierra la Recomendada y salir del reproductor recarga el catálogo.
- **features**: cada una se importa desde afuera solo por su puerta, el `__init__.py`. Adentro, los módulos se importan directo. Los tests también pueden importar los módulos internos.
- **shared**: `db`, `config`, `errores` y `texto`.

| Feature | Qué resuelve | Usa a |
| --- | --- | --- |
| `reproduccion` | Abrir una película, Progreso, Vista, Visita, subtítulos, Capturas, pantalla encendida y medir la duración | |
| `catalogo` | Tarjetas, filtros, Incompletas, filmografía y Recomendada | `discos`, `metadatos` |
| `metadatos` | Datos de OMDb y TMDb, edición, pósters, claves y `pelis.json` ([ADR 0001](adr/0001-pelis-json-copia-portatil.md)) | |
| `discos` | Discos externos, su base y los ids de sus películas en la UI | |
| `escaneo` | Carpetas nuevas, faltantes, reasignadas e informe | `metadatos` |
| `actualizacion` | Buscar, bajar y aplicar versiones nuevas, portable o instalada | |

## Puente

Medido al cerrar la mudanza (26/12/2026), contra la auditoría del 22/12, antes de sacar actualización y reproducción:

| | 22/12 | 26/12 |
| --- | --- | --- |
| Líneas | 974 | 488 |
| Slots y propiedades propios | 68 | 39 |
| Módulos del proyecto que importa | 22 | 9 (6 puertas y 3 de `shared`) |

QML llega a los dominios por `puente.catalogo`, `puente.reproduccion`, `puente.actualizacion` y `puente.edicion`. Discos, biblioteca, claves, faltantes, portadas y escaneo siguen con slots propios en `Puente`.

## Resultado del análisis (26/12/2026): screaming

| Señal | Antes de mudar | Después | Se cumple cuando | Cómo se mide |
| --- | --- | --- | --- | --- |
| Módulos sueltos de varios dominios en una carpeta | Sí, 39 en `src/pelis` | Solo en `qml/`, 25 | 15 o más de 3 o más dominios | Archivos por carpeta |
| Segundo actor con reglas propias | Sí, el dueño de la biblioteca | Igual | 1 pantalla o más sobre una entidad de otro actor | `docs/casos-de-uso.md` y las pantallas |
| Archivos | 68 | 81 | 50 o más | `.py`, `.qml` y `.js` de `src/pelis` |
| Test de una regla que importa media app | Sí, `test_discos.py` | No | 1 o más | Imports de los tests |
| Entidades repartidas | 0 | 0 | 3 o más en 4 o más carpetas de arriba | Carpetas con archivos de cada entidad |
| Ciclos de archivo en ejecución | 0 | 0 | 1 o más | `tests/test_arquitectura.py` |
| Ciclos de carpeta | 0 | 0 | 2 o más | `tests/test_arquitectura.py` |
| `shared` con dominio | No existía | 1 de 4 módulos (`db`) | Más de 20 archivos y más del 30% con dominio | Archivos de `shared` |
| Dos dominios que cambian siempre juntos | No | No | En cada cambio | `git log` |
| Prototipo | No | No | Todavía puede cambiar de rumbo | Versiones publicadas |

## Ciclos aceptados

Ninguno.

## Excepciones aceptadas

- **`shared/db.py` tiene vocabulario de dominio.** Es un solo esquema y `db.pelicula` la usan metadatos, escaneo, reproducción y `Puente`. Se reabre si un cambio de un dominio obliga a tocar las consultas de otro.

## Pendiente

- **Mudar `qml/` a carpetas por dominio.** Se postergó porque ningún test carga las pantallas. Se retoma cuando haya uno que las abra. El árbol propuesto es:
  - `comun/`: Tema, Boton, BotonMas, BotonPantallaCompleta, Campo, OpcionMenu, Rotulo y los `.js`
  - `catalogo/`: Catalogo, Detalle, Persona, Tarjeta, EtiquetaVista, SelectorFiltro, SelectorPais, SinBiblioteca y ElegirBiblioteca
  - `reproduccion/`: Reproductor y Visor
  - `metadatos/`: Editar, Faltantes y DialogoClaves
  - Un diálogo por dominio en `discos/`, `escaneo/` y `actualizacion/`
  - Suelto: Main

## Propuestas rechazadas

Ninguna.
