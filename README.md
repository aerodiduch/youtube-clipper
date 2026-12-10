# YouTube Clipper

[![CI](https://github.com/aerodiduch/youtube-clipper/actions/workflows/ci.yml/badge.svg)](https://github.com/aerodiduch/youtube-clipper/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/github/license/aerodiduch/youtube-clipper)](LICENSE) ![macOS | Windows | Linux](https://img.shields.io/badge/computer-macOS%20%7C%20Windows%20%7C%20Linux-555555) ![Chromium browsers](https://img.shields.io/badge/browser-Brave%20%7C%20Chrome%20%7C%20Edge%20%7C%20Vivaldi-FB542B) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)

[Español](README.es.md)

![A laptop with a video player and a trimming strip below it, and a phone with a chat sticker next to it](docs/cover.jpg)

An extension for Chromium browsers (Brave, Chrome, Edge, Vivaldi) that cuts a piece of the YouTube video you're watching and saves it to your computer as an MP4, without downloading the whole video. It works on macOS, Windows and Linux. I built it because I needed a quick way to pull short pieces out of videos to make stickers with sound.

- A scissors button in the player opens the editor right under the video, around the point where it's playing.
- One-minute strip: drag the in and out handles, move the strip 30 s back or forward, preview the piece in a loop.
- Exact cut to the frame, MP4 with H.264 + AAC up to 1080p.
- The file lands in your Downloads folder with the video title and the range: `Big Buck Bunny (5m01s a 5m16s).mp4`.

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
   It writes `com.ytclipper.host.json` in the `NativeMessagingHosts` folder of each browser you have (Brave, Chrome, Chromium, Edge, Vivaldi).
3. Open `brave://extensions` (or `chrome://extensions`, `edge://extensions`), turn on **Developer mode**, click **Load unpacked** and pick the `extension` folder.

## Windows

1. Install Python, yt-dlp, ffmpeg and deno with winget, in PowerShell:
   ```powershell
   winget install Python.Python.3.12 yt-dlp.yt-dlp Gyan.FFmpeg DenoLand.Deno
   ```
2. Download the repo ([ZIP](https://github.com/aerodiduch/youtube-clipper/archive/refs/heads/main.zip) or `git clone`), unzip it where it will stay, and register the helper from that folder:
   ```powershell
   powershell -ExecutionPolicy Bypass -File host\install.ps1
   ```
   It writes `host\clipper_host.bat` and `host\com.ytclipper.host.json`, and registers them under `HKEY_CURRENT_USER` for Brave, Chrome, Chromium, Edge and Vivaldi. If you move the folder, run it again.
3. Load the `extension` folder as in step 3 for macOS.

## Linux

1. Install Python 3, ffmpeg, yt-dlp and deno or node from your distribution or with `pipx install yt-dlp`.
2. Run `sh host/install.sh`, then load the `extension` folder as in step 3 for macOS.

The extension ID is always `cnkbfgkmgeiahmfncmnpkcpnpgbohdbh`, because `manifest.json` carries a fixed `key`. The helper only answers that ID.

## Install with an AI agent

Paste this into Claude Code, Codex or another coding agent that can run commands on your computer:

```
Install YouTube Clipper (https://github.com/aerodiduch/youtube-clipper) on this computer.
Read its README and follow the section for my operating system: install yt-dlp, ffmpeg
and deno (or node) if they're missing, clone the repo into a folder where it can stay,
and run the installer (host/install.sh on macOS and Linux, host\install.ps1 on Windows).
Then run the helper's tests with `python3 -m unittest discover -s tests` to check it works.
Finish by telling me the full path of the extension folder, so I can load it in
brave://extensions (or chrome://extensions) with Developer mode on.
```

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

- **The download fails with a 403 from YouTube.** Your yt-dlp is out of date; YouTube changes often. Update it: `brew upgrade yt-dlp`, `uv tool upgrade yt-dlp` or, on Windows, `winget upgrade yt-dlp.yt-dlp`.
- **"Falta instalar el ayudante".** The helper isn't registered: run the installer again (`host/install.sh` or `host\install.ps1`).
- **"Falta instalar: …".** The helper can't find one of the tools it lists.
- Everything the helper does goes to a log: `~/Library/Logs/youtube-clipper.log` on macOS, `%LOCALAPPDATA%\youtube-clipper\youtube-clipper.log` on Windows, `~/.local/state/youtube-clipper.log` on Linux.

## Security

- The only permission the extension asks for is `nativeMessaging`, to talk to the helper.
- The helper only answers this extension (`allowed_origins` in its manifest), checks the video ID and the range, writes only to your Downloads folder, and the "Mostrar en Finder" link (on Windows and Linux, "Mostrar en la carpeta") only opens files inside it.

## How it works

The YouTube web player no longer lets a page ask for a piece of a video: it streams with SABR (POST requests in a format of its own), not byte ranges. So the extension doesn't download anything itself. It hands the video and the range to a helper on your computer (`host/clipper_host.py`) through native messaging, the browser's official channel to a local program. The helper runs [yt-dlp](https://github.com/yt-dlp/yt-dlp) with `--download-sections`, which fetches only that range, and [ffmpeg](https://ffmpeg.org) cuts on the exact frame (`--force-keyframes-at-cuts`). In my tests a 12-second piece in 1080p at 60 fps took about 14 seconds.

The extension is plain JavaScript (Manifest V3) and uses YouTube's own color variables, so it follows the light and dark themes.

What was tested: the whole flow in Brave on macOS, with real downloads. On Windows and Linux, CI runs the helper's tests (request, progress, file name, cancel, errors) and the installer, with a stand-in for yt-dlp, because YouTube blocks downloads from GitHub's machines. I haven't tried it in a browser on Windows or Linux yet.

## Development

```sh
python3 -m unittest discover -s tests -v
```

The tests run the real helper over stdin and stdout, like the browser does, with `tests/fake_tool.py` in place of yt-dlp.

## License

MIT. yt-dlp and ffmpeg are not included; they keep their own licenses.
