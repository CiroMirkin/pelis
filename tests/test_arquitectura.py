"""Reglas de docs/arquitectura.md: sin ciclos, `shared` no conoce features y a otra feature se entra por su puerta."""

import ast
from pathlib import Path

SRC = Path(__file__).parents[1] / "src"
MODULOS = {".".join(p.relative_to(SRC).with_suffix("").parts).removesuffix(".__init__"): p for p in SRC.rglob("*.py")}


def imports(modulo):
    """(módulo de origen, módulo que se carga) de cada nombre importado del proyecto, también los de adentro de funciones."""
    ruta = MODULOS[modulo]
    paquete = modulo.split(".") if ruta.name == "__init__.py" else modulo.split(".")[:-1]
    for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
        if not isinstance(nodo, ast.ImportFrom):
            continue
        base = paquete[: len(paquete) - nodo.level + 1] if nodo.level else []
        origen = ".".join(base + (nodo.module.split(".") if nodo.module else []))
        if origen.split(".")[0] != "pelis":
            continue
        for alias in nodo.names:
            completo = f"{origen}.{alias.name}"
            yield origen, completo if completo in MODULOS else origen


def grupo(modulo):
    partes = modulo.split(".")
    if partes[1:2] == ["features"] and len(partes) > 2:
        return partes[2]
    return "shared" if partes[1:2] == ["shared"] else "app"


def ciclo(grafo):
    """El primer ciclo que encuentra, o None."""
    estado = {}

    def recorrer(nodo, camino):
        estado[nodo] = "abierto"
        for vecino in sorted(grafo.get(nodo, ())):
            if estado.get(vecino) == "abierto":
                return camino[camino.index(vecino):] + [vecino]
            if vecino not in estado and (hallado := recorrer(vecino, camino + [vecino])):
                return hallado
        estado[nodo] = "cerrado"
        return None

    for nodo in sorted(grafo):
        if nodo not in estado and (hallado := recorrer(nodo, [nodo])):
            return hallado
    return None


def test_no_hay_ciclos_entre_archivos():
    assert ciclo({m: {destino for _, destino in imports(m)} - {m} for m in MODULOS}) is None


def test_no_hay_ciclos_entre_features():
    grafo = {}
    for m in MODULOS:
        for _, destino in imports(m):
            if destino != "pelis" and grupo(destino) != grupo(m):  # de `pelis` solo sale la versión
                grafo.setdefault(grupo(m), set()).add(grupo(destino))
    assert ciclo(grafo) is None


def test_shared_no_conoce_a_nadie_de_arriba():
    assert [(m, d) for m in MODULOS if grupo(m) == "shared" for _, d in imports(m) if grupo(d) != "shared"] == []


def test_a_otra_feature_se_entra_por_su_puerta():
    profundos = [(m, origen) for m in MODULOS for origen, destino in imports(m)
                 if grupo(destino) not in ("app", "shared", grupo(m)) and origen != f"pelis.features.{grupo(destino)}"]
    assert profundos == []
