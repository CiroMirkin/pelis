from dataclasses import dataclass
from pathlib import Path


@dataclass
class Entrada:
    """Un disco visible para el usuario, esté abierto, oculto o descartado."""
    clave: str
    app_dir: Path
    etiqueta: str
    manual: bool
    oculto: bool = False
