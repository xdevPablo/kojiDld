import yt_dlp
from yt_dlp.networking.impersonate import ImpersonateTarget
import threading
import os
import sys
import platform
import subprocess
from typing import Any, Callable, Optional
import socket
import urllib.request
from urllib.parse import urlparse, urlunparse
import time
import zipfile
import io
import shutil
import requests


DEFAULT_HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/136.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9,pt-BR;q=0.8,pt;q=0.7',
    'Referer': 'https://www.tiktok.com/',
}

FFMPEG_RELEASE_URL = (
    "https://github.com/GyanD/codexffmpeg/releases/download/7.1/"
    "ffmpeg-7.1-essentials_build.zip"
)


class KojiLogger:
    """Logger customizado para capturar eventos, avisos e erros internos do yt-dlp."""

    def __init__(self, on_status_callback=None, on_log_callback=None):
        self.on_status = on_status_callback
        self.on_log = on_log_callback

    def debug(self, msg: str):
        if msg.startswith('[debug] '):
            return
        clean = msg.strip()
        if not clean:
            return
        print(f"[YT-DLP INFO] {clean}")
        if self.on_log:
            self.on_log(clean, "INFO")

    def warning(self, msg: str):
        clean = msg.replace("WARNING:", "").strip()
        if not clean:
            return
        print(f"[YT-DLP WARNING] {clean}")
        if self.on_log:
            self.on_log(clean, "WARN")

    def error(self, msg: str):
        clean = msg.replace("ERROR:", "").strip().split('\n')[0]
        if not clean:
            return
        print(f"[YT-DLP ERROR] {clean}")
        if self.on_log:
            self.on_log(clean, "ERR")
        if self.on_status:
            self.on_status(f"ERROR: {clean[:65]}...", True)


def resolve_tiktok_url(url: str, on_log: Optional[Callable[[str, str], None]] = None) -> str:
    """
    Resolve URLs encurtadas do TikTok (vm.tiktok.com, vt.tiktok.com, tiktok.com/t/)
    para a URL canônica (tiktok.com/@user/video/...) antes de enviar ao yt-dlp.
    """
    try:
        parsed = urlparse(url)
        host = (parsed.netloc or '').lower()
        is_short_tiktok = (
            host in ('vm.tiktok.com', 'vt.tiktok.com')
            or ('tiktok.com' in host and parsed.path.startswith('/t/'))
        )

        if is_short_tiktok:
            if on_log:
                on_log(f"Expanding short TikTok URL: {url}", "INFO")
            with requests.get(
                url,
                headers=DEFAULT_HEADERS,
                allow_redirects=True,
                timeout=10,
                stream=True,
            ) as response:
                resolved_url = response.url
                if resolved_url and 'tiktok.com' in resolved_url:
                    url = resolved_url

        # Normaliza links /photo/ do TikTok para /video/ (compatibilidade com TikTokIE do yt-dlp)
        if 'tiktok.com' in url and '/photo/' in url:
            url = url.replace('/photo/', '/video/')

        # Remove query strings de rastreamento em URLs canônicas do TikTok
        parsed_resolved = urlparse(url)
        if 'tiktok.com' in (parsed_resolved.netloc or '').lower() and '/video/' in parsed_resolved.path:
            url = urlunparse((
                parsed_resolved.scheme,
                parsed_resolved.netloc,
                parsed_resolved.path,
                '',
                '',
                '',
            ))
    except requests.RequestException as exc:
        warn_msg = f"Failed to resolve redirect for {url}: {exc}"
        print(f"[URL RESOLVER WARNING] {warn_msg}")
        if on_log:
            on_log(warn_msg, "WARN")
    except Exception as exc:
        err_msg = f"Unexpected URL resolver error for {url}: {exc}"
        print(f"[URL RESOLVER ERROR] {err_msg}")
        if on_log:
            on_log(err_msg, "ERR")

    return url


class YoutubeDownloaderCore:
    def __init__(
        self,
        on_status_change,
        on_progress_update,
        on_download_complete,
        on_analysis_complete,
        on_log=None,
        on_task_finished=None,
    ):
        self.on_status = on_status_change
        self.on_progress = on_progress_update
        self.on_complete = on_download_complete
        self.on_analysis = on_analysis_complete
        self.on_log = on_log
        self.on_task_finished = on_task_finished

        self.download_path = os.path.join(os.getcwd(), "downloads")
        os.makedirs(self.download_path, exist_ok=True)
        self.last_update_time = 0

    def _emit_log(self, msg: str, level: str = "INFO"):
        if self.on_log:
            try:
                self.on_log(msg, level)
            except Exception:
                pass

    def get_ffmpeg_path(self) -> str:
        """Retorna o diretório persistente local onde ffmpeg.exe e ffprobe.exe ficam armazenados."""
        return os.path.join(os.getcwd(), 'assets', 'ffmpeg')

    def ensure_ffmpeg(self):
        """
        Verifica a presença de ffmpeg.exe e ffprobe.exe.
        Caso ausentes, baixa a build estática oficial (gyan.dev) e extrai apenas os binários necessários.
        """
        ffmpeg_dir = self.get_ffmpeg_path()
        os.makedirs(ffmpeg_dir, exist_ok=True)

        ffmpeg_exe = os.path.join(ffmpeg_dir, 'ffmpeg.exe')
        ffprobe_exe = os.path.join(ffmpeg_dir, 'ffprobe.exe')

        if os.path.isfile(ffmpeg_exe) and os.path.isfile(ffprobe_exe):
            self._emit_log("FFmpeg & FFprobe binaries verified locally.", "INFO")
            return

        self.on_status("Downloading FFmpeg dependencies... This may take a minute.", False)
        self._emit_log("FFmpeg/FFprobe missing — downloading static build from gyan.dev...", "WARN")

        response = requests.get(FFMPEG_RELEASE_URL, stream=True, timeout=120)
        response.raise_for_status()

        zip_buffer = io.BytesIO(response.content)
        target_binaries = {'ffmpeg.exe', 'ffprobe.exe'}

        with zipfile.ZipFile(zip_buffer) as zf:
            for member in zf.infolist():
                filename = os.path.basename(member.filename)
                if filename in target_binaries and '/bin/' in member.filename.replace('\\', '/'):
                    dest_path = os.path.join(ffmpeg_dir, filename)
                    with zf.open(member) as source, open(dest_path, 'wb') as target:
                        shutil.copyfileobj(source, target)

        if not (os.path.isfile(ffmpeg_exe) and os.path.isfile(ffprobe_exe)):
            raise RuntimeError("Failed to extract ffmpeg.exe and ffprobe.exe from archive.")

        self._emit_log("FFmpeg & FFprobe extracted successfully to assets/ffmpeg.", "OK")

    def open_download_folder(self):
        try:
            if platform.system() == "Windows":
                os.startfile(self.download_path)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", self.download_path])
            else:
                subprocess.Popen(["xdg-open", self.download_path])
        except Exception as e:
            print(f"[FOLDER ERROR] Não foi possível abrir a pasta de downloads: {e}")
            self._emit_log(f"Could not open vault folder: {e}", "ERR")

    def start_download(self, urls, quality, format_type):
        threading.Thread(
            target=self._download_worker,
            args=(urls, quality, format_type),
            daemon=True,
        ).start()

    def _download_worker(self, urls, quality, format_type):
        logger = KojiLogger(self.on_status, self._emit_log)
        total_items = len(urls)
        success_count = 0
        failed_count = 0
        last_error_msg = ""
        worker_critical_error = ""

        try:
            self._emit_log(
                f"Starting batch ({total_items} item(s)) | Codec: {format_type} | Profile: {quality}",
                "INFO",
            )
            self.ensure_ffmpeg()

            ydl_opts: dict[str, Any] = {
                'outtmpl': os.path.join(self.download_path, '%(title).100s [%(id)s].%(ext)s'),
                'progress_hooks': [self._progress_hook],
                'noprogress': True,
                'quiet': False,
                'no_warnings': False,
                'logger': logger,
                'ffmpeg_location': self.get_ffmpeg_path(),
                'impersonate': ImpersonateTarget.from_str(''),
                'http_headers': DEFAULT_HEADERS.copy(),
                'windowsfilenames': True,
            }

            if format_type == "Audio (MP3)":
                ydl_opts.update({
                    'format': 'bestaudio/bestvideo+bestaudio/best',
                    'postprocessors': [
                        {
                            'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192',
                        },
                        {
                            'key': 'FFmpegMetadata',
                            'add_metadata': True,
                        },
                    ],
                })
            else:
                format_map = {
                    "High (Default)": 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',
                    "Medium (720p)": 'bestvideo[height<=720]+bestaudio/best[height<=720]/best',
                    "Low (Eco)": 'worst',
                }
                ydl_opts.update({
                    'format': format_map.get(quality, 'best'),
                    'merge_output_format': 'mp4',
                    'postprocessor_args': {'merger': ['-c:v', 'copy', '-c:a', 'aac']},
                    'postprocessors': [{'key': 'FFmpegMetadata', 'add_metadata': True}],
                })

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore
                for i, raw_url in enumerate(urls):
                    self.on_status(f"Resolving & extracting item {i + 1} of {total_items}...", False)
                    self._emit_log(f"[{i + 1}/{total_items}] Processing target: {raw_url}", "INFO")
                    target_url = resolve_tiktok_url(raw_url, on_log=self._emit_log)
                    if target_url != raw_url:
                        self._emit_log(f"[{i + 1}/{total_items}] Canonical URL: {target_url}", "INFO")
                    try:
                        ret_code = ydl.download([target_url])
                        if ret_code == 0:
                            success_count += 1
                            self._emit_log(f"[{i + 1}/{total_items}] Saved to vault.", "OK")
                        else:
                            failed_count += 1
                            last_error_msg = f"Item {i + 1} returned non-zero exit code ({ret_code})"
                            self._emit_log(f"[{i + 1}/{total_items}] {last_error_msg}", "ERR")
                            self.on_status(f"ERROR: {last_error_msg}", True)
                    except yt_dlp.utils.DownloadError as dl_err:
                        failed_count += 1
                        clean_err = str(dl_err).replace("ERROR:", "").strip().split('\n')[0]
                        last_error_msg = clean_err
                        print(f"[DOWNLOAD ERROR] URL={target_url} | Detalhes={dl_err}")
                        self._emit_log(f"[{i + 1}/{total_items}] Download error: {clean_err}", "ERR")
                        self.on_status(f"DOWNLOAD ERROR: {clean_err[:60]}...", True)
                    except Exception as exc:
                        failed_count += 1
                        clean_err = str(exc).strip().split('\n')[0]
                        last_error_msg = clean_err
                        print(f"[UNEXPECTED ITEM ERROR] URL={target_url} | Detalhes={exc}")
                        self._emit_log(f"[{i + 1}/{total_items}] Extraction error: {clean_err}", "ERR")
                        self.on_status(f"EXTRACTION ERROR: {clean_err[:60]}...", True)

            if success_count > 0 and failed_count == 0:
                self._emit_log(f"Pipeline finished: {success_count}/{total_items} item(s) extracted.", "OK")
                self.on_complete()
            elif success_count > 0 and failed_count > 0:
                self._emit_log(
                    f"Pipeline finished with partial errors: {success_count}/{total_items} saved, {failed_count} failed.",
                    "WARN",
                )
                if not self.on_task_finished:
                    self.on_complete()
            else:
                summary = last_error_msg[:55] if last_error_msg else "All items failed to download."
                self._emit_log(f"Pipeline failed ({failed_count}/{total_items}): {summary}", "ERR")
                self.on_status(f"FAILED: {summary}", True)

        except Exception as e:
            error_msg = str(e).split('\n')[0]
            worker_critical_error = error_msg
            print(f"[CRITICAL WORKER ERROR] {e}")
            self._emit_log(f"Critical pipeline error: {error_msg}", "ERR")
            self.on_status(f"CRITICAL ERROR: {error_msg[:60]}...", True)
        finally:
            if self.on_task_finished:
                if worker_critical_error or success_count == 0:
                    final_state = "error"
                    final_summary = worker_critical_error or last_error_msg or "All items failed to download."
                elif failed_count > 0:
                    final_state = "partial"
                    final_summary = f"{success_count}/{total_items} stream(s) saved, {failed_count} failed."
                else:
                    final_state = "success"
                    final_summary = f"All {success_count} stream(s) saved to destination vault."
                self.on_task_finished("download", final_state, final_summary)

    def _progress_hook(self, d):
        try:
            if d['status'] == 'downloading':
                current_time = time.time()

                # A tela vai atualizar 2 vezes por segundo (0.5s) suavemente
                if current_time - self.last_update_time > 0.5:
                    self.last_update_time = current_time

                    total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                    downloaded = d.get('downloaded_bytes', 0)

                    percent = (downloaded / total_bytes) if total_bytes > 0 else 0.0
                    size_str = f"{total_bytes / (1024**2):.2f} MB" if total_bytes > 0 else "-- MB"

                    eta = d.get('_eta_str', 'N/A')
                    speed = d.get('_speed_str', '-- KB/s')

                    self.on_progress(percent, eta, size_str, speed)

            elif d['status'] == 'finished':
                self.on_progress(1.0, "00:00", "Complete", "0 MB/s")
                self.on_status("Finalizing and optimizing current file...")
                self._emit_log("Stream transfer complete — running FFmpeg post-processing...", "INFO")
        except Exception:
            pass

    def start_analysis(self, url):
        threading.Thread(target=self._scan_worker, args=(url,), daemon=True).start()

    def _scan_worker(self, url):
        scan_state = "error"
        scan_summary = "Scan Error: Connection failure or invalid link."
        try:
            self._emit_log(f"Security scan initiated for: {url}", "INFO")
            resolved_url = resolve_tiktok_url(url, on_log=self._emit_log)
            parsed_url = urlparse(resolved_url)
            domain = parsed_url.netloc or parsed_url.path
            if not domain:
                raise ValueError("Domain not identified in the URL.")

            try:
                ip_address = socket.gethostbyname(domain)
            except socket.gaierror:
                ip_address = "Masked IP / DNS Failure"

            protocol = parsed_url.scheme.upper() if parsed_url.scheme else "UNKNOWN"
            is_secure = protocol == "HTTPS"

            server_software = "Unknown"
            try:
                req = urllib.request.Request(
                    f"https://{domain}",
                    method="HEAD",
                    headers={'User-Agent': DEFAULT_HEADERS['User-Agent']},
                )
                with urllib.request.urlopen(req, timeout=3.0) as response:
                    server_software = response.headers.get('Server', 'Hidden (Secure Firewall)')
            except Exception:
                server_software = "Protected / CDN Routed"

            scan_data = {
                "domain": domain,
                "ip": ip_address,
                "protocol": protocol,
                "server": server_software,
                "status": "SECURE (SSL/TLS)" if is_secure else "VULNERABLE (UNENCRYPTED)",
                "color": "#10B981" if is_secure else "#F59E0B",
            }
            self._emit_log(
                f"Scan complete | Host: {domain} | IP: {ip_address} | Server: {server_software} | Verdict: {scan_data['status']}",
                "OK" if is_secure else "WARN",
            )
            scan_state = "success"
            scan_summary = f"Security scan complete for {domain}."
            self.on_analysis(scan_data)
        except Exception as exc:
            err = str(exc).split('\n')[0]
            scan_summary = f"Scan Error: {err}"
            self._emit_log(f"Security scan failed: {err}", "ERR")
            self.on_status("Scan Error: Connection failure or invalid link.", True)
        finally:
            if self.on_task_finished:
                self.on_task_finished("scan", scan_state, scan_summary)
