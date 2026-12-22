"""Configuración persistente en ~/.config/enjambre/config.json."""
import json
import os

RUTA = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                    "enjambre", "config.json")

ESCENAS = {"seda": "Seda", "galaxia": "Galaxia", "atractor": "Atractor extraño",
           "organismo": "Organismo", "mar": "Mar", "nudo": "Nudo", "mandala": "Mandala"}
MODOS = {"dinamico": "Dinámico (sigue al sol)", "viaje": "Viaje (alterna claro y oscuro)",
         "claro": "Siempre claro", "oscuro": "Siempre oscuro"}
POSICIONES = {"viajera": "Viajera, cambia de esquina", "esquina": "Fija en la esquina", "centro": "Centro"}
ECONOMICO = {"auto": "Automático, tras un rato", "siempre": "Siempre", "nunca": "Nunca"}
CALIDADES = {"ligera": 220_000, "alta": 520_000, "ultra": 1_100_000}

DEFECTO = {
    "modo": "dinamico", "paleta": "auto", "escenas": list(ESCENAS), "segundos_escena": 75,
    "reloj": True, "formato_24h": True, "posicion": "viajera", "fecha": True,
    "musica": True, "formar_portada": True, "colores_portada": True, "reaccion_audio": True,
    "calidad": "alta", "fps": 60, "pantallas": "todas",
    "minutos_espera": 5, "economico": "auto", "minutos_economico": 20,
}


def _valida(c):
    """Descarta claves o valores que no encajen, para que un JSON a mano no rompa nada."""
    r = dict(DEFECTO)
    for k, v in c.items():
        if k in DEFECTO and type(v) in ((int, float) if type(DEFECTO[k]) is int else (type(DEFECTO[k]),)):
            r[k] = v
    r["escenas"] = [e for e in r["escenas"] if e in ESCENAS] or list(ESCENAS)
    for k, ops in (("modo", MODOS), ("calidad", CALIDADES), ("economico", ECONOMICO),
                   ("posicion", POSICIONES),
                   ("pantallas", ("todas", "principal"))):
        if r[k] not in ops:
            r[k] = DEFECTO[k]
    r["segundos_escena"] = min(max(r["segundos_escena"], 15), 900)
    r["minutos_espera"] = min(max(r["minutos_espera"], 1), 240)
    r["minutos_economico"] = min(max(r["minutos_economico"], 1), 600)
    r["fps"] = min(max(r["fps"], 15), 240)
    return r


def carga():
    try:
        with open(RUTA, encoding="utf-8") as f:
            return _valida(json.load(f))
    except (OSError, ValueError, AttributeError):
        return dict(DEFECTO, escenas=list(ESCENAS))


def guarda(c):
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    tmp = RUTA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_valida(c), f, ensure_ascii=False, indent=2)
    os.replace(tmp, RUTA)
