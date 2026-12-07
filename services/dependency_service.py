import os
import sys
import json
import shutil
import urllib.request
import zipfile
import threading
from pathlib import Path
from utils.paths import get_app_root

class DependencyService:
    """
    Ensures that all external binary dependencies (FFmpeg) are present
    in the application's local environment, making it 100% portable.
    """
    
    FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    PYPI_URL = "https://pypi.org/pypi/yt-dlp/json"
    
    def __init__(self):
        # We will store binaries in a "bin" folder next to the app
        self.bin_dir = get_app_root() / "bin"
        self.bin_dir.mkdir(exist_ok=True)

        # In a frozen (PyInstaller) build, bundled files live in _MEIPASS.
        # Remember that location so we can seed the local bin/ folder from it.
        self._bundled_bin_dir = None
        if getattr(sys, 'frozen', False):
            meipass = getattr(sys, '_MEIPASS', None)
            if meipass:
                bundled = Path(meipass) / "bin"
                if bundled.is_dir():
                    self._bundled_bin_dir = bundled
        
        self.ffmpeg_exe = self.bin_dir / "ffmpeg.exe"
        self.ffprobe_exe = self.bin_dir / "ffprobe.exe"

    def _ensure_local_binaries(self):
        """
        If FFmpeg was bundled into the frozen app, copy it into the local
        bin/ folder (once) so the app works fully offline on first run.
        """
        if self._bundled_bin_dir is None:
            return
        for name in ("ffmpeg.exe", "ffprobe.exe"):
            src = self._bundled_bin_dir / name
            dst = self.bin_dir / name
            if src.exists() and not dst.exists():
                try:
                    shutil.copy2(src, dst)
                except Exception:
                    pass

    def is_ffmpeg_installed(self) -> bool:
        """Checks if ffmpeg and ffprobe are already available."""
        self._ensure_local_binaries()
        return self.ffmpeg_exe.exists() and self.ffprobe_exe.exists()

    def get_ffmpeg_path(self) -> str:
        """Returns the absolute path to the bin directory for yt-dlp."""
        return str(self.bin_dir.absolute())

    def install_ffmpeg(self, progress_callback=None, completion_callback=None, error_callback=None):
        """
        Downloads and extracts FFmpeg asynchronously.
        Calls the appropriate callbacks to update the UI.
        """
        def worker():
            zip_path = self.bin_dir / "ffmpeg.zip"
            try:
                if progress_callback:
                    progress_callback("Downloading FFmpeg (this may take a minute)...")
                
                # Download
                urllib.request.urlretrieve(self.FFMPEG_URL, zip_path)
                
                if progress_callback:
                    progress_callback("Extracting FFmpeg...")
                
                # Extract specifically ffmpeg.exe and ffprobe.exe
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    for file_info in zip_ref.infolist():
                        if file_info.filename.endswith("ffmpeg.exe"):
                            file_info.filename = "ffmpeg.exe"
                            zip_ref.extract(file_info, self.bin_dir)
                        elif file_info.filename.endswith("ffprobe.exe"):
                            file_info.filename = "ffprobe.exe"
                            zip_ref.extract(file_info, self.bin_dir)
                
                # Cleanup zip
                if zip_path.exists():
                    zip_path.unlink()
                
                if completion_callback:
                    completion_callback()
                    
            except Exception as e:
                if zip_path.exists():
                    zip_path.unlink()
                if error_callback:
                    error_callback(str(e))

        threading.Thread(target=worker, daemon=True).start()

    def update_ytdlp(self, progress_callback=None):
        import sys
        import subprocess
        import os

        if progress_callback:
            progress_callback("Updating yt-dlp via pip...")

        kwargs = {"check": True, "capture_output": True}
        if os.name == "nt":
            # Prevent a console window from flashing while pip runs.
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        try:
            subprocess.run(
                [
                    sys.executable,
                    "-m", "pip", "install",
                    "--disable-pip-version-check",
                    "-U", "yt-dlp",
                ],
                **kwargs,
            )
        except subprocess.CalledProcessError as e:
            detail = e.stderr.decode(errors="replace").strip() if e.stderr else str(e)
            raise Exception(f"Failed to update yt-dlp: {detail}")
        except FileNotFoundError as e:
            raise Exception(f"pip is not available in this environment: {e}")

    def installed_ytdlp_version(self) -> str | None:
        """Return the currently installed yt-dlp version."""
        try:
            from importlib.metadata import version
            return version("yt-dlp")
        except Exception:
            return None

    def get_latest_ytdlp_version(self) -> str | None:
        """Query PyPI for the newest yt-dlp version (or None on failure)."""
        try:
            req = urllib.request.Request(self.PYPI_URL, headers={"User-Agent": "YT-Downloader"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("info", {}).get("version")
        except Exception:
            return None
