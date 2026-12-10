# YouTube Clipper

[![CI](https://github.com/aerodiduch/youtube-clipper/actions/workflows/ci.yml/badge.svg)](https://github.com/aerodiduch/youtube-clipper/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/github/license/aerodiduch/youtube-clipper)](LICENSE) ![macOS | Windows | Linux](https://img.shields.io/badge/computer-macOS%20%7C%20Windows%20%7C%20Linux-555555) ![Chromium browsers](https://img.shields.io/badge/browser-Brave%20%7C%20Chrome%20%7C%20Edge%20%7C%20Vivaldi-FB542B) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)

[English](README.md)

![Una notebook con un reproductor de video y una tira para recortar abajo, y al lado un teléfono con un sticker en un chat](docs/cover.jpg)

Extensión para navegadores basados en Chromium (Brave, Chrome, Edge, Vivaldi) que recorta un pedazo del video de YouTube que estás mirando y lo guarda en tu computadora como MP4, sin bajar el video entero. Anda en macOS, Windows y Linux. La hice porque necesitaba una forma rápida de sacar pedacitos de videos para hacer stickers con sonido.

- Una tijera en el reproductor abre el editor debajo del video, alrededor del punto donde está parado.
- Tira de un minuto: arrastrás la entrada y la salida, movés la tira 30 s para atrás o para adelante y probás el pedazo en loop.
- Corte exacto al cuadro, MP4 con H.264 + AAC hasta 1080p.
- El archivo queda en tu carpeta de Descargas con el título del video y el rango: `Big Buck Bunny (5m01s a 5m16s).mp4`.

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
   Escribe `com.ytclipper.host.json` en la carpeta `NativeMessagingHosts` de cada navegador que tengas (Brave, Chrome, Chromium, Edge, Vivaldi).
3. Abrí `brave://extensions` (o `chrome://extensions`, `edge://extensions`), prendé el **Modo de desarrollador**, tocá **Cargar descomprimida** y elegí la carpeta `extension`.

## Windows

1. Instalá Python, yt-dlp, ffmpeg y deno con winget, en PowerShell:
   ```powershell
   winget install Python.Python.3.12 yt-dlp.yt-dlp Gyan.FFmpeg DenoLand.Deno
   ```
2. Bajá el repo ([ZIP](https://github.com/aerodiduch/youtube-clipper/archive/refs/heads/main.zip) o `git clone`), descomprimilo donde va a quedar y registrá el ayudante desde esa carpeta:
   ```powershell
   powershell -ExecutionPolicy Bypass -File host\install.ps1
   ```
   Escribe `host\clipper_host.bat` y `host\com.ytclipper.host.json`, y los registra en `HKEY_CURRENT_USER` para Brave, Chrome, Chromium, Edge y Vivaldi. Si movés la carpeta, corrélo de nuevo.
3. Cargá la carpeta `extension` como en el paso 3 de macOS.

## Linux

1. Instalá Python 3, ffmpeg, yt-dlp y deno o node desde tu distribución, o yt-dlp con `pipx install yt-dlp`.
2. Corré `sh host/install.sh` y cargá la carpeta `extension` como en el paso 3 de macOS.

El ID de la extensión es siempre `cnkbfgkmgeiahmfncmnpkcpnpgbohdbh`, porque el `manifest.json` trae una `key` fija. El ayudante solo le responde a ese ID.

## Instalar con un agente de IA

Pegale esto a Claude Code, Codex u otro agente de programación que pueda correr comandos en tu computadora:

```
Instalá YouTube Clipper (https://github.com/aerodiduch/youtube-clipper) en esta computadora.
Leé su README y seguí la sección de mi sistema operativo: instalá yt-dlp, ffmpeg y deno
(o node) si faltan, cloná el repo en una carpeta donde pueda quedar y corré el instalador
(host/install.sh en macOS y Linux, host\install.ps1 en Windows).
Después corré las pruebas del ayudante con `python3 -m unittest discover -s tests` para
comprobar que anda. Al final decime la ruta completa de la carpeta de la extensión, así la
cargo en brave://extensions (o chrome://extensions) con el modo de desarrollador prendido.
```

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

- **La bajada falla con un 403 de YouTube.** Tu yt-dlp quedó viejo; YouTube cambia seguido. Actualizalo: `brew upgrade yt-dlp`, `uv tool upgrade yt-dlp` o, en Windows, `winget upgrade yt-dlp.yt-dlp`.
- **«Falta instalar el ayudante».** El ayudante no está registrado: corré de nuevo el instalador (`host/install.sh` o `host\install.ps1`).
- **«Falta instalar: …».** El ayudante no encuentra alguna de las herramientas que nombra.
- Todo lo que hace el ayudante queda en un registro: `~/Library/Logs/youtube-clipper.log` en macOS, `%LOCALAPPDATA%\youtube-clipper\youtube-clipper.log` en Windows y `~/.local/state/youtube-clipper.log` en Linux.

## Seguridad

- El único permiso que pide la extensión es `nativeMessaging`, para hablar con el ayudante.
- El ayudante solo le responde a esta extensión (`allowed_origins` en su manifiesto), valida el ID del video y el rango, escribe solo en tu carpeta de Descargas, y «Mostrar en Finder» (en Windows y Linux, «Mostrar en la carpeta») solo abre archivos de ahí.

## Cómo funciona

El reproductor web de YouTube ya no deja que una página pida un pedazo del video: lo transmite con SABR (pedidos POST con un formato propio), no por rangos de bytes. Por eso la extensión no baja nada por su cuenta. Le pasa el video y el rango a un ayudante en tu computadora (`host/clipper_host.py`) por *native messaging*, el canal oficial del navegador para hablar con un programa local. El ayudante corre [yt-dlp](https://github.com/yt-dlp/yt-dlp) con `--download-sections`, que baja solo ese rango, y [ffmpeg](https://ffmpeg.org) corta en el cuadro exacto (`--force-keyframes-at-cuts`). En mis pruebas, un pedazo de 12 segundos en 1080p a 60 cuadros por segundo tardó unos 14 segundos.

La extensión es JavaScript sin dependencias (Manifest V3) y usa las variables de color de YouTube, así sigue el tema claro y el oscuro.

Qué se probó: el recorrido completo en Brave sobre macOS, con bajadas reales. En Windows y Linux, el CI corre las pruebas del ayudante (pedido, progreso, nombre del archivo, cancelación y errores) y el instalador, con un reemplazo de yt-dlp, porque YouTube bloquea las bajadas desde las máquinas de GitHub. Todavía no lo probé en un navegador en Windows ni en Linux.

## Desarrollo

```sh
python3 -m unittest discover -s tests -v
```

Las pruebas corren el ayudante real por stdin y stdout, como lo hace el navegador, con `tests/fake_tool.py` en lugar de yt-dlp.

## Licencia

MIT. yt-dlp y ffmpeg no vienen incluidos; tienen sus propias licencias.
