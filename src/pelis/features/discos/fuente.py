import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .ids_globales import id_global
from .rutas import es_archivo, es_carpeta


@dataclass
class Fuente:
    """Una db con su biblioteca: la de la compu (indice 0, sin etiqueta) o la de un disco."""
    indice: int
    etiqueta: str
    app_dir: Path
    biblioteca: Path
    conn: sqlite3.Connection
    escribible: bool = True
    bloqueada: bool = False  # solo lectura porque la db estaba tomada y no por su esquema
    clave: str = ""

    def global_id(self, id_local):
        return id_global(self.indice, id_local)

    def sigue(self):
        """Si el disco sigue ahí: la db y la carpeta de películas existen."""
        try:
            return es_archivo(self.app_dir / "pelis.db") and es_carpeta(self.biblioteca)
        except OSError:
            return False

    def cerrar(self):
        try:
            self.conn.close()
        except sqlite3.Error:
            pass
