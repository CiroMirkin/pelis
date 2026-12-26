import unicodedata


def normalizar(texto):
    """Minúsculas y sin acentos, para buscar: 'Almodóvar' -> 'almodovar'."""
    descompuesto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))
