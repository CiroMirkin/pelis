"""Prueba descartable que se corre en la Raspberry con `python3 servir.py <carpeta> [<carpeta>]`.

No pide contraseña entonces cualquiera en la red puede bajar los videos mientras está abierto."""
import json, os, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

videos = sorted(os.path.join(d, f) for raiz in sys.argv[1:] for d, _, fs in os.walk(raiz) for f in fs
                if f.lower().endswith((".mkv", ".mp4", ".avi")))


class Pedido(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/":
            cuerpo = json.dumps([os.path.basename(v) for v in videos]).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        numero = self.path[1:]
        if not re.fullmatch(r"[0-9]+", numero) or int(numero) >= len(videos):
            self.send_error(404)
            return
        with open(videos[int(numero)], "rb") as f:
            total = os.fstat(f.fileno()).st_size
            rango = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
            desde = int(rango[1]) if rango else 0
            hasta = min(int(rango[2]), total - 1) if rango and rango[2] else total - 1
            if desde > hasta:
                self.send_error(416)
                return
            self.send_response(206 if rango else 200)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(hasta - desde + 1))
            if rango:
                self.send_header("Content-Range", f"bytes {desde}-{hasta}/{total}")
            self.end_headers()
            f.seek(desde)
            falta = hasta - desde + 1
            try:
                while falta and (trozo := f.read(min(262144, falta))):
                    self.wfile.write(trozo)
                    falta -= len(trozo)
            except OSError:  # el reproductor corta la conexión al saltar
                self.close_connection = True


print(len(videos), "videos en el puerto 8642")
ThreadingHTTPServer(("", 8642), Pedido).serve_forever()
