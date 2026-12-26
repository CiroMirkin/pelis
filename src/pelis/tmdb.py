"""Cliente de TMDb (https://www.themoviedb.org) que se usa para la sinopsis en español y el país de origen."""

import requests

from .metadatos import nombre_pais
from .errores import ErrorRed

URL = "https://api.themoviedb.org/3/find/{imdb_id}"
URL_PELICULA = "https://api.themoviedb.org/3/movie/{id}"
URL_CONFIGURACION = "https://api.themoviedb.org/3/configuration"
TIMEOUT = 15


class Tmdb:
    def __init__(self, api_key):
        self.api_key = api_key
        self.sesion = requests.Session()

    def sinopsis(self, imdb_id, idiomas):
        """Primera sinopsis no vacía en el orden de `idiomas` (ej. ["es-MX", "es-ES"]).

        Devuelve (texto, idioma) o (None, None) si TMDb no la tiene en ninguno.
        """
        for idioma in idiomas:
            resultados = self._buscar(imdb_id, idioma)
            texto = (resultados[0].get("overview") or "").strip() if resultados else ""
            if texto:
                return texto, idioma
        return None, None

    def pais(self, imdb_id):
        """El país de origen es la nacionalidad que muestra FilmAffinity aunque la peli sea una coproducción.

        Devuelve el nombre en inglés porque paises.js busca la bandera por el nombre en inglés.
        """
        resultados = self._buscar(imdb_id)
        if not resultados:
            return None
        peli = self._pedir(URL_PELICULA.format(id=resultados[0]["id"]), {})
        produccion = peli.get("production_countries") or []
        origen = (peli.get("origin_country") or [None])[0]
        nombres = [c.get("name") for c in produccion if c.get("iso_3166_1") == origen] or [c.get("name") for c in produccion]
        return nombre_pais(nombres[0]) if nombres else None

    def _buscar(self, imdb_id, idioma=None):
        params = {"external_source": "imdb_id"} | ({"language": idioma} if idioma else {})
        return self._pedir(URL.format(imdb_id=imdb_id), params).get("movie_results") or []

    def _pedir(self, url, params):
        try:
            r = self.sesion.get(url, params={"api_key": self.api_key, **params}, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            raise ErrorRed(str(e)) from e

    def clave_valida(self):
        """Lanza ErrorRed si no se pudo saber (sin red, error del servidor...)."""
        try:
            r = self.sesion.get(URL_CONFIGURACION, params={"api_key": self.api_key}, timeout=TIMEOUT)
        except requests.RequestException as e:
            raise ErrorRed(str(e)) from e
        if r.status_code == 200:
            return True
        if r.status_code == 401:
            return False
        raise ErrorRed(f"HTTP {r.status_code}")
