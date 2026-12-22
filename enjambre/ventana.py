"""Ventanas a pantalla completa y vista previa incrustable."""
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import APP_ID, config, sesion  # noqa: E402
from .audio import Audio  # noqa: E402
from .config import ESCENAS, MODOS  # noqa: E402
from .motor import FPS_ECO, Motor  # noqa: E402
from .musica import Musica  # noqa: E402

AYUDA = ("Esc salir   ·   Espacio otra figura   ·   P colores   ·   M claro/oscuro   ·   E económico   ·   "
         "mueve o pulsa el ratón")


class Lienzo(Gtk.GLArea):
    """Un Motor dentro de un widget GTK, dibujando a un divisor exacto del refresco."""

    def __init__(self, motor, fps, al_fallar=None):
        super().__init__()
        self.motor, self.fps, self.al_fallar = motor, fps, al_fallar
        self._t, self._n = None, 0
        self.set_required_version(3, 3)
        self.set_auto_render(False)
        self.set_has_alpha(False)
        self.connect("render", self._pinta)
        self.connect("unrealize", self._suelta)
        self.add_tick_callback(self._tic)

    def _tic(self, _w, _reloj):
        """Normal: un cuadro cada N refrescos exactos (72 de 144 Hz), para que el ritmo sea parejo."""
        if self.motor.en_reposo:
            GLib.timeout_add(1000 // FPS_ECO, self._tic_eco)
            return GLib.SOURCE_REMOVE
        v = self.get_window()
        mon = v and v.get_display().get_monitor_at_window(v)
        hz = (mon.get_refresh_rate() / 1000 if mon else 0) or 60
        self._n += 1
        if self._n % max(1, round(hz / self.fps)) == 0:
            self.queue_render()
        return GLib.SOURCE_CONTINUE

    def _tic_eco(self):
        """Económico: sin seguir el refresco del monitor, GTK duerme entre cuadro y cuadro."""
        if not self.get_realized():
            return GLib.SOURCE_REMOVE
        self.queue_render()
        if self.motor.en_reposo:
            return GLib.SOURCE_CONTINUE
        self.add_tick_callback(self._tic)
        return GLib.SOURCE_REMOVE

    def _pinta(self, _a, _ctx):
        from . import gl as G
        if self.get_error():
            return self._falla(self.get_error().message)
        ahora = time.monotonic()
        dt, self._t = ahora - (self._t or ahora - 1 / 60), ahora
        e = self.get_scale_factor()
        try:
            self.motor.cuadro(dt, G.fbo_actual(), self.get_allocated_width() * e, self.get_allocated_height() * e)
        except Exception as ex:
            return self._falla(repr(ex))
        return True

    def _falla(self, msg):
        print("enjambre: error de dibujo:", msg)
        if self.al_fallar:
            fn, self.al_fallar = self.al_fallar, None
            GLib.idle_add(fn)
        return True

    def _suelta(self, _w):
        self.make_current()
        if not self.get_error():
            self.motor.libera()


class Protector:
    """`auto=True`: lanzado por inactividad, cualquier tecla o movimiento lo cierra.
    `auto=False`: a mano, sólo Escape lo cierra y el ratón juega con las partículas."""

    def __init__(self, auto=False, cfg=None, escena=None):
        self.auto, self.cfg, self.codigo = auto, cfg or config.carga(), 0
        self.inicio, self._xy, self._saliendo = time.monotonic(), None, False
        self.eco = self.cfg["economico"] == "siempre"
        self.audio = Audio() if self.cfg["reaccion_audio"] and not self.eco else None
        self.motores, self.ventanas = [], []
        disp = Gdk.Display.get_default()
        mons = [disp.get_monitor(i) for i in range(disp.get_n_monitors())]
        prim = disp.get_primary_monitor() or mons[0]
        for m in mons:
            vivo = m == prim or self.cfg["pantallas"] == "todas"
            self._abre(m, vivo, m == prim, escena)
        self.musica = Musica(self._pista, self._portada) if self.cfg["musica"] else None
        if self.musica and self.eco:
            self.musica.cada(5000)
        if self.cfg["economico"] == "auto":
            GLib.timeout_add_seconds(self.cfg["minutos_economico"] * 60, lambda: self._economiza(True))
        self._cookie = sesion.inhibe("Protector de pantalla activo", APP_ID + ".protector")

    def _economiza(self, si):
        if si != self.eco and not self._saliendo:
            self.eco = si
            if self.audio:
                self.audio.cierra()
            self.audio = Audio() if self.cfg["reaccion_audio"] and not si else None
            for m in self.motores:
                m.eco, m.audio = si, self.audio
            if self.musica:
                self.musica.cada(5000 if si else 1000)
        return GLib.SOURCE_REMOVE

    def _abre(self, mon, vivo, principal, escena):
        v = Gtk.Window(title="Enjambre", decorated=False, skip_taskbar_hint=True, skip_pager_hint=True)
        v.set_keep_above(True)
        v.override_background_color(Gtk.StateFlags.NORMAL, Gdk.RGBA(0, 0, 0, 1))
        g = mon.get_geometry()
        v.move(g.x, g.y)
        v.set_default_size(g.width, g.height)
        v.fullscreen()
        v.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK
                     | Gdk.EventMask.KEY_PRESS_MASK | Gdk.EventMask.SCROLL_MASK)
        motor = None
        if vivo:
            motor = Motor(self.cfg, con_reloj=principal)
            motor.audio = self.audio
            if escena:
                motor.arranca_en(escena)
            self.motores.append(motor)
            capa = Gtk.Overlay()
            capa.add(Lienzo(motor, self.cfg["fps"], self._fallo))
            if principal and not self.auto:
                self._pista_teclas(capa)
            v.add(capa)
        v.connect("key-press-event", self._tecla)
        v.connect("motion-notify-event", self._mueve, motor)
        v.connect("button-press-event", self._pulsa, motor)
        v.connect("scroll-event", lambda *_: self.auto and self.cierra())
        v.connect("delete-event", lambda *_: self.cierra() or True)
        v.show_all()
        v.get_window().set_cursor(Gdk.Cursor.new_for_display(v.get_display(), Gdk.CursorType.BLANK_CURSOR))
        v.present()
        self.ventanas.append(v)

    def _pista_teclas(self, capa):
        self.aviso = Gtk.Label(label=AYUDA, halign=Gtk.Align.CENTER, valign=Gtk.Align.START, margin_top=34)
        css = Gtk.CssProvider()
        css.load_from_data(b"label{color:#fff;background:rgba(12,12,20,.62);padding:10px 20px;"
                           b"border-radius:99px;font-size:14px}")
        self.aviso.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.rev = Gtk.Revealer(child=self.aviso, transition_type=Gtk.RevealerTransitionType.CROSSFADE,
                                transition_duration=700, halign=Gtk.Align.CENTER, valign=Gtk.Align.START)
        capa.add_overlay(self.rev)
        capa.set_overlay_pass_through(self.rev, True)
        self._id_aviso = 0
        GLib.timeout_add(900, self._avisa, AYUDA, 5500)

    def _avisa(self, txt, ms=1800):
        self.aviso.set_text(txt)
        self.rev.set_reveal_child(True)
        if self._id_aviso:
            GLib.source_remove(self._id_aviso)

        def fin():
            self._id_aviso = 0
            self.rev.set_reveal_child(False)
        self._id_aviso = GLib.timeout_add(ms, fin)

    # ── Eventos ────────────────────────────────────────────────────────────
    def _tecla(self, _v, ev):
        k = Gdk.keyval_name(ev.keyval) or ""
        if self.auto or k == "Escape":
            self.cierra()
        elif k in ("space", "Right", "n"):
            for m in self.motores:
                m.siguiente()
            self._avisa({i: n for i, n in enumerate(ESCENAS.values())}[self.motores[0].esc_b])
        elif k.lower() == "p":
            for m in self.motores:
                m.nueva_paleta()
        elif k.lower() == "e":
            self._economiza(not self.eco)
            self._avisa("Modo económico" if self.eco else "Modo normal")
        elif k.lower() == "m":
            ops = list(MODOS)
            self.cfg = dict(self.cfg, modo=ops[(ops.index(self.cfg["modo"]) + 1) % len(ops)])
            for m in self.motores:
                m.aplica(self.cfg)
            self._avisa(MODOS[self.cfg["modo"]])
        return True

    @staticmethod
    def _mundo(v, ev):
        w, h = v.get_allocated_width(), v.get_allocated_height()
        return (ev.x - w / 2) / (h / 2), -(ev.y - h / 2) / (h / 2)

    def _mueve(self, v, ev, motor):
        if self.auto:
            # ignora el arranque y los temblores de la mesa
            if self._xy is None or time.monotonic() - self.inicio < 1.2:
                self._xy = (ev.x_root, ev.y_root)
            elif abs(ev.x_root - self._xy[0]) + abs(ev.y_root - self._xy[1]) > 24:
                self.cierra()
        elif motor:
            motor.raton = [*self._mundo(v, ev), 1.0]
        return True

    def _pulsa(self, v, ev, motor):
        if self.auto:
            self.cierra()
        elif motor and ev.type == Gdk.EventType.BUTTON_PRESS:
            motor.onda(*self._mundo(v, ev), 0., 1.6)
        return True

    def _pista(self, p):
        for m in self.motores:
            m.pon_pista(p)

    def _portada(self, p):
        for m in self.motores:
            m.pon_portada(p)

    def _fallo(self):
        self.codigo = 1
        self.cierra()

    def cierra(self):
        if self._saliendo:
            return
        self._saliendo = True
        for m in self.motores:
            m.saliendo = True
        GLib.timeout_add(380 if not self.codigo else 0, self._fin)

    def _fin(self):
        if self.musica:
            self.musica.cierra()
        if self.audio:
            self.audio.cierra()
        for v in self.ventanas:
            v.destroy()
        sesion.libera(self._cookie)
        Gtk.main_quit()

    def corre(self):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, lambda: self.cierra())
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 2, lambda: self.cierra())
        Gtk.main()
        return self.codigo
