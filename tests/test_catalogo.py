from pathlib import Path

from pelis.shared import db
from pelis.features.catalogo.catalogo import duraciones, es_incompleta, filmografia, horas, periodos, tarjeta, url_poster

MIN = 60_000


def test_periodos_decadas_hasta_los_2000_y_ultimos_cuatro_anios_sueltos():
    anios = [1942, 1964, 1968, 2004, 2015, 2021, 2023, 2025, 2026, None]
    assert periodos(anios, 2026) == [
        ("1940s", "Los 40s"), ("1960s", "Los 60s"), ("2000s", "Los 2000"),
        ("2023", "2023"), ("2025", "2025"), ("2026", "2026"),
    ]


def test_periodos_al_cambiar_de_decada():
    # En 2031 la de 2020 no se agrupa; sueltos: 2028 a 2031
    assert periodos([2021, 2029, 2031], 2031) == [("2029", "2029"), ("2031", "2031")]


def fila(**datos):
    base = {"id": 1, "titulo": "Alien", "year": 1979, "poster": None, "progreso_ms": None,
            "duracion_ms": None, "watched": 0, "omdb_estado": "encontrada", "genero": "Terror"}
    return {**base, **datos}


def test_tarjeta_fraccion_de_progreso():
    assert tarjeta(fila(duracion_ms=0, progreso_ms=500), Path("."))["progreso"] == 0.0
    assert tarjeta(fila(duracion_ms=1000, progreso_ms=None), Path("."))["progreso"] == 0.0
    assert tarjeta(fila(duracion_ms=1000, progreso_ms=500), Path("."))["progreso"] == 0.5


def test_tarjeta_sin_poster_y_sin_anio():
    t = tarjeta(fila(year=None), Path("."))
    assert t == {"peliculaId": 1, "titulo": "Alien", "anio": 0, "poster": "", "progreso": 0.0, "vista": False}


def test_url_poster_con_espacios_y_enie(tmp_path):
    carpeta = tmp_path / "El año pasado"
    carpeta.mkdir()
    (carpeta / "poster.jpg").write_bytes(b"")
    url = url_poster(tmp_path, "El año pasado/poster.jpg")
    assert url.startswith("file://") and "El%20a%C3%B1o%20pasado/poster.jpg?v=" in url


def test_url_poster_de_archivo_borrado_sin_version(tmp_path):
    assert url_poster(tmp_path, "nada/poster.jpg") == (tmp_path / "nada/poster.jpg").as_uri()


def test_incompleta_sin_datos_sin_poster_o_poster_borrado(tmp_path):
    (tmp_path / "poster.jpg").write_bytes(b"")
    assert not es_incompleta(fila(poster="poster.jpg"), tmp_path)
    assert es_incompleta(fila(poster="poster.jpg", omdb_estado="pendiente"), tmp_path)
    assert es_incompleta(fila(poster=None), tmp_path)
    assert es_incompleta(fila(poster="borrado.jpg"), tmp_path)


def test_peliculas_de_persona_comparten_tarjeta_y_suman_roles(tmp_path):
    conn = db.conectar(":memory:")
    pelicula_id = db.insertar_pelicula(conn, "Alien", 1979, "Alien", "Alien/Alien.mkv")
    db.fijar_metadatos(conn, pelicula_id, "Alien", 1979, directores=["Ridley Scott"], actores=["Ridley Scott"])
    assert filmografia(db.peliculas_de_persona(conn, "Ridley Scott"), tmp_path) == [
        {"peliculaId": pelicula_id, "titulo": "Alien", "anio": 1979, "poster": "", "progreso": 0.0,
         "vista": False, "roles": ["actor", "director"]},
    ]


def test_horas_corta_en_1_35_y_lo_largo_entra_en_3():
    assert [horas(m * MIN) for m in (45, 90, 95, 96, 100, 155, 156, 250)] == [1, 1, 1, 2, 2, 2, 3, 3]
    assert [horas(d) for d in (0, None)] == [0, 0]


def test_duraciones_solo_las_presentes_sin_las_no_medidas():
    assert duraciones([0, 3, 1, 3]) == [("1", "1 h"), ("3", "3 h")]


def test_cuenta_como_1_h_una_pelicula_de_30_minutos():
    assert horas(30 * MIN) == 1
