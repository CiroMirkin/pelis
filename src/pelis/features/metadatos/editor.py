import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

from ...shared import db
from ...shared.errores import ErrorRed
from . import busqueda, edicion, metadatos, poster
from .omdb import Omdb
from .tmdb import Tmdb

SOLO_LECTURA = "Este disco está en solo lectura: no se puede cambiar nada de sus películas."


class Editor(QObject):
    guardo = Signal()
    aplico = Signal()  # además de los datos puede haber cambiado el póster
    consultandoImdbChanged = Signal()
    # Resultado de una consulta a IMDb: {error} | {candidatos} | {aplicado, aviso}
    imdbRespondio = Signal("QVariantMap")
    _consultaLista = Signal(object)  # desde el hilo de la consulta y se procesa en el de la UI

    def __init__(self, config, resolver, *, crear_omdb=Omdb, crear_tmdb=Tmdb, parent=None):
        super().__init__(parent)
        self._config = config
        self._resolver = resolver
        self._crear_omdb = crear_omdb
        self._crear_tmdb = crear_tmdb
        self._consultando = False
        self._consultaLista.connect(self._consulta_lista)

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
            "conClave": bool(self._config.omdb_api_key),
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
        self.guardo.emit()
        return aviso

    @Property(bool, notify=consultandoImdbChanged)
    def consultandoImdb(self):
        return self._consultando

    @Slot(str, result=str)
    def imdbIdDe(self, texto):
        """Devuelve '' si no hay ID porque QML no tiene None."""
        return busqueda.imdb_id(texto) or ""

    @Slot(int, str)
    def buscarEnImdb(self, pelicula_id, texto):
        """Con un IMDb ID (o un link) trae los datos de esa película; con un título, lista candidatos."""
        imdb_id = busqueda.imdb_id(texto)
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
        idiomas = self._config.idiomas_sinopsis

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

    def _consultar(self, trabajo):
        if self._consultando:
            return
        if not self._config.omdb_api_key:
            self.imdbRespondio.emit({"error": "Falta la clave de OMDb."})
            return
        omdb = self._crear_omdb(self._config.omdb_api_key)
        tmdb = self._crear_tmdb(self._config.tmdb_api_key) if self._config.tmdb_api_key else None
        self._consultando = True
        self.consultandoImdbChanged.emit()

        def correr():
            try:
                resultado = trabajo(omdb, tmdb)
            except ErrorRed as e:
                resultado = {"error": f"No se pudo consultar IMDb: {e}"}
            except Exception as e:
                resultado = {"error": f"{type(e).__name__}: {e}"}
            self._consultaLista.emit(resultado)

        threading.Thread(target=correr, daemon=True).start()

    def _consulta_lista(self, resultado):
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
                self.aplico.emit()
                resultado["aplicado"] = True
        self.imdbRespondio.emit(resultado)
