import pytest

from pelis.features.metadatos.busqueda import anio_valido, imdb_id, separar_anio


@pytest.mark.parametrize("texto, esperado", [
    ("tt0078748", "tt0078748"),
    ("https://www.imdb.com/title/tt0078748/?ref_=fn_al_tt_1", "tt0078748"),
    ("TT12345678", "tt12345678"),
    ("Alien [tt0078748]", "tt0078748"),
    ("tt", None),
    ("tt123", None),
    ("", None),
    (None, None),
    ("Alien 1979", None),
])
def test_imdb_id_de(texto, esperado):
    assert imdb_id(texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("Alien 1979", ("Alien", 1979)),
    ("Alien (1979)", ("Alien", 1979)),
    ("Alien", ("Alien", None)),
    ("1917", ("1917", None)),
    ("2001 1968", ("2001", 1968)),
    ("Película 1879", ("Película 1879", None)),
    ("Película 2101", ("Película 2101", None)),
    ("Película 1880", ("Película", 1880)),
    ("Película 2100", ("Película", 2100)),
])
def test_separar_anio(texto, esperado):
    assert separar_anio(texto) == esperado


def test_anio_valido():
    assert [anio_valido(a) for a in (1879, 1880, 2100, 2101)] == [False, True, True, False]
