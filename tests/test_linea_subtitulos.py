from pelis.features.reproduccion.linea_subtitulos import Linea


def test_linea_texto_en():
    linea = Linea([(1000, 3000, "uno"), (2500, 4000, "dos"), (5000, 6000, "tres")])
    assert linea.texto_en(500) == ""
    assert linea.texto_en(1000) == "uno"
    assert linea.texto_en(2600) == "uno\ndos"
    assert linea.texto_en(4500) == ""
    assert linea.texto_en(5999) == "tres"


def test_linea_mantiene_un_evento_largo_aunque_empiecen_muchos_despues():
    eventos = [(1000, 11000, "cartel")] + [(2000 + i * 1000, 2500 + i * 1000, f"linea {i}") for i in range(6)]
    linea = Linea(eventos)

    assert linea.texto_en(10500) == "cartel"
    assert linea.texto_en(2400) == "cartel\nlinea 0"
    assert linea.texto_en(11000) == ""
