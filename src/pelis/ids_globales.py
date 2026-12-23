# El id de la UI es indice de la fuente * INTERVALO + id en su db y la compu es la fuente 0
INTERVALO = 1_000_000


def id_global(indice, id_local):
    return indice * INTERVALO + id_local


def separar(id_ui):
    """(indice de la fuente, id en su db)"""
    return divmod(id_ui, INTERVALO)
