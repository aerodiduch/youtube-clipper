# YouTube Clipper

[![License: MIT](https://img.shields.io/github/license/aerodiduch/youtube-clipper)](LICENSE) ![macOS](https://img.shields.io/badge/macOS-555555?logo=apple&logoColor=white) ![Brave](https://img.shields.io/badge/browser-Brave-FB542B?logo=brave&logoColor=white) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)

[Español](README.es.md)

![A laptop with a video player and a trimming strip below it, and a phone with a chat sticker next to it](docs/cover.jpg)

A Brave extension that cuts a piece of the YouTube video you're watching and saves it to your Mac as an MP4, without downloading the whole video. I only tested it in Brave; Chrome uses the same mechanism. I built it because I needed a quick way to pull short pieces out of videos to make stickers with sound.

- A scissors button in the player opens the editor right under the video, around the point where it's playing.
- One-minute strip: drag the in and out handles, move the strip 30 s back or forward, preview the piece in a loop.
- Exact cut to the frame, MP4 with H.264 + AAC up to 1080p.
- The file lands in `~/Downloads` with the video title and the range: `Big Buck Bunny (5m01s a 5m16s).mp4`.

The editor's buttons are in Spanish: **Entrada** (in), **Salida** (out), **Probar** (preview) and **Bajar** (download).

## macOS

1. Install yt-dlp, ffmpeg and a JavaScript runtime for yt-dlp (deno or node), for example with Homebrew:
   ```sh
   brew install yt-dlp ffmpeg deno
   ```
   The helper also finds them in `~/.local/bin` (`uv tool install yt-dlp`) and `/usr/local/bin`. It runs with the system Python (`/usr/bin/python3`, which comes with the Xcode Command Line Tools).
2. Clone the repo and register the helper:
   ```sh
   git clone https://github.com/aerodiduch/youtube-clipper.git
   sh youtube-clipper/host/install.sh
   ```
   It writes `com.ytclipper.host.json` in the `NativeMessagingHosts` folder of Brave (and of Chrome, if you have it).
3. Open `brave://extensions` (or `chrome://extensions`), turn on **Developer mode**, click **Load unpacked** and pick the `extension` folder.

The extension ID is always `cnkbfgkmgeiahmfncmnpkcpnpgbohdbh`, because `manifest.json` carries a fixed `key`. The helper only answers that ID.

## Use

- Scissors in the player: opens or closes the editor.
- Drag the edges of the selection to set the in and out points, or drag the whole selection.
- Click the strip to jump to that point of the video.
- `‹` and `›` move the strip 30 s. The in and out points stay where they are, so you can set the in point, move forward and set the out point later.
- **Entrada** and **Salida** set the in and out points where the video is.
- **Probar** plays the selection in a loop.
- With the strip focused: arrow keys move one frame (with Shift, one second), `I` and `O` set in and out, space plays the selection.
- Closing the editor or leaving the video while it downloads cancels the download and leaves no file behind.

## If something doesn't work

- **The download fails with a 403 from YouTube.** Your yt-dlp is out of date; YouTube changes often. Update it: `brew upgrade yt-dlp` or `uv tool upgrade yt-dlp`.
- **"Falta instalar el ayudante en la Mac".** The helper isn't registered: run `sh host/install.sh` again.
- **"Falta instalar en la Mac: …".** The helper can't find one of the tools it lists.
- Everything the helper does goes to `~/Library/Logs/youtube-clipper.log`.

## Security

- The only permission the extension asks for is `nativeMessaging`, to talk to the helper.
- The helper only answers this extension (`allowed_origins` in its manifest), checks the video ID and the range, writes only to `~/Downloads`, and "Mostrar en Finder" only opens files inside `~/Downloads`.

## How it works

The YouTube web player no longer lets a page ask for a piece of a video: it streams with SABR (POST requests in a format of its own), not byte ranges. So the extension doesn't download anything itself. It hands the video and the range to a helper on the Mac (`host/clipper_host.py`) through native messaging, the browser's official channel to a local program. The helper runs [yt-dlp](https://github.com/yt-dlp/yt-dlp) with `--download-sections`, which fetches only that range, and [ffmpeg](https://ffmpeg.org) cuts on the exact frame (`--force-keyframes-at-cuts`). In my tests a 12-second piece in 1080p at 60 fps took about 14 seconds.

The extension is plain JavaScript (Manifest V3) and uses YouTube's own color variables, so it follows the light and dark themes.

## License

MIT. yt-dlp and ffmpeg are not included; they keep their own licenses.
