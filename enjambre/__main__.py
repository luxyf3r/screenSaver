import argparse
import sys


def main():
    p = argparse.ArgumentParser(prog="enjambre", description="Protector de pantalla procedural hecho de partículas.")
    p.add_argument("accion", nargs="?", default="ajustes",
                   choices=["ajustes", "ver", "protege", "vigila", "activar", "desactivar", "estado"],
                   help="ajustes: panel (por defecto) · ver: a mano, sales con Escape · protege: como protector, "
                        "sales con cualquier tecla · activar/desactivar: uso automático · estado")
    p.add_argument("--escena", help="empezar por una figura (sólo con «ver»)")
    a = p.parse_args()
    from gi.repository import GLib
    GLib.set_prgname("enjambre")  # para que la barra de tareas lo asocie con su ícono
    from . import config, vigilante
    if a.escena and a.escena not in config.ESCENAS:
        p.error("figuras: " + ", ".join(config.ESCENAS))
    if a.accion == "vigila":
        return vigilante.corre()
    if a.accion == "activar":
        vigilante.activa()
    if a.accion == "desactivar":
        vigilante.desactiva()
    if a.accion in ("activar", "desactivar", "estado"):
        print("Protector automático:", "activado" if vigilante.activo() else "desactivado")
        return 0
    if a.accion == "ajustes":
        from .ajustes import corre
        return corre()
    from .ventana import Protector
    return Protector(auto=a.accion == "protege", escena=a.escena).corre()


sys.exit(main())
