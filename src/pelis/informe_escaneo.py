from dataclasses import dataclass, field


@dataclass
class Informe:
    agregadas: int = 0
    no_encontradas: list = field(default_factory=list)
    pendientes: list = field(default_factory=list)
    faltantes: list = field(default_factory=list)
    reactivadas: list = field(default_factory=list)
    reasignadas: list = field(default_factory=list)  # [(carpeta vieja, carpeta nueva)]
    problemas: list = field(default_factory=list)  # [(carpeta, motivo)]
    desde_archivo: list = field(default_factory=list)  # importadas desde pelis.json, sin OMDb
    archivos_invalidos: list = field(default_factory=list)  # [(carpeta, motivo)]
    archivos_sin_escribir: list = field(default_factory=list)  # [(carpeta, aviso)]: pelis.json que no se pudo escribir
    aviso_omdb: str = ""
    aviso_tmdb: str = ""
