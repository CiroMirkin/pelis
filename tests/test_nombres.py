import pytest

from pelis.features.escaneo.nombres import parsear_carpeta, parsear_video


@pytest.mark.parametrize("nombre, esperado", [
    ("Alien (1979)", ("Alien", 1979, None)),
    ("(1979) Alien", ("Alien", 1979, None)),
    ("Alien (1979) [tt0078748]", ("Alien", 1979, "tt0078748")),
    ("Gatillero (2025) [TT1234567]", ("Gatillero", 2025, "tt1234567")),
    ("Alien [tt123]", ("Alien", None, None)),
    ("Kill Bill Vol. 1 (2003)", ("Kill Bill Vol. 1", 2003, None)),
    ("Red Desert (1964)", ("Red Desert", 1964, None)),
    ("Punch-Drunk Love", ("Punch-Drunk Love", None, None)),
    ("2001 A Space Odyssey (1968)", ("2001 A Space Odyssey", 1968, None)),
])
def test_parsear_carpeta(nombre, esperado):
    assert parsear_carpeta(nombre) == esperado


@pytest.mark.parametrize("archivo, esperado", [
    ("Red.Desert.1964.1080p.BluRay.x264-[YTS.AM].mp4", ("Red Desert", 1964)),
    ("Alpha (2025) 1080p .mkv", ("Alpha", 2025)),
    ("Alien.Romulus.2024.1080p.WEB.mkv", ("Alien Romulus", 2024)),
    ("2001.A.Space.Odyssey.1968.mkv", ("2001 A Space Odyssey", 1968)),
    ("Blade_Runner_1982_Final_Cut.mkv", ("Blade Runner", 1982)),
    ("pelicula.1080p.mkv", (None, None)),
])
def test_parsear_video(archivo, esperado):
    assert parsear_video(archivo) == esperado
