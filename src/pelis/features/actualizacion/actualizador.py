import logging
import os
import sys
import threading

from PySide6.QtCore import Property, QCoreApplication, QObject, Signal, Slot

from ... import __version__
from . import actualizacion, descarga, instalacion, instalador, reemplazo
from ...shared.errores import ErrorRed

log = logging.getLogger(__name__)


class Actualizador(QObject):
    buscandoActualizacionChanged = Signal()
    hayActualizacionChanged = Signal()
    actualizacionRespondio = Signal("QVariantMap")
    _actualizacionLista = Signal(object)
    actualizandoChanged = Signal()
    descargaProgreso = Signal(float)
    descargaTerminada = Signal(str)
    _descargaLista = Signal(object)

    def __init__(self, config, prerelease=False, *, buscar=None, preparar=None, preparar_instalador=None,
                 instalacion_actual=None, escribir_script=None, escribir_script_instalador=None,
                 lanzar=None, en_build=None, salir=None, parent=None):
        super().__init__(parent)
        self._portable = config.portable
        self._prerelease = prerelease
        self._buscar = buscar
        self._preparar = preparar
        self._preparar_instalador = preparar_instalador
        self._instalacion_actual = instalacion_actual
        self._escribir_script = escribir_script
        self._escribir_script_instalador = escribir_script_instalador
        self._lanzar = lanzar
        self._en_build = en_build
        self._salir = salir
        self._buscando_actualizacion = False
        self._nueva = None
        self._chequeo_al_abrir = False
        self._actualizando = False
        self._cancelar_descarga = threading.Event()
        self._descargado = None
        self._actualizacionLista.connect(self._actualizacion_lista)
        self._descargaLista.connect(self._descarga_lista)

    def _hay_build(self):
        return (self._en_build or actualizacion.en_build)()

    def _consultar(self):
        return (self._buscar or actualizacion.buscar)(prerelease=self._prerelease)

    @Property(str, constant=True)
    def version(self):
        return __version__

    @Property(bool, constant=True)
    def puedeActualizar(self):
        return self._hay_build()

    @Property(bool, notify=buscandoActualizacionChanged)
    def buscandoActualizacion(self):
        return self._buscando_actualizacion

    @Property(bool, notify=hayActualizacionChanged)
    def hayActualizacion(self):
        return self._nueva is not None

    @Slot()
    def buscarActualizacionAlAbrir(self):
        if not self._hay_build() or self._buscando_actualizacion or self._chequeo_al_abrir:
            return
        self._chequeo_al_abrir = True

        def correr():
            try:
                nueva = self._consultar()
            except ErrorRed as e:
                log.info("No se pudo buscar actualización al abrir: %s", e)
                return
            self._actualizacionLista.emit({"nueva": nueva, "silencioso": True} if nueva else {"alDia": True, "silencioso": True})

        threading.Thread(target=correr, daemon=True).start()

    @Slot()
    def buscarActualizacion(self):
        if not self._hay_build() or self._buscando_actualizacion:
            return
        self._buscando_actualizacion = True
        self.buscandoActualizacionChanged.emit()

        def correr():
            try:
                nueva = self._consultar()
                resultado = {"nueva": nueva} if nueva else {"alDia": True}
            except ErrorRed as e:
                log.warning("No se pudo buscar actualización: %s", e)
                resultado = {"error": "No se pudo consultar GitHub. Revisá la conexión y probá de nuevo."}
            self._actualizacionLista.emit(resultado)

        threading.Thread(target=correr, daemon=True).start()

    def _actualizacion_lista(self, resultado):
        silencioso = resultado.get("silencioso", False)
        if not silencioso:
            self._buscando_actualizacion = False
            self.buscandoActualizacionChanged.emit()
        hubo = self._nueva is not None
        self._nueva = resultado.get("nueva")
        if hubo != (self._nueva is not None):
            self.hayActualizacionChanged.emit()
        if not silencioso:
            self.actualizacionRespondio.emit(resultado)

    @Property(bool, notify=actualizandoChanged)
    def actualizando(self):
        return self._actualizando

    @Slot()
    def actualizar(self):
        if self._actualizando or not self._nueva or not self._hay_build():
            return
        self._actualizando = True
        self.actualizandoChanged.emit()
        self._cancelar_descarga.clear()
        nueva = self._nueva
        instalada = not self._portable

        def correr():
            try:
                if instalada:
                    preparar = self._preparar_instalador or instalador.preparar_instalador
                    nuevo = preparar(nueva, progreso=self.descargaProgreso.emit,
                                     cancelado=self._cancelar_descarga.is_set)
                else:
                    inst = (self._instalacion_actual or instalacion.instalacion_actual)()
                    preparar = self._preparar or reemplazo.preparar
                    nuevo = preparar(inst, nueva, progreso=self.descargaProgreso.emit,
                                     cancelado=self._cancelar_descarga.is_set)
                resultado = {"nuevo": nuevo}
            except descarga.Cancelado:
                resultado = {"cancelado": True}
            except descarga.ErrorActualizacion as e:
                resultado = {"error": str(e)}
            except ErrorRed as e:
                log.warning("Falló la descarga de la actualización: %s", e)
                resultado = {"error": "Se cortó la descarga. Revisá la conexión y probá de nuevo."}
            except Exception as e:
                log.exception("Falló la actualización")
                resultado = {"error": f"{type(e).__name__}: {e}"}
            self._descargaLista.emit(resultado)

        threading.Thread(target=correr, daemon=True).start()

    @Slot()
    def cancelarActualizacion(self):
        self._cancelar_descarga.set()

    def _descarga_lista(self, resultado):
        self._actualizando = False
        self.actualizandoChanged.emit()
        self._descargado = resultado.get("nuevo")
        if not resultado.get("cancelado"):
            self.descargaTerminada.emit(resultado.get("error", ""))

    @Slot()
    def reiniciarParaActualizar(self):
        if self._descargado is None:
            return
        if self._portable:
            inst = (self._instalacion_actual or instalacion.instalacion_actual)()
            escribir = self._escribir_script or reemplazo.escribir_script
            script = escribir(inst, self._descargado, os.getpid(), sys.argv[1:])
        else:
            escribir = self._escribir_script_instalador or instalador.escribir_script_instalador
            script = escribir(self._descargado, os.getpid(), sys.argv[1:])
        (self._lanzar or reemplazo.lanzar)(script)
        (self._salir or QCoreApplication.quit)()

    def cerrar(self):
        self._cancelar_descarga.set()
