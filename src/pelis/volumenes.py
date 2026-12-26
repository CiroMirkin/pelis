from pathlib import Path


def volumenes_montados():
    """[(raíz, etiqueta)] de lo montado. Sin nombre de volumen, la etiqueta es el nombre de la carpeta de montaje."""
    from PySide6.QtCore import QStorageInfo

    res = []
    for v in QStorageInfo.mountedVolumes():
        if not (v.isValid() and v.isReady()):
            continue
        raiz = Path(v.rootPath())
        res.append((raiz, v.name() or raiz.name or str(raiz).rstrip("\\/")))
    return res
