import threading
import time
import os
from models import DownloadRequest
from components.video_info import VideoInfoPanel
from services import YouTubeService, DownloadService, DependencyService, SettingsService, HistoryService
from services.download_service import DownloadCancelled

class AppController:
    """
    Controller responsible for coordinating user inputs,
    invoking services, managing business state, and 
    updating the View. Ensures the View is thread-safe and stateless.
    """
    def __init__(self):
        self.view = None
        self.youtube_service = YouTubeService()
        self.download_service = DownloadService()
        self.dependency_service = DependencyService()
        self.settings_service = SettingsService()
        self.history_service = HistoryService()
        
        # Application State
        self.settings = self.settings_service.load_settings()
        self.video_data = None
        self.available_qualities = []
        self._download_in_progress = False

    def set_view(self, view):
        self.view = view

    def initialize(self):
        # Clean up old thumbnails so we don't leak disk space indefinitely
        threading.Thread(target=lambda: VideoInfoPanel.cleanup_cache(days=7), daemon=True).start()

        if not self.dependency_service.is_ffmpeg_installed():
            self.view.log("FFmpeg missing. Starting auto-install...")
            self.dependency_service.install_ffmpeg(
                progress_callback=self._on_ffmpeg_progress,
                completion_callback=self._on_ffmpeg_complete,
                error_callback=self._on_ffmpeg_error
            )
        else:
            self._configure_services()

    def _on_ffmpeg_progress(self, msg):
        self.view.root.after(0, lambda: self.view.set_status(msg))
        self.view.root.after(0, lambda: self.view.log(msg))

    def _on_ffmpeg_complete(self):
        self.view.root.after(0, lambda: self.view.set_status("Ready"))
        self.view.root.after(0, lambda: self.view.log("FFmpeg installed successfully!"))
        self._configure_services()

    def _on_update_complete(self):
        self.view.root.after(0, lambda: self.view.set_status("Ready"))
        self.view.root.after(0, lambda: self.view.log("Dependencies updated successfully!"))
        self.view.root.after(0, lambda: self.view.show_info("Success", "yt-dlp and FFmpeg are now fully up to date!"))
        self._configure_services()

    def _on_ffmpeg_error(self, error):
        self.view.root.after(0, lambda: self.view.show_error("Dependency Error", f"Failed to install FFmpeg:\n{error}"))
        self.view.root.after(0, lambda: self.view.set_status("FFmpeg installation failed"))

    def _configure_services(self):
        ffmpeg_path = self.dependency_service.get_ffmpeg_path()
        self.youtube_service.set_ffmpeg_path(ffmpeg_path)
        self.download_service.set_ffmpeg_path(ffmpeg_path)

    def update_download_path(self, new_path: str):
        self.settings.last_download_path = new_path
        self.settings_service.save_settings(self.settings)

    def get_history(self):
        return self.history_service.load_history()

    def update_dependencies(self):
        self.view.log("Starting dependency update...")
        self.view.set_status("Updating...")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self):
        try:
            self.dependency_service.update_ytdlp(progress_callback=self._on_ffmpeg_progress)
            self.dependency_service.install_ffmpeg(
                progress_callback=self._on_ffmpeg_progress,
                completion_callback=self._on_update_complete,
                error_callback=self._on_ffmpeg_error
            )
        except Exception as e:
            self._on_ffmpeg_error(str(e))

    def fetch_info(self, url):
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def _fetch_worker(self, url, attempt=1, max_retries=3):
        if not url:
            self.view.show_error("Error", "Enter a URL")
            return

        self.view.log(f"Fetching information... (Attempt {attempt})" if attempt > 1 else "Fetching information...")
        self.view.set_status("Fetching...")

        try:
            model = self.youtube_service.fetch_video_info(url)
            self.video_data = model.raw_info
            self.available_qualities = model.qualities

            self.view.on_fetch_success(model)
        except Exception as e:
            if attempt < max_retries:
                self.view.log(f"Network error: {str(e)}. Retrying in 5s...")
                time.sleep(5)
                self._fetch_worker(url, attempt + 1, max_retries)
            else:
                self.view.show_error("Error", f"Failed after {max_retries} attempts: {str(e)}")
                self.view.set_status("Error fetching")

    def start_download(self, url, path, quality_label, selected_items):
        if not quality_label:
            self.view.show_error("Error", "Select a quality")
            return

        selected_quality = next((q for q in self.available_qualities if q.label == quality_label), None)
        if not selected_quality:
            self.view.show_error("Error", "Invalid quality selected")
            return

        # Guard against an empty/cleared folder field
        save_path = (path or "").strip()
        if not save_path:
            save_path = os.path.join(os.path.expanduser("~"), "Downloads")

        is_playlist = self.video_data is not None and bool(self.video_data.get('entries'))

        request = DownloadRequest(
            url=url,
            save_path=save_path,
            quality=selected_quality,
            playlist_items=selected_items if selected_items else None,
            is_playlist=is_playlist
        )

        threading.Thread(target=self._download_worker, args=(request,), daemon=True).start()

    def _download_worker(self, request, attempt=1, max_retries=5):
        total_videos = len(request.playlist_items) if request.playlist_items else 1
        
        if attempt == 1:
            self._download_in_progress = True
            self.view.on_download_start(total_videos)
        else:
            self.view.log(f"Resuming download... (Attempt {attempt})")
            self.view.set_status(f"Resuming (Attempt {attempt})...")
        
        try:
            downloaded_files = self.download_service.download(request, progress_hook=self.view.progress_hook)
            self.view.on_download_success()
            
            title = self.video_data.get('title', request.url) if self.video_data else request.url
            total_size = sum(
                os.path.getsize(f) for f in downloaded_files
                if f and os.path.isfile(f)
            )
            history = self.history_service.add_entry(
                title=title,
                url=request.url,
                file_path=request.path,
                size=total_size
            )
            self.view.root.after(0, lambda: self.view.history_panel.load_history(history))
            self._download_in_progress = False

        except DownloadCancelled:
            self._download_in_progress = False
            self.view.root.after(0, lambda: self.view.log("Download cancelled."))
            self.view.root.after(0, lambda: self.view.set_status("Download cancelled"))

        except Exception as e:
            if not self.download_service.is_cancelled() and attempt < max_retries:
                self.view.log(f"Connection lost: {str(e)}. Retrying in 5s...")
                time.sleep(5)
                self._download_worker(request, attempt + 1, max_retries)
            else:
                self._download_in_progress = False
                if self.download_service.is_cancelled():
                    self.view.root.after(0, lambda: self.view.log("Download cancelled."))
                    self.view.root.after(0, lambda: self.view.set_status("Download cancelled"))
                else:
                    self.view.show_error("Error", f"Download failed after {max_retries} attempts: {str(e)}")
                    self.view.set_status("Error during download")

    def cancel_download(self):
        """Cancel the in-progress download, if any."""
        if self._download_in_progress:
            self.download_service.cancel()
            self.view.log("Cancelling download...")
        else:
            self.view.show_info("Info", "No download in progress.")
