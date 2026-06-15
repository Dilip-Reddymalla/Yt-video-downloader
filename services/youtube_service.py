from yt_dlp import YoutubeDL
from models import VideoInfoModel
from utils.helpers import seconds_to_time

class YouTubeService:
    """
    Handles all communication with yt-dlp.

    The UI should never call YoutubeDL directly.
    """

    def __init__(self):
        self.info_options = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
        }

    def set_ffmpeg_path(self, path):
        self.info_options["ffmpeg_location"] = path

    def fetch_raw_info(self, url):
        """
        Return the raw yt-dlp dictionary.

        This method is intended for services that still need
        access to the original yt-dlp metadata.
        """
        with YoutubeDL(self.info_options) as ydl:
            return ydl.extract_info(url, download=False)
        

    def fetch_video_info(self, url):
        """
        Fetch a URL and return a VideoInfoModel.
        """

        raw_info = self.fetch_raw_info(url)

        return self._build_video_model(raw_info)

    def _build_video_model(self, info: dict) -> VideoInfoModel:
        """
        Convert a raw yt-dlp dictionary into a UI-friendly model.
        """

        model = VideoInfoModel()

        model.raw_info = info

        model.title = info.get("title") or "-"

        model.channel = (
            info.get("uploader")
            or info.get("channel")
            or "-"
        )

        duration = info.get("duration")

        model.duration = (
            seconds_to_time(duration)
            if duration
            else "Unknown"
        )

        views = info.get("view_count")

        model.views = (
            f"{views:,}"
            if isinstance(views, int)
            else "Unknown"
        )

        upload = info.get("upload_date")

        if upload:
            model.upload_date = (
                f"{upload[:4]}-{upload[4:6]}-{upload[6:]}"
            )

        model.thumbnail = info.get("thumbnail")

        max_height = None
        
        model.qualities = self._extract_qualities(info)

        model.is_playlist = bool(info.get("entries"))

        model.playlist_entries = info.get("entries", [])

        return model
    
    def _extract_qualities(self, info: dict) -> list['QualityOption']:
        """
        Extract available video qualities from a yt-dlp info dictionary.

        Returns a sorted list of QualityOption objects.
        """
        from models import QualityOption
        
        formats = info.get("formats", [])
        
        # If no formats exist (e.g., flat playlist extraction), return generic standard profiles
        if not formats:
            return [
                QualityOption(label="Audio Only", format_selector="bestaudio/best", height=0, extension="m4a"),
                QualityOption(label="360p (Max)", format_selector="bestvideo[height<=360]+bestaudio/best", height=360, extension="mp4"),
                QualityOption(label="480p (Max)", format_selector="bestvideo[height<=480]+bestaudio/best", height=480, extension="mp4"),
                QualityOption(label="720p (Max)", format_selector="bestvideo[height<=720]+bestaudio/best", height=720, extension="mp4"),
                QualityOption(label="1080p (Max)", format_selector="bestvideo[height<=1080]+bestaudio/best", height=1080, extension="mp4"),
                QualityOption(label="Highest Quality", format_selector="bestvideo+bestaudio/best", height=9999, extension="best"),
            ]

        qualities_dict = {}

        # Always provide Audio Only and Highest Quality for single videos too
        qualities_dict["Audio Only"] = QualityOption(label="Audio Only", format_selector="bestaudio/best", height=0, extension="m4a")
        qualities_dict["Highest Quality"] = QualityOption(label="Highest Quality", format_selector="bestvideo+bestaudio/best", height=9999, extension="best")

        for fmt in formats:
            height = fmt.get("height")
            ext = fmt.get("ext")
            vcodec = fmt.get("vcodec")

            if not height or vcodec == "none":
                continue

            key = f"{height}p ({ext})"

            if key not in qualities_dict:
                qualities_dict[key] = QualityOption(
                    label=key,
                    format_selector=f"bestvideo[height<={height}]+bestaudio/best",
                    height=height,
                    extension=ext,
                    fps=fmt.get("fps"),
                    filesize=fmt.get("filesize") or fmt.get("filesize_approx"),
                    video_codec=vcodec
                )

        return sorted(qualities_dict.values(), key=lambda q: (q.height, q.extension))
    
    