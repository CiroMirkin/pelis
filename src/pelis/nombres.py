import re

from .features.metadatos import imdb_id

# Acepta cualquier cantidad de dígitos para sacar `[tt123]` del título aunque el ID se descarte
RE_IMDB_CARPETA = re.compile(r"\[tt\d+\]", re.IGNORECASE)
RE_ANIO_FINAL = re.compile(r"^(.*?)\s*\((\d{4})\)$")
RE_ANIO_INICIAL = re.compile(r"^\((\d{4})\)\s*(.+)$")
RE_ANIO_SUELTO = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")


def parsear_carpeta(nombre):
    """'Alien (1979) [tt0078748]' -> ('Alien', 1979, 'tt0078748'). Año e ID son opcionales."""
    imdb = imdb_id(" ".join(RE_IMDB_CARPETA.findall(nombre)))
    resto = RE_IMDB_CARPETA.sub("", nombre).strip()
    if m := RE_ANIO_FINAL.match(resto):
        titulo, anio = m.group(1), int(m.group(2))
    elif m := RE_ANIO_INICIAL.match(resto):
        titulo, anio = m.group(2), int(m.group(1))
    else:
        titulo, anio = resto, None
    return titulo.strip(), anio, imdb


def parsear_video(nombre_archivo):
    """'Red.Desert.1964.1080p.BluRay.mp4' -> ('Red Desert', 1964). Sin año -> (None, None)."""
    base = nombre_archivo.rsplit(".", 1)[0] if "." in nombre_archivo else nombre_archivo
    base = base.replace(".", " ").replace("_", " ")
    for m in RE_ANIO_SUELTO.finditer(base):
        titulo = base[: m.start()].strip(" -([")
        if titulo:
            return " ".join(titulo.split()), int(m.group(1))
    return None, None
