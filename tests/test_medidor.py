import pytest
from PySide6.QtCore import QCoreApplication

from pelis.features.reproduccion.medidor import Medidor
from pelis.features.discos.fuente import Fuente
from pelis.shared import db

CIEN_MINUTOS = 100 * 60_000


@pytest.fixture
def fuente(tmp_path):
    QCoreApplication.instance() or QCoreApplication([])
    conn = db.conectar(":memory:")
    yield Fuente(0, "", tmp_path, tmp_path, conn)
    conn.close()


def sin_duracion(fuente, nombre):
    return db.insertar_pelicula(fuente.conn, nombre, None, nombre, f"{nombre}/{nombre}.mp4")


def medidor(ilegibles=()):
    """Un Medidor que no abre los videos y la lista de los que se pidieron medir."""
    pedidos = []

    def cargar(ruta, listo):
        pedidos.append(ruta.name)
        listo(0 if ruta.name in ilegibles else CIEN_MINUTOS)

    return Medidor(cargar), pedidos


def test_mide_solo_las_peliculas_sin_duracion(fuente):
    db.guardar_duracion(fuente.conn, sin_duracion(fuente, "Medida"), 1000)
    sin_duracion(fuente, "Alien")
    sin_duracion(fuente, "Brazil")
    m, pedidos = medidor()
    m.medir_pendientes([fuente])
    assert sorted(pedidos) == ["Alien.mp4", "Brazil.mp4"]


def test_no_reintenta_las_que_no_se_pudieron_medir(fuente):
    sin_duracion(fuente, "Alien")
    sin_duracion(fuente, "Rota")
    m, pedidos = medidor(ilegibles={"Rota.mp4"})
    m.medir_pendientes([fuente])
    m.medir_pendientes([fuente])
    assert sorted(pedidos) == ["Alien.mp4", "Rota.mp4"]


def test_guarda_la_duracion_y_avisa_cada_pelicula_y_una_vez_el_final_de_la_tanda(fuente):
    ids = {sin_duracion(fuente, "Alien"), sin_duracion(fuente, "Brazil")}
    m, _ = medidor()
    medidas, finales = [], []
    m.medida.connect(lambda i, ms: medidas.append((i, ms)))
    m.tandaTerminada.connect(lambda: finales.append(True))
    m.medir_pendientes([fuente])
    assert set(medidas) == {(i, CIEN_MINUTOS) for i in ids}
    assert finales == [True]
    assert all(db.pelicula(fuente.conn, i)["duracion_ms"] == CIEN_MINUTOS for i in ids)


def test_si_no_se_midio_ninguna_no_avisa_el_final(fuente):
    sin_duracion(fuente, "Rota")
    m, _ = medidor(ilegibles={"Rota.mp4"})
    finales = []
    m.tandaTerminada.connect(lambda: finales.append(True))
    m.medir_pendientes([fuente])
    assert not finales


def test_en_solo_lectura_no_mide(fuente):
    local = sin_duracion(fuente, "Alien")
    fuente.escribible = False
    m, pedidos = medidor()
    m.medir_pendientes([fuente])
    m.medir(fuente, local, "Alien/Alien.mp4")
    assert not pedidos and not db.pelicula(fuente.conn, local)["duracion_ms"]
