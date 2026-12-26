import sqlite3
import sys

import pytest
from PySide6.QtCore import QCoreApplication, QTimer

from discos_de_prueba import crear_disco, en_solo_lectura

from pelis.features.discos import separar
from pelis.puente import Puente
from pelis.shared import db
from pelis.shared.config import Config


class Volumenes:
    """Lo que ve el sondeo: se le suman y se le sacan discos como si se enchufaran."""

    def __init__(self):
        self.montados = []

    def __call__(self):
        return list(self.montados)


@pytest.fixture
def volumenes():
    return Volumenes()


@pytest.fixture
def puente(tmp_path, volumenes):
    QCoreApplication.instance() or QCoreApplication([])
    (tmp_path / "compu" / "app").mkdir(parents=True)
    biblioteca = tmp_path / "compu" / "Peliculas"
    biblioteca.mkdir(parents=True)
    p = Puente(Config(tmp_path / "compu" / "app", biblioteca, "", "", [], "", ""), volumenes=volumenes)
    while p._hilo is not None:  # la importación al abrir bloquea las acciones que escriben portadas
        QCoreApplication.processEvents()
    yield p
    p.cerrar()


def titulos(puente):
    return [f["titulo"] for f in puente.catalogo._filas]


def tarjeta_de(puente, titulo):
    return next(f for f in puente.catalogo._filas if f["titulo"] == titulo)


def test_un_disco_con_app_entra_al_catalogo_y_al_sacarlo_desaparece(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    t = tarjeta_de(puente, "Alien")
    assert "disco" not in t
    assert puente.pelicula(t["peliculaId"])["disco"] == "Disco"
    assert separar(t["peliculaId"])[0] == 1
    assert puente.hayDiscos

    volumenes.montados = []
    puente._sondear()
    assert titulos(puente) == []
    assert not puente.hayDiscos


def test_la_db_de_la_compu_no_guarda_nada_de_un_disco(puente, volumenes, tmp_path):
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    puente._sondear()
    assert puente.conn.execute("SELECT count(*) FROM peliculas").fetchone()[0] == 0


def test_las_ediciones_de_una_peli_del_disco_van_a_la_db_del_disco(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    pid = tarjeta_de(puente, "Alien")["peliculaId"]
    puente.marcarVista(pid, True)
    assert tarjeta_de(puente, "Alien")["vista"]
    assert puente.pelicula(pid)["disco"] == "Disco"
    puente._discos.cerrar()
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    assert conn.execute("SELECT watched FROM peliculas").fetchone()[0] == 1
    conn.close()


def test_peli_repetida_en_compu_y_disco_da_dos_tarjetas(puente, volumenes, tmp_path):
    carpeta = puente.config.biblioteca / "Alien"
    carpeta.mkdir()
    db.insertar_pelicula(puente.conn, "Alien", 1979, "Alien", "Alien/Alien.mp4")
    puente.conn.commit()
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    puente._sondear()
    assert sorted(separar(f["peliculaId"])[0] for f in puente.catalogo._filas) == [0, 1]


def test_esquema_distinto_es_solo_lectura_y_avisa_una_vez(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    en_solo_lectura(disco)
    avisos = []
    puente.avisoDisco.connect(avisos.append)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    puente._sondear()
    pid = tarjeta_de(puente, "Alien")["peliculaId"]
    assert puente.pelicula(pid)["soloLectura"]
    puente.marcarVista(pid, True)
    assert not tarjeta_de(puente, "Alien")["vista"]
    assert puente.edicion.guardarEdicion(pid, {}).startswith("Este disco está en solo lectura")
    assert len(avisos) == 1 and "solo lectura" in avisos[0]


def test_funciona_sin_biblioteca_en_la_compu(tmp_path, volumenes):
    QCoreApplication.instance() or QCoreApplication([])
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    (tmp_path / "compu").mkdir()
    p = Puente(Config(tmp_path / "compu", None, "", "", [], "", ""), volumenes=volumenes)
    try:
        assert not p.hayBiblioteca and p.hayDiscos
        assert titulos(p) == ["Alien"]
    finally:
        p.cerrar()


def test_ocultar_un_disco_lo_saca_y_mostrarlo_lo_devuelve(puente, volumenes, tmp_path):
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    puente._sondear()
    clave = puente.discos()[0]["id"]
    puente.ocultarDisco(clave, True)
    assert titulos(puente) == [] and puente.discos()[0]["oculto"]
    puente.ocultarDisco(clave, False)
    assert titulos(puente) == ["Alien"]


def test_agregar_un_disco_a_mano_suma_sus_pelis_y_quitarlo_las_saca(puente, tmp_path):
    assert puente.agregarDisco(crear_disco(tmp_path).as_uri()) == ""
    assert titulos(puente) == ["Alien"]
    puente.quitarDisco(puente.discos()[0]["id"])
    assert titulos(puente) == []


def test_la_recomendada_puede_ser_de_un_disco_y_se_cierra_al_sacarlo(puente, volumenes, tmp_path):
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    puente._sondear()
    puente.recomendar()
    assert puente.recomendada["titulo"] == "Alien"
    volumenes.montados = []
    puente._sondear()
    assert puente.recomendada == {}


def test_la_filmografia_incluye_las_pelis_del_disco(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    conn.execute("INSERT INTO personas (nombre) VALUES ('Ridley Scott')")
    conn.execute("INSERT INTO pelicula_personas VALUES (1, 1, 'director')")
    conn.commit()
    conn.close()
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    peliculas = puente.peliculasDe("Ridley Scott")
    assert [p["titulo"] for p in peliculas] == ["Alien"]
    assert "disco" not in peliculas[0]
    assert puente.pelicula(peliculas[0]["peliculaId"])["disco"] == "Disco"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows no deja renombrar una db abierta, que es como se simula sacar el disco")

def test_avisa_si_se_saca_el_disco_en_plena_reproduccion_y_no_guarda_el_progreso(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    pid = tarjeta_de(puente, "Alien")["peliculaId"]
    puente.reproduccion.abrir(pid, -1)
    puente.reproduccion.reproduccionCargo(10 * 60 * 1000)
    avisos = []
    puente.discoSacado.connect(avisos.append)

    volumenes.montados = []
    (disco / "app" / "pelis.db").rename(disco / "app" / "movida.db")
    puente._sondear()
    puente._sondear()
    assert avisos == ["Disco"]
    puente.reproduccion.reproduccionSalio(10 * 60 * 1000)
    assert puente.hayDiscos  # durante la reproducción no se busca ni se cierra nada

    (disco / "app" / "movida.db").rename(disco / "app" / "pelis.db")
    puente.reproduccion.salioDelReproductor()
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    assert conn.execute("SELECT progreso_ms FROM peliculas").fetchone()[0] == 0
    conn.close()


def test_no_cambia_la_portada_de_una_peli_de_un_disco_en_solo_lectura(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path, archivos=("poster.jpg", "folder.jpg"))
    en_solo_lectura(disco)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    pid = tarjeta_de(puente, "Alien")["peliculaId"]
    assert not puente.siguientePortada(pid)


def test_rechaza_traer_datos_de_imdb_para_una_peli_de_un_disco_en_solo_lectura(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    en_solo_lectura(disco)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    pid = tarjeta_de(puente, "Alien")["peliculaId"]
    respuestas = []
    puente.edicion.imdbRespondio.connect(respuestas.append)
    puente.edicion.usarImdb(pid, "tt0078748")
    assert len(respuestas) == 1 and "solo lectura" in respuestas[0]["error"]


def test_no_mide_la_duracion_de_una_peli_de_un_disco_en_solo_lectura(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path, con_duracion=False)
    en_solo_lectura(disco)
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    pedidos = []
    puente._medidor._cargar = lambda ruta, listo: pedidos.append(ruta)
    puente.pelicula(tarjeta_de(puente, "Alien")["peliculaId"])
    assert not pedidos


def test_ordena_juntas_las_pelis_de_la_compu_y_del_disco_con_las_vistas_al_final(puente, volumenes, tmp_path):
    db.insertar_pelicula(puente.conn, "Zeta", 1990, "Zeta", "Zeta/Zeta.mp4")
    puente.conn.commit()
    disco = crear_disco(tmp_path, peliculas=("Alfa", "Mono"))
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    conn.execute("UPDATE peliculas SET watched = 1 WHERE titulo = 'Mono'")
    conn.commit()
    conn.close()
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    assert titulos(puente) == ["Alfa", "Zeta", "Mono"]


def test_ordena_por_anio_la_filmografia_de_la_compu_y_del_disco(puente, volumenes, tmp_path):
    disco = crear_disco(tmp_path)
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    conn.execute("INSERT INTO personas (nombre) VALUES ('Ridley Scott')")
    conn.execute("INSERT INTO pelicula_personas VALUES (1, 1, 'director')")
    conn.commit()
    conn.close()
    zeta = db.insertar_pelicula(puente.conn, "Zeta", 1990, "Zeta", "Zeta/Zeta.mp4")
    puente.conn.execute("INSERT INTO personas (nombre) VALUES ('Ridley Scott')")
    puente.conn.execute("INSERT INTO pelicula_personas VALUES (?, 1, 'director')", (zeta,))
    puente.conn.commit()
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    assert [p["titulo"] for p in puente.peliculasDe("Ridley Scott")] == ["Alien", "Zeta"]


def test_diez_segundos_despues_de_salir_del_reproductor_busca_los_discos_de_nuevo(puente, volumenes, tmp_path, monkeypatch):
    class TimerFalso(QTimer):
        llamadas = []

        @staticmethod
        def singleShot(ms, funcion):
            TimerFalso.llamadas.append((ms, funcion))

    monkeypatch.setattr("pelis.puente.QTimer", TimerFalso)
    volumenes.montados = [(crear_disco(tmp_path), "Disco")]
    puente._sondear()
    puente.reproduccion.abrir(tarjeta_de(puente, "Alien")["peliculaId"], -1)
    volumenes.montados = []
    puente.reproduccion.salioDelReproductor()
    ms, buscar = TimerFalso.llamadas[0]
    assert ms == 10_000
    assert puente.hayDiscos
    buscar()
    assert not puente.hayDiscos


def test_un_disco_que_no_se_puede_leer_no_rompe_el_catalogo_de_la_compu(puente, volumenes, tmp_path):
    db.insertar_pelicula(puente.conn, "Zeta", 1990, "Zeta", "Zeta/Zeta.mp4")
    puente.conn.commit()
    disco = crear_disco(tmp_path)
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    conn.execute("ALTER TABLE posters RENAME TO posters_vieja")
    conn.commit()
    conn.close()
    volumenes.montados = [(disco, "Disco")]
    puente._sondear()
    assert titulos(puente) == ["Zeta"]
