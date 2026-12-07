import threading
import time
import os
from models import DownloadRequest
from components.settings_dialog import SettingsDialog
from utils.helpers import cleanup_thumbnail_cache, restart_app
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
        self._pause_requested = False
        self._pending_request = None

    def set_view(self, view):
        self.view = view

    def initialize(self):
        # Clean up old thumbnails so we don't leak disk space indefinitely
        threading.Thread(target=lambda: cleanup_thumbnail_cache(days=7), daemon=True).start()

        if not self.dependency_service.is_ffmpeg_installed():
            self.view.log("FFmpeg missing. Starting auto-install...")
            self.dependency_service.install_ffmpeg(
                progress_callback=self._on_ffmpeg_progress,
                completion_callback=self._on_ffmpeg_complete,
                error_callback=self._on_ffmpeg_error
            )
        else:
            self._configure_services()

        # Ensure the standalone engine is present and auto-update it.
        threading.Thread(target=self._ensure_engine_worker, daemon=True).start()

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
        engine_path = self.dependency_service.get_engine_path()
        self.youtube_service.set_ffmpeg_path(ffmpeg_path)
        self.download_service.set_ffmpeg_path(ffmpeg_path)
        if engine_path:
            self.youtube_service.set_engine_path(engine_path)
            self.download_service.set_engine_path(engine_path)

    def _check_for_update_worker(self):
        """(Replaced by _ensure_engine_worker) kept for API compatibility."""
        pass

    @staticmethod
    def _ver_key(v):
        try:
            return tuple(int(x) for x in str(v).replace(",", ".").split("."))
        except Exception:
            return (0,)

    def _ensure_engine_worker(self):
        """Ensure the standalone engine exists and auto-update it to the latest."""
        try:
            if not self.dependency_service.is_engine_installed():
                self.view.log("Downloading the yt-dlp engine...")
                self.dependency_service.ensure_engine()
            self._configure_services()

            installed = self.dependency_service.installed_ytdlp_version()
            latest = self.dependency_service.get_latest_ytdlp_version()
            if installed and latest and self._ver_key(installed) != self._ver_key(latest):
                self.view.log(f"Updating yt-dlp engine ({installed} -> {latest})...")
                self.dependency_service.update_ytdlp(
                    progress_callback=self._on_ffmpeg_progress
                )
                self.view.root.after(
                    0, lambda: self.view.log("yt-dlp engine updated automatically.")
                )

            # Auto-refresh FFmpeg/FFprobe if missing or stale.
            if not self.dependency_service.is_ffmpeg_installed():
                self.view.log("Downloading FFmpeg...")
            self.dependency_service.ensure_ffmpeg_sync(
                progress_callback=self._on_ffmpeg_progress
            )
        except Exception as e:
            self.view.root.after(
                0, lambda: self.view.log(f"Engine setup/update skipped: {e}")
            )

    # ----------------------------------------------------------
    # Settings
    # ----------------------------------------------------------
    def open_settings(self):
        SettingsDialog(self.view.root, self)

    def restart(self):
        """Restart the application (used to apply an appearance change)."""
        restart_app()

    def apply_settings(self, theme: str, folder: str):
        self.settings.theme_preference = (theme or "").strip() or "darkly"
        if folder and os.path.isdir(folder):
            self.settings.last_download_path = folder
        self.settings_service.save_settings(self.settings)
        # Update the in-view download path field to match the new default.
        if self.view is not None and hasattr(self.view, "path_var"):
            self.view.root.after(0, lambda: self.view.path_var.set(self.settings.last_download_path))
        # NOTE: themes are applied at startup, not live, to avoid triggering
        # window re-creation / inconsistency issues during a session.

    def update_download_path(self, new_path: str):
        self.settings.last_download_path = new_path
        self.settings_service.save_settings(self.settings)

    def get_history(self):
        return self.history_service.load_history()

    # ----------------------------------------------------------
    # Dependency updates
    # ----------------------------------------------------------
    def update_dependencies(self):
        import sys
        if getattr(sys, "frozen", False):
            # Everything is bundled with this build; there is nothing to install.
            msg = (
                "Dependencies (yt-dlp + FFmpeg) are bundled with this build.\n"
                "To update the engine, download the latest release from GitHub."
            )
            self.view.log(msg)
            self.view.show_info("Update", msg)
            return

        self.view.log("Starting dependency update...")
        self.view.set_status("Updating...")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self):
        try:
            self.dependency_service.update_ytdlp(progress_callback=self._on_ffmpeg_progress)
        except Exception as e:
            import sys
            if getattr(sys, "frozen", False):
                msg = (
                    "Engine auto-update isn't available inside this packaged build. "
                    "Download the latest release from GitHub for a fresh copy."
                )
                self.view.root.after(0, lambda: self.view.show_info("Update", msg))
                self.view.root.after(0, lambda: self.view.log(msg))
            else:
                self._on_ffmpeg_error(str(e))
            return

        # Ensure FFmpeg binaries are present/current.
        self.dependency_service.install_ffmpeg(
            progress_callback=self._on_ffmpeg_progress,
            completion_callback=self._on_update_complete,
            error_callback=self._on_ffmpeg_error
        )

    # ----------------------------------------------------------
    # Info fetching
    # ----------------------------------------------------------
    def fetch_info(self, url):
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def _fetch_worker(self, url, attempt=1, max_retries=2):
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
                self.view.log(f"Network error: {str(e)}. Retrying in 3s...")
                time.sleep(3)
                self._fetch_worker(url, attempt + 1, max_retries)
            else:
                self.view.show_error("Error", f"Failed after {max_retries} attempts: {str(e)}")
                self.view.set_status("Error fetching")

    # ----------------------------------------------------------
    # Download lifecycle: start / pause / resume / cancel
    # ----------------------------------------------------------
    def start_download(self, url, path, quality_label, selected_items):
        if self._download_in_progress:
            self.view.show_info("Info", "A download is already in progress. Pause or cancel it first.")
            return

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

        # Fresh download: reset pause/cancel state
        self._pause_requested = False
        self._pending_request = None
        self.download_service.reset_cancel()
        threading.Thread(target=self._download_worker, args=(request,), daemon=True).start()

    def _download_worker(self, request, attempt=1, max_retries=5):
        total_videos = len(request.playlist_items) if request.playlist_items else 1
        
        if attempt == 1:
            self._download_in_progress = True
            self.view.on_download_start(total_videos)
        else:
            if self.download_service.is_cancelled() or self._pause_requested:
                self._download_in_progress = False
                if self._pause_requested:
                    self._pending_request = request
                    msg = "Download paused. Use 'Resume' to continue."
                else:
                    self._pending_request = None
                    self.download_service.cleanup_partial_files(request.save_path)
                    msg = "Download cancelled."
                self.view.root.after(0, lambda m=msg: self.view.log(m))
                self.view.root.after(0, lambda m=msg: self.view.set_status(m))
                return
            self.view.log(f"Resuming download... (Attempt {attempt})")
            self.view.set_status(f"Resuming (Attempt {attempt})...")
        
        try:
            downloaded_files = self.download_service.download(request, progress_hook=self.view.progress_hook)
            self.download_service.cleanup_after_download(request.save_path, downloaded_files)
            self.view.on_download_success()
            
            title = self.video_data.get('title', request.url) if self.video_data else request.url
            total_size = sum(
                os.path.getsize(f) for f in downloaded_files
                if f and os.path.isfile(f)
            )
            history = self.history_service.add_entry(
                title=title,
                url=request.url,
                file_path=request.save_path,
                size=total_size
            )
            self.view.root.after(0, lambda: self.view.history_panel.load_history(history))
            self._download_in_progress = False
            self._pause_requested = False
            self._pending_request = None

        except DownloadCancelled:
            self._download_in_progress = False
            if self._pause_requested:
                self._pending_request = request
                msg = "Download paused. Use 'Resume' to continue."
            else:
                self._pending_request = None
                self.download_service.cleanup_partial_files(request.save_path)
                msg = "Download cancelled."
            self.view.root.after(0, lambda m=msg: self.view.log(m))
            self.view.root.after(0, lambda m=msg: self.view.set_status(m))

        except Exception as e:
            if not self.download_service.is_cancelled() and not self._pause_requested and attempt < max_retries:
                self.view.log(f"Connection lost: {str(e)}. Retrying in 5s...")
                time.sleep(5)
                self._download_worker(request, attempt + 1, max_retries)
            else:
                self._download_in_progress = False
                if self._pause_requested:
                    self._pending_request = request
                    msg = "Download paused. Use 'Resume' to continue."
                elif self.download_service.is_cancelled():
                    self._pending_request = None
                    self.download_service.cleanup_partial_files(request.save_path)
                    msg = "Download cancelled."
                else:
                    self.view.show_error("Error", f"Download failed after {max_retries} attempts: {str(e)}")
                    msg = "Error during download"
                self.view.root.after(0, lambda m=msg: self.view.set_status(m))

    def cancel_download(self):
        """Fully cancel the in-progress download and delete partial files."""
        if self._download_in_progress:
            self._pause_requested = False
            self._pending_request = None
            self.download_service.cancel()
            self.view.log("Cancelling download...")
        else:
            self.view.show_info("Info", "No download in progress.")

    def pause_download(self):
        """Pause the in-progress download (keeps partial files for resume)."""
        if self._download_in_progress:
            self._pause_requested = True
            self.download_service.cancel()
            self.view.log("Pausing download...")
        else:
            self.view.show_info("Info", "No download in progress.")

    def resume_download(self):
        """Resume a previously paused download from where it left off."""
        if self._download_in_progress:
            return
        if self._pending_request is None:
            self.view.show_info("Info", "Nothing to resume.")
            return
        request = self._pending_request
        self._pending_request = None
        self._pause_requested = False
        self.download_service.reset_cancel()
        threading.Thread(target=self._download_worker, args=(request,), daemon=True).start()
