# YouTube Clipper

[![License: MIT](https://img.shields.io/github/license/aerodiduch/youtube-clipper)](LICENSE) ![macOS](https://img.shields.io/badge/macOS-555555?logo=apple&logoColor=white) ![Brave](https://img.shields.io/badge/browser-Brave-FB542B?logo=brave&logoColor=white) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)

[English](README.md)

![Una notebook con un reproductor de video y una tira para recortar abajo, y al lado un teléfono con un sticker en un chat](docs/cover.jpg)

Extensión para Brave que recorta un pedazo del video de YouTube que estás mirando y lo guarda en la Mac como MP4, sin bajar el video entero. La probé solo en Brave; Chrome usa el mismo mecanismo. La hice porque necesitaba una forma rápida de sacar pedacitos de videos para hacer stickers con sonido.

- Una tijera en el reproductor abre el editor debajo del video, alrededor del punto donde está parado.
- Tira de un minuto: arrastrás la entrada y la salida, movés la tira 30 s para atrás o para adelante y probás el pedazo en loop.
- Corte exacto al cuadro, MP4 con H.264 + AAC hasta 1080p.
- El archivo queda en `~/Downloads` con el título del video y el rango: `Big Buck Bunny (5m01s a 5m16s).mp4`.

## macOS

1. Instalá yt-dlp, ffmpeg y un intérprete de JavaScript para yt-dlp (deno o node), por ejemplo con Homebrew:
   ```sh
   brew install yt-dlp ffmpeg deno
   ```
   El ayudante también los encuentra en `~/.local/bin` (`uv tool install yt-dlp`) y en `/usr/local/bin`. Corre con el Python del sistema (`/usr/bin/python3`, que viene con las Command Line Tools de Xcode).
2. Cloná el repo y registrá el ayudante:
   ```sh
   git clone https://github.com/aerodiduch/youtube-clipper.git
   sh youtube-clipper/host/install.sh
   ```
   Escribe `com.ytclipper.host.json` en la carpeta `NativeMessagingHosts` de Brave (y de Chrome, si lo tenés).
3. Abrí `brave://extensions` (o `chrome://extensions`), prendé el **Modo de desarrollador**, tocá **Cargar descomprimida** y elegí la carpeta `extension`.

El ID de la extensión es siempre `cnkbfgkmgeiahmfncmnpkcpnpgbohdbh`, porque el `manifest.json` trae una `key` fija. El ayudante solo le responde a ese ID.

## Uso

- Tijera en el reproductor: abre o cierra el editor.
- Arrastrá los bordes de la selección para la entrada y la salida, o arrastrá la selección entera.
- Tocá la tira para ir a ese punto del video.
- `‹` y `›` mueven la tira 30 s. La entrada y la salida no se mueven con la tira: podés marcar la entrada, avanzar y marcar la salida más adelante.
- **Entrada** y **Salida** marcan el punto donde está el video.
- **Probar** reproduce la selección en loop.
- Con la tira seleccionada: las flechas avanzan de a un cuadro (con Shift, de a un segundo), `I` y `O` marcan entrada y salida, y la barra espaciadora prueba la selección.
- Si cerrás el editor o salís del video mientras baja, la bajada se cancela y no queda ningún archivo.

## Si algo no anda

- **La bajada falla con un 403 de YouTube.** Tu yt-dlp quedó viejo; YouTube cambia seguido. Actualizalo: `brew upgrade yt-dlp` o `uv tool upgrade yt-dlp`.
- **«Falta instalar el ayudante en la Mac».** El ayudante no está registrado: corré `sh host/install.sh` de nuevo.
- **«Falta instalar en la Mac: …».** El ayudante no encuentra alguna de las herramientas que nombra.
- Todo lo que hace el ayudante queda en `~/Library/Logs/youtube-clipper.log`.

## Seguridad

- El único permiso que pide la extensión es `nativeMessaging`, para hablar con el ayudante.
- El ayudante solo le responde a esta extensión (`allowed_origins` en su manifiesto), valida el ID del video y el rango, escribe solo en `~/Downloads`, y «Mostrar en Finder» solo abre archivos dentro de `~/Downloads`.

## Cómo funciona

El reproductor web de YouTube ya no deja que una página pida un pedazo del video: lo transmite con SABR (pedidos POST con un formato propio), no por rangos de bytes. Por eso la extensión no baja nada por su cuenta. Le pasa el video y el rango a un ayudante en la Mac (`host/clipper_host.py`) por *native messaging*, el canal oficial del navegador para hablar con un programa local. El ayudante corre [yt-dlp](https://github.com/yt-dlp/yt-dlp) con `--download-sections`, que baja solo ese rango, y [ffmpeg](https://ffmpeg.org) corta en el cuadro exacto (`--force-keyframes-at-cuts`). En mis pruebas, un pedazo de 12 segundos en 1080p a 60 cuadros por segundo tardó unos 14 segundos.

La extensión es JavaScript sin dependencias (Manifest V3) y usa las variables de color de YouTube, así sigue el tema claro y el oscuro.

## Licencia

MIT. yt-dlp y ffmpeg no vienen incluidos; tienen sus propias licencias.
