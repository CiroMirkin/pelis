import sqlite3
from pathlib import Path

from ...shared import db

ESPERA_DB = 0.5  # segundos: la db del disco puede estar tomada por su propia app
TABLAS = ("peliculas", "posters", "personas", "pelicula_personas")


def esquema(conn):
    """{tabla: columnas} de las tablas que la compu espera."""
    return {t: {f["name"] for f in conn.execute(f"PRAGMA table_info({t})")} for t in TABLAS}


def _esquema_esperado():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(db.ESQUEMA)
    try:
        return esquema(conn)
    finally:
        conn.close()


ESQUEMA_ESPERADO = _esquema_esperado()


def abrir_db(ruta):
    """(conexión, escribible, bloqueada). La compu nunca migra la db del disco.

    Escribible si el esquema coincide con el esperado y nadie más la tiene tomada.
    """
    ruta = Path(ruta).resolve()
    solo_lectura = sqlite3.connect(ruta.as_uri() + "?mode=ro", uri=True, timeout=ESPERA_DB)
    solo_lectura.row_factory = sqlite3.Row
    try:
        coincide = esquema(solo_lectura) == ESQUEMA_ESPERADO
    except sqlite3.Error:
        coincide = False
    if not coincide:
        return solo_lectura, False, False
    rw = sqlite3.connect(ruta, timeout=ESPERA_DB)
    rw.row_factory = sqlite3.Row
    try:
        rw.execute("BEGIN IMMEDIATE")
        rw.rollback()
    except sqlite3.OperationalError as e:
        rw.close()
        return solo_lectura, False, "locked" in str(e)
    solo_lectura.close()
    rw.execute("PRAGMA foreign_keys = ON")
    return rw, True, False
