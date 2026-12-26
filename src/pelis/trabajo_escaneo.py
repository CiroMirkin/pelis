from dataclasses import asdict

from PySide6.QtCore import QObject, Signal, Slot

from .shared import db
from .features.metadatos import poster
from .escaneo import escanear, importar_sin_red
from .features.metadatos import Omdb
from .features.metadatos import Tmdb


def _aviso_archivos(sin_escribir):
    if len(sin_escribir) <= 1:
        return "".join(aviso for _, aviso in sin_escribir)
    return (f"No se pudo escribir pelis.json en {len(sin_escribir)} carpetas, entre ellas «{sin_escribir[0][0]}». "
            "Los datos quedaron guardados y se reintenta en el próximo escaneo.")


class TrabajoEscaneo(QObject):
    progreso = Signal(int, int, str)
    terminado = Signal("QVariantMap")

    def __init__(self, config, sin_red=False):
        super().__init__()
        self.config = config
        self.sin_red = sin_red

    @Slot()
    def correr(self):
        try:
            conn = db.conectar(self.config.db_path)
            try:
                if self.sin_red:
                    informe = importar_sin_red(conn, self.config.biblioteca)
                    poster.rotar(conn, self.config.biblioteca)
                    self.terminado.emit({"sumadas": informe.agregadas + len(informe.reactivadas), "error": ""})
                    return
                omdb = Omdb(self.config.omdb_api_key) if self.config.omdb_api_key else None
                tmdb = Tmdb(self.config.tmdb_api_key) if self.config.tmdb_api_key else None
                informe = escanear(conn, self.config.biblioteca, omdb, self.progreso.emit,
                                   tmdb, self.config.idiomas_sinopsis)
            finally:
                conn.close()
        except Exception as e:  # el informe muestra el error en vez de dejar el diálogo colgado
            self.terminado.emit({"error": f"{type(e).__name__}: {e}"})
            return
        datos = asdict(informe)
        self.terminado.emit({
            "agregadas": datos["agregadas"],
            "noEncontradas": datos["no_encontradas"],
            "pendientes": datos["pendientes"],
            "faltantes": datos["faltantes"],
            "reactivadas": datos["reactivadas"],
            "reasignadas": [f"{v} → {n}" for v, n in datos["reasignadas"]],
            "problemas": [{"carpeta": c, "motivo": m} for c, m in datos["problemas"]],
            "desdeArchivo": datos["desde_archivo"],
            "archivosInvalidos": [{"carpeta": c, "motivo": m} for c, m in datos["archivos_invalidos"]],
            "sinClaveOmdb": not self.config.omdb_api_key,
            "aviso": "\n\n".join(a for a in (datos["aviso_omdb"], datos["aviso_tmdb"],
                                               _aviso_archivos(datos["archivos_sin_escribir"])) if a),
            "error": "",
        })
