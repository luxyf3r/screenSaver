"""Motor: dirige la coreografía y dibuja cada cuadro. No sabe nada de ventanas."""
import math
import time
from datetime import datetime

import numpy as np

from . import gl as G
from . import paleta as Pal
from . import sol, texto
from .config import CALIDADES, ESCENAS
from .texto import Pango

NUM = {n: i for i, n in enumerate(ESCENAS)}
NUM["portada"] = 7
#            persistencia, brillo, apertura, vaivén de cámara
ESTILO = {0: (.90, 1.00, .010, 1.0), 1: (.80, .95, .012, 1.0), 2: (.92, .66, .012, .8),
          3: (.70, .95, .010, .8), 4: (.66, .95, .006, .35), 5: (.72, .90, .014, 1.0),
          6: (.74, .95, .008, .8), 7: (.45, 5.50, .0, .15)}
T_MEZCLA, T_PALETA, T_MASCARA = 5.0, 6.0, 9.0
N_RELOJ = 137 * G.ANCHO  # filas completas
# Modo económico: menos partículas, tiempo más lento, media resolución y pocos cuadros
N_ECO, RITMO_ECO, FPS_ECO, T_ECO = 80_000, .4, 20, 6.0


def _suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _persp(alto_a_foco, foco, asp, n=.05, f=40):
    t = foco / alto_a_foco
    return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0],
                     [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]], np.float32)


class Motor:
    def __init__(self, cfg, semilla=None, con_reloj=True, n=None):
        self.cfg, self.rng = cfg, np.random.default_rng(semilla)
        self.con_reloj, self.n = con_reloj, n or CALIDADES[cfg["calidad"]]
        self.t = float(self.rng.uniform(0, 400))
        self._sol_vence, self._fond_clave = 0.0, None
        self.eco = cfg["economico"] == "siempre"
        self.k_eco, self.n_ef, self._int = float(self.eco), self.n, 0
        self.audio = self.pista = None
        self.w = self.h = 0
        self.listo = False
        self._bolsa, self._escenas_vistas = [], 0
        self.esc_a = self.esc_b = self._sortea()
        self.t_cambio, self.mezcla = self.t, 1.0
        self.dur = self._duracion()
        self.par_a = self.par_b = self._parametros(self.esc_b)
        self.ta0 = self.tb0 = self.t
        self.pal_a = self.pal_b = Pal.genera(cfg["paleta"], self.rng)
        self.t_pal = -1e9
        self.est = np.array(ESTILO[self.esc_b])
        claro = self._quiere_claro()
        self.desde = self.hacia = float(claro)
        self.t_masc, self.origen = -1e9, (.5, .5)
        self.ondas, self.f_ondas = np.full((4, 4), -1, np.float32), np.zeros(4, np.float32)
        self._i_onda, self._golpes, self._golpe = 0, 0, 0.0
        self._prox_onda = self.t + self.rng.uniform(15, 40)
        self.raton = [0.0, 0.0, 0.0]
        self.velo = 0.0
        self.saliendo = False
        self._hhmm, self._rafaga = [None] * 5, np.zeros(5, np.float32)
        self._txt_fecha, self._alfa_mus, self._mus_vista, self._lugar_mus = None, 0.0, None, None
        # lugar del reloj: «c» (centro) o (derecha, arriba); los textos lo siguen tras desvanecerse
        self._esq = (0, 0)
        self._lugar = self._lugar_txt = None
        self._salto, self._alfa_txt, self._corr = (1., 0., 0.), 1.0, np.zeros(2)
        self._forzar_portada = False

    # ── Coreografía ────────────────────────────────────────────────────────
    def _sortea(self):
        ops = self.cfg["escenas"]
        self._bolsa = [e for e in self._bolsa if e in ops]
        if not self._bolsa:
            self._bolsa = list(self.rng.permutation(ops))
            actual = getattr(self, "esc_b", None)
            if len(self._bolsa) > 1 and NUM[self._bolsa[-1]] == actual:
                self._bolsa.reverse()
        return NUM[self._bolsa.pop()]

    def _duracion(self):
        return self.cfg["segundos_escena"] * self.rng.uniform(.85, 1.2)

    def _parametros(self, e):
        r, u = self.rng, self.rng.uniform
        a, b = [0, 0, 0, 0], [u(0, 1), 0, 0, 0]
        if e == 0:
            a = [r.integers(2, 5), u(0, 40), u(.45, .75), u(.85, 1.3)]
        elif e == 1:
            a = [r.integers(2, 6), u(1.6, 3.8), u(.45, 1.0), u(-.4, .4)]
        elif e == 2:
            a = [r.integers(0, 6), u(-.6, .6), u(0, 6.28), 0]
        elif e == 3:
            a, b[0] = [u(1.5, 4.2), u(1, 4), u(1.5, 4.5), u(1, 4)], u(-.5, .5)
        elif e == 4:
            a = [u(0, 6.28), 0, 0, 0]
        elif e == 5:
            p, q = [(2, 3), (2, 5), (3, 4), (3, 5), (2, 7), (3, 7), (4, 5)][r.integers(7)]
            a, b[0] = [p, q, r.integers(4, 11), r.integers(2, 9)], u(-.6, .6)
        elif e == 6:
            a = [r.integers(500, 1900), u(.0012, .0036), u(0, 3), r.integers(3, 9)]
        return np.array([a, b], np.float32)

    def _cambia_escena(self, e):
        self.esc_a, self.par_a, self.ta0 = self.esc_b, self.par_b, self.tb0
        self.esc_b, self.par_b, self.tb0 = e, self._parametros(e), self.t
        self.mezcla, self.t_cambio, self.dur = 0.0, self.t, self._duracion()
        self._escenas_vistas += 1
        if self.cfg["posicion"] == "viajera" and e != 7:
            otras = [q for q in ((0, 0), (1, 0), (0, 1), (1, 1)) if q != self._esq]
            self._esq = otras[self.rng.integers(3)]

    def arranca_en(self, nombre):
        self.esc_a = self.esc_b = NUM[nombre]
        self.par_a = self.par_b = self._parametros(self.esc_b)
        self.est = np.array(ESTILO[self.esc_b])

    def siguiente(self):
        self._cambia_escena(self._sortea())
        if not self._usa_portada():
            self.nueva_paleta()

    def nueva_paleta(self, p=None):
        self.pal_a = self._pal_actual()
        self.pal_b, self.t_pal = p or Pal.genera(self.cfg["paleta"], self.rng), self.t

    def _pal_actual(self):
        k = _suave((self.t - self.t_pal) / T_PALETA)
        if k >= 1:
            return self.pal_b
        a, b = self.pal_a, self.pal_b
        dt = (b.tono - a.tono + 180) % 360 - 180
        return Pal.Paleta(a.col * (1 - k) + b.col * k, a.tono + dt * k, a.croma * (1 - k) + b.croma * k)

    def _usa_portada(self):
        return self.cfg["musica"] and self.cfg["colores_portada"] and self.pista and self.pista.portada

    def _quiere_claro(self):
        m = self.cfg["modo"]
        if m == "viaje":
            return self._escenas_vistas // 2 % 2 == 1
        return m == "claro" or (m == "dinamico" and self._sol() > -1.5)

    def _sol(self):
        ahora = time.monotonic()
        if ahora > self._sol_vence:
            self._sol_vence, self._sol_alt = ahora + 20, sol.altura()
        return self._sol_alt

    def aplica(self, cfg):
        """Cambios de configuración en vivo."""
        vieja, self.cfg = self.cfg, cfg
        if cfg["paleta"] != vieja["paleta"]:
            self.nueva_paleta()
        if cfg["colores_portada"] != vieja["colores_portada"] or cfg["musica"] != vieja["musica"]:
            self.nueva_paleta(Pal.de_portada(self.pista.portada) if self._usa_portada() else None)
        if self.esc_b != 7 and list(ESCENAS)[self.esc_b] not in cfg["escenas"]:
            self.siguiente()

    def onda(self, x=0., y=0., z=0., fuerza=1.0):
        self.ondas[self._i_onda] = (x, y, z, 0)
        self.f_ondas[self._i_onda] = fuerza
        self._i_onda = (self._i_onda + 1) % 4

    def pon_pista(self, pista):
        self.pista = pista
        if pista is None and self.cfg["colores_portada"] and self.cfg["musica"]:
            self.nueva_paleta()

    def pon_portada(self, pista):
        self.pista = pista
        if not self.cfg["musica"]:
            return
        self._sube_portada = True
        if self.cfg["colores_portada"]:
            self.nueva_paleta(Pal.de_portada(pista.portada))
        if self.cfg["formar_portada"]:
            self._forzar_portada = True
        self.onda(fuerza=.7)

    # ── Recursos de GL ─────────────────────────────────────────────────────
    def inicia(self):
        P = G.Programa
        self.p_sim, self.p_pts = P("pantalla.vert", "enjambre.frag"), P("puntos.vert", "puntos.frag")
        self.p_fondo, self.p_baja = P("pantalla.vert", "fondo.frag"), P("pantalla.vert", "baja.frag")
        self.p_sube, self.p_fin = P("pantalla.vert", "sube.frag"), P("pantalla.vert", "final.frag")
        self.p_rsim, self.p_rpts = P("pantalla.vert", "reloj_paso.frag"), P("reloj_punto.vert", "reloj_punto.frag")
        self.p_cuadro, self.p_estela = P("cuadro.vert", "cuadro.frag"), P("pantalla.vert", "estela.frag")
        self._progs = [self.p_sim, self.p_pts, self.p_fondo, self.p_baja, self.p_sube, self.p_fin,
                       self.p_rsim, self.p_rpts, self.p_cuadro, self.p_estela]
        self.vao = G.vao()
        self.part = G.Estado(self.n, (G.RGBA32F, G.RGBA32F, G.RGBA16F))
        self._nacer = self._nacer_reloj = True
        self.glifos = texto.Glifos(N_RELOJ) if self.con_reloj else None
        if self.con_reloj:
            self.destinos = np.zeros((N_RELOJ, 4), np.float32)
            self.puntos_reloj = G.Estado(N_RELOJ, (G.RGBA32F,))
            self.tx_dest = G.Textura(G.ANCHO, N_RELOJ // G.ANCHO, G.RGBA32F, datos=self.destinos, exacta=True)
        gris = np.full((1, 1, 4), 90, np.uint8)
        self.tx_cub = G.Textura(1, 1, G.RGBA8, G.RGBA, G.UBYTE, gris)
        self._sube_portada = bool(self.pista and self.pista.portada)
        self.tx_fecha = self.tx_mus = None
        r = self.rng
        K = r.normal(0, 1, (8, 3))
        K /= np.linalg.norm(K, axis=1)[:, None]
        esc = np.array([1.1, 1.5, 1.9, 2.4, 3.1, 4.0, 5.2, 6.8])
        A = np.cross(K, r.normal(0, 1, (8, 3)))
        A *= (.62 * (esc / 1.1) ** -.95 / np.linalg.norm(A, axis=1))[:, None]
        self.uK = np.c_[K * esc[:, None], r.uniform(0, 6.28, 8)].astype(np.float32)
        self.uA = np.c_[A, r.uniform(.15, .55, 8) * r.choice((-1, 1), 8)].astype(np.float32)
        self.lienzos, self.listo = [], True

    @property
    def en_reposo(self):
        """Ya terminó de pasar a económico: la ventana puede bajar los cuadros por segundo."""
        return self.eco and self.k_eco >= 1

    def _redimensiona(self, w, h, div):
        viejo = self.l_ac if self.lienzos else None
        resto = [x for x in self.lienzos if x is not viejo]
        for x in resto:
            x.libera()
        self.w, self.h, self._int = w, h, div
        self.l_ac, self.l_prev = G.Lienzo(w // div, h // div), G.Lienzo(w // div, h // div)
        self.l_fondo = G.Lienzo(max(w // 6, 8), max(h // 6, 8))
        self.l_reloj = G.Lienzo(w, h, G.R16F, mip=True) if self.con_reloj else G.Lienzo(8, 8, G.R16F)
        self.l_br, bw, bh = [], w // div, h // div
        for _ in range(6 if div == 1 else 5):
            bw, bh = max(bw // 2, 4), max(bh // 2, 4)
            self.l_br.append(G.Lienzo(bw, bh))
        self.lienzos = [self.l_ac, self.l_prev, self.l_fondo, self.l_reloj, *self.l_br]
        self.l_ac.activa(limpia=True)
        if viejo:  # conserva la imagen para que el cambio de resolución no parpadee
            self.p_baja(uTex=viejo.tex.usa(0), uPrimero=0.)
            self._tri()
            viejo.libera()
        self.l_reloj.activa(limpia=True)

    def libera(self):
        if not self.listo:
            return
        self.listo = False
        for x in (*self.lienzos, *self._progs, self.part, self.tx_cub, self.tx_fecha and self.tx_fecha[0],
                  self.tx_mus and self.tx_mus[0], *((self.puntos_reloj, self.tx_dest) if self.con_reloj else ())):
            if x:
                x.libera()
        G._borra(G.glDeleteVertexArrays, self.vao)

    # ── Un cuadro ──────────────────────────────────────────────────────────
    def cuadro(self, dt, fbo, w, h):
        if not self.listo:
            self.inicia()
        dt = min(max(dt, 1e-4), 1 / 12)
        self.k_eco = min(1.0, self.k_eco + dt / T_ECO) if self.eco else max(0.0, self.k_eco - dt / (T_ECO / 3))
        k = _suave(self.k_eco)
        ds = dt * (1 - (1 - RITMO_ECO) * k)  # tiempo de la simulación; el reloj usa el real
        self.n_ef = int(self.n * (min(1, N_ECO / self.n)) ** k)
        self.t += ds
        self._dirige(dt)
        G.glBindVertexArray(self.vao)
        G.glDisable(G.BLEND)
        div = 2 if self.en_reposo else 1
        if (w, h) != (self.w, self.h):
            self._txt_fecha = self._mus_vista = None  # la tipografía depende de la escala
        if (w, h, div) != (self.w, self.h, self._int):
            self._redimensiona(w, h, div)
        G.glDisable(0x0B71)  # profundidad
        G.glDisable(0x0C11)  # recorte
        G.glEnable(G.POINT_SIZE)
        self._simula(ds)
        self._reubica(dt)
        if self._reloj_visible():
            self._simula_reloj(dt)
        self._dibuja(dt, ds, fbo)

    def _dirige(self, dt):
        t = self.t
        self.velo = min(1, self.velo + dt / 1.6) if not self.saliendo else max(0, self.velo - dt / .35)
        dur = 16 if self.esc_b == 7 else self.dur
        if self._forzar_portada and self.mezcla >= 1:
            self._forzar_portada = False
            self._cambia_escena(7)
        elif t - self.t_cambio > dur:
            self.siguiente()
        self.mezcla = min(1.0, (t - self.t_cambio) / T_MEZCLA) if self.t_cambio > self.ta0 or self.mezcla < 1 else 1.0
        self.est += (np.array(ESTILO[self.esc_b]) - self.est) * (1 - math.exp(-dt * .9))
        claro = float(self._quiere_claro())
        if claro != self.hacia and t - self.t_masc > T_MASCARA:
            self.desde, self.hacia, self.t_masc = self.hacia, claro, t
            self.origen = tuple(self.rng.uniform(.15, .85, 2))
        viva = self.ondas[:, 3] >= 0
        self.ondas[viva, 3] += dt
        self.ondas[self.ondas[:, 3] > 5, 3] = -1
        if t > self._prox_onda:
            self._prox_onda = t + self.rng.uniform(18, 45)
            self.onda(*self.rng.uniform(-.8, .8, 3), .8)
        if self.audio and self.cfg["reaccion_audio"]:
            if self.audio.golpes != self._golpes:
                self._golpes, self._golpe = self.audio.golpes, 1.0
                if self.ondas[self._i_onda, 3] < 0:
                    self.onda(*self.rng.uniform(-.25, .25, 3), .38)
            self.u_audio = (*map(float, self.audio.bandas), self._golpe)
            self.u_esp = self.audio.espectro
        else:
            self.u_audio, self.u_esp = (0., 0., 0., 0.), np.zeros(32, np.float32)
        self._golpe *= math.exp(-dt * 5)
        self.raton[2] *= math.exp(-dt * 4)

    def _simula(self, dt):
        pasos = 1 if dt < 1 / 45 else 2
        for _ in range(pasos):
            d = dt / pasos
            px, vl, ax = self.part.usa()
            self.p_sim(uPos=px, uVel=vl, uAux=ax, uNacer=self._nacer, uN=self.n_ef, uT=self.t, uDt=d,
                       uMezcla=float(self.mezcla), uEscA=self.esc_a, uEscB=self.esc_b,
                       uParA=self.par_a, uParB=self.par_b, uTa=self.t - self.ta0 + 20, uTb=self.t - self.tb0 + 20,
                       uOnda=self.ondas, uOndaF=tuple(self.f_ondas), uRaton=(*self.raton, 0.), uAudio=self.u_audio,
                       uEspectro=self.u_esp, uK=self.uK, uA=self.uA)
            self.part.paso(None if self._nacer else -(-self.n_ef // G.ANCHO))
            self._nacer = False

    def _reloj_visible(self):
        return self.con_reloj and self.cfg["reloj"]

    def _simula_reloj(self, dt):
        a = datetime.now()
        hh = a.strftime("%H" if self.cfg["formato_24h"] else "%I")
        if not self.cfg["formato_24h"] and hh[0] == "0":
            hh = " " + hh[1]
        cambio = False
        for i, ch in enumerate(hh + a.strftime("%M") + ":"):
            if self._hhmm[i] != ch:
                self._rafaga[i] = 0 if self._hhmm[i] is not None else .1
                self._hhmm[i], cambio = ch, True
                self.destinos[self.glifos.desde[i]:self.glifos.desde[i + 1]] = self.glifos.puntos(i, ch)
        if cambio:
            self.tx_dest.sube(self.destinos, self.tx_dest.w, self.tx_dest.h)
        self._rafaga += dt
        cx, cy, esc = self._ancla(self._lugar)
        s = self.h / 2  # px por unidad de mundo
        ond = np.array([[(self.w / 2 + o[0] * s - cx) / esc, (self.h / 2 - o[1] * s - cy) / esc, o[3], 0]
                        for o in self.ondas], np.float32)
        mx, my, mf = self.raton
        self.p_rsim(uEst=self.puntos_reloj.usa()[0], uDest=self.tx_dest.usa(1), uNacer=self._nacer_reloj, uT=self.t, uDt=dt, uRafaga=self._rafaga, uAudio=self.u_audio, uOndaR=ond, uSalto=self._salto,
                    uOndaF=tuple(self.f_ondas), uRaton=((self.w / 2 + mx * s - cx) / esc,
                                                       (self.h / 2 - my * s - cy) / esc, mf, 0.))
        self.puntos_reloj.paso()
        self._nacer_reloj = False

    def _reubica(self, dt):
        """Si toca cambiar de lugar, el reloj se deshace y vuela; los textos se desvanecen y reaparecen."""
        if self.cfg["posicion"] == "viajera":
            nuevo = self._esq
        else:
            nuevo = "c" if self.cfg["posicion"] == "centro" and self.esc_b != 7 else (0, 0)
        self._salto = (1., 0., 0.)
        if self._lugar is None:
            self._lugar = self._lugar_txt = nuevo
        elif nuevo != self._lugar and self.con_reloj:
            (x0, y0, e0), (x1, y1, e1) = self._ancla(self._lugar), self._ancla(nuevo)
            self._salto = (e0 / e1, (x0 - x1) / e1, (y0 - y1) / e1)
            self._lugar = nuevo
            self._rafaga[:] = 0
        if self._lugar_txt != self._lugar:
            self._alfa_txt -= dt / .6
            if self._alfa_txt <= -1.2:  # un respiro mientras aterriza el reloj
                self._alfa_txt, self._lugar_txt = 0.0, self._lugar
        else:
            self._alfa_txt = min(1.0, self._alfa_txt + dt / .9)

    def _ancla(self, lugar):
        """Centro del reloj en px y su escala, con una deriva lenta para no marcar la pantalla."""
        u, t = min(self.h / 1080, self.w / 1500), self.t
        if lugar == "c":
            return (self.w / 2 + 110 * u * math.sin(t * .021), self.h * .47 + 60 * u * math.sin(t * .017 + 1), u)
        e = u * .74
        x = 104 * u + self.glifos.ancho * e / 2 + 18 * u * math.sin(t * .021)
        y = 205 * u + 12 * u * math.sin(t * .017 + 1)
        return self.w - x if lugar[0] else x, y - 18 * u if lugar[1] else self.h - y, e

    def _mascara(self):
        return dict(uProg=min(1.0, (self.t - self.t_masc) / T_MASCARA), uDesde=self.desde, uHacia=self.hacia,
                    uOrigen=self.origen, uAsp=self.w / self.h)

    def _dibuja(self, dt, ds, fbo):
        t, w, h, n = self.t, self.w, self.h, self.n_ef
        dec, brillo, aper, vaiven = map(float, self.est)
        pal = self._pal_actual()
        # cámara
        ya, pi_ = .34 * vaiven * math.sin(t * .071), .20 * vaiven * math.sin(t * .053 + 1)
        cy, sy, cp, sp = math.cos(ya), math.sin(ya), math.cos(pi_), math.sin(pi_)
        foco = 2.9
        V = np.eye(4, dtype=np.float32)
        V[:3, :3] = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        V[2, 3] = -foco * (1 + .04 * math.sin(t * .04))
        # con el reloj en la esquina, la figura se corre un poco para equilibrar
        Pm = _persp(1.0, foco, w / h)
        meta = (0, 0)
        if self._lugar != "c" and self._reloj_visible() and w / h > 1.3:
            meta = (.13 if self._lugar[0] else -.13, .05 if self._lugar[1] else -.05)
        self._corr += (np.array(meta) - self._corr) * (1 - math.exp(-dt * .8))
        Pm[:2, 2] = self._corr
        # acumulación con estela, independiente de los cuadros por segundo
        d = dec ** (ds * 60)
        self.l_ac, self.l_prev = self.l_prev, self.l_ac
        self.l_ac.activa()
        self.p_estela(uTex=self.l_prev.tex.usa(0), uD=d)
        self._tri()
        G.glEnable(G.BLEND)
        G.glBlendFunc(G.ONE, G.ONE)
        px, vl, ax = self.part.usa()
        peso = 1.05 * brillo * (1 - d) * 520_000 / n
        self.p_pts(uVista=V, uProy=Pm, uPal=pal.col, uCub=self.tx_cub.usa(3), uFoco=foco,
                   uPos=px, uVel=vl, uAux=ax, uApert=aper,
                   uTam=1.9 * (520_000 / n) ** .25, uPeso=peso, uAlto=float(self.l_ac.h), uT=t, uN=n)
        G.glDrawArrays(G.POINTS, 0, n)
        rel = self._reloj_visible()
        if rel:
            self.l_reloj.activa(limpia=True)
            cx, cy_, esc = self._ancla(self._lugar)
            seg = datetime.now().microsecond / 1e6
            self.p_rpts(uEst=self.puntos_reloj.usa()[0], uDest=self.tx_dest.usa(1), uAncla=(cx, cy_), uRes=(float(w), float(h)), uEsc=esc, uPesoR=1.15,
                        uLatido=.35 + .85 * math.exp(-seg * 2.2), uT=t)
            G.glDrawArrays(G.POINTS, 0, N_RELOJ)
        G.glDisable(G.BLEND)
        if rel:
            self.l_reloj.tex.mips()
        self.l_fondo.activa()
        self.p_fondo(uT=t, uAsp=w / h)
        self._tri()
        # resplandor
        self.l_br[0].activa()
        self.p_baja(uTex=self.l_ac.tex.usa(0), uPrimero=1., uExpo=1.)
        self._tri()
        for a, b in zip(self.l_br, self.l_br[1:]):
            b.activa()
            self.p_baja(uTex=a.tex.usa(0), uPrimero=0.)
            self._tri()
        G.glEnable(G.BLEND)
        G.glBlendFunc(G.ONE, G.ONE)
        for i in range(len(self.l_br) - 1, 0, -1):
            self.l_br[i - 1].activa()
            self.p_sube(uTex=self.l_br[i].tex.usa(0), uGan=.62)
            self._tri()
        G.glDisable(G.BLEND)
        # composición final
        self.masc = self._mascara()
        alt = self._sol() if self.cfg["modo"] == "dinamico" else (25 if self.hacia else -25)
        clave = (pal.tono, pal.croma, float(pal.col[2][0]), alt)
        if clave != self._fond_clave:
            self._fond_clave = clave
            self.fond = {k: tuple(v) for k, v in Pal.fondos(pal, alt).items()}
        G.glBindFramebuffer(G.FBO, fbo)
        G.glViewport(0, 0, w, h)
        cub = (_suave(self.mezcla * 1.3 - .3) if self.esc_b == 7 else 0) if self.esc_a != 7 else 1 - _suave(self.mezcla * 1.6)
        self.p_fin(uAcum=self.l_ac.tex.usa(0), uBrillo=self.l_br[0].tex.usa(1), uFondo=self.l_fondo.tex.usa(2),
                   uReloj=self.l_reloj.tex.usa(3), uExpo=1., uT=t, uReal=float(cub), uGolpe=float(self._golpe),
                   uVelo=float(_suave(self.velo)), uHayReloj=float(rel), **self.masc, **self.fond)
        self._tri()
        if self.con_reloj:
            G.glEnable(G.BLEND)
            G.glBlendFunc(G.ONE, G.ONE_MINUS_SRC_ALPHA)
            self._textos(dt)
            G.glDisable(G.BLEND)

    def _tri(self):
        G.glDrawArrays(G.TRIANGLES, 0, 3)

    def _cuadro(self, x, y, w, h, **u):
        ac = {k: self.fond[k] for k in ("uAcento", "uOscA", "uClaA")}
        self.p_cuadro(uRect=(x, y, w, h), uRes=(float(self.w), float(self.h)), **ac, **self.masc, **u)
        G.glDrawArrays(G.TRIANGLE_STRIP, 0, 4)

    def _pon_texto(self, viejo, lineas, u, ancho=None, alinea="izq"):
        a, w, h, m = texto.etiqueta(lineas, u, ancho, alinea)
        if viejo:
            viejo[0].sube(a, w, h)
            return viejo[0], w, h, m
        return G.Textura(w, h, G.RG8, G.RG, G.UBYTE, a), w, h, m

    def _textos(self, dt):
        u, c = min(self.h / 1080, self.w / 1500), self.cfg
        W = Pango.Weight
        lug = self._lugar_txt
        velo = float(_suave(self.velo))
        cx, cy, esc = self._ancla(lug)
        izq, abajo = cx - self.glifos.ancho * esc / 2, cy + 108 * esc
        if c["fecha"]:
            f = texto.fecha()
            if f != self._txt_fecha:
                self._txt_fecha = f
                self.tx_fecha = self._pon_texto(self.tx_fecha, [(f, 31, W.MEDIUM, .96)], u)
            tx, w, h, m = self.tx_fecha
            if lug == "c":
                x = cx - w / 2
            else:
                x = self.glifos.ancho * esc + izq - 6 * u - w + m if lug[0] else izq + 8 * u - m
            self._cuadro(x, abajo + 26 * u - m, float(w), float(h), uTex=tx.usa(0), uTipo=0,
                         uAlfa=velo * float(_suave(self._alfa_txt)))
        # tarjeta de música: se desvanece, cambia de contenido y vuelve a aparecer
        p = self.pista if c["musica"] else None
        clave = (p.clave, p.portada is not None) if p else None
        igual = clave is not None and clave == self._mus_vista and lug == self._lugar and lug == self._lugar_mus
        self._alfa_mus = min(1, self._alfa_mus + dt / .9) if igual else max(0, self._alfa_mus - dt / .5)
        if not igual and self._alfa_mus <= 0 and p:
            self._mus_vista, self._lugar_mus = clave, self._lugar
            ln = [(p.titulo, 27, W.SEMIBOLD, 1.0)]
            if p.artista or p.album:
                ln.append((" · ".join(x for x in (p.artista, p.album) if x), 20, W.NORMAL, .78))
            self.tx_mus = self._pon_texto(self.tx_mus, ln, u, 430)
        if self._sube_portada and self.pista and self.pista.portada:
            self._sube_portada = False
            im = np.asarray(self.pista.portada.convert("RGBA"))
            self.tx_cub.sube(np.ascontiguousarray(im), im.shape[1], im.shape[0])
        if self._alfa_mus > 0 and self.tx_mus and self._mus_vista:
            al = float(_suave(self._alfa_mus)) * velo
            tx, w, h, m = self.tx_mus
            hay = self._mus_vista[1]
            lado, sep = (92 * u, 22 * u) if hay else (0., 0.)
            tw = max(w - 2 * m, 240 * u)
            total = lado + sep + tw
            dx, dy = 12 * u * math.sin(self.t * .019 + 2), 8 * u * math.sin(self.t * .023)
            q = self._lugar_mus  # siempre al lado contrario del reloj
            x = dx + ((self.w - total) / 2 if q == "c" else 110 * u if q[0] else self.w - 110 * u - total)
            y = dy + (112 * u if q != "c" and q[1] else self.h - 185 * u)
            if hay:
                self._cuadro(x, y, lado, lado, uTex=self.tx_cub.usa(0), uTipo=1, uAlfa=al, uRadio=12 * u)
            self._cuadro(x + lado + sep - m, y - m - 2 * u, float(w), float(h), uTex=tx.usa(0), uTipo=0, uAlfa=al)
            if p and p.largo > 0:
                self._cuadro(x + lado + sep, y + lado - 7 * u if hay else y + 78 * u, tw, 4 * u,
                             uTipo=2, uAlfa=al, uAvance=p.avance())
