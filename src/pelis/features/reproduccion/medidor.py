import logging
import sqlite3

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QMediaPlayer

from ...shared import db

log = logging.getLogger(__name__)


class Medidor(QObject):
    """Mide la duración sin reproducir porque el reproductor solo la da al cargar el video."""

    medida = Signal(int, int)
    tandaTerminada = Signal()  # solo si se midió alguna

    def __init__(self, cargar=None, parent=None):
        """`cargar(ruta, listo)` llama a `listo` con los ms o con 0 si no se pudo leer el video."""
        super().__init__(parent)
        self._cargar = cargar or self._cargar_con_qt
        self._midiendo = set()
        self._tanda = None  # None si no hay una en curso
        self._tanda_medidas = 0
        self._sin_medir = set()  # para no reintentarlas en bucle

    def medir_pendientes(self, fuentes):
        """Van de a una para no abrir un reproductor por película."""
        if self._tanda is not None:
            return
        pendientes = []
        for fuente in fuentes:
            if not fuente.escribible:
                continue
            try:
                filas = fuente.conn.execute(
                    "SELECT id, video_path FROM peliculas WHERE estado = 'activa' AND COALESCE(duracion_ms, 0) = 0"
                ).fetchall()
            except sqlite3.Error as e:  # un disco que se fue a mitad de la lectura
                log.warning("No se pudo leer las duraciones de «%s»: %s", fuente.etiqueta, e)
                continue
            pendientes += [(fuente, f["id"], f["video_path"]) for f in filas
                           if fuente.global_id(f["id"]) not in self._sin_medir]
        if pendientes:
            self._tanda = pendientes
            self._tanda_medidas = 0
            self._medir_siguiente()

    def _medir_siguiente(self):
        if not self._tanda:
            medidas, self._tanda = self._tanda_medidas, None
            if medidas:
                self.tandaTerminada.emit()
            return
        fuente, local, video_path = self._tanda.pop()

        def terminada(ok):
            if ok:
                self._tanda_medidas += 1
            else:
                self._sin_medir.add(fuente.global_id(local))
            self._medir_siguiente()

        self.medir(fuente, local, video_path, terminada)

    def medir(self, fuente, local, video_path, terminada=lambda ok: None):
        """En un disco en solo lectura no se mide porque no hay dónde guardarla."""
        pelicula_id = fuente.global_id(local)
        if pelicula_id in self._midiendo or not fuente.escribible:
            terminada(False)
            return
        self._midiendo.add(pelicula_id)

        def listo(duracion_ms):
            ok = False
            if duracion_ms > 0:
                try:
                    db.guardar_duracion(fuente.conn, local, duracion_ms)
                except sqlite3.Error as e:  # el disco se fue mientras se medía
                    log.warning("No se pudo guardar la duración en «%s»: %s", fuente.etiqueta, e)
                else:
                    ok = True
                    self.medida.emit(pelicula_id, duracion_ms)
            self._midiendo.discard(pelicula_id)
            terminada(ok)

        self._cargar(fuente.biblioteca / video_path, listo)

    def _cargar_con_qt(self, ruta, listo):
        reproductor = QMediaPlayer(self)

        def estado(status):
            if status not in (QMediaPlayer.LoadedMedia, QMediaPlayer.InvalidMedia):
                return
            duracion_ms = reproductor.duration() if status == QMediaPlayer.LoadedMedia else 0
            reproductor.deleteLater()
            listo(duracion_ms)

        reproductor.mediaStatusChanged.connect(estado)
        reproductor.setSource(QUrl.fromLocalFile(str(ruta)))
