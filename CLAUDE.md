# YouTube Clipper: notas para agentes

- Vault: `~/vault/proyectos/youtube-clipper/` (README con la investigación y PENDIENTES, el único backlog).
- El panel no lleva textos de ayuda ni leyendas: solo acciones (Entrada, Salida, Probar, Bajar), datos (rango, marcas de tiempo) y errores. Los íconos tienen `title` y `aria-label`.
- Colores: variables de YouTube (`--yt-spec-*`) con un valor de respaldo, para seguir el tema claro y el oscuro.
- `host/clipper_host.py`: Brave lo lanza con un PATH mínimo, así que las herramientas van por ruta absoluta (`TOOLS`). Su stdout es solo el protocolo de native messaging (4 bytes de largo + JSON); todo lo demás va al log `~/Library/Logs/youtube-clipper.log`.
- yt-dlp escribe el nombre final: el ayudante no puede renombrar dentro de `~/Downloads` (macOS lo bloquea para procesos lanzados por el navegador).
- Después de cambiar `extension/`, recargar la tarjeta en `brave://extensions` y la pestaña de YouTube. El ID es fijo por la `key` del manifest.
