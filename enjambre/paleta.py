"""Paletas en OKLCH: procedurales, con nombre, o extraídas de la carátula del disco."""
import numpy as np

_M = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
               [-1.2684380046, 2.6097574011, -0.3413193965],
               [-0.0041960863, -0.7034186147, 1.7076147010]])
_L = np.array([[1, 0.3963377774, 0.2158037573], [1, -0.1055613458, -0.0638541728],
               [1, -0.0894841775, -1.2914855480]])
_Li, _Mi = np.linalg.inv(_L), np.linalg.inv(_M)


def lch(L, c, h):
    """OKLCH → RGB lineal, bajando la croma hasta entrar en gama."""
    a = np.radians(h)
    for _ in range(24):
        rgb = _M @ (_L @ np.array([L, c * np.cos(a), c * np.sin(a)])) ** 3
        if rgb.min() >= -1e-3 and rgb.max() <= 1.001:
            break
        c *= .92
    return np.clip(rgb, 0, 1)


def a_lab(rgb_lineal):
    return np.cbrt(np.clip(rgb_lineal, 0, 1) @ _Mi.T) @ _Li.T


# nombre: (etiqueta, tonos, croma)
CON_NOMBRE = {
    "aurora": ("Aurora", (165, 190, 230, 290, 330), 1.0),
    "atardecer": ("Atardecer", (300, 350, 20, 50, 80), 1.0),
    "oceano": ("Océano", (265, 245, 220, 195, 170), .95),
    "neon": ("Neón", (295, 330, 355, 210, 190), 1.35),
    "bosque": ("Bosque", (165, 150, 130, 105, 80), .85),
    "fuego": ("Fuego", (10, 25, 42, 62, 90), 1.15),
    "plata": ("Plata", (250, 250, 250, 80, 80), .12),
}
_ESQUEMAS = ((0, 18, 42, 70, 100), (0, 25, 55, 170, 195), (0, 30, 130, 155, 250),
             (0, -30, -65, -100, 60), (0, 15, 180, 195, 215), (0, 60, 120, 40, 90))
_LUZ = (.47, .60, .70, .79, .87)
_CROMA = (.19, .20, .17, .14, .095)


class Paleta:
    """`col`: 5 colores RGB lineales. `tono` y `croma` guían los fondos."""

    def __init__(self, col, tono, croma=1.0):
        self.col, self.tono, self.croma = np.asarray(col, np.float32), float(tono), float(croma)


def _de_tonos(tonos, croma):
    return Paleta([lch(L, c * croma, h) for L, c, h in zip(_LUZ, _CROMA, tonos)], tonos[0], croma)


def genera(nombre, rng):
    if nombre in CON_NOMBRE:
        _, tonos, cr = CON_NOMBRE[nombre]
        giro = rng.uniform(-9, 9)
        return _de_tonos([t + giro for t in tonos], cr)
    base, signo = rng.uniform(0, 360), rng.choice((-1, 1))
    esq = _ESQUEMAS[rng.integers(len(_ESQUEMAS))]
    return _de_tonos([base + signo * d for d in esq], rng.uniform(.9, 1.2))


def de_portada(img):
    """5 colores representativos y distintos entre sí de una imagen PIL."""
    q = img.convert("RGB").resize((72, 72)).quantize(28)
    pal = np.array(q.getpalette()[:28 * 3], float).reshape(-1, 3) / 255
    n = np.bincount(np.asarray(q).ravel(), minlength=len(pal))[:len(pal)].astype(float)
    lab = a_lab(np.where(pal <= .04045, pal / 12.92, ((pal + .055) / 1.055) ** 2.4))
    cr = np.hypot(lab[:, 1], lab[:, 2])
    peso = np.sqrt(n) * (.12 + 5 * cr) * np.clip(lab[:, 0] * 3, 0, 1)
    if (cr * n).sum() / n.sum() < .012:  # portada en blanco y negro
        return genera("plata", np.random.default_rng(1))
    elegidos = [int(np.argmax(peso))]
    while len(elegidos) < 5:
        dist = np.min([np.hypot(*(lab[:, 1:] - lab[e, 1:]).T) + .3 * abs(lab[:, 0] - lab[e, 0])
                       for e in elegidos], axis=0)
        elegidos.append(int(np.argmax(peso * dist ** .8)))
    tono = np.degrees(np.arctan2(lab[elegidos, 2], lab[elegidos, 1]))
    croma = np.clip(cr[elegidos] * 1.25, .05, .21)
    orden = np.argsort(lab[elegidos, 0])
    col = [lch(L, croma[o], tono[o]) for L, o in zip(_LUZ, orden)]
    return Paleta(col, tono[0], min(1.0, croma[0] / .15))


def fondos(p, sol):
    """Colores de fondo, neblina y texto según la paleta y la altura del sol (grados)."""
    dorada = float(np.exp(-((sol - 1) / 9.0) ** 2))  # hora dorada / crepúsculo
    noche = float(np.clip(-sol / 18, 0, 1))
    k, h = p.croma, p.tono
    return {
        "uOscA": lch(.115 - .02 * noche, .030 * k, h + 25),
        "uOscB": lch(.205 - .045 * noche + .02 * dorada, (.050 + .02 * dorada) * k, h - 20),
        "uClaA": lch(.905 - .015 * dorada, (.030 + .03 * dorada) * k, h * (1 - dorada * .6) + 55 * dorada * .6),
        "uClaB": lch(.972, .012 * k, h + 40),
        "uNeb": np.asarray(p.col[2], float),
        "uAcento": lch(.27, .065 * k, h),
    }
