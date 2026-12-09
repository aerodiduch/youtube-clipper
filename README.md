# YouTube Clipper

Extensión para Brave (o Chrome) que recorta un pedazo del video de YouTube que estás mirando y lo baja a la Mac como MP4, sin bajar el video entero.

En el reproductor aparece un botón con una tijera. Al tocarlo se abre, debajo del video, una tira de un minuto alrededor de donde está parado. Ahí marcás la entrada y la salida, lo probás y tocás **Bajar**. El archivo queda en `~/Downloads` con el título del video y el rango, por ejemplo `Big Buck Bunny (5m01s a 5m16s).mp4`.

## Cómo funciona

YouTube ya no deja pedir pedazos del video desde la página: el reproductor web usa SABR (pedidos POST con un formato propio), así que la extensión no baja nada por su cuenta. Le pasa el video y el rango a un ayudante en la Mac (`host/clipper_host.py`) por *native messaging*, el canal oficial de Chrome para hablar con un programa local. El ayudante corre `yt-dlp` con `--download-sections`, que baja solo ese rango, y `ffmpeg` corta en el cuadro exacto (`--force-keyframes-at-cuts`).

El resultado es H.264 + AAC hasta 1080p, que se abre en QuickTime, en el iPhone y en WhatsApp.

## Instalar

Necesitás `yt-dlp` en `~/.local/bin/yt-dlp`, y `ffmpeg`, `ffprobe` y `node` en `/opt/homebrew/bin` (rutas fijas en `TOOLS`, dentro de `host/clipper_host.py`).

1. Registrá el ayudante: `sh host/install.sh`. Escribe `com.ytclipper.host.json` en la carpeta `NativeMessagingHosts` de Brave (y de Chrome, si existe).
2. En `brave://extensions`, prendé el modo desarrollador, tocá **Load unpacked** y elegí la carpeta `extension/`.

El ID de la extensión es siempre `cnkbfgkmgeiahmfncmnpkcpnpgbohdbh`, porque el `manifest.json` trae una `key` fija. Si lo cambiás, actualizá `EXT_ID` en `install.sh`.

## Usar

- Tijera en el reproductor: abre o cierra el editor.
- Arrastrá los bordes de la selección para la entrada y la salida, o arrastrá la selección entera.
- Tocá la tira para ir a ese punto del video.
- `‹` y `›` mueven la tira 30 s. La entrada y la salida no se mueven con la tira: podés marcar la entrada, avanzar y marcar la salida más adelante.
- **Entrada** y **Salida** marcan el punto donde está el video.
- **Probar** reproduce la selección en loop.
- Con la tira enfocada: flechas para ir cuadro a cuadro (con Shift, de a 1 s), `I` y `O` para entrada y salida, espacio para probar.

## Si algo falla

- El log del ayudante está en `~/Library/Logs/youtube-clipper.log`.
- Un 403 de YouTube suele ser un `yt-dlp` viejo: `uv tool upgrade yt-dlp`.
