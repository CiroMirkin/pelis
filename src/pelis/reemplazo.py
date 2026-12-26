"""Solo para la app portable porque la instalada se actualiza con `instalador`."""

import os
import shlex
import shutil
import subprocess
import tarfile
import zipfile

import requests

from .descarga import ErrorActualizacion, bajar_verificado


def preparar(inst, nueva, sesion=requests, progreso=lambda fraccion: None, cancelado=lambda: False):
    """Baja y verifica el paquete de este sistema y lo extrae en `inst.descarga`; devuelve la carpeta extraída.

    No toca la instalación: si algo falla o se cancela, borra la descarga y deja todo como estaba.
    """
    nombre = inst.paquete(nueva["version"])
    if nombre not in nueva["paquetes"] or "SHA256SUMS" not in nueva["paquetes"]:
        raise ErrorActualizacion(f"La versión {nueva['version']} no trae el paquete para este sistema.")
    shutil.rmtree(inst.descarga, ignore_errors=True)
    inst.descarga.mkdir(parents=True)
    try:
        archivo = bajar_verificado(sesion, nueva, nombre, inst.descarga, progreso, cancelado)
        nuevo = inst.descarga / "nuevo"
        if inst.windows:
            with zipfile.ZipFile(archivo) as z:
                z.extractall(nuevo)
        else:
            with tarfile.open(archivo) as t:
                t.extractall(nuevo, filter="data")
        archivo.unlink()
        if not (nuevo / "pelis-app" / "app" / inst.sistema / inst.ejecutable).is_file() \
                or not (nuevo / inst.lanzador).is_file():
            raise ErrorActualizacion("El paquete descargado no tiene el formato esperado.")
        return nuevo
    except BaseException:
        shutil.rmtree(inst.descarga, ignore_errors=True)
        raise


SCRIPT_WIN = r"""@echo off
chcp 65001 >nul
rem Lo escribió Pelis al actualizar: espera a que cierre, cambia la carpeta del programa y la vuelve a abrir.
set "PID={pid}"
set "APP={app}"
set "RAIZ={raiz}"
set "NUEVO={nuevo}"
:esperar
tasklist /FI "PID eq %PID%" /NH 2>nul | find "%PID%" >nul && (timeout /t 1 /nobreak >nul & goto esperar)
if exist "%APP%\win.anterior" rmdir /s /q "%APP%\win.anterior"
set /a INTENTOS=0
:mover
move "%APP%\win" "%APP%\win.anterior" >nul 2>nul && goto poner
set /a INTENTOS+=1
if %INTENTOS% lss 10 (timeout /t 1 /nobreak >nul & goto mover)
goto abrir
:poner
move "%NUEVO%\pelis-app\app\win" "%APP%\win" >nul 2>nul || (move "%APP%\win.anterior" "%APP%\win" >nul & goto abrir)
copy /y "%NUEVO%\Pelis.bat" "%RAIZ%\Pelis.bat" >nul
copy /y "%NUEVO%\pelis-app\app\pelis.toml.ejemplo" "%APP%\pelis.toml.ejemplo" >nul
type nul > "%APP%\actualizando-win"
:abrir
rmdir /s /q "%APP%\actualizacion-win"
start "" "%APP%\win\pelis.exe" {args}
(goto) 2>nul & del "%~f0"
"""

SCRIPT_LINUX = """#!/bin/sh
# Lo escribió Pelis al actualizar: espera a que cierre, cambia la carpeta del programa y la vuelve a abrir.
PID={pid}
APP={app}
RAIZ={raiz}
NUEVO={nuevo}
while kill -0 "$PID" 2>/dev/null; do sleep 0.5; done
rm -rf "$APP/linux.anterior"
if mv "$APP/linux" "$APP/linux.anterior"; then
    if mv "$NUEVO/pelis-app/app/linux" "$APP/linux"; then
        cp "$NUEVO/pelis.sh" "$RAIZ/pelis.sh" && chmod +x "$RAIZ/pelis.sh"
        cp "$NUEVO/pelis-app/app/pelis.toml.ejemplo" "$APP/pelis.toml.ejemplo"
        : > "$APP/actualizando-linux"
    else
        mv "$APP/linux.anterior" "$APP/linux"
    fi
fi
rm -rf "$APP/actualizacion-linux"
nohup "$APP/linux/pelis" {args} >/dev/null 2>&1 &
rm -f -- "$0"
"""


def escribir_script(inst, nuevo, pid, args=()):
    """Escribe en `app/` el script que hace el cambio cuando Pelis cierra; devuelve su ruta."""
    if inst.windows:
        texto = SCRIPT_WIN.format(pid=pid, app=inst.app, raiz=inst.raiz, nuevo=nuevo,
                                  args=" ".join(f'"{a}"' for a in args))
        script = inst.app / "actualizar-win.bat"
        script.write_text(texto.replace("\n", "\r\n"), encoding="utf-8")
    else:
        texto = SCRIPT_LINUX.format(pid=pid, app=shlex.quote(str(inst.app)), raiz=shlex.quote(str(inst.raiz)),
                                    nuevo=shlex.quote(str(nuevo)), args=" ".join(shlex.quote(a) for a in args))
        script = inst.app / "actualizar-linux.sh"
        script.write_text(texto, encoding="utf-8")
    return script


def lanzar(script):
    """Corre el script desprendido de Pelis, para que siga vivo cuando la app cierre."""
    if script.suffix == ".bat":
        subprocess.Popen(["cmd", "/c", str(script)], close_fds=True,
                         creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
    else:
        # PyInstaller apunta LD_LIBRARY_PATH a sus librerías; el script usa las del sistema
        env = dict(os.environ)
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
        subprocess.Popen(["/bin/sh", str(script)], start_new_session=True, env=env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def terminar(inst):
    """Al arrancar bien después de actualizar: borra la versión anterior y el testigo."""
    if inst.testigo.exists():
        shutil.rmtree(inst.anterior, ignore_errors=True)
        inst.testigo.unlink(missing_ok=True)
