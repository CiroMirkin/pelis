import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instalacion:
    """Lugares del build: raiz/pelis-app/app/<win|linux>/, los mismos que arman build_win.bat y build_linux.sh.

    `app/` la comparten los dos sistemas, así que todo lo de una actualización lleva el nombre del sistema.
    """

    programa: Path

    @property
    def sistema(self):
        return self.programa.name

    @property
    def windows(self):
        return self.sistema == "win"

    @property
    def app(self):
        return self.programa.parent

    @property
    def raiz(self):
        return self.app.parent.parent

    @property
    def descarga(self):
        return self.app / f"actualizacion-{self.sistema}"

    @property
    def anterior(self):
        return self.app / f"{self.sistema}.anterior"

    @property
    def testigo(self):
        return self.app / f"actualizando-{self.sistema}"

    @property
    def ejecutable(self):
        return "pelis.exe" if self.windows else "pelis"

    @property
    def lanzador(self):
        return "Pelis.bat" if self.windows else "pelis.sh"

    def paquete(self, version):
        return f"Pelis-windows-v{version}-portable.zip" if self.windows else f"Pelis-linux-v{version}-portable.tar.gz"


def instalacion_actual():
    return Instalacion(Path(sys.executable).resolve().parent)
