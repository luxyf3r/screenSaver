"""Dibuja sin ventana (EGL) y guarda PNG. Útil para probar y para capturas."""
import ctypes as C
import time

import numpy as np
from PIL import Image

from . import gl as G


def contexto():
    e = C.CDLL("libEGL.so.1")
    e.eglGetProcAddress.restype = C.c_void_p
    PV, I = C.c_void_p, C.c_int
    fn = lambda n, r, *a: C.CFUNCTYPE(r, *a)(e.eglGetProcAddress(n))
    devs, n = (PV * 8)(), I()
    fn(b"eglQueryDevicesEXT", C.c_uint, I, PV, PV)(8, devs, C.byref(n))
    pd = fn(b"eglGetPlatformDisplayEXT", PV, C.c_uint, PV, PV)
    for f, r, a in (("eglInitialize", C.c_uint, (PV, PV, PV)), ("eglBindAPI", C.c_uint, (C.c_uint,)),
                    ("eglChooseConfig", C.c_uint, (PV, PV, PV, I, PV)), ("eglCreateContext", PV, (PV, PV, PV, PV)),
                    ("eglMakeCurrent", C.c_uint, (PV, PV, PV, PV))):
        getattr(e, f).restype, getattr(e, f).argtypes = r, a
    for d in devs[:n.value]:
        dpy = pd(0x313F, d, None)
        if not dpy or not e.eglInitialize(dpy, None, None):
            continue
        e.eglBindAPI(0x30A2)
        cfg, k = PV(), I()
        e.eglChooseConfig(dpy, (I * 5)(0x3033, 1, 0x3040, 8, 0x3038), C.byref(cfg), 1, C.byref(k))
        ctx = e.eglCreateContext(dpy, cfg, None, (I * 7)(0x3098, 3, 0x30FB, 3, 0x30FD, 1, 0x3038))
        if ctx and e.eglMakeCurrent(dpy, None, None, ctx):
            return e, dpy, ctx
    raise RuntimeError("Sin contexto EGL")


def lee(lz):
    G.glFinish()
    G.glBindFramebuffer(G.FBO, lz.id)
    a = np.empty((lz.h, lz.w, 4), np.uint8)
    G.glPixelStorei(0x0D05, 1)
    G.glReadPixels(0, 0, lz.w, lz.h, G.RGBA, G.UBYTE, a.ctypes.data)
    return Image.fromarray(a[::-1, :, :3])


def corre(motor, lz, segundos, fps=60):
    t0 = time.perf_counter()
    for _ in range(int(segundos * fps)):
        motor.cuadro(1 / fps, lz.id, lz.w, lz.h)
    G.glFinish()
    return (time.perf_counter() - t0) / max(1, int(segundos * fps)) * 1000


def main():
    """python3 -m enjambre.foto galaxia claro salida.png [segundos] [ancho] [alto] [semilla]"""
    import sys

    from . import config
    from .motor import Motor
    figura, modo, salida, *n = sys.argv[1:]
    seg, w, h, sem = (int(x) for x in (*n, *("12", "1280", "720", "7")[len(n):]))
    contexto()
    lz = G.Lienzo(w * 2, h * 2, G.RGBA8)
    m = Motor(dict(config.DEFECTO, modo=modo, escenas=[figura], segundos_escena=900), semilla=sem)
    corre(m, lz, seg)
    lee(lz).resize((w, h), Image.LANCZOS).save(salida, quality=90)


if __name__ == "__main__":
    main()
