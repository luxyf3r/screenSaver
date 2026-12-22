#!/bin/bash
# Instala Enjambre para el usuario actual (sin tocar el sistema, salvo paquetes que falten).
#   ./instalar.sh            instala o actualiza
#   ./instalar.sh --quitar   desinstala (conserva tus ajustes)
set -euo pipefail
ORIGEN="$(dirname "$(readlink -f "$0")")"
DATOS="${XDG_DATA_HOME:-$HOME/.local/share}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
APP="$DATOS/enjambre"
MENU="$DATOS/applications/enjambre.desktop"
MENU_VER="$DATOS/applications/enjambre-ver.desktop"
ICONO="$DATOS/icons/hicolor/256x256/apps/enjambre.png"
ORDEN="$HOME/.local/bin/enjambre"

if [ "${1:-}" = "--quitar" ]; then
    [ -x "$APP/enjambre.sh" ] && "$APP/enjambre.sh" desactivar
    rm -rf "$APP"
    rm -f "$MENU" "$MENU_VER" "$ICONO" "$ORDEN"
    echo "Enjambre desinstalado. Tus ajustes siguen en $CONF/enjambre (bórralos si quieres)."
    exit 0
fi

# ── Dependencias: se revisa lo que de verdad se usa y se pide instalar sólo lo que falte ──
faltan=()
prueba() { /usr/bin/python3 -c "$1" 2>/dev/null || faltan+=("${@:2}"); }
[ -x /usr/bin/python3 ] || { echo "Falta Python 3: sudo apt install python3"; exit 1; }
prueba 'import gi' python3-gi
prueba 'import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk' gir1.2-gtk-3.0
prueba 'import gi; gi.require_version("PangoCairo","1.0"); from gi.repository import PangoCairo' gir1.2-pango-1.0
prueba 'import cairo, gi; gi.require_foreign("cairo")' python3-gi-cairo
prueba 'import numpy' python3-numpy
prueba 'import PIL' python3-pil
prueba 'import ctypes; ctypes.CDLL("libOpenGL.so.0")' libopengl0
command -v parec >/dev/null || faltan+=(pulseaudio-utils)
[ -n "$(fc-list "URW Gothic" family 2>/dev/null)" ] || faltan+=(fonts-urw-base35)
if [ ${#faltan[@]} -gt 0 ]; then
    echo "Faltan estos paquetes: ${faltan[*]}"
    read -r -p "¿Instalarlos ahora con apt? (pedirá tu contraseña) [S/n] " r
    [[ "$r" =~ ^[Nn] ]] && { echo "Sin ellos no puedo continuar."; exit 1; }
    sudo apt install -y "${faltan[@]}"
fi

# ── Copia ──
mkdir -p "$APP" "$(dirname "$MENU")" "$(dirname "$ICONO")" "$(dirname "$ORDEN")"
if [ "$ORIGEN" != "$(readlink -f "$APP")" ]; then
    rm -rf "$APP/enjambre"
    cp -r "$ORIGEN/enjambre" "$ORIGEN/enjambre.sh" "$ORIGEN/instalar.sh" "$ORIGEN/datos" "$APP/"
    find "$APP" -name __pycache__ -prune -exec rm -rf {} +
fi
cp "$APP/datos/enjambre.png" "$ICONO"
ln -sf "$APP/enjambre.sh" "$ORDEN"
cat > "$MENU" <<F
[Desktop Entry]
Type=Application
Name=Enjambre
GenericName=Ajustes del protector de pantalla
Comment=Configura y activa el protector de pantalla de partículas
StartupWMClass=enjambre
Exec="$APP/enjambre.sh"
Icon=enjambre
Categories=Settings;DesktopSettings;
Keywords=screensaver;protector;pantalla;particulas;
Actions=ver;

[Desktop Action ver]
Name=Ver a pantalla completa
Exec="$APP/enjambre.sh" ver
F
cat > "$MENU_VER" <<F
[Desktop Entry]
Type=Application
Name=Enjambre: ver ahora
GenericName=Protector de pantalla
Comment=Muestra el protector a pantalla completa (Esc para salir)
Exec="$APP/enjambre.sh" ver
Icon=enjambre
Categories=Settings;DesktopSettings;
Keywords=screensaver;protector;pantalla;particulas;
StartupNotify=false
F
gtk-update-icon-cache -q -t "$DATOS/icons/hicolor" 2>/dev/null || true

# Si ya estaba activado (quizás desde otra carpeta), que use esta copia
if [ -e "$CONF/autostart/enjambre.desktop" ]; then
    "$APP/enjambre.sh" desactivar >/dev/null
    sleep 1
    "$APP/enjambre.sh" activar
fi
echo
echo "¡Listo! En el menú tienes «Enjambre» (ajustes y activación) y «Enjambre: ver ahora»."
echo "También desde la terminal:  $ORDEN ver"
