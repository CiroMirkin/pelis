import time

import pytest
from PySide6.QtCore import QCoreApplication

from pelis import actualizacion, db, instalacion, instalador, poster
from pelis.catalogo import url_poster
from pelis.config import Config
from pelis.errores import ErrorRed
from pelis.puente import Puente


def esperar_importacion(puente):
    while puente._hilo is not None:
        QCoreApplication.processEvents()


def importar(puente):
    puente._iniciar_escaneo(sin_red=True)
    esperar_importacion(puente)


@pytest.fixture
def puente(tmp_path):
    QCoreApplication.instance() or QCoreApplication([])
    biblioteca = tmp_path / "Peliculas"
    biblioteca.mkdir()
    p = Puente(Config(tmp_path, biblioteca, "", "", [], "", ""), volumenes=lambda: [])
    esperar_importacion(p)
    yield p
    p.conn.close()


def pelicula(puente, nombre, *archivos):
    """Película con duración (no hay que medirla) y su poster registrado, si tiene."""
    carpeta = puente.config.biblioteca / nombre
    carpeta.mkdir()
    for a in archivos:
        (carpeta / a).parent.mkdir(exist_ok=True)
        (carpeta / a).touch()
    pelicula_id = db.insertar_pelicula(puente.conn, nombre, None, nombre, f"{nombre}/{nombre}.mp4")
    db.guardar_duracion(puente.conn, pelicula_id, 1000)
    poster.revisar(puente.conn, puente.config.biblioteca, pelicula_id)
    return pelicula_id


def url(puente, relativa):
    return url_poster(puente.config.biblioteca, relativa)


def bajado(puente, pelicula_id, nombre):
    (puente.config.biblioteca / nombre / "posters").mkdir(exist_ok=True)
    (puente.config.biblioteca / nombre / "posters" / "poster.jpg").touch()
    poster._usar(puente.conn, pelicula_id, f"{nombre}/posters/poster.jpg", "omdb")
    puente.conn.commit()


def test_abrir_el_detalle_con_una_imagen_nueva_actualiza_la_recomendada(puente):
    p = pelicula(puente, "Alien")
    bajado(puente, p, "Alien")
    puente.recomendar()
    (puente.config.biblioteca / "Alien" / "folder.jpg").touch()

    puente.pelicula(p)

    assert puente.recomendada["poster"] == url(puente, "Alien/folder.jpg")


def test_abrir_el_detalle_sin_el_poster_no_deja_una_imagen_rota_en_la_recomendada(puente):
    p = pelicula(puente, "Alien", "poster.jpg")
    puente.recomendar()
    assert puente.recomendada["poster"] == url(puente, "Alien/poster.jpg")
    (puente.config.biblioteca / "Alien" / "poster.jpg").unlink()

    puente.pelicula(p)

    assert puente.recomendada["poster"] == ""


def test_aplicar_datos_de_imdb_con_poster_bajado_actualiza_la_recomendada(puente):
    p = pelicula(puente, "Alien")
    puente.recomendar()
    destino = puente.config.biblioteca / "Alien" / "posters" / "poster.jpg"
    destino.parent.mkdir()
    destino.touch()

    puente._imdb_listo({"aplicar": (p, {"omdb_id": "tt0078748", "omdb_estado": "encontrada"}, True)})

    assert puente.recomendada["poster"] == url(puente, "Alien/posters/poster.jpg")


def test_el_cambio_de_poster_de_otra_pelicula_no_altera_la_recomendada(puente):
    pelicula(puente, "Alien", "poster.jpg")
    puente.recomendar()
    otra = pelicula(puente, "Aliens", "poster.jpg", "folder.jpg")
    antes = puente.recomendada

    assert puente.siguientePortada(otra)
    (puente.config.biblioteca / "Aliens" / "cover.jpg").touch()
    puente.pelicula(otra)

    assert puente.recomendada == antes


def test_pasar_a_la_portada_siguiente_actualiza_catalogo_y_recomendada(puente):
    p = pelicula(puente, "Alien", "poster.jpg", "folder.jpg")
    puente.recomendar()

    assert puente.siguientePortada(p)

    esperado = url(puente, "Alien/folder.jpg")
    assert puente.recomendada["poster"] == esperado
    assert [f["poster"] for f in puente.catalogo._filas] == [esperado]


def test_renovar_las_portadas_actualiza_catalogo_y_recomendada(puente):
    pelicula(puente, "Alien", "poster.jpg", "folder.jpg")
    puente.recomendar()

    assert puente.renovarPortadas() == 1

    esperado = url(puente, "Alien/folder.jpg")
    assert puente.recomendada["poster"] == esperado
    assert [f["poster"] for f in puente.catalogo._filas] == [esperado]


def test_terminar_un_escaneo_actualiza_catalogo_y_recomendada(puente):
    p = pelicula(puente, "Alien", "Alien.mp4", "poster.jpg", "folder.jpg")
    puente.recomendar()
    puente.conn.execute("UPDATE peliculas SET poster_actualizado_en = NULL WHERE id = ?", (p,))  # le toca rotar
    puente.conn.commit()

    importar(puente)

    esperado = url(puente, "Alien/folder.jpg")
    assert puente.recomendada["poster"] == esperado
    assert [f["poster"] for f in puente.catalogo._filas] == [esperado]


def contar_recargas(puente):
    recargas = []
    puente.catalogo.modelReset.connect(lambda: recargas.append(True))
    return recargas


def vista_en_catalogo(puente, pelicula_id):
    modelo = puente.catalogo
    rol = {v: k for k, v in modelo.roleNames().items()}
    filas = [modelo.index(i, 0) for i in range(modelo.rowCount())]
    return next(modelo.data(f, rol[b"vista"]) for f in filas if modelo.data(f, rol[b"peliculaId"]) == pelicula_id)


def reproducir(puente, pelicula_id, visita_ms=-1):
    puente.abrir(pelicula_id, visita_ms)
    return puente.reproduccionCargo(3_600_000)


def test_pausar_no_recarga_el_catalogo(puente):
    p = pelicula(puente, "Alien")
    reproducir(puente, p)
    recargas = contar_recargas(puente)

    puente.reproduccionPauso(300_000)

    assert recargas == []
    assert db.pelicula(puente.conn, p)["progreso_ms"] == 300_000


def test_empezar_la_recomendada_la_cierra(puente):
    p = pelicula(puente, "Alien")
    puente.recomendar()
    assert puente.recomendada["id"] == p
    reproducir(puente, p)

    puente.reproduccionPauso(300_000)

    assert puente.recomendada == {}


def test_llegar_al_final_recarga_el_catalogo_con_la_pelicula_vista(puente):
    p = pelicula(puente, "Alien")
    importar(puente)
    reproducir(puente, p)

    puente.reproduccionTermino()

    assert vista_en_catalogo(puente, p)


def test_una_visita_arranca_pausada_en_la_posicion_pedida(puente):
    p = pelicula(puente, "Alien")

    assert reproducir(puente, p, visita_ms=600_000) == {"desde": 600_000, "pausada": True}
    assert puente.reproduccionCargo(3_600_000) == {}


def test_salir_del_reproductor_recarga_el_catalogo(puente):
    recargas = contar_recargas(puente)

    puente.salioDelReproductor()

    assert recargas == [True]


def esperar_claves(puente, segundos=5):
    respuestas = []
    puente.clavesRespondio.connect(respuestas.append)
    limite = time.monotonic() + segundos
    while not respuestas:
        assert time.monotonic() < limite, "guardarClaves no respondió"
        QCoreApplication.processEvents()
    return respuestas[0]


class Responde:
    """Reemplaza a Omdb/Tmdb: la clave es válida o no según `valida`."""
    def __init__(self, valida=True):
        self.valida = valida
        self.claves = []

    def __call__(self, clave):
        self.claves.append(clave)
        return self

    def clave_valida(self):
        return self.valida


class SinRed(Responde):
    """Reemplaza a Omdb/Tmdb cuando no se pudo saber si la clave sirve."""
    def clave_valida(self):
        raise ErrorRed("sin conexión")


def validar_con(monkeypatch, omdb=None, tmdb=None):
    omdb, tmdb = omdb or Responde(), tmdb or Responde()
    monkeypatch.setattr("pelis.claves.Omdb", omdb)
    monkeypatch.setattr("pelis.claves.Tmdb", tmdb)
    return omdb, tmdb


def test_guardar_claves_validas_las_aplica_en_caliente_y_las_recuerda(puente, monkeypatch):
    validar_con(monkeypatch)
    puente.guardarClaves(" k1 ", "k2")
    r = esperar_claves(puente)

    assert r["guardado"] and not r["errores"]
    assert puente.claves() == {"omdb": "k1", "tmdb": "k2"}
    reabierto = Puente(Config(puente.config.app_dir, puente.config.biblioteca, "", "", [], "", ""), volumenes=lambda: [])
    esperar_importacion(reabierto)
    assert reabierto.claves() == {"omdb": "k1", "tmdb": "k2"}
    reabierto.conn.close()


def test_una_clave_invalida_no_guarda_ninguna(puente, monkeypatch):
    validar_con(monkeypatch, tmdb=Responde(False))
    puente.guardarClaves("k1", "k2")
    r = esperar_claves(puente)

    assert not r["guardado"] and r["errores"] == {"tmdb": "La clave no es válida."}
    assert puente.claves() == {"omdb": "", "tmdb": ""}


def test_sin_red_guarda_igual_y_avisa(puente, monkeypatch):
    validar_con(monkeypatch, omdb=SinRed())
    puente.guardarClaves("k1", "")
    r = esperar_claves(puente)

    assert r["guardado"] and r["sinVerificar"]
    assert puente.claves()["omdb"] == "k1"


def test_solo_se_validan_las_claves_que_cambiaron(puente, monkeypatch):
    validar_con(monkeypatch)
    puente.guardarClaves("k1", "k2")
    esperar_claves(puente)
    validar_con(monkeypatch, Responde(False), Responde(False))  # si se consultara alguna, fallaría

    puente.guardarClaves("k1", "k2")
    assert esperar_claves(puente)["guardado"]


def test_vaciar_la_clave_de_omdb_se_guarda_y_avisa(puente, monkeypatch):
    validar_con(monkeypatch)
    puente.guardarClaves("k1", "")
    esperar_claves(puente)

    puente.guardarClaves("", "")
    r = esperar_claves(puente)

    assert r["guardado"] and r["omdbVacia"]
    assert puente.claves()["omdb"] == ""


def test_la_clave_guardada_en_la_app_gana_incluso_vacia_sobre_la_del_toml(tmp_path):
    QCoreApplication.instance() or QCoreApplication([])
    biblioteca = tmp_path / "Peliculas"
    biblioteca.mkdir()
    (tmp_path / "preferencias.ini").write_text("[claves]\nomdb=\n")
    p = Puente(Config(tmp_path, biblioteca, "del-toml", "tmdb-del-toml", [], "", ""), volumenes=lambda: [])
    esperar_importacion(p)

    assert p.claves() == {"omdb": "", "tmdb": "tmdb-del-toml"}
    p.conn.close()


def test_guardar_una_clave_de_omdb_nueva_informa_cuantas_pendientes_hay(puente, monkeypatch):
    validar_con(monkeypatch)
    pelicula(puente, "Alien", "Alien.mp4")
    db.marcar_pendiente(puente.conn, 1)
    puente.conn.commit()

    puente.guardarClaves("k1", "")

    assert esperar_claves(puente)["pendientes"] == 1


def test_solo_la_clave_de_tmdb_nueva_no_ofrece_buscar_pendientes(puente, monkeypatch):
    validar_con(monkeypatch)
    pelicula(puente, "Alien", "Alien.mp4")
    db.marcar_pendiente(puente.conn, 1)
    puente.conn.commit()

    puente.guardarClaves("", "k2")

    assert esperar_claves(puente)["pendientes"] == 0


def test_vaciar_una_clave_no_la_valida(puente, monkeypatch):
    validar_con(monkeypatch)
    puente.guardarClaves("k1", "")
    esperar_claves(puente)
    omdb, _ = validar_con(monkeypatch, omdb=Responde(False))

    puente.guardarClaves("", "")
    r = esperar_claves(puente)

    assert r["guardado"] and not r["errores"]
    assert omdb.claves == []


def test_guardar_dos_veces_seguidas_valida_una_sola_vez(puente, monkeypatch):
    omdb, _ = validar_con(monkeypatch)

    puente.guardarClaves("k1", "")
    puente.guardarClaves("otra", "")
    esperar_claves(puente)

    assert omdb.claves == ["k1"]
    assert puente.claves()["omdb"] == "k1"


def test_imdb_id_de_un_texto(puente):
    assert puente.imdbIdDe("https://www.imdb.com/title/tt0078748/?ref_=x") == "tt0078748"
    assert puente.imdbIdDe("TT0078748") == "tt0078748"
    assert puente.imdbIdDe("Alien 1979") == ""


def test_sin_biblioteca_el_catalogo_queda_vacio(tmp_path):
    biblioteca = tmp_path / "Peliculas"
    biblioteca.mkdir()
    p = Puente(Config(tmp_path, biblioteca, "", "", [], "", ""), volumenes=lambda: [])
    esperar_importacion(p)
    try:
        pelicula(p, "Alien")
        p._recargar_catalogo()
        assert p.catalogo.rowCount() == 1
        p.config.biblioteca = None
        p._recargar_catalogo()
        assert not p.hayBiblioteca and p.rutaBiblioteca == "" and p.catalogo.rowCount() == 0
    finally:
        p.conn.close()


def test_al_abrir_sin_biblioteca_no_se_importa_nada(tmp_path):
    p = Puente(Config(tmp_path, None, "", "", [], "", ""), volumenes=lambda: [])
    try:
        assert p._hilo is None
    finally:
        p.conn.close()


def test_una_biblioteca_que_no_esta_se_informa_con_su_ruta(tmp_path):
    p = Puente(Config(tmp_path, tmp_path / "Disco", "", "", [], "", ""), volumenes=lambda: [])
    try:
        assert not p.hayBiblioteca and p.rutaBiblioteca == str(tmp_path / "Disco")
    finally:
        p.conn.close()


def test_cambiar_biblioteca_guarda_la_eleccion_y_recarga_el_catalogo(puente, tmp_path):
    pelicula(puente, "Alien", "folder.jpg")
    puente._recargar_catalogo()
    anterior = puente.catalogo._filas[0]["poster"]
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    assert puente.cambiarBiblioteca(str(nueva))
    assert puente.config.biblioteca == nueva.resolve()
    assert puente._preferencias.value("biblioteca/ruta") == "Otra"  # portable: relativa a app/
    assert anterior and puente.catalogo._filas[0]["poster"] == url_poster(nueva, "Alien/folder.jpg") != anterior


def test_cambiar_biblioteca_cierra_la_recomendada(puente, tmp_path):
    pelicula(puente, "Alien")
    puente.recomendar()
    assert puente.recomendada
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    puente.cambiarBiblioteca(str(nueva))
    assert not puente.recomendada


def test_cambiar_biblioteca_avisa_a_la_interfaz(puente, tmp_path):
    avisos = []
    puente.bibliotecaChanged.connect(lambda: avisos.append(True))
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    puente.cambiarBiblioteca(str(nueva))
    assert avisos and puente.rutaBiblioteca == str(nueva.resolve())


def test_cambiar_biblioteca_acepta_una_url_de_archivo(puente, tmp_path):
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    assert puente.cambiarBiblioteca(nueva.as_uri())
    assert puente.config.biblioteca == nueva.resolve()


def test_cambiar_biblioteca_no_hace_nada_con_un_escaneo_en_curso(puente, tmp_path):
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    anterior = puente.config.biblioteca
    puente._iniciar_escaneo(sin_red=True)
    assert not puente.cambiarBiblioteca(str(nueva))
    assert puente.config.biblioteca == anterior
    esperar_importacion(puente)


def test_cambiar_biblioteca_rechaza_lo_que_no_es_una_carpeta(puente, tmp_path):
    assert not puente.cambiarBiblioteca(str(tmp_path / "no-existe"))


def test_el_aviso_solo_si_la_carpeta_nueva_no_tiene_ninguna_de_la_base(puente, tmp_path):
    nueva = tmp_path / "Otra"
    nueva.mkdir()
    assert not puente.cambiarBibliotecaPierdePeliculas(str(nueva))  # base vacía: primera apertura
    pelicula(puente, "Alien")
    pelicula(puente, "Aliens")
    assert puente.cambiarBibliotecaPierdePeliculas(str(nueva))
    (nueva / "Alien").mkdir()  # con una sola de las dos alcanza para no avisar
    assert not puente.cambiarBibliotecaPierdePeliculas(str(nueva))


@pytest.mark.parametrize("portable, esperado", [(False, ["instalador"]), (True, ["portable"])])
def test_una_app_instalada_baja_el_instalador_y_una_portable_el_paquete(tmp_path, monkeypatch, portable, esperado):
    QCoreApplication.instance() or QCoreApplication([])
    biblioteca = tmp_path / "Peliculas"
    biblioteca.mkdir()
    puente = Puente(Config(tmp_path, biblioteca, "", "", [], "", "", portable=portable))
    esperar_importacion(puente)
    usados = []
    monkeypatch.setattr(actualizacion, "en_build", lambda: True)
    monkeypatch.setattr(instalacion, "instalacion_actual", lambda: None)
    monkeypatch.setattr(actualizacion, "preparar", lambda inst, nueva, **_: usados.append("portable") or tmp_path)
    monkeypatch.setattr(instalador, "preparar_instalador", lambda nueva, **_: usados.append("instalador") or tmp_path)
    monkeypatch.setattr(actualizacion, "escribir_script", lambda *a: usados.append("script portable") or "script")
    monkeypatch.setattr(instalador, "escribir_script_instalador", lambda *a: usados.append("script instalador") or "script")
    monkeypatch.setattr(actualizacion, "lanzar", lambda script: None)
    puente._nueva = {"version": "0.2.0"}

    puente.actualizar()
    while puente._actualizando:
        QCoreApplication.processEvents()
    puente.reiniciarParaActualizar()

    assert usados == [esperado[0], "script " + esperado[0]]
    puente.conn.close()


def test_hay_actualizacion_se_marca_con_el_resultado_de_la_busqueda(puente):
    avisos = []
    puente.hayActualizacionChanged.connect(lambda: avisos.append(puente.hayActualizacion))
    assert puente.hayActualizacion is False
    puente._actualizacion_lista({"nueva": {"version": "9.9.9"}})
    puente._actualizacion_lista({"alDia": True, "silencioso": True})
    assert avisos == [True, False]


def test_el_chequeo_silencioso_no_pisa_el_estado_buscando(puente):
    puente._buscando_actualizacion = True
    puente._actualizacion_lista({"alDia": True, "silencioso": True})
    assert puente.buscandoActualizacion is True


def sin_duracion(puente, nombre):
    return db.insertar_pelicula(puente.conn, nombre, None, nombre, f"{nombre}/{nombre}.mp4")


def medidor_falso(puente, monkeypatch, fallan=()):
    """Reemplaza la medición real (necesita el reproductor de Qt) y devuelve los videos que se pidieron medir."""
    pedidos = []

    def medir(fuente, local, video_path, terminada=None):
        pedidos.append(video_path)
        ok = video_path not in fallan
        if ok:
            db.guardar_duracion(fuente.conn, local, 100 * 60_000)
        terminada(ok)

    monkeypatch.setattr(puente, "_medir_duracion", medir)
    return pedidos


def test_mide_solo_las_peliculas_sin_duracion(puente, monkeypatch):
    pelicula(puente, "Medida")
    sin_duracion(puente, "Alien")
    sin_duracion(puente, "Brazil")
    pedidos = medidor_falso(puente, monkeypatch)
    puente.medirPendientes()
    assert sorted(pedidos) == ["Alien/Alien.mp4", "Brazil/Brazil.mp4"]


def test_no_reintenta_las_que_no_se_pudieron_medir(puente, monkeypatch):
    sin_duracion(puente, "Alien")
    sin_duracion(puente, "Rota")
    pedidos = medidor_falso(puente, monkeypatch, fallan={"Rota/Rota.mp4"})
    puente.medirPendientes()
    puente.medirPendientes()
    assert sorted(pedidos) == ["Alien/Alien.mp4", "Rota/Rota.mp4"]


def test_al_terminar_la_tanda_el_filtro_ofrece_la_duracion_medida(puente, monkeypatch):
    sin_duracion(puente, "Alien")
    pelicula(puente, "Corta")
    puente._recargar_catalogo()
    assert [d["clave"] for d in puente.catalogo.duraciones] == ["1"]
    medidor_falso(puente, monkeypatch)
    puente.medirPendientes()
    assert [d["clave"] for d in puente.catalogo.duraciones] == ["1", "2"]


def test_el_detalle_muestra_hong_kong_sar_china_como_hong_kong(puente):
    p = pelicula(puente, "In the Mood for Love")
    puente.conn.execute("UPDATE peliculas SET pais = 'Hong Kong SAR China' WHERE id = ?", (p,))
    assert puente.pelicula(p)["pais"] == "Hong Kong"
