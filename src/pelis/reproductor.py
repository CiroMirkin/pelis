import logging
import threading

from PySide6.QtCore import Property, QBuffer, QObject, QUrl, Signal, Slot

from . import capturas, subtitulos
from .shared import db
from .linea_subtitulos import Linea
from .shared.nombres import idioma_de
from .reproduccion import Sesion

log = logging.getLogger(__name__)


class Reproduccion(QObject):
    capturaGuardada = Signal(bool)
    externoChanged = Signal()
    volumenChanged = Signal()
    estiloSubsChanged = Signal()
    empezo = Signal(int)
    duracionMedida = Signal(int, int)
    vista = Signal()
    salio = Signal()
    enCursoChanged = Signal()
    abrio = Signal()

    def __init__(self, config, preferencias, resolver, parent=None):
        super().__init__(parent)
        self._config = config
        self._preferencias = preferencias
        self._resolver = resolver
        self._linea = Linea([])
        self._externos = []
        self._sesion = None
        self._sesion_id = 0
        self._fuente = None
        self._video = None

    @Property(bool, notify=enCursoChanged)
    def enCurso(self):
        return self._fuente is not None

    @property
    def fuente(self):
        return self._fuente

    @Slot(int, float, result="QVariantMap")
    def abrir(self, pelicula_id, visita_ms):
        """QML pasa -1 cuando no es una Visita porque no tiene None."""
        fuente, local = self._resolver(pelicula_id)
        p = db.pelicula(fuente.conn, local)
        self._sesion = Sesion(fuente.conn, local, int(visita_ms) if visita_ms >= 0 else None, fuente.escribible)
        self._sesion_id = pelicula_id
        habia = self._fuente is not None
        self._fuente = fuente
        video = fuente.biblioteca / p["video_path"]
        self._video = video
        self._externos = subtitulos.externos(video) if video.parent.is_dir() else []
        self._linea = Linea([])
        self.abrio.emit()
        if not habia:
            self.enCursoChanged.emit()
        return {
            "url": QUrl.fromLocalFile(str(video)).toString(),
            "titulo": p["titulo"],
            "externos": [x.name for x in self._externos],
            "soloLectura": not fuente.escribible,
        }

    @Slot(QObject, int)
    def capturar(self, sink, posicion_ms):
        # En el hilo de la UI solo se toma el cuadro porque convertirlo y codificar un 4K a PNG tarda y va aparte
        cuadro = sink.videoFrame()
        if self._fuente is None or not self._fuente.escribible or not cuadro.isValid():
            log.warning("Captura fallida: todavía no hay cuadro")
            self.capturaGuardada.emit(False)
            return
        carpeta = self._video.parent

        def correr():
            try:
                imagen = cuadro.toImage()
                buffer = QBuffer()
                buffer.open(QBuffer.WriteOnly)
                if imagen.isNull() or not imagen.save(buffer, "PNG"):
                    raise OSError("no se pudo codificar el PNG")
                ruta = capturas.guardar(carpeta, posicion_ms, bytes(buffer.data()))
            except Exception:
                # Cualquier falla tiene que llegar al aviso porque si no moriría en silencio con el hilo
                log.exception("Captura fallida en %s", carpeta)
                self.capturaGuardada.emit(False)
                return
            log.info("Captura guardada: %s", ruta)
            self.capturaGuardada.emit(True)

        threading.Thread(target=correr, daemon=True).start()

    @Slot("QVariantList", "QVariantList", result="QVariantMap")
    def eleccionInicial(self, pistas_audio, pistas_subs):
        audio = subtitulos.elegir_audio(pistas_audio, self._config.audio_preferido)
        sub = subtitulos.elegir_subtitulo(
            self._video, [x.name for x in self._externos], pistas_subs, self._config.subs_preferido
        )
        tipo, indice = sub if sub else ("", -1)
        return {"audio": audio, "subTipo": tipo, "subIndice": indice}

    # float y no int porque las posiciones de QML son real y un int desbordaba (3fea30d)
    @Slot(float, result="QVariantMap")
    def reproduccionCargo(self, duracion_ms):
        """{} reemplaza al None de la sesión porque un slot no puede devolver None a QML."""
        desde = self._sesion.cargo(int(duracion_ms))
        if desde is None:
            return {}
        if duracion_ms > 0:
            self.duracionMedida.emit(self._sesion_id, int(duracion_ms))
        return {"desde": desde, "pausada": self._sesion.arranca_pausada}

    @Slot(float)
    def reproduccionPauso(self, posicion_ms):
        self._resultado(self._sesion.pauso(int(posicion_ms)))

    @Slot()
    def reproduccionReanudo(self):
        self._sesion.reanudo()

    @Slot()
    def reproduccionTermino(self):
        self._resultado(self._sesion.termino())

    @Slot(float)
    def reproduccionSalio(self, posicion_ms):
        self._resultado(self._sesion.salio(int(posicion_ms)))

    def _resultado(self, resultado):
        if resultado:
            self.empezo.emit(self._sesion_id)
        if resultado == "vista":
            self.vista.emit()

    @Slot()
    def salioDelReproductor(self):
        habia = self._fuente is not None
        self._fuente = None
        if habia:
            self.enCursoChanged.emit()
        self.salio.emit()

    @Slot()
    def dejarDeEscribir(self):
        if self._sesion is not None:
            self._sesion.escribe = False

    def _volumen(self):
        return float(self._preferencias.value("reproductor/volumen", 1.0))

    def _set_volumen(self, valor):
        if valor != self._volumen():
            self._preferencias.setValue("reproductor/volumen", valor)
            self._preferencias.sync()
            self.volumenChanged.emit()

    def _silenciado(self):
        return self._preferencias.value("reproductor/silenciado", False, type=bool)

    def _set_silenciado(self, valor):
        if valor != self._silenciado():
            self._preferencias.setValue("reproductor/silenciado", valor)
            self._preferencias.sync()
            self.volumenChanged.emit()

    # Volumen de 0 a 1 en escala de percepción y se recuerda entre películas
    volumen = Property(float, _volumen, _set_volumen, notify=volumenChanged)
    silenciado = Property(bool, _silenciado, _set_silenciado, notify=volumenChanged)

    def _subs_tamano(self):
        return float(self._preferencias.value("subtitulos/tamano", 1.0))

    def _set_subs_tamano(self, valor):
        if valor != self._subs_tamano():
            self._preferencias.setValue("subtitulos/tamano", valor)
            self._preferencias.sync()
            self.estiloSubsChanged.emit()

    def _subs_color(self):
        return str(self._preferencias.value("subtitulos/color", "#ffffff"))

    def _set_subs_color(self, valor):
        if valor != self._subs_color():
            self._preferencias.setValue("subtitulos/color", valor)
            self._preferencias.sync()
            self.estiloSubsChanged.emit()

    # El estilo es global para los subtítulos externos y sobrevive entre películas
    subsTamano = Property(float, _subs_tamano, _set_subs_tamano, notify=estiloSubsChanged)
    subsColor = Property(str, _subs_color, _set_subs_color, notify=estiloSubsChanged)

    @Slot(int, result=str)
    def cargarExterno(self, indice):
        """Activa un subtítulo externo (-1 = ninguno). Devuelve un error legible o ''."""
        if indice < 0:
            self._linea = Linea([])
        else:
            try:
                eventos, _ = subtitulos.leer(self._externos[indice])
            except Exception as e:
                self._linea = Linea([])
                self.externoChanged.emit()
                return f"No se pudo leer {self._externos[indice].name}: {e}"
            self._linea = Linea(eventos)
        self.externoChanged.emit()
        return ""

    @Slot(int, result=str)
    def textoEn(self, ms):
        return self._linea.texto_en(ms)

    @Slot(str, result=str)
    def idiomaDe(self, texto):
        """Código de idioma ('es', 'en', ...) que aparece en un nombre de archivo o título, o ''."""
        return idioma_de(texto) or ""

    def cerrar(self):
        self._sesion = None
        self._fuente = None
