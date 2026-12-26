import pytest
import requests

from pelis.shared.errores import ErrorRed
from pelis.features.metadatos.tmdb import Tmdb


class RespuestaFalsa:
    def __init__(self, status_code):
        self.status_code = status_code


class SesionFalsa:
    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.pedidos = []

    def get(self, url, params, timeout):
        self.pedidos.append(params)
        return self.respuesta


def tmdb_con(status_code):
    tmdb = Tmdb("k1")
    tmdb.sesion = SesionFalsa(RespuestaFalsa(status_code))
    return tmdb


def test_clave_aceptada_es_valida():
    assert tmdb_con(200).clave_valida() is True


def test_clave_rechazada_no_es_valida():
    assert tmdb_con(401).clave_valida() is False


@pytest.mark.parametrize("status", [429, 500, 503])
def test_error_del_servidor_no_dice_si_la_clave_sirve(status):
    with pytest.raises(ErrorRed):
        tmdb_con(status).clave_valida()


def test_la_clave_se_envia_en_la_consulta():
    tmdb = tmdb_con(200)
    tmdb.clave_valida()
    assert tmdb.sesion.pedidos[0]["api_key"] == "k1"


# --- país de origen ---

class RespuestaJson:
    def __init__(self, datos):
        self.datos = datos

    def raise_for_status(self):
        pass

    def json(self):
        return self.datos


class SesionPorUrl:
    """Responde según la URL pedida y una URL sin respuesta es un error de red."""

    def __init__(self, respuestas):
        self.respuestas = respuestas

    def get(self, url, params, timeout):
        if url not in self.respuestas:
            raise requests.ConnectionError("sin red")
        return RespuestaJson(self.respuestas[url])


FIND_VIDEODROME = "https://api.themoviedb.org/3/find/tt0086541"
PELI_VIDEODROME = "https://api.themoviedb.org/3/movie/837"


def tmdb_respondiendo(respuestas):
    tmdb = Tmdb("k1")
    tmdb.sesion = SesionPorUrl(respuestas)
    return tmdb


def test_pais_es_el_de_origen_aunque_haya_varios_de_produccion():
    tmdb = tmdb_respondiendo({
        FIND_VIDEODROME: {"movie_results": [{"id": 837}]},
        PELI_VIDEODROME: {"origin_country": ["CA"], "production_countries": [
            {"iso_3166_1": "US", "name": "United States of America"}, {"iso_3166_1": "CA", "name": "Canada"}]},
    })
    assert tmdb.pais("tt0086541") == "Canada"


def test_pais_de_origen_que_no_figura_en_produccion_cae_al_primero_de_produccion():
    tmdb = tmdb_respondiendo({
        FIND_VIDEODROME: {"movie_results": [{"id": 837}]},
        PELI_VIDEODROME: {"origin_country": ["XX"], "production_countries": [{"iso_3166_1": "CA", "name": "Canada"}]},
    })
    assert tmdb.pais("tt0086541") == "Canada"


def test_sin_pais_de_origen_usa_el_primero_de_produccion():
    tmdb = tmdb_respondiendo({
        FIND_VIDEODROME: {"movie_results": [{"id": 837}]},
        PELI_VIDEODROME: {"production_countries": [{"iso_3166_1": "CA", "name": "Canada"}]},
    })
    assert tmdb.pais("tt0086541") == "Canada"


def test_devuelve_el_nombre_de_pais_crudo_de_tmdb():
    tmdb = tmdb_respondiendo({
        FIND_VIDEODROME: {"movie_results": [{"id": 837}]},
        PELI_VIDEODROME: {"origin_country": ["HK"], "production_countries": [
            {"iso_3166_1": "HK", "name": "Hong Kong SAR China"}, {"iso_3166_1": "FR", "name": "France"}]},
    })
    assert tmdb.pais("tt0086541") == "Hong Kong SAR China"


def test_peli_que_tmdb_no_tiene_no_tiene_pais():
    assert tmdb_respondiendo({FIND_VIDEODROME: {"movie_results": []}}).pais("tt0086541") is None


def test_peli_sin_paises_en_tmdb_no_tiene_pais():
    tmdb = tmdb_respondiendo({
        FIND_VIDEODROME: {"movie_results": [{"id": 837}]},
        PELI_VIDEODROME: {"origin_country": [], "production_countries": []},
    })
    assert tmdb.pais("tt0086541") is None


def test_pais_sin_red_es_error_de_red():
    with pytest.raises(ErrorRed):
        tmdb_respondiendo({}).pais("tt0086541")
