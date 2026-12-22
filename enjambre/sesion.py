"""Conexión con la sesión de Cinnamon/GNOME: inactividad e inhibidores."""
from gi.repository import Gio, GLib

from . import APP_ID

SM = ("org.gnome.SessionManager", "/org/gnome/SessionManager", "org.gnome.SessionManager")
INACTIVIDAD = 8


# Hay que conservar la referencia: si la conexión se cierra, la sesión borra el inhibidor.
_BUS = Gio.bus_get_sync(Gio.BusType.SESSION)


def _llama(dest, ruta, iface, met, args=None):
    return _BUS.call_sync(dest, ruta, iface, met, args, None, Gio.DBusCallFlags.NONE, 2000, None).unpack()


def inhibe(motivo, quien=APP_ID):
    """Impide que la sesión pase a inactiva: ni protector original ni apagado de pantalla.
    Se libera solo cuando este proceso termina."""
    try:
        return _llama(*SM, "Inhibit", GLib.Variant("(susu)", (quien, 0, motivo, INACTIVIDAD)))[0]
    except GLib.Error as e:
        print("enjambre: no pude inhibir el apagado de pantalla:", e.message)


def libera(cookie):
    if cookie:
        try:
            _llama(*SM, "Uninhibit", GLib.Variant("(u)", (cookie,)))
        except GLib.Error:
            pass


def otro_inhibe():
    """¿Alguien más pidió no molestar? (un video, una presentación, Enjambre abierto a mano…)"""
    try:
        for ruta in _llama(*SM, "GetInhibitors")[0]:
            i = ("org.gnome.SessionManager", ruta, "org.gnome.SessionManager.Inhibitor")
            try:
                if _llama(*i, "GetFlags")[0] & INACTIVIDAD and _llama(*i, "GetAppId")[0] != APP_ID:
                    return True
            except GLib.Error:
                continue  # desapareció entre medio
    except GLib.Error:
        pass
    return False


def inactivo():
    """Segundos sin teclado ni ratón."""
    for d, r in (("org.cinnamon.Muffin.IdleMonitor", "/org/cinnamon/Muffin/IdleMonitor/Core"),
                 ("org.gnome.Mutter.IdleMonitor", "/org/gnome/Mutter/IdleMonitor/Core")):
        try:
            return _llama(d, r, d, "GetIdletime")[0] / 1000
        except GLib.Error:
            continue
    return 0.0
