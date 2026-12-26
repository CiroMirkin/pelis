import time
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QCoreApplication, QSettings, QUrl
from PySide6.QtGui import QColor, QImage

from pelis.features.reproduccion import capturas
from pelis.shared import db
from pelis.shared.config import Config
from pelis.features.discos.fuente import Fuente
from pelis.features.discos.ids_globales import separar
from pelis.features.reproduccion.reproduccion import Reproduccion

UNA_HORA = 3_600_000


class CuadroFalso:
    def isValid(self):
        return True

    def toImage(self):
        imagen = QImage(4, 4, QImage.Format_RGB32)
        imagen.fill(QColor("red"))
        return imagen


class SinkFalso:
    def videoFrame(self):
        return CuadroFalso()


@pytest.fixture
def app():
    return QCoreApplication.instance() or QCoreApplication([])


@pytest.fixture
def entorno(tmp_path, app):
    biblioteca = tmp_path / "Peliculas"
    carpeta = biblioteca / "Alien"
    carpeta.mkdir(parents=True)
    (carpeta / "Alien.mp4").touch()
    conn = db.conectar(":memory:")
    pelicula_id = db.insertar_pelicula(conn, "Alien", 1979, "Alien", "Alien/Alien.mp4")
    config = Config(tmp_path, biblioteca, "", "", [], "es", "es")
    fuente = Fuente(0, "", tmp_path, biblioteca, conn)
    ruta_preferencias = tmp_path / "preferencias.ini"

    def crear(escribible=True, preferencias=None, fuente_=None):
        f = fuente_ or Fuente(0, "", tmp_path, biblioteca, conn, escribible)
        prefs = preferencias if preferencias is not None else QSettings(str(ruta_preferencias), QSettings.IniFormat)
        return Reproduccion(config, prefs, lambda id_ui: (f, separar(id_ui)[1])), f, prefs

    yield SimpleNamespace(crear=crear, conn=conn, pid=pelicula_id, fuente=fuente, config=config,
                          biblioteca=biblioteca, carpeta=carpeta, tmp_path=tmp_path,
                          ruta_preferencias=ruta_preferencias)
    conn.close()


def esperar(condicion, segundos=5):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        QCoreApplication.processEvents()
        if condicion():
            return
        time.sleep(0.005)
    raise AssertionError("la condición no se cumplió a tiempo")


def test_abrir_devuelve_url_titulo_y_externos(entorno):
    (entorno.carpeta / "Alien.srt").write_text("")
    (entorno.carpeta / "Extras.srt").write_text("")
    r, fuente, _ = entorno.crear()

    info = r.abrir(entorno.pid, -1)

    video = entorno.carpeta / "Alien.mp4"
    assert info == {
        "url": QUrl.fromLocalFile(str(video)).toString(),
        "titulo": "Alien",
        "externos": ["Alien.srt", "Extras.srt"],
        "soloLectura": False,
    }
    assert r.enCurso is True
    assert r.fuente is fuente


def test_una_visita_arranca_pausada_en_la_posicion_pedida_y_no_toca_progreso_ni_vista(entorno):
    db.guardar_progreso(entorno.conn, entorno.pid, 600_000)
    r, _, _ = entorno.crear()
    empezo, vista = [], []
    r.empezo.connect(empezo.append)
    r.vista.connect(lambda: vista.append(True))
    r.abrir(entorno.pid, 1_200_000)

    assert r.reproduccionCargo(UNA_HORA) == {"desde": 1_200_000, "pausada": True}
    assert r.reproduccionCargo(UNA_HORA) == {}
    r.reproduccionPauso(1_500_000)
    r.reproduccionTermino()
    r.reproduccionReanudo()
    r.reproduccionSalio(2_000_000)

    assert empezo == []
    assert vista == []
    assert db.pelicula(entorno.conn, entorno.pid)["progreso_ms"] == 600_000
    assert db.pelicula(entorno.conn, entorno.pid)["watched"] == 0


def test_pausar_despues_de_tres_minutos_emite_empezo(entorno):
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(UNA_HORA)
    empezo = []
    r.empezo.connect(empezo.append)

    r.reproduccionPauso(179_999)
    assert empezo == []
    r.reproduccionPauso(180_000)

    assert empezo == [entorno.pid]
    assert db.pelicula(entorno.conn, entorno.pid)["progreso_ms"] == 180_000


def test_terminar_emite_vista_y_marca_la_pelicula(entorno):
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(UNA_HORA)
    empezo, vista = [], []
    r.empezo.connect(empezo.append)
    r.vista.connect(lambda: vista.append(True))

    r.reproduccionTermino()

    assert empezo == [entorno.pid]
    assert vista == [True]
    assert db.pelicula(entorno.conn, entorno.pid)["progreso_ms"] == 0
    assert db.pelicula(entorno.conn, entorno.pid)["watched"] == 1


def test_salir_emite_salio_y_guarda_el_progreso(entorno):
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(UNA_HORA)
    empezo, salio = [], []
    r.empezo.connect(empezo.append)
    r.salio.connect(lambda: salio.append(True))

    r.reproduccionSalio(300_000)
    assert empezo == [entorno.pid]
    assert salio == []
    assert db.pelicula(entorno.conn, entorno.pid)["progreso_ms"] == 300_000

    r.salioDelReproductor()

    assert salio == [True]
    assert r.enCurso is False
    assert r.fuente is None


def test_cargar_un_externo_ilegible_devuelve_el_error_y_deja_la_linea_vacia(entorno):
    (entorno.carpeta / "Alien.srt").write_text("1\n00:00:01,000 --> 00:00:02,000\nHola\n")
    (entorno.carpeta / "Malo.srt").write_bytes(b"\x81\x8d\x8f\x90\x9d")
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    cambios = []
    r.externoChanged.connect(lambda: cambios.append(True))

    assert r.cargarExterno(0) == ""
    assert r.textoEn(1_500) == "Hola"
    error = r.cargarExterno(1)

    assert error.startswith("No se pudo leer Malo.srt: ")
    assert r.textoEn(1_500) == ""
    assert len(cambios) == 2


def test_volumen_y_estilo_de_subtitulos_se_recuerdan_entre_instancias(entorno):
    r, _, _ = entorno.crear()
    volumen, estilo = [], []
    r.volumenChanged.connect(lambda: volumen.append((r.volumen, r.silenciado)))
    r.estiloSubsChanged.connect(lambda: estilo.append((r.subsTamano, r.subsColor)))

    assert (r.volumen, r.silenciado, r.subsTamano, r.subsColor) == (1.0, False, 1.0, "#ffffff")
    r.volumen = 0.4
    r.silenciado = True
    r.subsTamano = 1.25
    r.subsColor = "#ffe14d"

    assert volumen == [(0.4, False), (0.4, True)]
    assert estilo == [(1.25, "#ffffff"), (1.25, "#ffe14d")]
    otra, _, _ = entorno.crear(preferencias=QSettings(str(entorno.ruta_preferencias), QSettings.IniFormat))
    assert (otra.volumen, otra.silenciado, otra.subsTamano, otra.subsColor) == (0.4, True, 1.25, "#ffe14d")


def test_en_solo_lectura_no_se_captura_ni_se_guarda_nada(entorno):
    r, _, _ = entorno.crear(escribible=False)
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(10 * 60_000)
    capturas_avisadas, empezo, vista = [], [], []
    r.capturaGuardada.connect(capturas_avisadas.append)
    r.empezo.connect(empezo.append)
    r.vista.connect(lambda: vista.append(True))

    r.reproduccionPauso(600_000)
    r.reproduccionTermino()
    r.capturar(SinkFalso(), 5000)

    assert capturas_avisadas == [False]
    assert empezo == [] and vista == []
    assert not (entorno.carpeta / "capturas").exists()
    fila = db.pelicula(entorno.conn, entorno.pid)
    assert fila["progreso_ms"] == 0
    assert fila["duracion_ms"] is None
    assert fila["watched"] == 0


def test_una_captura_valida_se_escribe_y_avisa(entorno):
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(UNA_HORA)
    resultados = []
    r.capturaGuardada.connect(resultados.append)

    r.capturar(SinkFalso(), 5000)

    esperar(lambda: bool(resultados))
    assert resultados == [True]
    assert len(capturas.listar(entorno.carpeta)) == 1


def test_dejar_de_escribir_corta_el_guardado_de_progreso(entorno):
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)
    r.reproduccionCargo(10 * 60_000)
    empezo = []
    r.empezo.connect(empezo.append)

    r.dejarDeEscribir()
    r.reproduccionPauso(600_000)
    r.reproduccionSalio(600_000)

    assert empezo == []
    assert db.pelicula(entorno.conn, entorno.pid)["progreso_ms"] == 0


def test_eleccion_inicial_prefiere_el_idioma_configurado(entorno):
    (entorno.carpeta / "Alien.es.srt").write_text("1\n00:00:01,000 --> 00:00:02,000\nHola\n")
    r, _, _ = entorno.crear()
    r.abrir(entorno.pid, -1)

    assert r.eleccionInicial([{"idioma": "en"}, {"idioma": "es"}], []) == {
        "audio": 1, "subTipo": "externo", "subIndice": 0,
    }
    assert r.idiomaDe("Alien.es") == "es"
    assert r.idiomaDe("Alien") == ""
