import os
import re
import subprocess
import threading
import time
from pathlib import Path

from models import DownloadRequest

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4a", ".mp3",
                    ".opus", ".flac", ".wav", ".ogg", ".mka"}


def _no_window_flags():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


class DownloadCancelled(Exception):
    """Raised internally when the user cancels an in-progress download."""


class DownloadService:
    """
    Downloads using the standalone `yt-dlp.exe` engine via subprocess,
    forwarding progress events to the UI hook.
    """

    def __init__(self):
        self.engine_path = None
        self.ffmpeg_path = None
        self._cancel_requested = threading.Event()

    def cancel(self):
        self._cancel_requested.set()

    def reset_cancel(self):
        self._cancel_requested.clear()

    def is_cancelled(self) -> bool:
        return self._cancel_requested.is_set()

    def set_engine_path(self, path):
        self.engine_path = path

    def set_ffmpeg_path(self, path):
        self.ffmpeg_path = path

    # ----------------------------------------------------------
    def download(self, request: DownloadRequest, progress_hook=None):
        outtmpl = self._output_template(request)
        cmd = self._build_command(request, outtmpl)

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=self._engine_env(),
            **_no_window_flags(),
        )

        self._stream_progress(proc, progress_hook)

        return self._collect_finished_files(request.save_path)

    def _engine_env(self):
        env = dict(os.environ)
        if self.ffmpeg_path:
            env["PATH"] = self.ffmpeg_path + os.pathsep + env.get("PATH", "")
        return env

    # ----------------------------------------------------------
    def _output_template(self, request):
        if request.is_playlist:
            return os.path.join(request.save_path, "%(playlist_title)s",
                                "%(playlist_index)s - %(title)s.%(ext)s")
        return os.path.join(request.save_path, "%(title)s.%(ext)s")

    def _build_command(self, request, outtmpl):
        cmd = [self.engine_path]
        if self.ffmpeg_path:
            cmd += ["--ffmpeg-location", self.ffmpeg_path]
            deno = os.path.join(self.ffmpeg_path, "deno.exe")
            if os.path.exists(deno):
                cmd += ["--js-runtimes", f"deno:{deno}"]
        cmd += [request.url, "-f", request.quality.format_selector,
                "-o", outtmpl, "--newline", "--no-mtime"]

        if request.quality.format_selector == "bestaudio/best":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0",
                    "--embed-thumbnail"]
        else:
            cmd += ["--merge-output-format", "mp4", "--embed-thumbnail",
                    "--embed-subs", "--sub-langs", "en"]

        if request.playlist_items:
            cmd += ["--playlist-items", ",".join(request.playlist_items)]
        return cmd

    def _stream_progress(self, proc, progress_hook):
        percent_re = re.compile(r"\[download\]\s+([\d.]+)%")
        stderr_lines = []

        def _collect_err():
            try:
                for line in proc.stderr:
                    stderr_lines.append(line)
            except Exception:
                pass

        reader = threading.Thread(target=_collect_err, daemon=True)
        reader.start()

        try:
            for line in proc.stdout:
                if self._cancel_requested.is_set():
                    proc.terminate()
                    break
                m = percent_re.search(line)
                if m and progress_hook:
                    pct = float(m.group(1))
                    progress_hook({
                        "status": "downloading",
                        "total_bytes": 100000,
                        "downloaded_bytes": pct * 1000,
                        "speed": None,
                        "eta": None,
                    })
            proc.wait()
        except Exception:
            proc.wait()

        if self._cancel_requested.is_set():
            raise DownloadCancelled()
        if proc.returncode != 0:
            tail = "".join(stderr_lines[-20:]).strip()
            raise Exception(tail or "yt-dlp download failed")

    def _collect_finished_files(self, save_path):
        if not save_path or not os.path.isdir(save_path):
            return []
        cutoff = time.time() - 600
        found = []
        for root, _dirs, files in os.walk(save_path):
            for name in files:
                full = os.path.join(root, name)
                ext = Path(name).suffix.lower()
                if ext not in VIDEO_EXTENSIONS:
                    continue
                try:
                    if os.path.getmtime(full) >= cutoff:
                        found.append(full)
                except OSError:
                    pass
        return found

    # ----------------------------------------------------------
    def cleanup_partial_files(self, save_path):
        if not save_path or not os.path.isdir(save_path):
            return 0
        removed = 0
        for root, _dirs, files in os.walk(save_path):
            for name in files:
                if name.endswith(".part") or name.endswith(".ytdl"):
                    try:
                        os.remove(os.path.join(root, name))
                        removed += 1
                    except OSError:
                        pass
        return removed

    def cleanup_after_download(self, save_path, downloaded_files):
        if not save_path or not os.path.isdir(save_path):
            return 0
        bases = {Path(f).stem for f in downloaded_files if f}
        helper_exts = {".webp", ".png", ".jpg", ".jpeg", ".vtt", ".srt"}
        removed = 0
        for root, _dirs, files in os.walk(save_path):
            for name in files:
                full = os.path.join(root, name)
                if full in (downloaded_files or []):
                    continue
                ext = Path(name).suffix.lower()
                if ext in (".part", ".ytdl") or (ext in helper_exts and any(
                        name.startswith(b) for b in bases)):
                    try:
                        os.remove(full)
                        removed += 1
                    except OSError:
                        pass
        return removed
