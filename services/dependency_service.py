import os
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
    
    def __init__(self):
        # We will store binaries in a "bin" folder in the project root
        self.bin_dir = get_app_root() / "bin"
        self.bin_dir.mkdir(exist_ok=True)
        
        self.ffmpeg_exe = self.bin_dir / "ffmpeg.exe"
        self.ffprobe_exe = self.bin_dir / "ffprobe.exe"

    def is_ffmpeg_installed(self) -> bool:
        """Checks if ffmpeg and ffprobe are already downloaded."""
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
        if progress_callback:
            progress_callback("Updating yt-dlp via pip...")
            
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
                check=True,
                capture_output=True
            )
        except subprocess.CalledProcessError as e:
            raise Exception(f"Failed to update yt-dlp: {e.stderr.decode()}")
