"""Prueba descartable que se corre en la PC con `python3 medir.py <ip de la Raspberry> [parte del nombre ...]`."""
import ctypes as C, json, sys, time, urllib.request

base = f"http://{sys.argv[1]}:8642/"
nombres = json.load(urllib.request.urlopen(base, timeout=10))
m = C.CDLL("libmpv.so.2")
m.mpv_create.restype = C.c_void_p
m.mpv_get_property_string.restype = C.c_char_p
m.mpv_wait_event.restype = C.POINTER(C.c_int)
m.mpv_wait_event.argtypes = [C.c_void_p, C.c_double]
LISTO = 21  # MPV_EVENT_PLAYBACK_RESTART
# Sin profile=fast una placa Intel UHD 600 pierde unos 80 cuadros cada 5 s en 4K HDR
OPCIONES = dict(config="no", profile="fast", vo="gpu", ao="null", hwdec="auto-safe", fullscreen="yes", sid="no", ytdl="no")

for i, nombre in enumerate(nombres):
    if sys.argv[2:] and not any(x.lower() in nombre.lower() for x in sys.argv[2:]):
        continue
    h = C.c_void_p(m.mpv_create())
    for k, v in OPCIONES.items():
        m.mpv_set_option_string(h, k.encode(), v.encode())
    m.mpv_initialize(h)

    def orden(*a):
        m.mpv_command(h, (C.c_char_p * (len(a) + 1))(*[x.encode() for x in a], None))

    def leer(k):
        return (m.mpv_get_property_string(h, k.encode()) or b"").decode()

    def correr(segundos, hasta=None):
        t = time.time()
        espera = 0
        while time.time() - t < segundos:
            evento = m.mpv_wait_event(h, 0.05)[0]
            espera += leer("paused-for-cache") == "yes"
            if hasta and evento == hasta:
                return time.time() - t, espera
        return (None if hasta else segundos), espera

    def perdidos():
        return int(leer("frame-drop-count") or 0) + int(leer("decoder-frame-drop-count") or 0)

    orden("loadfile", base + str(i))
    arranque, _ = correr(20, LISTO)
    orden("seek", "45", "absolute-percent")
    salto, _ = correr(20, LISTO)
    antes, pos = perdidos(), float(leer("time-pos") or 0)
    _, esperas = correr(20)
    avance = float(leer("time-pos") or 0) - pos
    print(f"{nombre[:50]}: {leer('video-codec').split()[0] if leer('video-codec') else 'sin video'}, hw={leer('hwdec-current')}, "
          f"arranque {arranque and round(arranque, 1)} s, salto {salto and round(salto, 1)} s, avanzó {avance:.1f} de 20 s, "
          f"cuadros perdidos {perdidos() - antes}, pausas por red {esperas}", flush=True)
    m.mpv_terminate_destroy(h)
