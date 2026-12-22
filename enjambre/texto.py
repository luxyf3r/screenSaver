"""Tipografía: puntos de destino para el reloj de partículas y texturas para los textos."""
from datetime import datetime

import cairo
import gi
import numpy as np
from PIL import Image, ImageFilter

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
         "noviembre diciembre").split()
FUENTE_RELOJ, FUENTE = "URW Gothic, Ubuntu Sans, Sans", "Ubuntu Sans, Ubuntu, Sans"


def fecha(t=None):
    t = t or datetime.now()
    return f"{DIAS[t.weekday()]}, {t.day} de {MESES[t.month - 1]}"


def _disposicion(cr, txt, fuente, px, peso, ancho=None):
    ly = PangoCairo.create_layout(cr)
    d = Pango.FontDescription(fuente)
    d.set_absolute_size(px * Pango.SCALE)
    d.set_weight(peso)
    ly.set_font_description(d)
    ly.set_text(txt, -1)
    if ancho:
        ly.set_width(int(ancho * Pango.SCALE))
        ly.set_ellipsize(Pango.EllipsizeMode.END)
        ly.set_single_paragraph_mode(True)
    return ly


def _medidor():
    return cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 8, 8))


class Glifos:
    """Convierte «HH:MM» en nubes de puntos, una ranura por carácter."""
    PX = 300

    def __init__(self, n):
        self.rng = np.random.default_rng()
        c = int(n * .05)
        d = (n - c) // 4
        self.n = (d, d, d, d, n - 4 * d)
        self.desde = np.concatenate([[0], np.cumsum(self.n)])
        self.adv = max(self._mide(x) for x in "0123456789")
        self.adv_c = self.adv * .46
        self.ancho = 4 * self.adv + self.adv_c
        x0 = -self.ancho / 2
        a = self.adv
        self.x = (x0, x0 + a, x0 + 2 * a + self.adv_c, x0 + 3 * a + self.adv_c, x0 + 2 * a)

    def _mide(self, ch):
        return _disposicion(_medidor(), ch, FUENTE_RELOJ, self.PX, Pango.Weight.SEMIBOLD).get_pixel_size()[0]

    def puntos(self, ranura, ch):
        """(n, 4) float32: x, y (px a 1080p, centrados), peso, ranura."""
        n, w = self.n[ranura], self.adv if ranura < 4 else self.adv_c
        sal = np.zeros((n, 4), np.float32)
        sal[:, 3] = ranura
        if ch == " ":
            sal[:, 0] = self.x[ranura] + w
            return sal
        E, H = 2, int(self.PX * 1.4)
        s = cairo.ImageSurface(cairo.FORMAT_A8, int(w * E) + 8, H * E)
        cr = cairo.Context(s)
        cr.scale(E, E)
        ly = _disposicion(cr, ch, FUENTE_RELOJ, self.PX, Pango.Weight.SEMIBOLD)
        lw, _ = ly.get_pixel_size()
        base = ly.get_baseline() / Pango.SCALE
        cr.move_to((w - lw) / 2, H * .85 - base)
        PangoCairo.show_layout(cr, ly)
        s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(s.get_height(), s.get_stride()).astype(float)
        area = a.sum() / 255 / E ** 2
        # reparto parejo (no al azar): sin huecos, el dígito asentado se ve sólido
        ac = np.cumsum(a.ravel())
        k = np.searchsorted(ac, (np.arange(n) + self.rng.random(n)) * ac[-1] / n).clip(0, a.size - 1)
        self.rng.shuffle(k)  # pero cada partícula vuela a un sitio cualquiera
        yy, xx = np.divmod(k, a.shape[1])
        j = self.rng.random((2, n))
        sal[:, 0] = self.x[ranura] + (xx + j[0]) / E
        sal[:, 1] = (yy + j[1]) / E - H * .85 + self.PX * .355  # centrado en la altura de cifra
        if ranura == 4:
            sal[:, 1] -= self.PX * .09
        sal[:, 2] = area / n
        return sal


def etiqueta(lineas, escala, ancho=None, alinea="izq"):
    """Dibuja líneas (texto, px, peso, opacidad) → (matriz RG8, ancho, alto) con halo difuso en G."""
    med, M = _medidor(), int(26 * escala)
    lys, y, w = [], 0, 1
    for txt, px, peso, op in lineas:
        ly = _disposicion(med, txt, FUENTE, px * escala, peso, ancho and ancho * escala)
        lw, lh = ly.get_pixel_size()
        lys.append((txt, px, peso, op, y, lw))
        y += int(lh * 1.04)
        w = max(w, lw)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w + 2 * M, y + 2 * M)
    cr = cairo.Context(s)
    for txt, px, peso, op, yy, lw in lys:
        x = {"izq": 0, "centro": (w - lw) / 2, "der": w - lw}[alinea]
        cr.move_to(M + x, M + yy)
        cr.set_source_rgba(1, 1, 1, op)
        PangoCairo.show_layout(cr, _disposicion(cr, txt, FUENTE, px * escala, peso, ancho and ancho * escala))
    s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(s.get_height(), -1, 4)[..., 3].copy()
    halo = np.asarray(Image.fromarray(a).filter(ImageFilter.GaussianBlur(11 * escala)), float)
    halo = np.clip(halo * 4.2, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(np.dstack([a, halo])), a.shape[1], a.shape[0], M
