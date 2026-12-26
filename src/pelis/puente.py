"""Puente entre la lógica en Python y la UI en QML."""

import logging
import random
import sqlite3
import threading
from pathlib import Path

from PySide6.QtCore import (
    Property, QObject, QSettings, QThread, QTimer,
    QUrl, Signal, Slot,
)
from PySide6.QtGui import QDesktopServices
from PySide6.QtMultimedia import QMediaPlayer

from .features.reproduccion import Pantalla, Reproduccion, capturas
from . import edicion, metadatos, poster
from .shared import db
from .actualizador import Actualizador
from .catalogo import filmografia, url_poster
from .modelo_catalogo import ModeloCatalogo
from .recomendacion import Recomendacion
from .trabajo_escaneo import TrabajoEscaneo
from .shared import nombres
from .shared.nombres import normalizar
from .claves import GestorClaves
from .discos import Discos
from .volumenes import volumenes_montados
from .fuente import Fuente
from .ids_globales import separar
from .shared.config import texto_de_biblioteca
from .shared.errores import ErrorRed
from .omdb import Omdb
from .tmdb import Tmdb

log = logging.getLogger(__name__)

SOLO_LECTURA = "Este disco está en solo lectura: no se puede cambiar nada de sus películas."


class Puente(QObject):
    escaneandoChanged = Signal()
    escaneoProgreso = Signal(int, int, str)
    escaneoTerminado = Signal("QVariantMap")
    importacionTerminada = Signal(int)
    recomendadaChanged = Signal()
    duracionMedida = Signal(int, int)
    contadoresChanged = Signal()  # faltantes y sin ver
    consultandoImdbChanged = Signal()
    # Resultado de una consulta a IMDb: {error} | {candidatos} | {aplicado, aviso}
    imdbRespondio = Signal("QVariantMap")
    _imdbListo = Signal(object)  # desde el hilo de la consulta; se procesa en el de la UI
    bibliotecaChanged = Signal()
    validandoClavesChanged = Signal()
    clavesRespondio = Signal("QVariantMap")
    discosChanged = Signal()
    avisoDisco = Signal(str)
    discoSacado = Signal(str)  # la etiqueta del disco de la película en curso

    def __init__(self, config, prerelease=False, volumenes=volumenes_montados):
        super().__init__()
        self.config = config
        self._actualizacion = Actualizador(config, prerelease, parent=self)
        self.conn = db.conectar(config.db_path)
        self._catalogo = ModeloCatalogo(self)
        # Preferencias de la app (no de la biblioteca): quedan junto a pelis.toml
        self._preferencias = QSettings(str(config.app_dir / "preferencias.ini"), QSettings.IniFormat)
        self._claves = GestorClaves(config, self._preferencias, self.conn, self)
        self._claves.validandoChanged.connect(self.validandoClavesChanged)
        self._claves.respondio.connect(self.clavesRespondio)
        self._hilo = None
        self._trabajo = None
        self._escanear_despues = False  # pidieron escanear mientras corría la importación al abrir
        self._recomendacion = Recomendacion()
        self._consultando = False
        self._midiendo = set()  # ids con una medición de duración en curso
        self._tanda = None  # películas por medir en segundo plano, una por vez; None si no hay tanda
        self._tanda_medidas = 0
        self._sin_medir = set()  # ids que no se pudieron medir para no reintentarlos en bucle
        self._imdbListo.connect(self._imdb_listo)
        self._pantalla = Pantalla()
        self._volumenes = volumenes
        self._discos = Discos(config, self._preferencias)
        self._sacado = False
        self._reproduccion = Reproduccion(config, self._preferencias, self._resolver, parent=self)
        self._reproduccion.empezo.connect(self._empezo)
        self._reproduccion.duracionMedida.connect(self._duracion_medida)
        self._reproduccion.vista.connect(self._recargar_catalogo)
        self._reproduccion.salio.connect(self._al_salir_del_reproductor)
        self._reproduccion.abrio.connect(self._al_abrir_reproduccion)
        self._discos.sondear(self._volumenes())
        self._avisos_iniciales = self._tomar_avisos()  # se guardan porque la UI todavía no está conectada a `avisoDisco`
        self._recargar_catalogo()
        self._timer = QTimer(self)
        self._timer.setInterval(3000)
        self._timer.timeout.connect(self._sondear)
        self._timer.start()
        if self.hayBiblioteca:
            self._iniciar_escaneo(sin_red=True)

    def _local(self):
        return Fuente(0, "", self.config.app_dir, self.config.biblioteca or Path(), self.conn)

    def _fuentes(self):
        """Las que tienen películas para ofrecer: la de la compu si tiene biblioteca y los discos abiertos."""
        return ([self._local()] if self.hayBiblioteca else []) + list(self._discos.abiertas.values())

    def _resolver(self, id_ui):
        """(Fuente, id en su db) de una película de la UI; la fuente es None si su disco ya no está."""
        indice, local = separar(id_ui)
        return (self._local() if indice == 0 else self._discos.abiertas.get(indice)), local

    def _recargar_catalogo(self):
        # Sin biblioteca no hay dónde buscar los pósters entonces el catálogo local queda vacío
        filas = db.catalogo(self.conn) if self.hayBiblioteca else []
        grupos = []
        for f in self._discos.abiertas.values():
            try:
                grupos.append(([dict(r) for r in db.catalogo(f.conn)], f.biblioteca, f.indice))
            except sqlite3.Error as e:  # por un esquema de otra versión o un disco que se fue a mitad de la lectura
                log.warning("No se pudo leer el catálogo de «%s»: %s", f.etiqueta, e)
        self._catalogo.recargar(filas, self.config.biblioteca or Path(), grupos)
        self.contadoresChanged.emit()

    @Slot()
    def medirPendientes(self):
        """Mide una por vez las películas sin duración para que el filtro de duración las incluya.
        Lo llama la UI porque crear un QMediaPlayer necesita el loop de Qt y no se puede desde el constructor."""
        if self._tanda is not None:
            return
        pendientes = []
        for fuente in self._fuentes():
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
                self._recargar_catalogo()
            return
        fuente, local, video_path = self._tanda.pop()

        def terminada(ok):
            if ok:
                self._tanda_medidas += 1
            else:
                self._sin_medir.add(fuente.global_id(local))
            self._medir_siguiente()

        self._medir_duracion(fuente, local, video_path, terminada)

    # --- reproducción conectada con recomendación y catálogo ---

    def _empezo(self, pelicula_id):
        self._avisar_recomendada(self._recomendacion.empezo(pelicula_id))

    def _duracion_medida(self, pelicula_id, duracion_ms):
        self._avisar_recomendada(self._recomendacion.duracion(pelicula_id, duracion_ms))

    def _al_abrir_reproduccion(self):
        self._sacado = False

    def _al_salir_del_reproductor(self):
        self._recargar_catalogo()
        QTimer.singleShot(10_000, self._sondear)  # porque durante la reproducción no se buscan discos

    # --- discos externos ---

    def _tomar_avisos(self):
        avisos, self._discos.avisos = self._discos.avisos, []
        return avisos

    def _sondear(self):
        """Con una reproducción en curso solo mira que siga su disco y si no busca los discos que entran o salen."""
        if self._reproduccion.enCurso:
            fuente = self._reproduccion.fuente
            if fuente is not None and fuente.indice and not self._sacado and not fuente.sigue():
                self._sacado = True
                self._reproduccion.dejarDeEscribir()  # porque el disco ya no está y no se intenta guardar el progreso
                self.discoSacado.emit(fuente.etiqueta)
            return
        if self._discos.sondear(self._volumenes()):
            if self._recomendacion.datos and self._resolver(self._recomendacion.datos["id"])[0] is None:
                self._avisar_recomendada(self._recomendacion.cerrar())
            self._recargar_catalogo()
            self.discosChanged.emit()
        for aviso in self._tomar_avisos():
            self.avisoDisco.emit(aviso)

    @Slot(result="QVariantList")
    def avisosIniciales(self):
        avisos, self._avisos_iniciales = self._avisos_iniciales, []
        return avisos

    @Property(bool, notify=discosChanged)
    def hayDiscos(self):
        return bool(self._discos.abiertas)

    @Slot(result="QVariantList")
    def discos(self):
        return self._discos.lista()

    @Slot(str, result=str)
    def agregarDisco(self, destino):
        """Guarda un disco a mano. Devuelve un error para mostrar, o ''."""
        error = self._discos.agregar(self._carpeta(destino))
        if not error:
            self._sondear()
            self.discosChanged.emit()
        return error

    @Slot(str)
    def quitarDisco(self, clave):
        self._discos.quitar(clave)
        self._sondear()
        self.discosChanged.emit()

    @Slot(str, bool)
    def ocultarDisco(self, clave, oculto):
        self._discos.ocultar(clave, oculto)
        self._sondear()
        self.discosChanged.emit()

    # --- biblioteca ---

    @Property(bool, notify=bibliotecaChanged)
    def hayBiblioteca(self):
        return self.config.biblioteca is not None and self.config.biblioteca.is_dir()

    @Property(str, notify=bibliotecaChanged)
    def rutaBiblioteca(self):
        """Se informa aunque no exista para que la pantalla de elegir la muestre cuando el disco no está montado."""
        return str(self.config.biblioteca or "")

    @staticmethod
    def _carpeta(destino):
        return Path(QUrl(destino).toLocalFile() if destino.startswith("file:") else destino)

    @Slot(str, result=bool)
    def cambiarBibliotecaPierdePeliculas(self, destino):
        """Con la base vacía nunca avisa porque no hay nada que perder."""
        carpeta = self._carpeta(destino)
        carpetas = db.peliculas_por_carpeta(self.conn)
        return bool(carpetas) and not any((carpeta / c).is_dir() for c in carpetas)

    @Slot(str, result=bool)
    def cambiarBiblioteca(self, destino):
        """Con un escaneo en curso no cambia porque ese escaneo sigue leyendo la biblioteca anterior."""
        carpeta = self._carpeta(destino)
        if self._hilo is not None or not carpeta.is_dir():
            return False
        self._preferencias.setValue("biblioteca/ruta", texto_de_biblioteca(self.config, carpeta))
        self._preferencias.sync()
        self.config.biblioteca = carpeta.resolve()
        self._avisar_recomendada(self._recomendacion.cerrar())
        self._discos.sondear(self._volumenes())  # un disco con esta misma biblioteca se descarta
        self._recargar_catalogo()
        self.bibliotecaChanged.emit()
        return True

    # --- catálogo y detalle ---

    @Property(QObject, constant=True)
    def catalogo(self):
        return self._catalogo

    @Property(QObject, constant=True)
    def actualizacion(self):
        return self._actualizacion

    @Property(QObject, constant=True)
    def reproduccion(self):
        return self._reproduccion

    # --- recomendación a pedido ---

    @Property("QVariantMap", notify=recomendadaChanged)
    def recomendada(self):
        return self._recomendacion.datos

    def _avisar_recomendada(self, cambio):
        if cambio:
            self.recomendadaChanged.emit()

    def _candidata(self):
        """(Fuente, fila) de una película para recomendar, al azar entre las fuentes que tienen, o None."""
        candidatas = []
        for f in self._fuentes():
            try:
                fila = db.recomendada(f.conn)
            except sqlite3.Error:
                continue
            if fila is not None:
                candidatas.append((f, {**dict(fila), "id": f.global_id(fila["id"])}))
        return random.choice(candidatas) if candidatas else None

    @Property(bool, notify=contadoresChanged)
    def puedeRecomendar(self):
        return not self._recomendacion.usada and self._candidata() is not None

    @Slot()
    def recomendar(self):
        candidata = self._candidata()
        fuente, p = candidata if candidata else (None, None)
        if self._recomendacion.elegir(p, fuente.biblioteca if fuente else None):
            self.recomendadaChanged.emit()
            self.contadoresChanged.emit()
            if not p["duracion_ms"]:
                self._medir_duracion(fuente, separar(p["id"])[1], p["video_path"])

    def _medir_duracion(self, fuente, local, video_path, terminada=None):
        """La duración la da el reproductor al cargar; para la recomendada y el detalle se mide sin reproducir.
        En un disco en solo lectura no se mide porque no hay dónde guardarla.
        `terminada(ok)` avisa cuando acabó, con ok falso si no se pudo medir y guardar."""
        pelicula_id = fuente.global_id(local)
        if pelicula_id in self._midiendo or not fuente.escribible:
            if terminada:
                terminada(False)
            return
        self._midiendo.add(pelicula_id)
        medidor = QMediaPlayer(self)

        def estado(status):
            if status not in (QMediaPlayer.LoadedMedia, QMediaPlayer.InvalidMedia):
                return
            ok = False
            if status == QMediaPlayer.LoadedMedia and medidor.duration() > 0:
                try:
                    db.guardar_duracion(fuente.conn, local, medidor.duration())
                except sqlite3.Error as e:  # el disco se fue mientras se medía
                    log.warning("No se pudo guardar la duración en «%s»: %s", fuente.etiqueta, e)
                else:
                    ok = True
                    self._avisar_recomendada(self._recomendacion.duracion(pelicula_id, medidor.duration()))
                    self.duracionMedida.emit(pelicula_id, medidor.duration())
            self._midiendo.discard(pelicula_id)
            medidor.deleteLater()
            if terminada:
                terminada(ok)

        medidor.mediaStatusChanged.connect(estado)
        medidor.setSource(QUrl.fromLocalFile(str(fuente.biblioteca / video_path)))

    def _posters_cambiaron(self):
        """Tras cambiar algún poster: lo refleja en el catálogo y en la recomendada, si es la suya."""
        self._recargar_catalogo()
        if self._recomendacion.datos:
            fuente, local = self._resolver(self._recomendacion.datos["id"])
            p = db.pelicula(fuente.conn, local) if fuente else None
            self._avisar_recomendada(self._recomendacion.poster(url_poster(fuente.biblioteca, p["poster"]) if p else ""))

    @Slot()
    def cerrarRecomendacion(self):
        self._avisar_recomendada(self._recomendacion.cerrar())

    @Slot(int, result="QVariantMap")
    def pelicula(self, pelicula_id):
        fuente, local = self._resolver(pelicula_id)
        p = db.pelicula(fuente.conn, local) if fuente else None
        if p is None:
            return {}
        # Al abrir el detalle se mira la carpeta: un poster agregado a mano aparece sin re-escanear
        if fuente.escribible and poster.revisar(fuente.conn, fuente.biblioteca, local):
            self._posters_cambiaron()
            p = db.pelicula(fuente.conn, local)
        if not p["duracion_ms"] and p["video_path"]:
            self._medir_duracion(fuente, local, p["video_path"])
        biblioteca = fuente.biblioteca
        return {
            "id": pelicula_id,
            "disco": fuente.etiqueta,
            "soloLectura": not fuente.escribible,
            "titulo": p["titulo"],
            "anio": p["year"] or 0,
            "sinopsis": p["sinopsis"] or "",
            "pais": metadatos.primer_pais(p["pais"]) or "",
            "genero": p["genero"] or "",
            "directores": [{"nombre": n, "otras": o} for n, o in db.personas_de(fuente.conn, local, "director")],
            "actores": [{"nombre": n, "otras": o} for n, o in db.personas_de(fuente.conn, local, "actor")],
            "omdbEstado": p["omdb_estado"],
            "poster": url_poster(biblioteca, p["poster"]),
            # Se mira la carpeta en cada apertura: las tomadas en el reproductor aparecen al volver.
            # `momento`: ms que dice el nombre, o None si no es cronológica (el visor no ofrece «Ir a»)
            "capturas": [{"url": url_poster(biblioteca, r), "momento": capturas.momento_ms(r)}
                         for r in capturas.listar(biblioteca / p["folder_path"])],
            "vista": bool(p["watched"]),
            "progreso": p["progreso_ms"] or 0,
            "duracion": p["duracion_ms"] or 0,
        }

    @Slot(bool)
    def mantenerPantalla(self, activa):
        self._pantalla.mantener(activa)

    @Slot(int, bool)
    def marcarVista(self, pelicula_id, vista):
        fuente, local = self._resolver(pelicula_id)
        if fuente is None or not fuente.escribible:
            return
        db.marcar_vista(fuente.conn, local, vista)
        if vista:
            self._avisar_recomendada(self._recomendacion.empezo(pelicula_id))
        self._recargar_catalogo()

    @Property(int, notify=contadoresChanged)
    def cantidadSinVer(self):
        return db.sin_ver(self.conn)

    @Slot()
    def marcarTodasVistas(self):
        db.marcar_todas_vistas(self.conn)
        self.cerrarRecomendacion()
        self._recargar_catalogo()

    @Slot(result=int)
    def renovarPortadas(self):
        if self._hilo is not None:  # el escaneo también escribe posters
            return 0
        rotadas = poster.rotar(self.conn, self.config.biblioteca, dias=0)
        self._posters_cambiaron()
        return rotadas

    @Slot(int, result=bool)
    def siguientePortada(self, pelicula_id):
        fuente, local = self._resolver(pelicula_id)
        if self._hilo is not None or fuente is None or not fuente.escribible:  # el escaneo también escribe posters
            return False
        cambio = poster.siguiente(fuente.conn, fuente.biblioteca, local)
        if cambio:
            self._posters_cambiaron()
        return cambio

    @Slot(str, result="QVariantList")
    def peliculasDe(self, nombre):
        """Películas de una persona, con los mismos datos que una tarjeta del catálogo, también las de los discos."""
        fuentes = self._fuentes()
        resultado = []
        for f in fuentes:
            try:
                filas = [{**dict(r), "id": f.global_id(r["id"])} for r in db.peliculas_de_persona(f.conn, nombre)]
            except sqlite3.Error:
                continue
            resultado += filmografia(filas, f.biblioteca)
        if len(fuentes) > 1:
            resultado.sort(key=lambda t: (not t["anio"], t["anio"], t["titulo"].casefold()))
        return resultado

    @Slot(int)
    def abrirCarpeta(self, pelicula_id):
        fuente, local = self._resolver(pelicula_id)
        if fuente:
            p = db.pelicula(fuente.conn, local)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(fuente.biblioteca / p["folder_path"])))

    @Slot(int)
    def abrirConSistema(self, pelicula_id):
        fuente, local = self._resolver(pelicula_id)
        if fuente:
            p = db.pelicula(fuente.conn, local)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(fuente.biblioteca / p["video_path"])))

    # --- edición ---

    @Slot(int, result="QVariantMap")
    def datosEdicion(self, pelicula_id):
        fuente, local = self._resolver(pelicula_id)
        p = db.pelicula(fuente.conn, local)
        return {
            "titulo": p["titulo"],
            "anio": str(p["year"] or ""),
            "sinopsis": p["sinopsis"] or "",
            "pais": p["pais"] or "",
            "genero": p["genero"] or "",
            "director": ", ".join(p["director"]),
            "elenco": ", ".join(p["actor"]),
            "imdbId": p["omdb_id"] or "",
            "origen": p["metadatos_origen"] if p["omdb_estado"] == "encontrada" else "",
            "carpeta": p["folder_path"],
            "conClave": bool(self.config.omdb_api_key),
        }

    @Slot(int, "QVariantMap", result=str)
    def guardarEdicion(self, pelicula_id, campos):
        """Guarda el formulario. Devuelve un error para mostrar, o ''."""
        fuente, local = self._resolver(pelicula_id)
        if fuente is None or not fuente.escribible:
            return SOLO_LECTURA
        try:
            aviso = edicion.guardar_manual(fuente.conn, fuente.biblioteca, local, campos)
        except edicion.DatoInvalido as e:
            return str(e)
        self._recargar_catalogo()
        return aviso

    @Property(bool, notify=consultandoImdbChanged)
    def consultandoImdb(self):
        return self._consultando

    @Slot(str, result=str)
    def imdbIdDe(self, texto):
        """Devuelve '' si no hay ID porque QML no tiene None."""
        return nombres.imdb_id(texto) or ""

    @Slot(int, str)
    def buscarEnImdb(self, pelicula_id, texto):
        """Con un IMDb ID (o un link) trae los datos de esa película; con un título, lista candidatos."""
        imdb_id = nombres.imdb_id(texto)
        if imdb_id:
            self.usarImdb(pelicula_id, imdb_id)
        elif texto.strip():
            self._consultar(lambda omdb, tmdb: {"candidatos": edicion.candidatos(omdb, texto)})

    @Slot(int, str)
    def usarImdb(self, pelicula_id, imdb_id):
        """Reemplaza los metadatos por los de `imdb_id` (corregir match o resincronizar)."""
        fuente, local = self._resolver(pelicula_id)
        if fuente is None or not fuente.escribible:
            self.imdbRespondio.emit({"error": SOLO_LECTURA})
            return
        destino = poster.destino_omdb(fuente.conn, fuente.biblioteca, local, reemplazar=True)
        idiomas = self.config.idiomas_sinopsis

        def trabajo(omdb, tmdb):
            datos = omdb.por_id(imdb_id)
            if datos is None:
                return {"error": f"IMDb no tiene una película con el ID {imdb_id}."}
            encontrados, aviso = metadatos.obtener(datos, tmdb, idiomas)
            bajado = False
            if destino is not None and encontrados["poster_url"]:
                try:
                    destino.parent.mkdir(exist_ok=True)
                    omdb.bajar_poster(encontrados["poster_url"], destino)
                    bajado = True
                except ErrorRed:
                    pass
            return {"aplicar": (pelicula_id, encontrados, bajado), "aviso": aviso}

        self._consultar(trabajo)

    @Property(bool, notify=validandoClavesChanged)
    def validandoClaves(self):
        return self._claves.validando

    @Slot(result="QVariantMap")
    def claves(self):
        return self._claves.claves()

    @Slot(str, str)
    def guardarClaves(self, omdb, tmdb):
        self._claves.guardar(omdb, tmdb)

    def _consultar(self, trabajo):
        if self._consultando:
            return
        if not self.config.omdb_api_key:
            self.imdbRespondio.emit({"error": "Falta la clave de OMDb."})
            return
        omdb = Omdb(self.config.omdb_api_key)
        tmdb = Tmdb(self.config.tmdb_api_key) if self.config.tmdb_api_key else None
        self._consultando = True
        self.consultandoImdbChanged.emit()

        def correr():
            try:
                resultado = trabajo(omdb, tmdb)
            except ErrorRed as e:
                resultado = {"error": f"No se pudo consultar IMDb: {e}"}
            except Exception as e:
                resultado = {"error": f"{type(e).__name__}: {e}"}
            self._imdbListo.emit(resultado)

        threading.Thread(target=correr, daemon=True).start()

    def _imdb_listo(self, resultado):
        self._consultando = False
        self.consultandoImdbChanged.emit()
        if "aplicar" in resultado:
            pelicula_id, encontrados, bajado = resultado.pop("aplicar")
            fuente, local = self._resolver(pelicula_id)
            if fuente is None:
                resultado = {"error": "El disco de esta película ya no está."}
            else:
                aviso = edicion.aplicar_omdb(fuente.conn, fuente.biblioteca, local, encontrados, bajado)
                resultado["aviso"] = "\n\n".join(a for a in (resultado.get("aviso"), aviso) if a)
                self._posters_cambiaron()
                resultado["aplicado"] = True
        self.imdbRespondio.emit(resultado)

    # --- faltantes ---

    @Property(int, notify=contadoresChanged)
    def cantidadFaltantes(self):
        return len(db.faltantes(self.conn))

    @Slot(result="QVariantList")
    def faltantes(self):
        return [{"id": f["id"], "titulo": f["titulo"], "anio": f["year"] or 0, "carpeta": f["folder_path"],
                 "vista": bool(f["watched"]), "progreso": f["progreso_ms"] or 0}
                for f in db.faltantes(self.conn)]

    @Slot(result="QVariantList")
    def carpetasParaReasignar(self):
        return [{"id": f["id"], "titulo": f["titulo"], "anio": f["year"] or 0, "carpeta": f["folder_path"],
                 "busqueda": normalizar(f"{f['titulo']} {f['folder_path']}")}
                for f in db.activas_recientes(self.conn)]

    @Slot(str, result=str)
    def normalizar(self, texto):
        return normalizar(texto)

    @Slot(int, int, result=str)
    def reasignar(self, faltante_id, nueva_id):
        """El registro faltante toma la carpeta de `nueva_id`. Devuelve un error para mostrar, o ''."""
        aviso = edicion.fusionar(self.conn, self.config.biblioteca, faltante_id, nueva_id)
        self._recargar_catalogo()
        return aviso

    # --- escaneo ---

    @Property(bool, notify=escaneandoChanged)
    def escaneando(self):
        return self._hilo is not None

    @Slot()
    def escanear(self):
        if self._hilo is not None:
            if self._trabajo.sin_red:
                self._escanear_despues = True
            return
        self._iniciar_escaneo(sin_red=False)

    def _iniciar_escaneo(self, sin_red):
        self._hilo = QThread()
        self._trabajo = TrabajoEscaneo(self.config, sin_red)
        self._trabajo.moveToThread(self._hilo)
        self._hilo.started.connect(self._trabajo.correr)
        self._trabajo.progreso.connect(self.escaneoProgreso)
        self._trabajo.terminado.connect(self._escaneo_terminado)
        self._hilo.start()
        self.escaneandoChanged.emit()

    def _escaneo_terminado(self, informe):
        sin_red = self._trabajo.sin_red
        self._hilo.quit()
        self._hilo.wait()
        self._hilo = self._trabajo = None
        self._posters_cambiaron()
        self.escaneandoChanged.emit()
        if not sin_red:
            self.escaneoTerminado.emit(informe)
            return
        # Un error acá (ej. disco desconectado) no se muestra: el escaneo manual lo va a informar
        if informe.get("sumadas"):
            self.importacionTerminada.emit(informe["sumadas"])
        if self._escanear_despues:
            self._escanear_despues = False
            self.escanear()

    def cerrar(self):
        if self._hilo is not None:
            self._hilo.quit()
            self._hilo.wait()
        self._timer.stop()
        self._actualizacion.cerrar()
        self._reproduccion.cerrar()
        self._discos.cerrar()
        self._preferencias.sync()
        self.conn.close()
