from datetime import date

from PySide6.QtCore import Property, QAbstractListModel, QModelIndex, Qt, Signal, Slot

from ..metadatos import metadatos
from .catalogo import CLAVES_TARJETA, duraciones, en_periodo, es_incompleta, horas, periodos, tarjeta
from ...ids_globales import id_global
from ...shared.nombres import normalizar


class ModeloCatalogo(QAbstractListModel):
    ROLES = {Qt.UserRole + 1 + i: clave.encode() for i, clave in enumerate(CLAVES_TARJETA)}

    periodosChanged = Signal()
    periodoChanged = Signal()
    duracionesChanged = Signal()
    duracionChanged = Signal()
    paisesChanged = Signal()
    paisChanged = Signal()
    vistasChanged = Signal()
    incompletasChanged = Signal()

    def __init__(self, parent=None, anio_actual=None):
        super().__init__(parent)
        self._todas = []
        self._filas = []
        self._palabras = []
        self._vistas = "todas"  # "todas", "vistas" o "noVistas"
        self._anio_actual = anio_actual  # None = el de hoy
        self._periodo = ""  # "" = todos, "1960s" = una década, "2025" = un año
        self._periodos = []
        self._duracion = ""  # "" = todas, "2" = las de 2 h
        self._duraciones = []
        self._pais = ""  # "" = todos
        self._paises = []
        self._solo_incompletas = False

    def recargar(self, filas, biblioteca, discos=()):
        self._todas = self._tarjetas(filas, biblioteca, 0)
        if discos:
            for filas_disco, biblioteca_disco, indice in discos:
                self._todas += self._tarjetas(filas_disco, biblioteca_disco, indice)
            # Cada db viene ordenada por separado entonces se ordena de nuevo como lo hace db.catalogo
            self._todas.sort(key=lambda t: (t["vista"], not (t["progreso"] > 0 and not t["vista"]),
                                            t["titulo"].casefold()))
        self.incompletasChanged.emit()
        # Solo las épocas presentes en la biblioteca, nunca vacías
        opciones = [{"clave": c, "etiqueta": e}
                    for c, e in periodos([f["anio"] for f in self._todas], self._anio_actual or date.today().year)]
        if opciones != self._periodos:
            self._periodos = opciones
            self.periodosChanged.emit()
        if self._periodo and self._periodo not in [o["clave"] for o in opciones]:
            self._periodo = ""
            self.periodoChanged.emit()
        opciones = [{"clave": c, "etiqueta": e} for c, e in duraciones([f["_horas"] for f in self._todas])]
        if opciones != self._duraciones:
            self._duraciones = opciones
            self.duracionesChanged.emit()
        if self._duracion and self._duracion not in [o["clave"] for o in opciones]:
            self._duracion = ""
            self.duracionChanged.emit()
        opciones = [{"clave": p, "etiqueta": p} for p in sorted({f["_pais"] for f in self._todas if f["_pais"]})]
        if opciones != self._paises:
            self._paises = opciones
            self.paisesChanged.emit()
        if self._pais and self._pais not in [o["clave"] for o in opciones]:
            self._pais = ""
            self.paisChanged.emit()
        self._aplicar()

    @staticmethod
    def _tarjetas(filas, biblioteca, indice):
        return [
            {
                **tarjeta({**dict(f), "id": id_global(indice, f["id"])}, biblioteca),
                "_busqueda": normalizar(f"{f['titulo']} | {f['personas'] or ''}"),
                "_incompleta": es_incompleta(f, biblioteca),
                "_horas": horas(f["duracion_ms"]),
                "_pais": metadatos.primer_pais(f["pais"]),
            }
            for f in filas
        ]

    @Property(list, notify=periodosChanged)
    def periodos(self):
        return self._periodos

    @Property(str, notify=periodoChanged)
    def periodo(self):
        return self._periodo

    @Property(list, notify=duracionesChanged)
    def duraciones(self):
        return self._duraciones

    @Property(str, notify=duracionChanged)
    def duracion(self):
        return self._duracion

    @Property(list, notify=paisesChanged)
    def paises(self):
        return self._paises

    @Property(str, notify=paisChanged)
    def pais(self):
        return self._pais

    @Property(str, notify=vistasChanged)
    def vistas(self):
        return self._vistas

    def _poner_vistas(self, cuales):
        if cuales != self._vistas:
            self._vistas = cuales
            self.vistasChanged.emit()

    @Slot(str)
    def filtrarPeriodo(self, clave):
        if clave != self._periodo:
            self._periodo = clave
            self.periodoChanged.emit()
            # Elegir otra época es pedir algo nuevo entonces se suelta el filtro de vistas
            if clave:
                self._poner_vistas("todas")
        self._aplicar()

    @Slot(str)
    def filtrarDuracion(self, clave):
        if clave != self._duracion:
            self._duracion = clave
            self.duracionChanged.emit()
            # Pedir una duración nueva suelta el filtro de vistas igual que la época
            if clave:
                self._poner_vistas("todas")
        self._aplicar()

    @Slot(str)
    def filtrarPais(self, clave):
        if clave != self._pais:
            self._pais = clave
            self.paisChanged.emit()
            if clave:
                self._poner_vistas("todas")
        self._aplicar()

    @Property(int, notify=incompletasChanged)
    def cantidadIncompletas(self):
        return sum(f["_incompleta"] for f in self._todas)

    @Property(bool, notify=incompletasChanged)
    def soloIncompletas(self):
        return self._solo_incompletas

    @Slot(bool)
    def filtrarIncompletas(self, solo):
        """Deja solo las películas sin datos o sin portada."""
        self._solo_incompletas = solo
        self.incompletasChanged.emit()
        self._aplicar()

    @Slot(str)
    def filtrar(self, texto):
        """Deja las películas cuyo título, director o reparto contienen todas las palabras de `texto`."""
        palabras = normalizar(texto).split()
        # Buscar otra cosa es pedir algo nuevo entonces se suelta el filtro de vistas para que no esconda el resultado.
        # Repetir la misma búsqueda (Enter, ↓, la espera de 300 ms) no lo toca.
        if palabras and palabras != self._palabras:
            self._poner_vistas("todas")
        self._palabras = palabras
        self._aplicar()

    @Slot(str)
    def filtrarVistas(self, cuales):
        self._poner_vistas(cuales if cuales in ("todas", "vistas", "noVistas") else "todas")
        self._aplicar()

    def _aplicar(self):
        vista = {"vistas": True, "noVistas": False}.get(self._vistas)
        self.beginResetModel()
        self._filas = [
            f for f in self._todas
            if (vista is None or f["vista"] == vista)
            and en_periodo(f["anio"], self._periodo)
            and (not self._duracion or str(f["_horas"]) == self._duracion)
            and (not self._pais or f["_pais"] == self._pais)
            and (not self._solo_incompletas or f["_incompleta"])
            and all(p in f["_busqueda"] for p in self._palabras)
        ]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._filas)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or role not in self.ROLES:
            return None
        return self._filas[index.row()][self.ROLES[role].decode()]

    def roleNames(self):
        return self.ROLES
