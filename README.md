<p align="center"><img src="datos/enjambre.png" width="128" alt=""></p>
<h1 align="center">Enjambre</h1>
<p align="center">Un protector de pantalla procedural para Linux Mint Cinnamon.<br>
Medio millón de partículas que mutan entre figuras abstractas, escriben la hora<br>
y forman la carátula de lo que estás escuchando.</p>

| | |
|---|---|
| ![Organismo](docs/img/organismo.jpg) | ![Mandala](docs/img/mandala.jpg) |
| ![Galaxia](docs/img/galaxia.jpg) | ![Atractor extraño](docs/img/atractor.jpg) |
| ![Mar](docs/img/mar.jpg) | ![Seda](docs/img/seda.jpg) |

## Qué hace

- **Siete figuras que nunca se repiten igual:** seda, galaxia, atractor extraño, organismo, mar, nudo y mandala.
- **La hora está hecha de partículas.** Con cada figura nueva se deshace y vuela a otra esquina.
- **Tu música.** Muestra lo que suena, forma la carátula con partículas, toma sus colores y se mueve al ritmo.
- **Claro y oscuro.** De noche las partículas son luz; de día, tinta sobre papel. Puede seguir al sol, alternar
  o quedar fijo.
- **La pantalla no se apaga** mientras está activado.
- **Modo económico** para dejarlo toda la noche: entra solo a los 20 minutos y gasta mucho menos.

## Instalación

Necesitas Linux Mint con Cinnamon (sesión X11, la normal) y una tarjeta de video con OpenGL 3.3 o superior.

```bash
cd enjambre        # la carpeta donde clonaste o descomprimiste el proyecto
./instalar.sh
```

El instalador revisa qué paquetes faltan y te ofrece instalarlos con `apt`. Todo lo demás queda en tu carpeta
personal. Después:

1. Abre **Enjambre** desde el menú.
2. Enciende **Activar automáticamente** y elige tras cuántos minutos aparece.

En el menú queda también **Enjambre: ver ahora**, que lo muestra al instante. Para tenerlo a mano, haz clic derecho
sobre él y elige agregarlo al panel, al escritorio o a los favoritos.

Para actualizar, vuelve a ejecutar `./instalar.sh`. Para quitarlo, `./instalar.sh --quitar`.

> También funciona sin instalar, con `./enjambre.sh`. En ese caso no muevas ni borres la carpeta mientras esté
> activado, porque el inicio automático apunta a ella.

## Uso

![Panel de ajustes](docs/img/ajustes.png)

| Comando | Qué hace |
|---|---|
| `enjambre` | Panel de ajustes con vista previa en vivo |
| `enjambre ver` | Verlo ahora a pantalla completa |
| `enjambre ver --escena galaxia` | Empezar por una figura |
| `enjambre activar` / `desactivar` / `estado` | Protector automático |

Si la terminal no encuentra `enjambre`, cierra la sesión y vuelve a entrar, o usa `~/.local/bin/enjambre`.

**Teclas en `ver`:** `Esc` salir · `Espacio` otra figura · `P` otros colores · `M` claro/oscuro · `E` económico.
El ratón agita las partículas y el clic lanza una onda. Cuando aparece solo, cualquier tecla o movimiento lo cierra.

## Consumo

Medido en un portátil con una NVIDIA GTX 970M, a 1920×1080:

| | GPU | CPU (de un núcleo) |
|---|---|---|
| Escritorio en reposo | 11–13 W | – |
| Normal | ~38 W | ~19 % |
| Económico | ~16 W | ~4 % |

En una tarjeta integrada, elige **Partículas: Ligera** o **Modo económico: Siempre**.

## Privacidad

- Para seguir el ritmo escucha la **salida** de los parlantes, nunca el micrófono. No graba nada y se puede apagar.
- La posición del sol se calcula con tu zona horaria, sin internet.
- Sólo se conecta a la red si tu reproductor entrega la carátula como dirección web.

## Problemas frecuentes

- **No aparece solo.** Mira `enjambre estado`. Un video u otra app que pida no molestar lo pospone a propósito.
- **No pide contraseña al volver.** Es así a propósito: no bloquea la sesión. Para bloquear usa `Ctrl+Alt+L`.
- **Pantalla negra o error de dibujo.** Ejecuta `enjambre ver` en una terminal para leer el mensaje. Lo más común
  es que falte OpenGL 3.3 o el driver de la tarjeta.

Cómo está hecho por dentro: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

## Licencia

[MIT](LICENSE): úsalo, cámbialo y compártelo libremente.
