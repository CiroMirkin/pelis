from pathlib import Path

from pelis.features.catalogo.recomendacion import Recomendacion


def fila(**datos):
    base = {"id": 1, "titulo": "Alien", "year": 1979, "poster": None, "progreso_ms": None,
            "duracion_ms": None, "watched": 0, "omdb_estado": "encontrada", "genero": "Terror"}
    return {**base, **datos}


def test_recomendada_se_elige_una_sola_vez():
    r = Recomendacion()
    assert r.elegir(fila(), Path("."))
    assert not r.elegir(fila(id=2, titulo="Brazil"), Path("."))
    assert r.datos["titulo"] == "Alien"


def test_recomendada_sin_candidatas_no_gasta_el_boton():
    r = Recomendacion()
    assert not r.elegir(None, Path("."))
    assert not r.usada
    assert r.elegir(fila(), Path("."))
    assert r.usada


def test_recomendada_cerrada_no_se_vuelve_a_elegir():
    r = Recomendacion()
    r.elegir(fila(), Path("."))
    assert r.cerrar()
    assert r.datos == {}
    assert r.usada
    assert not r.elegir(fila(id=2), Path("."))
    assert not r.cerrar()


def test_recomendada_cerrar_sin_usarla_no_gasta_el_boton():
    # «Marcar todas como vistas» cierra sin haber pedido nada; un escaneo puede traer candidatas después
    r = Recomendacion()
    assert not r.cerrar()
    assert not r.usada
    assert r.elegir(fila(), Path("."))


def test_recomendada_empezo_solo_cierra_la_suya():
    r = Recomendacion()
    r.elegir(fila(), Path("."))
    assert not r.empezo(2)
    assert r.datos
    assert r.empezo(1)
    assert r.datos == {}


def test_recomendada_poster_y_duracion_sin_cambio_devuelven_false():
    r = Recomendacion()
    assert not r.poster("file:///x.jpg")
    r.elegir(fila(), Path("."))
    assert not r.poster("")
    assert r.poster("file:///x.jpg")
    assert not r.duracion(1, 0)
    assert not r.duracion(2, 9000)
    assert r.duracion(1, 9000)
    assert r.datos["duracion"] == 9000
