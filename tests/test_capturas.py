import sys

import pytest

from pelis.features.reproduccion import capturas


def test_nombre_es_la_posicion_truncada_al_segundo(tmp_path):
    # 1 h 2 min 3,999 s
    assert capturas.ruta_libre(tmp_path, 3_723_999) == tmp_path / "capturas" / "01-02-03.png"


def test_si_ya_existe_usa_el_primer_sufijo_libre(tmp_path):
    carpeta = tmp_path / "capturas"
    carpeta.mkdir()
    (carpeta / "00-12-34.png").touch()
    assert capturas.ruta_libre(tmp_path, 754_000) == carpeta / "00-12-34(2).png"
    (carpeta / "00-12-34(2).png").touch()
    assert capturas.ruta_libre(tmp_path, 754_500) == carpeta / "00-12-34(3).png"


def test_un_hueco_en_los_sufijos_se_reusa(tmp_path):
    carpeta = tmp_path / "capturas"
    carpeta.mkdir()
    for nombre in ("00-00-05.png", "00-00-05(3).png"):
        (carpeta / nombre).touch()
    assert capturas.ruta_libre(tmp_path, 5_000) == carpeta / "00-00-05(2).png"


def test_las_horas_van_siempre_en_dos_digitos(tmp_path):
    assert capturas.ruta_libre(tmp_path, 0).name == "00-00-00.png"
    assert capturas.ruta_libre(tmp_path, 36_000_000).name == "10-00-00.png"


def test_guardar_crea_la_carpeta_y_no_pisa(tmp_path):
    primera = capturas.guardar(tmp_path, 61_000, b"uno")
    segunda = capturas.guardar(tmp_path, 61_200, b"dos")
    assert (primera.name, primera.read_bytes()) == ("00-01-01.png", b"uno")
    assert (segunda.name, segunda.read_bytes()) == ("00-01-01(2).png", b"dos")


def _capturas(tmp_path, *nombres):
    carpeta = tmp_path / "capturas"
    carpeta.mkdir()
    for nombre in nombres:
        (carpeta / nombre).touch()
    return carpeta


def test_listar_ordena_por_posicion_y_sufijo(tmp_path):
    _capturas(tmp_path, "01-23-45(2).png", "00-00-10(10).png", "01-23-45.png", "00-00-10(3).png")
    assert [r.name for r in capturas.listar(tmp_path)] == [
        "00-00-10(3).png", "00-00-10(10).png", "01-23-45.png", "01-23-45(2).png"]


def test_listar_deja_las_demas_al_final_alfabeticas(tmp_path):
    _capturas(tmp_path, "foto.jpg", "Bosque.webp", "23-59-59.png", "afiche.JPEG", "1-2-3.png")
    assert [r.name for r in capturas.listar(tmp_path)] == [
        "23-59-59.png", "1-2-3.png", "afiche.JPEG", "Bosque.webp", "foto.jpg"]


def test_listar_solo_imagenes(tmp_path):
    carpeta = _capturas(tmp_path, "00-00-01.PNG", "notas.txt", "00-00-02.gif")
    (carpeta / "sub.png").mkdir()
    assert [r.name for r in capturas.listar(tmp_path)] == ["00-00-01.PNG"]


def test_listar_sin_carpeta_es_vacio(tmp_path):
    assert capturas.listar(tmp_path) == []


def test_un_symlink_roto_ocupa_el_nombre(tmp_path):
    carpeta = tmp_path / "capturas"
    carpeta.mkdir()
    (carpeta / "00-00-05.png").symlink_to(tmp_path / "no-existe")
    assert capturas.ruta_libre(tmp_path, 5_000) == carpeta / "00-00-05(2).png"


def test_listar_desempata_por_nombre(tmp_path):
    _capturas(tmp_path, "b.png", "00-00-01.png", "00-00-01(1).webp", "00-00-01.jpg")
    assert [r.name for r in capturas.listar(tmp_path)] == [
        "00-00-01(1).webp", "00-00-01.jpg", "00-00-01.png", "b.png"]


@pytest.mark.skipif(sys.platform == "win32", reason="en Windows b.png y B.png son el mismo archivo")
def test_listar_desempata_mayusculas_por_nombre(tmp_path):
    _capturas(tmp_path, "b.png", "B.png")
    assert [r.name for r in capturas.listar(tmp_path)] == ["B.png", "b.png"]


def test_listar_entiende_cien_horas_o_mas(tmp_path):
    nombre = capturas.ruta_libre(tmp_path, 360_000_000).name
    assert nombre == "100-00-00.png"
    _capturas(tmp_path, nombre, "99-00-00.png", "0.png")
    assert [r.name for r in capturas.listar(tmp_path)] == ["99-00-00.png", "100-00-00.png", "0.png"]


def test_guardar_no_deja_temporales_y_listar_los_ignora(tmp_path):
    capturas.guardar(tmp_path, 1_000, b"uno")
    carpeta = tmp_path / "capturas"
    assert [r.name for r in carpeta.iterdir()] == ["00-00-01.png"]
    (carpeta / ".captura-a1b2.tmp").touch()  # una escritura en curso
    assert [r.name for r in capturas.listar(tmp_path)] == ["00-00-01.png"]


def test_borrar_saca_la_captura(tmp_path):
    _capturas(tmp_path, "00-00-01.png", "00-00-02.png")
    assert capturas.borrar(tmp_path, "00-00-01.png") is True
    assert [r.name for r in capturas.listar(tmp_path)] == ["00-00-02.png"]


def test_borrar_una_que_no_esta_no_falla(tmp_path):
    _capturas(tmp_path, "00-00-01.png")
    assert capturas.borrar(tmp_path, "00-00-09.png") is False
    assert [r.name for r in capturas.listar(tmp_path)] == ["00-00-01.png"]


def test_borrar_nunca_sale_de_la_carpeta_de_capturas(tmp_path):
    _capturas(tmp_path, "00-00-01.png")
    (tmp_path / "pelicula.mkv").touch()
    sub = tmp_path / "capturas" / "sub"
    sub.mkdir()
    (sub / "00-00-03.png").touch()
    for nombre in ("../pelicula.mkv", "..", "", "sub/00-00-03.png", str(tmp_path / "pelicula.mkv"),
                   str(tmp_path / "capturas" / "00-00-01.png")):
        assert capturas.borrar(tmp_path, nombre) is False
    assert (tmp_path / "pelicula.mkv").exists()
    assert (sub / "00-00-03.png").exists()
    assert (tmp_path / "capturas" / "00-00-01.png").exists()


def test_borrar_un_symlink_saca_el_enlace_y_no_el_destino(tmp_path):
    destino = tmp_path / "afuera.png"
    destino.write_bytes(b"el original")
    enlace = _capturas(tmp_path) / "00-00-01.png"
    enlace.symlink_to(destino)
    assert capturas.borrar(tmp_path, "00-00-01.png") is True
    assert not enlace.is_symlink()
    assert destino.read_bytes() == b"el original"


def test_borrar_no_toca_una_carpeta_con_nombre_de_imagen(tmp_path):
    carpeta = _capturas(tmp_path)
    (carpeta / "dir.png").mkdir()
    (carpeta / "dir.png" / "dentro.png").touch()
    assert capturas.borrar(tmp_path, "dir.png") is False
    assert (carpeta / "dir.png" / "dentro.png").exists()


def test_borrar_solo_lo_que_listar_muestra(tmp_path):
    carpeta = _capturas(tmp_path, "notas.txt")
    assert capturas.borrar(tmp_path, "notas.txt") is False
    assert (carpeta / "notas.txt").exists()


def test_momento_sale_del_nombre(tmp_path):
    assert capturas.momento_ms(tmp_path / "01-23-45.png") == 5_025_000


def test_momento_ignora_el_sufijo(tmp_path):
    assert capturas.momento_ms(tmp_path / "00-00-10(3).jpg") == 10_000


def test_momento_de_cien_horas_o_mas(tmp_path):
    assert capturas.momento_ms(tmp_path / "100-00-01.png") == 360_001_000


def test_momento_es_none_si_no_es_cronologica(tmp_path):
    for nombre in ("foto.png", "1-2-3.png", "01-23-45 copia.png", "01-23-45().png"):
        assert capturas.momento_ms(tmp_path / nombre) is None
