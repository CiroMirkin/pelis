import pytest

from pelis.features.reproduccion.idioma import idioma_de


@pytest.mark.parametrize("texto, esperado", [
    ("Alien.spa", "es"),
    ("Alien.Español", "es"),
    ("Latino", "es"),
    ("Castellano Forzados", "es"),
    ("Spanish", "es"),
    ("English SDH", "en"),
    ("Alien.eng", "en"),
    ("Alien 1979", None),
    ("Ukrainian", None),
    ("", None),
    (None, None),
])
def test_idioma_de(texto, esperado):
    assert idioma_de(texto) == esperado


def test_idioma_de_con_preferido():
    assert idioma_de("English", "es") is None
    assert idioma_de("English", "en") == "en"
    assert idioma_de("Alien.fr", "fr") == "fr"
