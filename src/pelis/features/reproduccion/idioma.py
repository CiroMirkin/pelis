import re

RE_PALABRAS = re.compile(r"[a-zà-ÿ]+")

ALIAS_IDIOMA = {
    "es": {"es", "esp", "spa", "spanish", "español", "espanol", "latino", "castellano"},
    "en": {"en", "eng", "english"},
}


def idioma_de(texto, preferido=None):
    """Código de idioma ('es', 'en', ...) que aparece en el texto, o None.

    Si se pasa `preferido`, solo dice si el texto coincide con ese idioma.
    """
    if not texto:
        return None
    palabras = set(RE_PALABRAS.findall(texto.lower()))
    for codigo, alias in ALIAS_IDIOMA.items():
        if (preferido is None or codigo == preferido) and palabras & alias:
            return codigo
    if preferido and preferido.lower() in palabras:
        return preferido
    return None
