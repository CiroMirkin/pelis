import pytest
import requests

from pelis.features.actualizacion import actualizacion
from pelis.shared.errores import ErrorRed


@pytest.mark.parametrize("tag, actual, esperado", [
    ("v0.2.0", "0.1.0", True),
    ("v0.1.0", "0.1.0", False),
    ("v0.1.0", "0.2.0", False),
    ("v0.10.0", "0.9.0", True),     # numérico, no alfabético
    ("v0.2.0", "0.2.0-rc2", True),  # la final le gana a su RC
    ("v0.2.0-rc1", "0.2.0", False),
    ("v0.2.0-rc2", "0.2.0-rc1", True),
    ("v0.2.0-rc1", "0.1.5", True),
    ("nightly", "0.1.0", False),
    ("v0.2.0", "dev", False),
])
def test_es_mas_nueva(tag, actual, esperado):
    assert actualizacion.es_mas_nueva(tag, actual) is esperado


class Respuesta:
    def __init__(self, status_code=200, datos=None, error=None):
        self.status_code = status_code
        self.datos = datos
        self.error = error

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        if self.error:
            raise self.error
        return self.datos


class Sesion:
    def __init__(self, respuesta=None, error=None):
        self.respuesta = respuesta
        self.error = error
        self.urls = []

    def get(self, url, **_):
        self.urls.append(url)
        if self.error:
            raise self.error
        return self.respuesta


RELEASE = {
    "tag_name": "v0.3.0",
    "body": "## Nuevo\n\n- Buscar actualización",
    "assets": [
        {"name": "Pelis-windows-v0.3.0-portable.zip", "browser_download_url": "https://x/win.zip"},
        {"name": "SHA256SUMS", "browser_download_url": "https://x/SHA256SUMS"},
    ],
}


def test_hay_version_nueva():
    sesion = Sesion(Respuesta(datos=RELEASE))
    assert actualizacion.buscar(sesion, actual="0.2.0") == {
        "version": "0.3.0",
        "notas": "## Nuevo\n\n- Buscar actualización",
        "paquetes": {"Pelis-windows-v0.3.0-portable.zip": "https://x/win.zip", "SHA256SUMS": "https://x/SHA256SUMS"},
    }
    assert sesion.urls == [actualizacion.API]


def test_al_dia():
    assert actualizacion.buscar(Sesion(Respuesta(datos=RELEASE)), actual="0.3.0") is None


def test_sin_releases_es_al_dia():
    assert actualizacion.buscar(Sesion(Respuesta(status_code=404)), actual="0.1.0") is None


@pytest.mark.parametrize("sesion", [
    Sesion(error=requests.ConnectionError("sin red")),
    Sesion(error=requests.Timeout("timeout")),
    Sesion(Respuesta(status_code=503)),
    Sesion(Respuesta(error=ValueError("no es JSON"))),
    Sesion(Respuesta(datos={"message": "API rate limit exceeded"})),
])
def test_sin_conexion_o_respuesta_rara(sesion):
    with pytest.raises(ErrorRed):
        actualizacion.buscar(sesion, actual="0.1.0")


TODAS = [
    {"tag_name": "v0.2.0", "draft": False, "body": "final", "assets": []},
    {"tag_name": "v0.3.0-rc2", "draft": False, "body": "rc2", "assets": []},
    {"tag_name": "v0.3.0-rc1", "draft": False, "body": "rc1", "assets": []},
    {"tag_name": "v0.4.0", "draft": True, "body": "borrador", "assets": []},
]


def test_con_prerelease_toma_la_mas_nueva_rc_incluidas():
    sesion = Sesion(Respuesta(datos=TODAS))
    assert actualizacion.buscar(sesion, actual="0.2.0", prerelease=True)["version"] == "0.3.0-rc2"
    assert sesion.urls == [actualizacion.API_TODAS]


def test_con_prerelease_al_dia_y_sin_releases():
    assert actualizacion.buscar(Sesion(Respuesta(datos=TODAS)), actual="0.3.0-rc2", prerelease=True) is None
    assert actualizacion.buscar(Sesion(Respuesta(datos=[])), actual="0.1.0", prerelease=True) is None


def test_desde_una_rc_se_actualiza_a_su_final():
    final = {"tag_name": "v0.3.0", "body": "", "assets": []}
    assert actualizacion.buscar(Sesion(Respuesta(datos=final)), actual="0.3.0-rc2")["version"] == "0.3.0"
