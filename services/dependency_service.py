import os
import sys
import json
import shutil
import subprocess
import time
import urllib.request
import zipfile
import threading
from pathlib import Path

from utils.paths import get_app_root


def _no_window_flags():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


class DependencyService:
    """
    Ensures the external binary dependencies are present next to the app:
      - FFmpeg / FFprobe (bundled, seeded from the build)
      - yt-dlp.exe (the updatable engine)
    """

    FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    YTDLP_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe"
    PYPI_URL = "https://pypi.org/pypi/yt-dlp/json"
    FFMPEG_REFRESH_DAYS = 7

    def __init__(self):
        self.bin_dir = get_app_root() / "bin"
        self.bin_dir.mkdir(exist_ok=True)

        # Seed location for bundled binaries (PyInstaller puts datas in _MEIPASS)
        self._bundled_bin_dir = None
        if getattr(sys, 'frozen', False):
            meipass = getattr(sys, '_MEIPASS', None)
            if meipass:
                bundled = Path(meipass) / "bin"
                if bundled.is_dir():
                    self._bundled_bin_dir = bundled

        self.ffmpeg_exe = self.bin_dir / "ffmpeg.exe"
        self.ffprobe_exe = self.bin_dir / "ffprobe.exe"
        self.ytdlp_exe = self.bin_dir / "yt-dlp.exe"

    # ----------------------------------------------------------
    # Seeding from a bundled build
    # ----------------------------------------------------------
    def _ensure_local_binaries(self):
        if self._bundled_bin_dir is None:
            return
        for name in ("ffmpeg.exe", "ffprobe.exe", "yt-dlp.exe"):
            src = self._bundled_bin_dir / name
            dst = self.bin_dir / name
            if src.exists() and not dst.exists():
                try:
                    shutil.copy2(src, dst)
                except Exception:
                    pass

    # ----------------------------------------------------------
    # FFmpeg
    # ----------------------------------------------------------
    def is_ffmpeg_installed(self) -> bool:
        self._ensure_local_binaries()
        return self.ffmpeg_exe.exists() and self.ffprobe_exe.exists()

    def get_ffmpeg_path(self) -> str:
        return str(self.bin_dir.absolute())

    def install_ffmpeg(self, progress_callback=None, completion_callback=None, error_callback=None):
        def worker():
            try:
                self._download_ffmpeg(progress_callback)
                if completion_callback:
                    completion_callback()
            except Exception as e:
                if error_callback:
                    error_callback(str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _download_ffmpeg(self, progress_callback=None):
        """Download the latest FFmpeg master build and extract the two exes."""
        zip_path = self.bin_dir / "ffmpeg.zip"
        try:
            if progress_callback:
                progress_callback("Downloading FFmpeg (this may take a minute)...")
            urllib.request.urlretrieve(self.FFMPEG_URL, zip_path)
            if progress_callback:
                progress_callback("Extracting FFmpeg...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    if file_info.filename.endswith("ffmpeg.exe"):
                        file_info.filename = "ffmpeg.exe"
                        zip_ref.extract(file_info, self.bin_dir)
                    elif file_info.filename.endswith("ffprobe.exe"):
                        file_info.filename = "ffprobe.exe"
                        zip_ref.extract(file_info, self.bin_dir)
            if zip_path.exists():
                zip_path.unlink()
            try:
                (self.bin_dir / ".ffmpeg_updated").write_text(str(time.time()))
            except Exception:
                pass
        except Exception:
            if zip_path.exists():
                zip_path.unlink()
            raise

    def ensure_ffmpeg_sync(self, progress_callback=None):
        """
        Ensure FFmpeg/FFprobe are present, refreshing them if they are missing
        or older than FFMPEG_REFRESH_DAYS (auto-update).
        """
        if self.is_ffmpeg_installed():
            marker = self.bin_dir / ".ffmpeg_updated"
            stale = True
            try:
                last = float(marker.read_text())
                stale = (time.time() - last) > self.FFMPEG_REFRESH_DAYS * 86400
            except Exception:
                stale = True
            if not stale:
                return
        self._download_ffmpeg(progress_callback)

    def update_ffmpeg_sync(self, progress_callback=None):
        """Force a refresh of FFmpeg/FFprobe now."""
        self._download_ffmpeg(progress_callback)

    # ----------------------------------------------------------
    # Engine (yt-dlp.exe)
    # ----------------------------------------------------------
    def is_engine_installed(self) -> bool:
        self._ensure_local_binaries()
        return self.ytdlp_exe.exists()

    def get_engine_path(self) -> str | None:
        self._ensure_local_binaries()
        return str(self.ytdlp_exe) if self.ytdlp_exe.exists() else None

    def ensure_engine(self):
        """Download the standalone yt-dlp.exe if it is missing."""
        if self.is_engine_installed():
            return
        try:
            urllib.request.urlretrieve(self.YTDLP_URL, self.ytdlp_exe)
        except Exception as e:
            raise Exception(f"Failed to download yt-dlp engine: {e}")

    def update_ytdlp(self, progress_callback=None):
        """Self-update the standalone engine (yt-dlp.exe -U)."""
        self.ensure_engine()
        if progress_callback:
            progress_callback("Updating the yt-dlp engine...")
        try:
            result = subprocess.run(
                [str(self.ytdlp_exe), "-U"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                **_no_window_flags(),
            )
        except FileNotFoundError as e:
            raise Exception(f"Engine not found: {e}")
        if result.returncode != 0:
            raise Exception((result.stderr or result.stdout).strip() or "Engine update failed")

    def installed_ytdlp_version(self) -> str | None:
        try:
            if not self.ytdlp_exe.exists():
                return None
            result = subprocess.run(
                [str(self.ytdlp_exe), "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                **_no_window_flags(),
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return None

    def get_latest_ytdlp_version(self) -> str | None:
        try:
            req = urllib.request.Request(self.PYPI_URL, headers={"User-Agent": "YT-Downloader"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("info", {}).get("version")
        except Exception:
            return None
