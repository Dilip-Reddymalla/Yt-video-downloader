import os
from yt_dlp import YoutubeDL
from models import QualityOption
from models import DownloadRequest


class DownloadService:
    """
    Handles all downloading through yt-dlp.

    The UI should never directly communicate
    with YoutubeDL.
    """

    def __init__(self):
        self.ffmpeg_path = None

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
            ydl_opts["writethumbnail"] = True
            ydl_opts["postprocessors"].append({
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            })
            ydl_opts["postprocessors"].append({
                "key": "EmbedThumbnail",
            })

        finished_files = []

        def _wrapped_hook(d):
            # Capture each finished file so the controller can report real sizes.
            if d.get("status") == "finished":
                fp = d.get("info_dict", {}).get("filepath")
                if fp and fp not in finished_files:
                    finished_files.append(fp)
            if progress_hook:
                progress_hook(d)

        if progress_hook:
            ydl_opts["progress_hooks"] = [_wrapped_hook]
        else:
            ydl_opts["progress_hooks"] = [_wrapped_hook]

        if request.playlist_items:
            ydl_opts["playlist_items"] = ",".join(request.playlist_items)

        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([request.url])

        return list(finished_files)