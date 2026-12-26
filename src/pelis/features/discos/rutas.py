from pathlib import Path


def es_archivo(ruta):
    """Un punto de montaje del sistema (ej. /boot/efi) puede negar el acceso: eso es que no hay disco ahí."""
    try:
        return Path(ruta).is_file()
    except OSError:
        return False


def es_carpeta(ruta):
    try:
        return Path(ruta).is_dir()
    except OSError:
        return False
