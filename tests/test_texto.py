import pytest

from pelis.shared.texto import normalizar


@pytest.mark.parametrize("texto, esperado", [
    ("Pedro Almodóvar", "pedro almodovar"),
    ("ÉL", "el"),
    ("Peña", "pena"),
    ("Kill Bill Vol. 1", "kill bill vol. 1"),
])
def test_normalizar(texto, esperado):
    assert normalizar(texto) == esperado
