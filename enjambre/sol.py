"""Altura del sol sin internet: la ubicación aproximada sale de la zona horaria."""
import math
import os
import re
from datetime import datetime, timezone


def _ubicacion():
    try:
        zona = os.path.realpath("/etc/localtime").split("zoneinfo/", 1)[1]
        with open("/usr/share/zoneinfo/zone.tab", encoding="utf-8") as f:
            for ln in f:
                c = ln.rstrip("\n").split("\t")
                if len(c) > 2 and c[2] == zona:
                    m = re.fullmatch(r"([+-])(\d{2,3})(\d\d)(?:\d\d)?([+-])(\d{3})(\d\d)(?:\d\d)?", c[1])
                    la = (int(m[2]) + int(m[3]) / 60) * (1 if m[1] == "+" else -1)
                    lo = (int(m[5]) + int(m[6]) / 60) * (1 if m[4] == "+" else -1)
                    return la, lo
    except (OSError, IndexError, TypeError):
        pass
    d = datetime.now().astimezone().utcoffset().total_seconds() / 3600
    return 30.0, d * 15


LAT, LON = _ubicacion()


def altura(t=None):
    """Grados sobre el horizonte (negativo = de noche)."""
    t = t or datetime.now(timezone.utc)
    n = (t - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lam = math.radians(280.46 + 0.9856474 * n + 1.915 * math.sin(g) + 0.02 * math.sin(2 * g))
    e = math.radians(23.439)
    dec = math.asin(math.sin(e) * math.sin(lam))
    ra = math.atan2(math.cos(e) * math.sin(lam), math.cos(lam))
    st = math.radians((280.46062 + 360.98564737 * n + LON) % 360)
    la = math.radians(LAT)
    return math.degrees(math.asin(math.sin(la) * math.sin(dec)
                                  + math.cos(la) * math.cos(dec) * math.cos(st - ra)))
