import sqlite3

from pelis.shared import db


def crear_disco(raiz, nombre="Disco", peliculas=("Alien",), con_toml=True, con_duracion=True, archivos=()):
    """Un disco con su propia app: app/pelis.db, app/pelis.toml y la carpeta de películas al lado.
    `archivos` se crean dentro de la carpeta de cada película."""
    disco = raiz / nombre
    (disco / "app").mkdir(parents=True)
    (disco / "Peliculas").mkdir()
    if con_toml:
        (disco / "app" / "pelis.toml").write_text('biblioteca = "../Peliculas"\n')
    conn = db.conectar(disco / "app" / "pelis.db")
    for titulo in peliculas:
        (disco / "Peliculas" / titulo).mkdir()
        (disco / "Peliculas" / titulo / f"{titulo}.mp4").touch()
        for archivo in archivos:
            (disco / "Peliculas" / titulo / archivo).touch()
        pid = db.insertar_pelicula(conn, titulo, 1979, titulo, f"{titulo}/{titulo}.mp4")
        if con_duracion:
            db.guardar_duracion(conn, pid, 1000)
    conn.commit()
    conn.close()
    return disco


def en_solo_lectura(disco):
    """Le agrega a la db una columna que esta versión no conoce, así que la compu la abre en solo lectura."""
    conn = sqlite3.connect(disco / "app" / "pelis.db")
    conn.execute("ALTER TABLE peliculas ADD COLUMN de_otra_version TEXT")
    conn.commit()
    conn.close()
