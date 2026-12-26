import hashlib

import requests

from .actualizacion import TIMEOUT
from ...shared.errores import ErrorRed

CHUNK = 1 << 16


class ErrorActualizacion(Exception):
    """La actualización no se puede aplicar; el mensaje es para el usuario."""


class Cancelado(Exception):
    """El usuario canceló la descarga."""


def leer_sumas(texto):
    """Formato de sha256sum: '<hash>  <nombre>' por línea -> {nombre: hash}."""
    sumas = {}
    for linea in texto.splitlines():
        partes = linea.split(maxsplit=1)
        if len(partes) == 2:
            sumas[partes[1].lstrip("*")] = partes[0].lower()
    return sumas


def sha256(archivo):
    h = hashlib.sha256()
    with open(archivo, "rb") as f:
        for bloque in iter(lambda: f.read(CHUNK), b""):
            h.update(bloque)
    return h.hexdigest()


def descargar(sesion, url, destino, progreso=lambda fraccion: None, cancelado=lambda: False):
    try:
        with sesion.get(url, stream=True, timeout=TIMEOUT) as r:
            r.raise_for_status()
            total = int(r.headers.get("Content-Length") or 0)
            hecho = 0
            with open(destino, "wb") as f:
                for bloque in r.iter_content(CHUNK):
                    if cancelado():
                        raise Cancelado()
                    f.write(bloque)
                    hecho += len(bloque)
                    if total:
                        progreso(min(hecho / total, 1.0))
    except requests.RequestException as e:
        raise ErrorRed(str(e)) from e


def bajar_verificado(sesion, nueva, nombre, carpeta, progreso, cancelado):
    urls = nueva["paquetes"]
    if nombre not in urls or "SHA256SUMS" not in urls:
        raise ErrorActualizacion(f"La versión {nueva['version']} no trae el paquete para este sistema.")
    sumas_archivo = carpeta / "SHA256SUMS"
    descargar(sesion, urls["SHA256SUMS"], sumas_archivo, cancelado=cancelado)
    esperado = leer_sumas(sumas_archivo.read_text(encoding="utf-8")).get(nombre)
    archivo = carpeta / nombre
    descargar(sesion, urls[nombre], archivo, progreso, cancelado)
    if esperado is None or sha256(archivo) != esperado:
        raise ErrorActualizacion("La descarga llegó dañada (no coincide con SHA256SUMS). Probá de nuevo.")
    return archivo
