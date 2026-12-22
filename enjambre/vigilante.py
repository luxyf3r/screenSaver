"""Vigilante: espera a que no haya actividad y lanza el protector en su propio proceso."""
import os
import signal
import subprocess
import sys
import time

from gi.repository import GLib

from . import config, sesion

LANZADOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "enjambre.sh")
AUTOINICIO = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                          "autostart", "enjambre.desktop")
_CANDADO = os.path.join(GLib.get_user_runtime_dir(), "enjambre-vigilante.pid")


def _pid():
    """PID del vigilante en marcha, o None."""
    try:
        with open(_CANDADO) as f:
            p = int(f.read())
        with open(f"/proc/{p}/cmdline", "rb") as f:
            c = f.read()
        return p if b"enjambre" in c and b"vigila" in c else None
    except (OSError, ValueError):
        return None


def activo():
    return os.path.exists(AUTOINICIO)


def activa():
    os.makedirs(os.path.dirname(AUTOINICIO), exist_ok=True)
    with open(AUTOINICIO, "w", encoding="utf-8") as f:
        f.write("[Desktop Entry]\nType=Application\nName=Enjambre (protector de pantalla)\n"
                f'Exec="{LANZADOR}" vigila\nIcon=preferences-desktop-screensaver\n'
                "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=8\nNoDisplay=true\n")
    if not _pid():
        subprocess.Popen([LANZADOR, "vigila"], start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def desactiva():
    if activo():
        os.remove(AUTOINICIO)
    p = _pid()
    if p:
        os.kill(p, signal.SIGTERM)


def corre():
    if _pid():
        print("enjambre: el vigilante ya está en marcha")
        return 0
    with open(_CANDADO, "w") as f:
        f.write(str(os.getpid()))
    # Mientras el vigilante viva, Cinnamon no lanza su protector ni apaga la pantalla.
    sesion.inhibe("Enjambre se encarga del protector de pantalla")
    hijo, fallos = None, 0

    def fin(*_):
        if hijo and hijo.poll() is None:
            hijo.terminate()
        os.remove(_CANDADO)
        sys.exit(0)
    signal.signal(signal.SIGTERM, fin)
    signal.signal(signal.SIGINT, fin)

    while True:
        espera = config.carga()["minutos_espera"] * 60
        falta = espera - sesion.inactivo()
        if falta > 0:
            time.sleep(min(max(falta, 1), 30))  # relee la configuración al menos cada 30 s
            continue
        if sesion.otro_inhibe():
            time.sleep(15)
            continue
        t = time.monotonic()
        hijo = subprocess.Popen([LANZADOR, "protege"])
        cod = hijo.wait()
        # si el protector no logra arrancar, no insistir en bucle
        fallos = fallos + 1 if cod and time.monotonic() - t < 10 else 0
        time.sleep(min(600, 20 * 2 ** fallos) if fallos else 1)
