import threading
import time

import pytest
from PySide6.QtCore import QCoreApplication

from pelis.features.actualizacion import descarga
from pelis.features.actualizacion.actualizador import Actualizador
from pelis.shared.config import Config
from pelis.shared.errores import ErrorRed


@pytest.fixture
def app():
    return QCoreApplication.instance() or QCoreApplication([])


def esperar(condicion, segundos=5):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        QCoreApplication.processEvents()
        if condicion():
            return
        time.sleep(0.005)
    raise AssertionError("la condición no se cumplió a tiempo")


def actualizador(tmp_path, portable=True, **kwargs):
    config = Config(tmp_path, None, "", "", [], "", "", portable=portable)
    return Actualizador(config, **kwargs)


def test_el_chequeo_silencioso_marca_hay_actualizacion_sin_responder(app, tmp_path):
    a = actualizador(tmp_path, buscar=lambda **_: {"version": "9.9.9"}, en_build=lambda: True)
    respuestas, avisos = [], []
    a.actualizacionRespondio.connect(respuestas.append)
    a.hayActualizacionChanged.connect(lambda: avisos.append(a.hayActualizacion))

    assert a.hayActualizacion is False
    a.buscarActualizacionAlAbrir()
    esperar(lambda: a.hayActualizacion)

    assert avisos == [True]
    assert respuestas == []
    assert a.buscandoActualizacion is False


def test_el_chequeo_silencioso_sin_red_no_avisa_error(app, tmp_path):
    termino = threading.Event()

    def buscar(**_):
        try:
            raise ErrorRed("sin red")
        finally:
            termino.set()

    a = actualizador(tmp_path, buscar=buscar, en_build=lambda: True)
    respuestas = []
    a.actualizacionRespondio.connect(respuestas.append)
    a.buscarActualizacionAlAbrir()
    assert termino.wait(5)
    esperar(lambda: not a.buscandoActualizacion)
    QCoreApplication.processEvents()
    assert respuestas == []
    assert a.hayActualizacion is False


def test_el_chequeo_silencioso_no_corta_una_busqueda_manual(app, tmp_path):
    inicio_silencioso, seguir_silencioso = threading.Event(), threading.Event()
    inicio_manual, seguir_manual = threading.Event(), threading.Event()
    llamadas = []

    def buscar(**_):
        llamadas.append(True)
        if len(llamadas) == 1:
            inicio_silencioso.set()
            seguir_silencioso.wait(5)
            return {"version": "9.9.9"}
        inicio_manual.set()
        seguir_manual.wait(5)
        return {"version": "9.9.9"}

    a = actualizador(tmp_path, buscar=buscar, en_build=lambda: True)
    respuestas = []
    a.actualizacionRespondio.connect(respuestas.append)

    a.buscarActualizacionAlAbrir()
    assert inicio_silencioso.wait(5)
    a.buscarActualizacion()
    assert a.buscandoActualizacion is True
    assert inicio_manual.wait(5)
    seguir_silencioso.set()
    esperar(lambda: a.hayActualizacion)

    assert a.buscandoActualizacion is True
    assert respuestas == []

    seguir_manual.set()
    esperar(lambda: bool(respuestas))
    assert a.buscandoActualizacion is False
    assert respuestas == [{"nueva": {"version": "9.9.9"}}]


def test_un_error_de_red_responde_con_el_mensaje_de_conexion(app, tmp_path):
    def buscar(**_):
        raise ErrorRed("sin red")

    a = actualizador(tmp_path, buscar=buscar, en_build=lambda: True)
    respuestas = []
    a.actualizacionRespondio.connect(respuestas.append)
    a.buscarActualizacion()
    esperar(lambda: bool(respuestas))

    assert respuestas == [{"error": "No se pudo consultar GitHub. Revisá la conexión y probá de nuevo."}]
    assert a.buscandoActualizacion is False
    assert a.hayActualizacion is False


def test_con_prerelease_pide_las_rc_y_responde_al_dia(app, tmp_path):
    llamadas = []

    def buscar(prerelease=False):
        llamadas.append(prerelease)
        return None

    a = actualizador(tmp_path, buscar=buscar, prerelease=True, en_build=lambda: True)
    respuestas = []
    a.actualizacionRespondio.connect(respuestas.append)
    a.buscarActualizacion()
    esperar(lambda: bool(respuestas))

    assert llamadas == [True]
    assert respuestas == [{"alDia": True}]
    assert a.hayActualizacion is False


def test_fuera_de_un_build_no_hace_nada(app, tmp_path):
    llamadas = []
    a = actualizador(tmp_path,
                     buscar=lambda **_: llamadas.append("buscar"),
                     preparar=lambda *_, **__: llamadas.append("preparar"),
                     en_build=lambda: False)

    assert a.puedeActualizar is False
    a.buscarActualizacionAlAbrir()
    a.buscarActualizacion()
    a.actualizar()
    a.cancelarActualizacion()
    a.reiniciarParaActualizar()
    time.sleep(0.05)
    QCoreApplication.processEvents()

    assert llamadas == []
    assert a.buscandoActualizacion is False
    assert a.actualizando is False
    assert a.hayActualizacion is False


def test_cancelar_no_avisa_error(app, tmp_path):
    inicio = threading.Event()

    def preparar(inst, nueva, progreso=None, cancelado=None):
        inicio.set()
        while not cancelado():
            time.sleep(0.005)
        raise descarga.Cancelado()

    a = actualizador(tmp_path,
                     buscar=lambda **_: {"version": "0.2.0"},
                     preparar=preparar,
                     instalacion_actual=lambda: None,
                     lanzar=lambda *_: usados.append("lanzar"),
                     salir=lambda: usados.append("salir"),
                     en_build=lambda: True)
    terminadas, usados = [], []
    a.descargaTerminada.connect(terminadas.append)

    a.buscarActualizacion()
    esperar(lambda: a.hayActualizacion)
    a.actualizar()
    assert a.actualizando is True
    assert inicio.wait(5)
    a.cancelarActualizacion()
    esperar(lambda: not a.actualizando)
    QCoreApplication.processEvents()

    assert terminadas == []
    assert a.hayActualizacion is True
    a.reiniciarParaActualizar()
    assert usados == []


def test_un_error_de_red_en_la_descarga_avisa_el_corte(app, tmp_path):
    def preparar(inst, nueva, progreso=None, cancelado=None):
        raise ErrorRed("sin red")

    a = actualizador(tmp_path,
                     buscar=lambda **_: {"version": "0.2.0"},
                     preparar=preparar,
                     instalacion_actual=lambda: None,
                     en_build=lambda: True)
    terminadas = []
    a.descargaTerminada.connect(terminadas.append)

    a.buscarActualizacion()
    esperar(lambda: a.hayActualizacion)
    a.actualizar()
    esperar(lambda: not a.actualizando and terminadas)

    assert terminadas == ["Se cortó la descarga. Revisá la conexión y probá de nuevo."]
    assert a.hayActualizacion is True


@pytest.mark.parametrize("portable, esperado", [(False, "instalador"), (True, "portable")])
def test_una_app_instalada_usa_el_instalador_y_una_portable_reemplaza_la_carpeta(app, tmp_path, portable, esperado):
    usados, progresos, terminadas, avisos_actualizando, salidas = [], [], [], [], []

    def preparar_portable(inst, nueva, progreso=None, cancelado=None):
        usados.append("portable")
        progreso(1.0)
        return tmp_path / "portable"

    def preparar_instalador(nueva, progreso=None, cancelado=None):
        usados.append("instalador")
        progreso(1.0)
        return tmp_path / "instalador"

    def escribir_portable(inst, nuevo, pid, args):
        usados.append("script portable")
        return "script"

    def escribir_instalador(nuevo, pid, args):
        usados.append("script instalador")
        return "script"

    a = actualizador(tmp_path,
                     portable=portable,
                     buscar=lambda **_: {"version": "0.2.0"},
                     preparar=preparar_portable,
                     preparar_instalador=preparar_instalador,
                     instalacion_actual=lambda: None,
                     escribir_script=escribir_portable,
                     escribir_script_instalador=escribir_instalador,
                     lanzar=lambda script: usados.append("lanzar " + script),
                     en_build=lambda: True,
                     salir=lambda: salidas.append(True))
    a.descargaProgreso.connect(progresos.append)
    a.descargaTerminada.connect(terminadas.append)
    a.actualizandoChanged.connect(lambda: avisos_actualizando.append(a.actualizando))

    a.buscarActualizacion()
    esperar(lambda: a.hayActualizacion)
    a.actualizar()
    assert a.actualizando is True
    esperar(lambda: not a.actualizando and terminadas)

    assert usados == [esperado]
    assert progresos == [1.0]
    assert terminadas == [""]
    assert avisos_actualizando == [True, False]

    a.reiniciarParaActualizar()
    assert usados == [esperado, "script " + esperado, "lanzar script"]
    assert salidas == [True]
