import time
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QCoreApplication

from pelis.features.metadatos.editor import Editor
from pelis.features.discos.fuente import Fuente
from pelis.shared import db
from pelis.shared.config import Config
from pelis.shared.errores import ErrorRed

ALIEN = {"imdbID": "tt0078748", "Title": "Alien", "Year": "1979", "Plot": "En el espacio.", "Country": "UK, USA",
         "Director": "Ridley Scott", "Actors": "Sigourney Weaver", "Genre": "Horror", "Poster": "N/A"}


class OmdbFalso:
    def __init__(self, error=None):
        self.error = error

    def por_id(self, imdb_id):
        if self.error:
            raise self.error
        return ALIEN if imdb_id == ALIEN["imdbID"] else None

    def buscar(self, titulo, anio=None):
        return [{"imdbID": ALIEN["imdbID"], "Title": titulo, "Year": "1979", "Poster": "N/A"}]


@pytest.fixture
def entorno(tmp_path):
    QCoreApplication.instance() or QCoreApplication([])
    (tmp_path / "Alien").mkdir()
    conn = db.conectar(":memory:")
    pid = db.insertar_pelicula(conn, "Alien", None, "Alien", "Alien/Alien.mp4")
    fuente = Fuente(0, "", tmp_path, tmp_path, conn)

    def crear(clave="k", omdb=None):
        editor = Editor(Config(tmp_path, tmp_path, clave, "", [], "", ""), lambda id_ui: (fuente, id_ui),
                        crear_omdb=lambda _: omdb or OmdbFalso())
        avisos = SimpleNamespace(respuestas=[], guardo=[], aplico=[])
        editor.imdbRespondio.connect(avisos.respuestas.append)
        editor.guardo.connect(lambda: avisos.guardo.append(True))
        editor.aplico.connect(lambda: avisos.aplico.append(True))
        return editor, avisos

    yield SimpleNamespace(crear=crear, conn=conn, pid=pid, fuente=fuente)
    conn.close()


def respuesta(avisos):
    limite = time.monotonic() + 5
    while not avisos.respuestas:
        assert time.monotonic() < limite, "la consulta no respondió"
        QCoreApplication.processEvents()
    return avisos.respuestas[0]


def test_buscar_por_titulo_lista_candidatos_sin_tocar_la_pelicula(entorno):
    editor, avisos = entorno.crear()
    editor.buscarEnImdb(entorno.pid, "Alien 1979")
    assert [c["imdbId"] for c in respuesta(avisos)["candidatos"]] == ["tt0078748"]
    assert db.pelicula(entorno.conn, entorno.pid)["omdb_id"] is None
    assert not avisos.aplico


def test_buscar_con_un_link_de_imdb_aplica_esa_pelicula(entorno):
    editor, avisos = entorno.crear()
    editor.buscarEnImdb(entorno.pid, "https://www.imdb.com/title/tt0078748/")
    assert respuesta(avisos)["aplicado"]
    p = db.pelicula(entorno.conn, entorno.pid)
    assert p["omdb_id"] == "tt0078748" and p["year"] == 1979 and p["director"] == ["Ridley Scott"]
    assert avisos.aplico == [True]


@pytest.mark.parametrize("omdb, imdb_id, esperado", [
    (OmdbFalso(), "tt9999999", "no tiene una película con el ID"),
    (OmdbFalso(ErrorRed("sin red")), "tt0078748", "No se pudo consultar IMDb"),
])
def test_si_la_consulta_falla_responde_el_error_y_se_puede_volver_a_consultar(entorno, omdb, imdb_id, esperado):
    editor, avisos = entorno.crear(omdb=omdb)
    editor.usarImdb(entorno.pid, imdb_id)
    assert editor.consultandoImdb
    assert esperado in respuesta(avisos)["error"]
    assert not editor.consultandoImdb and not avisos.aplico


def test_sin_clave_de_omdb_avisa_y_no_consulta(entorno):
    editor, avisos = entorno.crear(clave="")
    editor.usarImdb(entorno.pid, "tt0078748")
    assert avisos.respuestas == [{"error": "Falta la clave de OMDb."}]


def test_guardar_el_formulario_avisa_solo_si_los_datos_son_validos(entorno):
    editor, avisos = entorno.crear()
    assert "título" in editor.guardarEdicion(entorno.pid, {"titulo": " "})
    assert not avisos.guardo
    assert editor.guardarEdicion(entorno.pid, {"titulo": "Alien", "anio": "1979"}) == ""
    assert avisos.guardo == [True]
    assert editor.datosEdicion(entorno.pid)["anio"] == "1979"


def test_en_solo_lectura_no_guarda(entorno):
    entorno.fuente.escribible = False
    editor, avisos = entorno.crear()
    assert "solo lectura" in editor.guardarEdicion(entorno.pid, {"titulo": "Otra"})
    assert db.pelicula(entorno.conn, entorno.pid)["titulo"] == "Alien" and not avisos.guardo


def test_imdb_id_de_un_texto(entorno):
    editor, _ = entorno.crear()
    assert editor.imdbIdDe("https://www.imdb.com/title/tt0078748/?ref_=x") == "tt0078748"
    assert editor.imdbIdDe("Alien 1979") == ""
