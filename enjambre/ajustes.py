"""Panel de ajustes con vista previa en vivo: cada cambio se ve al instante."""
import os
import subprocess

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import config, vigilante  # noqa: E402
from .config import ECONOMICO, ESCENAS, MODOS, POSICIONES  # noqa: E402
from .motor import Motor  # noqa: E402
from .paleta import CON_NOMBRE  # noqa: E402
from .ventana import Lienzo  # noqa: E402

ICONO = os.path.join(os.path.dirname(vigilante.LANZADOR), "datos", "enjambre.png")
CSS = b"""
.vista { border-radius: 10px; }
.titulo { font-weight: 700; font-size: 11px; letter-spacing: 1px; opacity: .6; }
.probar { font-weight: 700; padding: 10px 22px; }
.nota { opacity: .65; font-size: 11px; }
"""


class Ajustes(Gtk.Window):
    def __init__(self):
        super().__init__(title="Enjambre")
        try:
            self.set_icon_from_file(ICONO)
        except GLib.Error:
            self.set_icon_name("preferences-desktop-screensaver")
        self.set_default_size(1060, 640)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.cfg, self._guardado, self._ver = config.carga(), 0, None
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        caja = Gtk.Box(spacing=0)
        self.add(caja)
        caja.pack_start(self._vista(), True, True, 0)
        rollo = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        rollo.set_size_request(400, -1)
        rollo.add(self._controles())
        caja.pack_end(rollo, False, False, 0)
        self.connect("destroy", self._adios)
        self.show_all()

    # ── Vista previa ───────────────────────────────────────────────────────
    def _vista(self):
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=18)
        self.motor = Motor(self.cfg, n=140_000)
        self.hueco = Gtk.AspectFrame(ratio=16 / 9, obey_child=False, shadow_type=Gtk.ShadowType.NONE)
        self._pon_vista()
        v.pack_start(self.hueco, True, True, 0)
        fila = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
        for txt, fn, clase in (("Otra figura", lambda *_: self.motor.siguiente(), None),
                               ("Otros colores", lambda *_: self.motor.nueva_paleta(), None),
                               ("Ver a pantalla completa", self._prueba, "suggested-action")):
            b = Gtk.Button(label=txt)
            if clase:
                b.get_style_context().add_class(clase)
                b.get_style_context().add_class("probar")
            b.set_valign(Gtk.Align.CENTER)
            b.connect("clicked", fn)
            fila.pack_start(b, False, False, 0)
        v.pack_start(fila, False, False, 0)
        nota = Gtk.Label(label="En pantalla completa: Esc para salir, Espacio cambia de figura, el ratón la agita.")
        nota.get_style_context().add_class("nota")
        v.pack_start(nota, False, False, 0)
        return v

    def _pon_vista(self):
        self.lienzo = Lienzo(self.motor, 60)
        self.lienzo.set_size_request(480, 270)
        self.hueco.add(self.lienzo)
        self.lienzo.show()

    def _prueba(self, *_):
        if self._ver:
            return
        self._guarda_ya()
        self.hueco.remove(self.lienzo)  # libera la GPU mientras corre a pantalla completa
        self._ver = subprocess.Popen([vigilante.LANZADOR, "ver"])

        def vuelve(*_):
            self._ver = None
            self.motor = Motor(self.cfg, n=140_000)
            self._pon_vista()
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, self._ver.pid, vuelve)

    # ── Controles ──────────────────────────────────────────────────────────
    def _controles(self):
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9, margin=20, margin_start=8)
        self.col = c

        self._titulo("PROTECTOR DE PANTALLA")
        sw = Gtk.Switch(active=vigilante.activo(), valign=Gtk.Align.CENTER)
        sw.connect("notify::active", lambda s, _: vigilante.activa() if s.get_active() else vigilante.desactiva())
        self._fila("Activar automáticamente", sw)
        self._numero("Aparece tras (minutos)", "minutos_espera", 1, 240, 1)
        self._opciones("Monitores", "pantallas", {"todas": "Todos", "principal": "Sólo el principal"})

        self._titulo("APARIENCIA")
        self._opciones("Fondo", "modo", MODOS)
        self._opciones("Colores", "paleta", {"auto": "Procedurales (sorpresa)",
                                             **{k: v[0] for k, v in CON_NOMBRE.items()}})
        self._numero("Segundos por figura", "segundos_escena", 15, 900, 5)
        self._titulo("FIGURAS")
        rej = Gtk.Grid(column_spacing=18, row_spacing=4)
        for i, (k, n) in enumerate(ESCENAS.items()):
            ch = Gtk.CheckButton(label=n, active=k in self.cfg["escenas"])
            ch.connect("toggled", self._figura, k)
            rej.attach(ch, i % 2, i // 2, 1, 1)
        c.pack_start(rej, False, False, 0)

        self._titulo("RELOJ")
        self._interruptor("Hora de partículas", "reloj")
        self._interruptor("Formato 24 horas", "formato_24h")
        self._interruptor("Fecha", "fecha")
        self._opciones("Posición", "posicion", POSICIONES)

        self._titulo("MÚSICA")
        self._interruptor("Mostrar lo que suena", "musica")
        self._interruptor("Formar la carátula con partículas", "formar_portada")
        self._interruptor("Usar los colores de la carátula", "colores_portada")
        self._interruptor("Moverse al ritmo del sonido", "reaccion_audio")

        self._titulo("CONSUMO")
        self._opciones("Modo económico", "economico", ECONOMICO)
        self._numero("Pasar a económico tras (minutos)", "minutos_economico", 1, 600, 5)
        self._titulo("CALIDAD")
        self._opciones("Partículas", "calidad", {"ligera": "Ligera (220 mil)", "alta": "Alta (520 mil)",
                                                 "ultra": "Ultra (1,1 millones)"})
        self._opciones("Cuadros por segundo", "fps", {30: "30", 60: "60", 144: "Máximo del monitor"})
        return c

    def _titulo(self, t):
        e = Gtk.Label(label=t, xalign=0, margin_top=12)
        e.get_style_context().add_class("titulo")
        self.col.pack_start(e, False, False, 0)

    def _fila(self, txt, w):
        f = Gtk.Box(spacing=12)
        f.pack_start(Gtk.Label(label=txt, xalign=0), True, True, 0)
        f.pack_end(w, False, False, 0)
        self.col.pack_start(f, False, False, 0)

    def _interruptor(self, txt, k):
        s = Gtk.Switch(active=self.cfg[k], valign=Gtk.Align.CENTER)
        s.connect("notify::active", lambda s, _: self._pon(k, s.get_active()))
        self._fila(txt, s)

    def _numero(self, txt, k, a, b, paso):
        s = Gtk.SpinButton.new_with_range(a, b, paso)
        s.set_value(self.cfg[k])
        s.connect("value-changed", lambda s: self._pon(k, s.get_value_as_int()))
        self._fila(txt, s)

    def _opciones(self, txt, k, ops):
        c, claves = Gtk.ComboBoxText(), list(ops)
        for o in ops.values():
            c.append_text(o)
        c.set_active(claves.index(self.cfg[k]) if self.cfg[k] in claves else 0)
        c.connect("changed", lambda c: self._pon(k, claves[c.get_active()]))
        self._fila(txt, c)

    def _figura(self, ch, k):
        act = [e for e in ESCENAS if (e in self.cfg["escenas"] and e != k) or (e == k and ch.get_active())]
        if not act:  # siempre queda al menos una
            return ch.set_active(True)
        self._pon("escenas", act)

    def _pon(self, k, v):
        self.cfg = dict(self.cfg, **{k: v})
        self.motor.aplica(self.cfg)
        self.motor.eco = self.cfg["economico"] == "siempre"
        if self._guardado:
            GLib.source_remove(self._guardado)
        self._guardado = GLib.timeout_add(400, self._guarda_luego)

    def _guarda_luego(self):
        self._guardado = 0
        self._guarda_ya()
        return GLib.SOURCE_REMOVE

    def _guarda_ya(self):
        if self._guardado:
            GLib.source_remove(self._guardado)
            self._guardado = 0
        config.guarda(self.cfg)

    def _adios(self, *_):
        self._guarda_ya()
        Gtk.main_quit()


def corre():
    Ajustes()
    Gtk.main()
    return 0
