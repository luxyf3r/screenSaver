"""Qué está sonando, vía MPRIS (Spotify, Chrome, VLC, Rhythmbox, reproductores propios…)."""
import io
import threading
import time
import urllib.parse
import urllib.request

from gi.repository import Gio, GLib
from PIL import Image

PRE = "org.mpris.MediaPlayer2."


class Pista:
    def __init__(self, titulo, artista, album, arte, largo):
        self.titulo, self.artista, self.album, self.arte, self.largo = titulo, artista, album, arte, largo
        self.portada = None   # imagen PIL cuadrada, cuando termina de cargar
        self.pos, self.ref = 0.0, time.monotonic()

    @property
    def clave(self):
        return self.titulo, self.artista, self.album

    def avance(self):
        if self.largo <= 0:
            return 0.0
        return min(1.0, (self.pos + time.monotonic() - self.ref) / self.largo)


class Musica:
    """Consulta cada segundo; llama `al_cambiar(pista | None)` y `al_portada(pista)`."""

    def __init__(self, al_cambiar, al_portada):
        self.al_cambiar, self.al_portada = al_cambiar, al_portada
        self.pista, self._nombre, self._viva = None, None, True
        self._bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self._sondea()
        self._reloj = GLib.timeout_add(1000, self._sondea)

    def cada(self, ms):
        GLib.source_remove(self._reloj)
        self._reloj = GLib.timeout_add(ms, self._sondea)

    def _llama(self, dest, ruta, iface, met, args, listo):
        def fin(bus, res):
            try:
                r = bus.call_finish(res).unpack()
            except GLib.Error:
                r = None
            if self._viva:
                listo(r)
        self._bus.call(dest, ruta, iface, met, args, None, Gio.DBusCallFlags.NO_AUTO_START, 900, None, fin)

    def _sondea(self):
        def nombres(r):
            js = [n for n in (r[0] if r else ()) if n.startswith(PRE) and "playerctld" not in n]
            if not js:
                return self._elige([])
            datos = []
            def uno(n):
                def listo(p):
                    datos.append((n, p[0] if p else {}))
                    if len(datos) == len(js):
                        self._elige(datos)
                return listo
            for n in js:
                self._llama(n, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "GetAll",
                            GLib.Variant("(s)", ("org.mpris.MediaPlayer2.Player",)), uno(n))
        self._llama("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                    "ListNames", None, nombres)
        return self._viva

    def _elige(self, datos):
        sonando = [(n, p) for n, p in datos
                   if p.get("PlaybackStatus") == "Playing" and (p.get("Metadata") or {}).get("xesam:title")]
        if not sonando:
            if self.pista:
                self.pista = self._nombre = None
                self.al_cambiar(None)
            return
        sonando.sort(key=lambda x: x[0] != self._nombre)  # no saltar entre reproductores
        self._nombre, p = sonando[0]
        m = p["Metadata"]
        art = m.get("xesam:artist") or ""
        nueva = Pista(str(m["xesam:title"]), ", ".join(map(str, art)) if isinstance(art, list) else str(art),
                      str(m.get("xesam:album") or ""), str(m.get("mpris:artUrl") or ""),
                      float(m.get("mpris:length") or 0) / 1e6)
        cambio = not self.pista or self.pista.clave != nueva.clave
        if cambio:
            self.pista = nueva
            self.al_cambiar(nueva)
        # algunos reproductores publican la carátula un instante después que el título
        if nueva.arte and (cambio or self.pista.arte != nueva.arte):
            self.pista.arte = nueva.arte
            threading.Thread(target=self._carga, args=(self.pista, nueva.arte), daemon=True).start()
        self.pista.largo = nueva.largo
        self.pista.pos, self.pista.ref = float(p.get("Position") or 0) / 1e6, time.monotonic()

    def _carga(self, pista, url):
        try:
            u = urllib.parse.urlparse(url)
            if u.scheme == "file":
                with open(urllib.parse.unquote(u.path), "rb") as f:
                    crudo = f.read(20_000_000)
            elif u.scheme in ("http", "https"):
                with urllib.request.urlopen(url, timeout=8) as r:
                    crudo = r.read(20_000_000)
            else:
                return
            im = Image.open(io.BytesIO(crudo)).convert("RGB")
            n = min(im.size)
            x, y = (im.width - n) // 2, (im.height - n) // 2
            im = im.crop((x, y, x + n, y + n)).resize((640, 640), Image.LANCZOS)
        except Exception as e:  # una carátula rota nunca debe tumbar el protector
            print("enjambre: carátula no disponible:", e)
            return
        def listo():
            if self._viva and pista is self.pista and pista.arte == url:
                pista.portada = im
                self.al_portada(pista)
        GLib.idle_add(listo)

    def cierra(self):
        self._viva = False
        GLib.source_remove(self._reloj)
