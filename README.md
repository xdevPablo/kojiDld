<p align="center">
  <img src="assets/logo.png" alt="KOJI DDL" width="260" />
</p>

<p align="center">
  <strong>Watermark-free YouTube &amp; TikTok media acquisition engine with pre-download forensic telemetry and a native dark-crimson desktop interface.</strong>
</p>

<p align="center">
  <a href="https://github.com/xdevPablo/kojiDld/releases/latest">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/github/release/xdevPablo/kojiDld.svg?variant=outline&size=sm&theme=rose&mode=dark" />
      <img alt="Latest Release" src="https://shieldcn.dev/github/release/xdevPablo/kojiDld.svg?variant=outline&size=sm&theme=rose&mode=light" />
    </picture>
  </a>
  <a href="https://github.com/xdevPablo/kojiDld/actions/workflows/release.yml">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/github/ci/xdevPablo/kojiDld.svg?workflow=release.yml&variant=outline&size=sm&theme=rose&mode=dark" />
      <img alt="Release Workflow Status" src="https://shieldcn.dev/github/ci/xdevPablo/kojiDld.svg?workflow=release.yml&variant=outline&size=sm&theme=rose&mode=light" />
    </picture>
  </a>
  <a href="https://github.com/xdevPablo/kojiDld/stargazers">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/github/stars/xdevPablo/kojiDld.svg?variant=outline&size=sm&theme=rose&mode=dark" />
      <img alt="GitHub Stars" src="https://shieldcn.dev/github/stars/xdevPablo/kojiDld.svg?variant=outline&size=sm&theme=rose&mode=light" />
    </picture>
  </a>
  <a href="https://www.python.org/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Python-3.11%2B-rose.svg?logo=python&variant=outline&size=sm&theme=rose&mode=dark" />
      <img alt="Python 3.11+" src="https://shieldcn.dev/badge/Python-3.11%2B-rose.svg?logo=python&variant=outline&size=sm&theme=rose&mode=light" />
    </picture>
  </a>
  <a href="https://flet.dev/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Flet-0.84.0-rose.svg?logo=flutter&variant=outline&size=sm&theme=rose&mode=dark" />
      <img alt="Flet 0.84.0" src="https://shieldcn.dev/badge/Flet-0.84.0-rose.svg?logo=flutter&variant=outline&size=sm&theme=rose&mode=light" />
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://github.com/xdevPablo/kojiDld/releases/latest"><strong>Download Latest Release</strong></a>
  &nbsp;&bull;&nbsp;
  <a href="#core-capabilities">Features</a>
  &nbsp;&bull;&nbsp;
  <a href="#forensic-security-scanner">Forensic Scanner</a>
  &nbsp;&bull;&nbsp;
  <a href="#option-b-run-or-build-from-source">Build from Source</a>
</p>

<br />

## Interface Preview

<p align="center">
  <!-- TODO: Arraste aqui o novo print ou GIF da v2.0.2 -->
  <img src="https://github.com/user-attachments/assets/9c79e591-a835-4c42-90f0-7ce76c8fa22e" alt="KOJI DDL v2.0.2 Interface Preview" width="820" />
  <br />
  <sub><em>KOJI DDL v2.0.2 — Dark Crimson workspace with Pipeline Parameters, Telemetry Deck, and Live Activity Console.</em></sub>
</p>

---

## Core Capabilities

| Capability | Technical Specification |
| :--- | :--- |
| **Watermark-Free Stream Acquisition** | Direct extraction for **YouTube** and **TikTok** powered by `yt-dlp` and `curl_cffi` TLS impersonation. Automatically expands short TikTok redirects (`vm.tiktok.com`, `vt.tiktok.com`, `tiktok.com/t/`), normalizes `/photo/` routes, and strips tracking parameters before extraction. |
| **Smart Batch Queue (1 to 10 Streams)** | Switch dynamically between `1 Link`, `3 Links`, `5 Links`, and `10 Links`. Already-entered URLs are preserved automatically when resizing capacity, isolated vertical scrolling activates at `5+` slots, and per-item fault isolation prevents a single failed stream from aborting the queue. |
| **Forensic Security Scanner** | Run `SECURITY SCAN` prior to download to resolve redirects, look up public IPv4 via DNS, probe remote HTTPS `HEAD` headers for edge/server fingerprinting, and surface an `SSL/TLS` verdict inside a dedicated **Forensic Telemetry Report** modal. |
| **Live Pipeline Activity Console** | Embedded monospace (`Consolas`) activity deck with `[HH:MM:SS]` timestamps, semantic severity levels (`SYS`, `INFO`, `OK`, `WARN`, `ERR`), 150-line selectable buffer, real-time `SIZE // SPEED // ETA` transfer metrics (0.5s cadence), and one-click `CLEAR` flush. |
| **Zero-Config FFmpeg & Dynamic Vault** | Automatically verifies `assets/ffmpeg/` on first run and provisions `ffmpeg.exe` and `ffprobe.exe` from the official `gyan.dev` FFmpeg 7.1 static build when absent. Saves all media to `./downloads/` and illuminates `OPEN VAULT` in emerald upon completion. |

### Output Codecs & Stream Profiles

| Output Codec | Stream Profile | Pipeline Behavior |
| :--- | :--- | :--- |
| **`Video (MP4)`** | `High (Default)` | Best video (`mp4`) + best audio (`m4a`) remuxed cleanly into `.mp4` (`-c:v copy -c:a aac`) with embedded metadata. |
| **`Video (MP4)`** | `Medium (720p)` | Best available stream capped at `<= 720p`, merged into `.mp4` with metadata. |
| **`Video (MP4)`** | `Low (Eco)` | Lightweight stream selection (`worst`) optimized for minimal bandwidth and storage. |
| **`Audio (MP3)`** | *Auto-managed* | Automatically locks the video profile selector, extracts `bestaudio`, and transcodes to **192 kbps MP3** with metadata tags. |

### Forensic Security Scanner

Before committing a URL to the download pipeline, **SECURITY SCAN** performs a non-destructive pre-flight check on the target host:

| Telemetry Field | Inspection Method |
| :--- | :--- |
| **`TARGET HOST`** | Canonical domain extracted after resolving short TikTok redirects. |
| **`PUBLIC IPv4`** | Direct DNS resolution (`socket.gethostbyname`) with fallback detection for masked or unreachable hosts. |
| **`EDGE / SERVER`** | Remote HTTPS `HEAD` header inspection (`Server` header, identifying CDN-routed or firewall-masked edges). |
| **`VERDICT`** | Protocol transport assessment: **`SECURE (SSL/TLS)`** (emerald) vs. **`VULNERABLE (UNENCRYPTED)`** (amber). |

---

## Quick Start

### Option A: Windows Executable (Recommended, No Python Required)

1. Open the [**Latest Release**](https://github.com/xdevPablo/kojiDld/releases/latest) page.
2. Download **`KOJI-DDL-Windows-x64.zip`** and extract it to any folder of your choice.
3. Run **`kojiDld.exe`** — `ffmpeg.exe` and `ffprobe.exe` are downloaded and configured automatically inside `assets/ffmpeg/` on your first extraction.

### Option B: Run or Build from Source

Requires **Python 3.11+** (release builds are compiled and verified on **Python 3.14**).

```powershell
# 1. Clone the repository
git clone https://github.com/xdevPablo/kojiDld.git
cd kojiDld

# 2. Create and activate an isolated virtual environment
python -m venv .venv
.venv\Scripts\activate

# 3. Install pinned UI and extraction dependencies
pip install -r requirements.txt

# 4. Launch KOJI DDL
python main.py
```

#### Build a Standalone Windows `.exe` & `.zip` Locally

With `.venv` created, run the local build pipeline script:

```powershell
.\build.bat
```

`build.bat` validates `.venv`, cleans `build/` and `dist/`, compiles the application with `pyinstaller kojiDld.spec --clean -y`, and outputs both `dist\kojiDld.exe` and the ready-to-distribute archive `dist\KOJI-DDL-Windows-x64.zip`.

---

## Architecture & Tech Stack

KOJI DDL separates reactive desktop presentation from concurrent network and media pipelines:

| Layer | File / Workflow | Responsibility |
| :--- | :--- | :--- |
| **Desktop UI** | [`main.py`](main.py) | Reactive Dark Crimson interface built on **Flet `0.84.0`** (Material 3). Manages responsive viewport layout, URL validation, batch slot state preservation, thread-safe UI dispatching (`asyncio` event loop via `loop.call_soon_threadsafe`), floating `SnackBar` alerts, and forensic modals. |
| **Acquisition & Telemetry Core** | [`core.py`](core.py) | Background daemon workers (`YoutubeDownloaderCore`) handling `yt-dlp` downloads, `curl_cffi` impersonation, TikTok canonical URL resolution, DNS/HTTPS forensic scanning, throttled progress hooks, `KojiLogger` console streaming, and on-demand FFmpeg provisioning. |
| **Packaging & CI/CD** | [`kojiDld.spec`](kojiDld.spec) · [`build.bat`](build.bat) · [`release.yml`](.github/workflows/release.yml) | Reproducible **PyInstaller** standalone executable spec and automated **GitHub Actions** pipeline (`windows-latest`, Python `3.14`) that builds, archives `KOJI-DDL-Windows-x64.zip`, and publishes GitHub Releases on `v*` tags. |

**Core Dependencies:** [Python](https://www.python.org/) (`3.11+` / CI `3.14`) · [Flet](https://flet.dev/) (`0.84.0`) · [yt-dlp](https://github.com/yt-dlp/yt-dlp) (`>=2026.10.0`) · [curl_cffi](https://github.com/lexiforest/curl_cffi) (`>=0.7.0`) · [Requests](https://requests.readthedocs.io/) (`>=2.31.0`) · [FFmpeg](https://ffmpeg.org/) (`7.1` auto-provisioned) · [PyInstaller](https://pyinstaller.org/) (`>=6.19.0`).

> [!NOTE]
> **Legal & Fair Use Notice:** KOJI DDL is intended strictly for personal archiving, educational workflows, and media you own or have explicit permission to download. Please respect copyright laws, creator rights, and the Terms of Service of every source platform.

---

<p align="center">
  Built and maintained by <a href="https://github.com/xdevPablo"><strong>Pablo (xdevPablo)</strong></a>.
</p>
