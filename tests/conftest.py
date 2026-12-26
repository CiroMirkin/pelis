import gc

import pytest


@pytest.fixture(autouse=True)
def _liberar_puentes_viejos(request):
    # Si no, el recolector puede destruir el Puente de un test anterior desde el hilo del escaneo y Qt se cae al tocar sus timers
    if hasattr(request.module, "Puente"):
        gc.collect()
