"""Escucha lo que suena por los parlantes (nunca el micrófono) y lo resume en bandas."""
import subprocess
import threading

import numpy as np

HZ, VENTANA, SALTO = 44100, 2048, 735


class Audio:
    def __init__(self):
        self.bandas = np.zeros(3)
        self.espectro = np.zeros(32, np.float32)
        self.golpes = 0  # contador; el motor detecta cambios
        self._proc = None
        self._fin = threading.Event()
        threading.Thread(target=self._corre, daemon=True).start()

    def _corre(self):
        cmd = ["parec", "-d", "@DEFAULT_MONITOR@", "--format=float32le", f"--rate={HZ}",
               "--channels=1", "--latency-msec=25", "--client-name=Enjambre"]
        try:
            self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return
        if self._fin.is_set():
            self._proc.terminate()
        hann, buf = np.hanning(VENTANA), np.zeros(VENTANA)
        fr = np.fft.rfftfreq(VENTANA, 1 / HZ)
        bordes = np.geomspace(40, 14000, 33)
        idx = np.clip(np.searchsorted(fr, bordes), 1, len(fr) - 1)
        rangos = [(fr >= a) & (fr < b) for a, b in ((30, 140), (140, 2200), (2200, 11000))]
        tope, tope_e = np.full(3, 1e-3), 1e-3
        media_g, espera = 0.0, 0
        while not self._fin.is_set():
            crudo = self._proc.stdout.read(SALTO * 4)
            if len(crudo) < SALTO * 4:
                break
            buf = np.roll(buf, -SALTO)
            buf[-SALTO:] = np.frombuffer(crudo, np.float32)
            mag = np.abs(np.fft.rfft(buf * hann)) / VENTANA
            crudas = np.array([np.sqrt((mag[r] ** 2).sum()) for r in rangos])
            tope = np.maximum(tope * .9985, np.maximum(crudas, 2e-3))  # ganancia automática
            v = np.clip(crudas / tope, 0, 1) ** 1.3
            sube = v > self.bandas
            self.bandas = self.bandas + (v - self.bandas) * np.where(sube, .55, .10)
            esp = np.array([mag[a:max(b, a + 1)].max() for a, b in zip(idx[:-1], idx[1:])])
            esp *= np.linspace(.7, 3.2, 32)
            tope_e = max(tope_e * .998, esp.max(), 1.5e-3)
            esp = np.clip(esp / tope_e, 0, 1) ** .8
            self.espectro = np.where(esp > self.espectro, self.espectro * .4 + esp * .6,
                                     self.espectro * .90 + esp * .10).astype(np.float32)
            espera = max(0, espera - 1)
            if v[0] > .45 and v[0] > media_g * 1.45 and not espera:
                self.golpes += 1
                espera = 14
            media_g = media_g * .94 + v[0] * .06

    def cierra(self):
        self._fin.set()
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
            self._proc.wait(2)
