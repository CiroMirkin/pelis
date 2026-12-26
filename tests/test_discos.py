import sqlite3

import pytest
from PySide6.QtCore import QSettings

from discos_de_prueba import crear_disco, en_solo_lectura

from pelis.features.discos.discos import Discos
from pelis.features.discos.ids_globales import INTERVALO
from pelis.shared.config import Config


@pytest.fixture
def config(tmp_path):
    (tmp_path / "compu" / "app").mkdir(parents=True)
    (tmp_path / "compu" / "Peliculas").mkdir()
    return Config(tmp_path / "compu" / "app", tmp_path / "compu" / "Peliculas", "", "", [], "", "")


def abrir(config):
    return Discos(config, QSettings(str(config.app_dir / "preferencias.ini"), QSettings.IniFormat))


@pytest.fixture
def discos(config):
    d = abrir(config)
    yield d
    d.cerrar()


def etiquetas(discos):
    return sorted(f.etiqueta for f in discos.abiertas.values())


def unica(discos):
    (fuente,) = discos.abiertas.values()
    return fuente


def test_un_disco_se_abre_al_aparecer_y_se_cierra_al_sacarlo(discos, tmp_path):
    montados = [(crear_disco(tmp_path), "Disco")]
    assert discos.sondear(montados)
    assert etiquetas(discos) == ["Disco"]
    assert not discos.sondear(montados)  # sin cambios no hace falta recargar el catálogo
    assert discos.sondear([])
    assert not discos.abiertas


def test_un_disco_con_pelis_instalada_se_reconoce_al_conectarlo(discos, tmp_path):
    disco = crear_disco(tmp_path)
    (disco / "pelis-app").mkdir()
    (disco / "app").rename(disco / "pelis-app" / "app")
    (disco / "pelis-app" / "app" / "pelis.toml").write_text('biblioteca = "../../Peliculas"\n')
    discos.sondear([(disco, "Disco")])
    assert etiquetas(discos) == ["Disco"]


def test_un_volumen_con_pelis_db_en_la_raiz_no_se_detecta_solo(discos, tmp_path):
    disco = crear_disco(tmp_path)
    (disco / "app" / "pelis.db").rename(disco / "pelis.db")
    (disco / "pelis.toml").write_text('biblioteca = "Peliculas"\n')
    discos.sondear([(disco, "Disco")])
    assert not discos.abiertas


def test_esquema_distinto_es_solo_lectura_y_avisa_una_vez(discos, tmp_path):
    disco = crear_disco(tmp_path)
    en_solo_lectura(disco)
    discos.sondear([(disco, "Disco")])
    discos.sondear([(disco, "Disco")])
    assert not unica(discos).escribible
    assert len(discos.avisos) == 1 and "solo lectura" in discos.avisos[0]


def test_una_base_tomada_por_otra_app_se_abre_en_solo_lectura_hasta_que_se_libera(discos, tmp_path):
    disco = crear_disco(tmp_path)
    ocupante = sqlite3.connect(disco / "app" / "pelis.db")
    ocupante.execute("BEGIN IMMEDIATE")
    discos.sondear([(disco, "Disco")])
    assert not unica(discos).escribible

    ocupante.rollback()
    ocupante.close()
    discos.sondear([(disco, "Disco")])
    assert unica(discos).escribible


def test_se_descarta_el_disco_que_es_esta_misma_app_aunque_su_biblioteca_sea_otra(discos, config, tmp_path):
    (tmp_path / "compu" / "app" / "pelis.db").touch()
    (tmp_path / "compu" / "Otras").mkdir()
    (config.app_dir / "pelis.toml").write_text('biblioteca = "../Otras"\n')
    discos.sondear([(tmp_path / "compu", "Compu")])
    assert not discos.abiertas and discos.lista() == []


def test_se_descarta_el_disco_con_la_misma_biblioteca(discos, config, tmp_path):
    disco = crear_disco(tmp_path)
    (disco / "app" / "pelis.toml").write_text(f"biblioteca = '{config.biblioteca}'\n")
    discos.sondear([(disco, "Disco")])
    assert not discos.abiertas and discos.lista() == []


def test_un_disco_sin_biblioteca_se_omite_con_un_aviso(discos, tmp_path):
    disco = crear_disco(tmp_path, con_toml=False)
    discos.sondear([(disco, "Disco")])
    discos.sondear([(disco, "Disco")])
    assert not discos.abiertas
    assert len(discos.avisos) == 1 and "Disco" in discos.avisos[0]


def test_la_biblioteca_del_disco_la_gana_su_preferencias_ini(discos, tmp_path):
    disco = crear_disco(tmp_path)
    otra = disco / "Otras"
    otra.mkdir()
    ajustes = QSettings(str(disco / "app" / "preferencias.ini"), QSettings.IniFormat)
    ajustes.setValue("biblioteca/ruta", "../Otras")
    ajustes.sync()
    discos.sondear([(disco, "Disco")])
    assert unica(discos).biblioteca == otra.resolve()


def test_disco_agregado_a_mano_se_guarda_se_reintenta_y_se_quita(discos, config, tmp_path):
    assert discos.agregar(crear_disco(tmp_path)) == ""
    discos.sondear([])
    assert discos.lista()[0]["manual"] and discos.lista()[0]["abierto"]

    reabiertos = abrir(config)
    reabiertos.sondear([])
    assert len(reabiertos.abiertas) == 1

    reabiertos.quitar(reabiertos.lista()[0]["id"])
    reabiertos.sondear([])
    assert not reabiertos.abiertas and reabiertos.lista() == []


def test_agregar_una_carpeta_sin_app_da_error(discos, tmp_path):
    (tmp_path / "vacia").mkdir()
    assert "no tiene una app" in discos.agregar(tmp_path / "vacia")


def test_no_deja_agregar_la_app_que_se_esta_usando(discos, config):
    (config.app_dir / "pelis.db").touch()
    assert "la app que estás usando" in discos.agregar(config.app_dir)
    assert discos.lista() == []


def test_los_detectados_solos_no_se_pueden_quitar(discos, tmp_path):
    montados = [(crear_disco(tmp_path), "Disco")]
    discos.sondear(montados)
    discos.quitar(discos.lista()[0]["id"])
    discos.sondear(montados)
    assert etiquetas(discos) == ["Disco"]


def test_dos_discos_a_la_vez_dan_ids_distintos_a_la_misma_pelicula(discos, tmp_path):
    discos.sondear([(crear_disco(tmp_path, "A"), "A"), (crear_disco(tmp_path, "B"), "B")])
    ids = {f.global_id(1) for f in discos.abiertas.values()}
    assert len(ids) == 2 and all(i >= INTERVALO for i in ids)


def test_el_disco_que_vuelve_conserva_su_indice(discos, tmp_path):
    montados = [(crear_disco(tmp_path), "Disco")]
    discos.sondear(montados)
    antes = unica(discos).indice
    discos.sondear([])
    discos.sondear([(crear_disco(tmp_path, "Otro"), "Otro")] + montados)
    assert next(f for f in discos.abiertas.values() if f.etiqueta == "Disco").indice == antes


def test_un_disco_agregado_a_mano_muestra_la_etiqueta_de_su_volumen(discos, tmp_path):
    discos.agregar(crear_disco(tmp_path))
    discos.sondear([(tmp_path, "Mi volumen")])
    assert etiquetas(discos) == ["Mi volumen"]
