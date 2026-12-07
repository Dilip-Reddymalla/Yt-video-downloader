import os
import threading
from pathlib import Path
from yt_dlp import YoutubeDL
from models import QualityOption
from models import DownloadRequest


class DownloadCancelled(Exception):
    """Raised internally when the user cancels an in-progress download."""


class DownloadService:
    """
    Handles all downloading through yt-dlp.

    The UI should never directly communicate
    with YoutubeDL.
    """

    def __init__(self):
        self.ffmpeg_path = None
        self._cancel_requested = threading.Event()

    def cancel(self):
        """Request cancellation of the current download (thread-safe)."""
        self._cancel_requested.set()

    def is_cancelled(self) -> bool:
        return self._cancel_requested.is_set()

    def cleanup_partial_files(self, save_path):
        """
        Remove incomplete .part/.ytdl files yt-dlp leaves behind after a
        cancelled or paused+aborted download. Called on full cancel.
        """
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
        """
        Remove thumbnail/fragment leftovers that share a downloaded video's
        base name (e.g. title.webp, title.png), plus any .part/.ytdl files.
        The actual downloaded video files are kept.
        """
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

    def set_ffmpeg_path(self, path):
        self.ffmpeg_path = path

    def download(
        self,
        request: DownloadRequest,
        progress_hook=None,
    ):
        """
        Download a video or playlist.
        """

        if request.is_playlist:
            outtmpl = os.path.join(
                request.save_path,
                "%(playlist_title)s",
                "%(playlist_index)s - %(title)s.%(ext)s"
            )
        else:
            outtmpl = os.path.join(
                request.save_path,
                "%(title)s.%(ext)s"
            )

        is_audio_only = request.quality.format_selector == "bestaudio/best"

        ydl_opts = {
            "format": request.quality.format_selector,
            "outtmpl": outtmpl,
            "noplaylist": False,
            "compat_opts": set(["no-live-chat"]),
            "subtitleslangs": ["en", "en.*", "-live_chat"],
            "postprocessors": [],
        }

        if self.ffmpeg_path:
            ydl_opts["ffmpeg_location"] = self.ffmpeg_path

        if is_audio_only:
            ydl_opts["postprocessors"].append({
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            })
            ydl_opts["writethumbnail"] = True
            ydl_opts["postprocessors"].append({
                "key": "EmbedThumbnail",
            })
        else:
            ydl_opts["merge_output_format"] = "mp4"
            ydl_opts["writesubtitles"] = True
            ydl_opts["embedsubtitles"] = True
            ydl_opts["subtitlesformat"] = "vtt"
            ydl_opts["writethumbnail"] = True
            ydl_opts["postprocessors"].append({
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            })
            ydl_opts["postprocessors"].append({
                "key": "EmbedThumbnail",
            })

        # Clear any stale cancellation request before starting.
        self._cancel_requested.clear()

        finished_files = []

        def _wrapped_hook(d):
            if self._cancel_requested.is_set():
                raise DownloadCancelled()
            # Capture each finished file so the controller can report real sizes.
            if d.get("status") == "finished":
                fp = d.get("info_dict", {}).get("filepath")
                if fp and fp not in finished_files:
                    finished_files.append(fp)
            if progress_hook:
                progress_hook(d)

        ydl_opts["progress_hooks"] = [_wrapped_hook]

        if request.playlist_items:
            ydl_opts["playlist_items"] = ",".join(request.playlist_items)

        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([request.url])

        return list(finished_files)