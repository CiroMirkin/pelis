from .catalogo import url_poster


class Recomendacion:
    """La película que se ofrece a pedido, una por apertura. Cada método devuelve si `datos` cambió."""

    def __init__(self):
        self.datos = {}
        self.usada = False  # ya se pidió en esta apertura; cerrar la franja no la devuelve

    def elegir(self, fila, biblioteca):
        """Se elige una vez por apertura; sin `fila` (sin candidatas) no se gasta."""
        if self.usada or fila is None:
            return False
        self.usada = True
        self.datos = {
            "id": fila["id"],
            "titulo": fila["titulo"],
            "anio": fila["year"] or 0,
            "genero": fila["genero"] or "",
            "duracion": fila["duracion_ms"] or 0,
            "poster": url_poster(biblioteca, fila["poster"]),
        }
        return True

    def cerrar(self):
        if not self.datos:
            return False
        self.datos = {}
        return True

    def empezo(self, pelicula_id):
        # Una vez empezada o vista, la recomendación ya cumplió
        return self.datos.get("id") == pelicula_id and self.cerrar()

    def poster(self, url):
        if not self.datos or url == self.datos["poster"]:
            return False
        self.datos = {**self.datos, "poster": url}
        return True

    def duracion(self, pelicula_id, ms):
        if self.datos.get("id") != pelicula_id or ms == self.datos["duracion"]:
            return False
        self.datos = {**self.datos, "duracion": ms}
        return True
