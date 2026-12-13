from pathlib import Path

from pelis import db, poster
from pelis.catalogo import (
    Recomendacion, duraciones, es_incompleta, filmografia, horas, periodos, tarjeta, url_poster,
)
from pelis.puente import ModeloCatalogo


def catalogo(*peliculas, anio_actual=2026):
    """peliculas: (titulo, year, vista)"""
    conn = db.conectar(":memory:")
    for titulo, year, vista in peliculas:
        pelicula_id = db.insertar_pelicula(conn, titulo, year, titulo, f"{titulo}/{titulo}.mkv")
        db.marcar_vista(conn, pelicula_id, vista)
    modelo = ModeloCatalogo(anio_actual=anio_actual)
    modelo.recargar(db.catalogo(conn), Path("."))
    return modelo, conn


def titulos(modelo):
    rol = next(r for r, nombre in modelo.roleNames().items() if nombre == b"titulo")
    return [modelo.data(modelo.index(i), rol) for i in range(modelo.rowCount())]


def test_periodos_decadas_hasta_los_2000_y_ultimos_cuatro_anios_sueltos():
    anios = [1942, 1964, 1968, 2004, 2015, 2021, 2023, 2025, 2026, None]
    assert periodos(anios, 2026) == [
        ("1940s", "Los 40s"), ("1960s", "Los 60s"), ("2000s", "Los 2000"),
        ("2023", "2023"), ("2025", "2025"), ("2026", "2026"),
    ]


def test_periodos_al_cambiar_de_decada():
    # En 2031 la de 2020 no se agrupa; sueltos: 2028 a 2031
    assert periodos([2021, 2029, 2031], 2031) == [("2029", "2029"), ("2031", "2031")]


def test_buscar_pasa_el_filtro_de_vistas_a_todas():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False), ("Brazil", 1985, True))
    modelo.filtrarVistas("noVistas")
    assert titulos(modelo) == ["Aliens"]
    modelo.filtrar("alien")
    assert modelo.vistas == "todas"
    assert sorted(titulos(modelo)) == ["Alien", "Aliens"]


def test_elegir_epoca_pasa_el_filtro_de_vistas_a_todas():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False), ("Brazil", 1985, True))
    modelo.filtrarVistas("vistas")
    assert titulos(modelo) == ["Alien", "Brazil"]
    modelo.filtrarPeriodo("1970s")
    assert modelo.vistas == "todas"
    assert titulos(modelo) == ["Alien"]


def test_borrar_la_busqueda_o_la_epoca_no_cambia_el_filtro_de_vistas():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False), ("Brazil", 1985, True))
    modelo.filtrar("alien")
    modelo.filtrarPeriodo("1970s")
    modelo.filtrarVistas("vistas")
    assert titulos(modelo) == ["Alien"]
    modelo.filtrar("")
    modelo.filtrarPeriodo("")
    assert modelo.vistas == "vistas"
    assert titulos(modelo) == ["Alien", "Brazil"]


def test_repetir_la_misma_busqueda_o_epoca_no_cambia_el_filtro_de_vistas():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False), ("Brazil", 1985, True))
    modelo.filtrar("Alien")
    modelo.filtrarPeriodo("1980s")
    modelo.filtrarVistas("noVistas")
    modelo.filtrar("Alien")  # Enter o ↓ en el buscador con el mismo texto
    modelo.filtrarPeriodo("1980s")
    assert modelo.vistas == "noVistas"
    assert titulos(modelo) == ["Aliens"]


def test_la_barra_se_entera_cuando_el_filtro_de_vistas_vuelve_solo_a_todas():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False))
    modelo.filtrarVistas("noVistas")
    avisos = []
    modelo.vistasChanged.connect(lambda: avisos.append(modelo.vistas))
    modelo.filtrar("alien")
    assert avisos == ["todas"]


def test_filtros_de_vistas_periodo_y_busqueda_se_combinan():
    modelo, _ = catalogo(("Alien", 1979, True), ("Aliens", 1986, False), ("Brazil", 1985, True),
                         ("Alpha", 2025, False), ("Sin año", None, False))
    modelo.filtrarPeriodo("1980s")
    assert titulos(modelo) == ["Aliens", "Brazil"]
    modelo.filtrar("brazil")
    assert modelo.vistas == "todas"
    assert titulos(modelo) == ["Brazil"]
    modelo.filtrarVistas("noVistas")
    assert titulos(modelo) == []
    modelo.filtrar("")
    assert modelo.vistas == "noVistas"
    assert titulos(modelo) == ["Aliens"]
    modelo.filtrarPeriodo("")
    assert titulos(modelo) == ["Aliens", "Alpha", "Sin año"]


def test_periodo_elegido_que_desaparece_vuelve_a_todos():
    modelo, conn = catalogo(("Alien", 1979, False), ("Brazil", 1985, False))
    modelo.filtrarPeriodo("1970s")
    db.cambiar_estado(conn, 1, "faltante")
    modelo.recargar(db.catalogo(conn), Path("."))
    assert modelo.periodo == ""
    assert [p["clave"] for p in modelo.periodos] == ["1980s"]
    assert titulos(modelo) == ["Brazil"]


def test_filtro_incompletas_sin_datos_o_sin_portada(tmp_path):
    conn = db.conectar(":memory:")
    for titulo in ("Completa", "Sin datos", "Sin poster", "Poster borrado"):
        pelicula_id = db.insertar_pelicula(conn, titulo, None, titulo, f"{titulo}/{titulo}.mkv")
        if titulo != "Sin datos":
            db.fijar_metadatos(conn, pelicula_id, titulo, None)
        (tmp_path / titulo).mkdir()
        if titulo != "Sin poster":
            (tmp_path / titulo / "poster.jpg").write_bytes(b"")
            poster.revisar(conn, tmp_path, pelicula_id)
    (tmp_path / "Poster borrado" / "poster.jpg").unlink()
    modelo = ModeloCatalogo(anio_actual=2026)
    modelo.recargar(db.catalogo(conn), tmp_path)
    assert modelo.cantidadIncompletas == 3
    modelo.filtrarIncompletas(True)
    assert titulos(modelo) == ["Poster borrado", "Sin datos", "Sin poster"]
    modelo.filtrar("datos")
    assert titulos(modelo) == ["Sin datos"]
    modelo.filtrar("")
    modelo.filtrarIncompletas(False)
    assert len(titulos(modelo)) == 4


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



MIN = 60_000


def test_horas_corta_en_1_35_y_lo_largo_entra_en_3():
    assert [horas(m * MIN) for m in (45, 90, 95, 96, 100, 155, 156, 250)] == [1, 1, 1, 2, 2, 2, 3, 3]
    assert [horas(d) for d in (0, None)] == [0, 0]


def test_duraciones_solo_las_presentes_sin_las_no_medidas():
    assert duraciones([0, 3, 1, 3]) == [("1", "1 h"), ("3", "3 h")]


def con_duraciones(*peliculas):
    """peliculas: (titulo, year, minutos)"""
    modelo, conn = catalogo(*[(t, y, False) for t, y, _ in peliculas])
    for i, (_, _, minutos) in enumerate(peliculas, 1):
        db.guardar_duracion(conn, i, minutos * MIN)
    modelo.recargar(db.catalogo(conn), Path("."))
    return modelo, conn


def test_filtrar_por_duracion_y_combinar_con_epoca():
    modelo, _ = con_duraciones(("Corta", 1985, 80), ("Media", 1986, 100), ("Larga", 1990, 170), ("Otra", 1987, 110))
    assert [d["clave"] for d in modelo.duraciones] == ["1", "2", "3"]
    modelo.filtrarDuracion("2")
    assert titulos(modelo) == ["Media", "Otra"]
    modelo.filtrarPeriodo("1980s")
    modelo.filtrarDuracion("3")
    assert titulos(modelo) == []
    modelo.filtrarDuracion("")
    assert titulos(modelo) == ["Corta", "Media", "Otra"]


def test_peliculas_sin_duracion_solo_se_ven_en_todas():
    modelo, _ = con_duraciones(("Medida", 1985, 100), ("Sin medir", 1986, 0), ("Larga", 1987, 150))
    assert [d["clave"] for d in modelo.duraciones] == ["2"]
    modelo.filtrarDuracion("2")
    assert titulos(modelo) == ["Larga", "Medida"]


def test_elegir_duracion_pasa_el_filtro_de_vistas_a_todas():
    modelo, _ = con_duraciones(("Corta", 1985, 80), ("Media", 1986, 100))
    modelo.filtrarVistas("noVistas")
    modelo.filtrarDuracion("1")
    assert modelo.vistas == "todas"
    assert titulos(modelo) == ["Corta"]


def test_duracion_elegida_que_desaparece_vuelve_a_todas():
    modelo, conn = con_duraciones(("Corta", 1985, 80), ("Media", 1986, 100))
    modelo.filtrarDuracion("1")
    db.cambiar_estado(conn, 1, "faltante")
    modelo.recargar(db.catalogo(conn), Path("."))
    assert modelo.duracion == ""
    assert titulos(modelo) == ["Media"]


def test_cuenta_como_1_h_una_pelicula_de_30_minutos():
    assert horas(30 * MIN) == 1


def test_avisa_a_la_barra_cuando_aparecen_o_cambian_las_duraciones():
    modelo, conn = con_duraciones(("Corta", 1985, 80), ("Media", 1986, 100))
    avisos = []
    modelo.duracionChanged.connect(lambda: avisos.append(("elegida", modelo.duracion)))
    modelo.duracionesChanged.connect(lambda: avisos.append(("opciones", [d["clave"] for d in modelo.duraciones])))
    modelo.filtrarDuracion("2")
    db.guardar_duracion(conn, 1, 170 * MIN)
    modelo.recargar(db.catalogo(conn), Path("."))
    assert avisos == [("elegida", "2"), ("opciones", ["2", "3"])]


# --- país ---

def con_paises(*peliculas):
    """peliculas: (titulo, pais)"""
    conn = db.conectar(":memory:")
    for titulo, pais in peliculas:
        pelicula_id = db.insertar_pelicula(conn, titulo, 1985, titulo, f"{titulo}/{titulo}.mkv")
        conn.execute("UPDATE peliculas SET pais = ? WHERE id = ?", (pais, pelicula_id))
    modelo = ModeloCatalogo(anio_actual=2026)
    modelo.recargar(db.catalogo(conn), Path("."))
    return modelo, conn


def test_el_filtro_de_pais_ofrece_los_paises_presentes_en_orden_alfabetico():
    modelo, _ = con_paises(("Videodrome", "Canada"), ("Brazil", "United Kingdom"), ("Scanners", "Canada"),
                           ("Sin datos", None))
    assert modelo.paises == [{"clave": "Canada", "etiqueta": "Canada"},
                             {"clave": "United Kingdom", "etiqueta": "United Kingdom"}]


def test_filtrar_por_pais_deja_las_de_ese_pais():
    modelo, _ = con_paises(("Videodrome", "Canada"), ("Brazil", "United Kingdom"), ("Scanners", "Canada"))
    modelo.filtrarPais("Canada")
    assert titulos(modelo) == ["Scanners", "Videodrome"]
    modelo.filtrarPais("")
    assert titulos(modelo) == ["Brazil", "Scanners", "Videodrome"]


def test_una_carga_a_mano_con_varios_paises_cuenta_solo_por_el_primero():
    modelo, _ = con_paises(("Alien", "UK, USA"), ("Tiburón", "USA"))
    assert [p["clave"] for p in modelo.paises] == ["UK", "USA"]
    modelo.filtrarPais("USA")
    assert titulos(modelo) == ["Tiburón"]


def test_hong_kong_sar_china_y_hong_kong_son_el_mismo_pais_en_el_filtro():
    modelo, _ = con_paises(("Happy Together", "Hong Kong SAR China"), ("Chungking Express", "Hong Kong"))
    assert modelo.paises == [{"clave": "Hong Kong", "etiqueta": "Hong Kong"}]
    modelo.filtrarPais("Hong Kong")
    assert titulos(modelo) == ["Chungking Express", "Happy Together"]


def test_elegir_un_pais_suelta_el_filtro_de_vistas():
    modelo, _ = con_paises(("Videodrome", "Canada"), ("Brazil", "United Kingdom"))
    modelo.filtrarVistas("vistas")
    modelo.filtrarPais("Canada")
    assert modelo.vistas == "todas"


def test_pais_elegido_que_desaparece_vuelve_a_todos():
    modelo, conn = con_paises(("Videodrome", "Canada"), ("Brazil", "United Kingdom"))
    modelo.filtrarPais("Canada")
    db.cambiar_estado(conn, 1, "faltante")
    modelo.recargar(db.catalogo(conn), Path("."))
    assert modelo.pais == ""
    assert titulos(modelo) == ["Brazil"]
