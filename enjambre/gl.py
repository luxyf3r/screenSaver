"""Envoltorio mínimo de OpenGL 3.3 con ctypes (sin dependencias externas)."""
import ctypes as C
import os

_lib = C.CDLL("libOpenGL.so.0")
I, U, F, P = C.c_int, C.c_uint, C.c_float, C.c_void_p
_FN = {
    "glActiveTexture": (None, U), "glAttachShader": (None, U, U),
    "glBindFramebuffer": (None, U, U),
    "glBindTexture": (None, U, U), "glBindVertexArray": (None, U),
    "glBlendFunc": (None, U, U),
    "glCheckFramebufferStatus": (U, U),
    "glClear": (None, U), "glClearColor": (None, F, F, F, F), "glCompileShader": (None, U),
    "glCreateProgram": (U,), "glCreateShader": (U, U),
    "glDeleteFramebuffers": (None, I, P), "glDeleteProgram": (None, U),
    "glDeleteShader": (None, U), "glDeleteTextures": (None, I, P),
    "glDeleteVertexArrays": (None, I, P), "glDisable": (None, U),
    "glDrawArrays": (None, U, I, I), "glDrawBuffers": (None, I, P),
    "glEnable": (None, U), "glFinish": (None,), "glFramebufferTexture2D": (None, U, U, U, U, I),
    "glGenFramebuffers": (None, I, P),
    "glGenTextures": (None, I, P), "glGenVertexArrays": (None, I, P),
    "glGenerateMipmap": (None, U), "glGetError": (U,), "glGetIntegerv": (None, U, P),
    "glGetProgramInfoLog": (None, U, I, P, P), "glGetProgramiv": (None, U, U, P),
    "glGetShaderInfoLog": (None, U, I, P, P), "glGetShaderiv": (None, U, U, P),
    "glGetString": (C.c_char_p, U), "glGetUniformLocation": (I, U, C.c_char_p),
    "glLinkProgram": (None, U), "glPixelStorei": (None, U, I),
    "glReadPixels": (None, I, I, I, I, U, U, P), "glShaderSource": (None, U, I, P, P),
    "glTexImage2D": (None, U, I, I, I, I, I, U, U, P), "glTexParameteri": (None, U, U, I),
    "glUniform1f": (None, I, F), "glUniform1i": (None, I, I), "glUniform2f": (None, I, F, F),
    "glUniform3f": (None, I, F, F, F), "glUniform4f": (None, I, F, F, F, F),
    "glUniform1fv": (None, I, I, P), "glUniform1iv": (None, I, I, P),
    "glUniform3fv": (None, I, I, P), "glUniform4fv": (None, I, I, P),
    "glUniformMatrix4fv": (None, I, I, C.c_ubyte, P), "glUseProgram": (None, U),
    "glViewport": (None, I, I, I, I),
}
for _n, _sig in _FN.items():
    _f = getattr(_lib, _n)
    _f.restype, _f.argtypes = _sig[0], list(_sig[1:])
    globals()[_n] = _f

VERTEX, FRAGMENT = 0x8B31, 0x8B30
TEX2D, FBO = 0x0DE1, 0x8D40
ANCHO = 1024  # partículas por fila; igual que en comun.glsl
DRAW_FBO_BINDING = 0x8CA6
RGBA32F, RGBA16F, R16F, RG8, RGBA8 = 0x8814, 0x881A, 0x822D, 0x822B, 0x8058
RED, RG, RGBA, BGRA = 0x1903, 0x8227, 0x1908, 0x80E1
UBYTE, FLOAT = 0x1401, 0x1406
BLEND, POINT_SIZE = 0x0BE2, 0x8642
ZERO, ONE, SRC_ALPHA, ONE_MINUS_SRC_ALPHA, CONST_ALPHA = 0, 1, 0x0302, 0x0303, 0x8003
POINTS, TRIANGLES, TRIANGLE_STRIP = 0, 4, 5
LINEAR, LINEAR_MIPMAP_LINEAR, CLAMP = 0x2601, 0x2703, 0x812F
NEAREST = 0x2600

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shaders")


def _gen(fn):
    x = U()
    fn(1, C.byref(x))
    return x.value


def _borra(fn, x):
    if x:
        fn(1, C.byref(U(x)))


def _fuente(nombre):
    with open(os.path.join(_DIR, nombre), encoding="utf-8") as f:
        txt = f.read()
    if nombre != "comun.glsl":
        txt = txt.replace("#incluye comun", _fuente("comun.glsl"))
    return txt


class Programa:
    """Compila y enlaza shaders; `prog(uTal=valor)` activa el programa y fija uniforms."""

    def __init__(self, *archivos):
        self.id = glCreateProgram()
        sh = []
        for a in archivos:
            tipo = {"vert": VERTEX, "frag": FRAGMENT}[a.rsplit(".", 1)[1]]
            s = glCreateShader(tipo)
            src = _fuente(a).encode()
            glShaderSource(s, 1, C.byref(C.c_char_p(src)), None)
            glCompileShader(s)
            ok = I()
            glGetShaderiv(s, 0x8B81, C.byref(ok))
            if not ok.value:
                buf = C.create_string_buffer(4096)
                glGetShaderInfoLog(s, 4096, None, buf)
                raise RuntimeError(f"Shader {a}:\n{buf.value.decode(errors='replace')}")
            glAttachShader(self.id, s)
            sh.append(s)
        glLinkProgram(self.id)
        ok = I()
        glGetProgramiv(self.id, 0x8B82, C.byref(ok))
        if not ok.value:
            buf = C.create_string_buffer(4096)
            glGetProgramInfoLog(self.id, 4096, None, buf)
            raise RuntimeError(f"Enlace {archivos}:\n{buf.value.decode(errors='replace')}")
        for s in sh:
            glDeleteShader(s)
        self._loc = {}

    def __call__(self, **uniforms):
        glUseProgram(self.id)
        for k, v in uniforms.items():
            loc = self._loc.get(k)
            if loc is None:
                loc = self._loc[k] = glGetUniformLocation(self.id, k.encode())
            if loc < 0:
                continue
            if isinstance(v, (bool, int)):
                glUniform1i(loc, int(v))
            elif isinstance(v, float):
                glUniform1f(loc, v)
            elif isinstance(v, (tuple, list)):
                (None, None, glUniform2f, glUniform3f, glUniform4f)[len(v)](loc, *map(float, v))
            else:  # arreglo de numpy float32
                self._arreglo(loc, v, k in ("uVista", "uProy"))
        return self

    @staticmethod
    def _arreglo(loc, a, matriz):
        ptr = a.ctypes.data
        if matriz:
            glUniformMatrix4fv(loc, 1, 1, ptr)
        elif a.ndim == 1 and a.dtype.kind == "i":
            glUniform1iv(loc, len(a), ptr)
        elif a.ndim == 1:
            glUniform1fv(loc, len(a), ptr)
        elif a.shape[1] == 3:
            glUniform3fv(loc, len(a), ptr)
        else:
            glUniform4fv(loc, len(a), ptr)

    def libera(self):
        glDeleteProgram(self.id)


class Textura:
    def __init__(self, w, h, interno, fmt=RGBA, tipo=FLOAT, datos=None, mip=False, exacta=False):
        self.id, self.w, self.h = _gen(glGenTextures), w, h
        self._f = (interno, fmt, tipo)
        glBindTexture(TEX2D, self.id)
        filtro = NEAREST if exacta else LINEAR
        for p, v in ((0x2801, LINEAR_MIPMAP_LINEAR if mip else filtro), (0x2800, filtro),
                     (0x2802, CLAMP), (0x2803, CLAMP)):
            glTexParameteri(TEX2D, p, v)
        self.sube(datos, w, h)

    def sube(self, datos, w, h):
        self.w, self.h = w, h
        glBindTexture(TEX2D, self.id)
        glPixelStorei(0x0CF5, 1)
        glTexImage2D(TEX2D, 0, self._f[0], w, h, 0, self._f[1], self._f[2],
                     datos.ctypes.data if datos is not None else None)

    def usa(self, unidad):
        glActiveTexture(0x84C0 + unidad)
        glBindTexture(TEX2D, self.id)
        return unidad

    def mips(self):
        glBindTexture(TEX2D, self.id)
        glGenerateMipmap(TEX2D)

    def libera(self):
        _borra(glDeleteTextures, self.id)


class Lienzo:
    """Framebuffer con una textura de color."""

    def __init__(self, w, h, interno=RGBA16F, mip=False):
        fmt = {R16F: RED}.get(interno, RGBA)
        self.tex = Textura(w, h, interno, fmt, UBYTE if interno == RGBA8 else FLOAT, mip=mip)
        self.w, self.h = w, h
        self.id = _gen(glGenFramebuffers)
        glBindFramebuffer(FBO, self.id)
        glFramebufferTexture2D(FBO, 0x8CE0, TEX2D, self.tex.id, 0)
        if glCheckFramebufferStatus(FBO) != 0x8CD5:
            raise RuntimeError("Framebuffer incompleto")

    def activa(self, limpia=False):
        glBindFramebuffer(FBO, self.id)
        glViewport(0, 0, self.w, self.h)
        if limpia:
            glClearColor(0, 0, 0, 0)
            glClear(0x4000)

    def libera(self):
        _borra(glDeleteFramebuffers, self.id)
        self.tex.libera()


class Estado:
    """Memoria de una simulación: dos juegos de texturas float; cada paso lee uno y escribe el otro.

    Se usan texturas y no SSBO con compute shaders porque basta OpenGL 3.3 y porque, en el equipo donde
    se desarrolló, la versión con SSBO sufría fallos de memoria esporádicos de la GPU (ver docs)."""

    def __init__(self, n, formatos):
        self.alto = (n + ANCHO - 1) // ANCHO
        self.juegos = []
        for _ in range(2):
            tex = [Textura(ANCHO, self.alto, f, exacta=True) for f in formatos]
            fbo = _gen(glGenFramebuffers)
            glBindFramebuffer(FBO, fbo)
            for k, t in enumerate(tex):
                glFramebufferTexture2D(FBO, 0x8CE0 + k, TEX2D, t.id, 0)
            glDrawBuffers(len(tex), (U * len(tex))(*(0x8CE0 + k for k in range(len(tex)))))
            if glCheckFramebufferStatus(FBO) != 0x8CD5:
                raise RuntimeError("Framebuffer de simulación incompleto")
            self.juegos.append((fbo, tex))

    def usa(self):
        """Enlaza el estado actual a las unidades 0, 1, 2…"""
        return [t.usa(k) for k, t in enumerate(self.juegos[0][1])]

    def paso(self, filas=None):
        """Dibuja el próximo estado con el programa activo y lo vuelve el actual."""
        glBindFramebuffer(FBO, self.juegos[1][0])
        glViewport(0, 0, ANCHO, min(filas or self.alto, self.alto))
        glDrawArrays(TRIANGLES, 0, 3)
        self.juegos.reverse()

    def libera(self):
        for fbo, tex in self.juegos:
            _borra(glDeleteFramebuffers, fbo)
            for t in tex:
                t.libera()


def vao():
    return _gen(glGenVertexArrays)


def fbo_actual():
    x = I()
    glGetIntegerv(DRAW_FBO_BINDING, C.byref(x))
    return x.value
