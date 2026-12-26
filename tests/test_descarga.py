from pelis.features.actualizacion import descarga


def test_leer_sumas():
    assert descarga.leer_sumas("ABC  a.zip\ndef *b.tar.gz\n\nbasura\n") == {"a.zip": "abc", "b.tar.gz": "def"}
