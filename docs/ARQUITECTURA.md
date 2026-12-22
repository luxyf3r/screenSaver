# Cómo está hecho

Python 3 con GTK 3 para las ventanas, OpenGL 3.3 llamado directamente con `ctypes` y numpy para lo demás.
No hay compilación ni dependencias de pip.

## Módulos

| Archivo | Responsabilidad |
|---|---|
| `enjambre.sh` | Lanzador; ejecuta `python3 -m enjambre` |
| `enjambre/__main__.py` | Comandos |
| `enjambre/config.py` | Ajustes y su validación (`~/.config/enjambre/config.json`) |
| `enjambre/motor.py` | Coreografía y dibujo de cada cuadro; no sabe de ventanas |
| `enjambre/gl.py` | Envoltorio mínimo de OpenGL |
| `enjambre/shaders/` | Todo lo que corre en la GPU |
| `enjambre/ventana.py` | Pantalla completa, teclado, ratón y ritmo de cuadros |
| `enjambre/ajustes.py` | Panel con vista previa |
| `enjambre/vigilante.py` | Espera la inactividad y lanza el protector en otro proceso |
| `enjambre/sesion.py` | Inactividad e inhibidores por D-Bus |
| `enjambre/musica.py` | Qué suena, por MPRIS |
| `enjambre/audio.py` | Graves, medios, agudos y golpes desde el monitor de la salida (`parec`) |
| `enjambre/paleta.py` | Colores en OKLCH: procedurales, con nombre o de la carátula |
| `enjambre/texto.py` | Glifos a puntos, y textos a texturas |
| `enjambre/sol.py` | Altura del sol según la zona horaria |
| `enjambre/foto.py` | Dibuja sin ventana, para capturas y pruebas |

## Un cuadro

1. **Simular** (`enjambre.frag`). Cada partícula es un píxel de tres texturas: posición, velocidad y aspecto. Un paso
   lee un juego y escribe el otro. Cada figura es una *guía*: un destino hacia el que tira un resorte, o un campo de
   velocidad que la arrastra. Al cambiar de figura, cada partícula parte con un retraso propio.
2. **Reloj** (`reloj_paso.frag`). Sus partículas van aparte. `texto.py` reparte los destinos de forma pareja dentro
   de cada dígito; si el reparto fuera al azar, quedarían huecos y se vería con ruido.
3. **Acumular** (`estela.frag`, `puntos.*`). El cuadro anterior se atenúa y encima se suman los puntos. El canal alfa
   guarda la densidad.
4. **Resplandor** (`baja.frag`, `sube.frag`) y fondo (`fondo.frag`).
5. **Componer** (`final.frag`). La misma densidad se interpreta de dos formas: en oscuro *emite* luz, en claro *absorbe*
   como tinta. `mascara()` decide qué mundo ve cada píxel, y por eso el cambio se derrama por la pantalla.

## Pantalla encendida

Cinnamon apaga la pantalla y lanza su protector cuando la sesión queda inactiva. Mientras el vigilante vive, mantiene un
inhibidor en `org.gnome.SessionManager`, así que eso no ocurre. No se cambia ningún ajuste del sistema. El inhibidor dura
lo que dure la conexión D-Bus: `sesion.py` conserva la suya abierta, porque si se cierra se pierde.

## Modo económico

80 mil partículas, mitad de resolución interna, tiempo a 0,4×, 20 cuadros por segundo y sin analizar audio. En modo
normal se dibuja cada N refrescos exactos del monitor (72 cuadros en uno de 144 Hz) para que el ritmo sea parejo; en
económico se usa un temporizador y GTK duerme entre cuadros.

## Agregar una figura

1. En `config.py`, agrega nombre y etiqueta a `ESCENAS`. El orden define el número. La carátula usa el 7, así que
   habrá que moverla (`NUM["portada"]` y `esc_b == 7` en `motor.py`, y la rama final de `guia()`).
2. En `enjambre.frag`, agrega su rama en `guia()`: `g.obj` (destino), `g.col` (0 a 1 en la paleta) y `g.lum` (brillo).
   Las unidades son de mundo: la pantalla va de -1 a 1 en vertical.
3. En `motor.py`, agrega su fila en `ESTILO` y sus parámetros al azar en `_parametros()`.

Para verla sin abrir ventanas:

```bash
python3 -m enjambre.foto galaxia oscuro prueba.png      # opcional: segundos ancho alto semilla
```

## Nota sobre fallos de GPU

La primera versión simulaba con compute shaders y SSBO. En el equipo de desarrollo (GTX 970M, driver 535) el kernel
registró fallos esporádicos `Xid 31` en los que la GPU usaba datos como si fueran direcciones. Esa tarjeta tenía además
antecedentes de otros errores (`Xid 8` y `Xid 79`), así que la causa pudo ser el hardware. En una comparación simultánea de
5 minutos por versión, la de SSBO falló una vez y la actual ninguna: es un buen indicio, no una prueba.

Por si acaso, los shaders descartan valores corruptos y la estela se limpia sola: si algo falla, la figura se rearma en
segundos. Para revisar: `journalctl -k | grep Xid`.
