import json
import subprocess
import os

from models import VideoInfoModel


def _no_window_flags():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


class YouTubeService:
    """
    Fetches YouTube metadata by running the standalone `yt-dlp.exe` binary
    (the updatable engine) instead of an embedded Python library.
    """

    def __init__(self):
        self.engine_path = None
        self.ffmpeg_path = None

    def set_engine_path(self, path):
        self.engine_path = path

    def set_ffmpeg_path(self, path):
        self.ffmpeg_path = path

    def _run(self, args):
        if not self.engine_path or not os.path.exists(self.engine_path):
            raise Exception("The yt-dlp engine is not available.")
        cmd = [self.engine_path]
        env = dict(os.environ)
        if self.ffmpeg_path:
            cmd += ["--ffmpeg-location", self.ffmpeg_path]
            deno = os.path.join(self.ffmpeg_path, "deno.exe")
            if os.path.exists(deno):
                cmd += ["--js-runtimes", f"deno:{deno}"]
            env["PATH"] = self.ffmpeg_path + os.pathsep + env.get("PATH", "")
        cmd += args
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            **_no_window_flags(),
        )

    def fetch_raw_info(self, url):
        result = self._run([
            "--skip-download", "--dump-single-json", "--no-warnings",
            "--flat-playlist", url,
        ])
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise Exception(detail or "yt-dlp failed")
        return json.loads(result.stdout)

    def fetch_video_info(self, url):
        raw_info = self.fetch_raw_info(url)
        return self._build_video_model(raw_info)

    # ------------------------------------------------------------------
    # Model building (shared with the previous library-based implementation)
    # ------------------------------------------------------------------
    def _build_video_model(self, info: dict) -> VideoInfoModel:
        model = VideoInfoModel()
        model.raw_info = info
        model.title = info.get("title") or "-"
        model.channel = info.get("uploader") or info.get("channel") or "-"

        duration = info.get("duration")
        model.duration = self._seconds_to_time(duration) if duration else "Unknown"

        views = info.get("view_count")
        model.views = f"{views:,}" if isinstance(views, int) else "Unknown"

        upload = info.get("upload_date")
        if upload:
            model.upload_date = f"{upload[:4]}-{upload[4:6]}-{upload[6:]}"

        model.thumbnail = info.get("thumbnail")
        model.qualities = self._extract_qualities(info)
        model.is_playlist = bool(info.get("entries"))
        model.playlist_entries = info.get("entries", [])
        return model

    def _seconds_to_time(self, seconds):
        hours, rem = divmod(int(seconds), 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"

    def _extract_qualities(self, info):
        from models import QualityOption
        formats = info.get("formats", [])
        if not formats:
            return [
                QualityOption(label="Audio Only", format_selector="bestaudio/best", height=0, extension="m4a"),
                QualityOption(label="360p (Max)", format_selector="bestvideo[height<=360]+bestaudio/best", height=360, extension="mp4"),
                QualityOption(label="480p (Max)", format_selector="bestvideo[height<=480]+bestaudio/best", height=480, extension="mp4"),
                QualityOption(label="720p (Max)", format_selector="bestvideo[height<=720]+bestaudio/best", height=720, extension="mp4"),
                QualityOption(label="1080p (Max)", format_selector="bestvideo[height<=1080]+bestaudio/best", height=1080, extension="mp4"),
                QualityOption(label="Highest Quality", format_selector="bestvideo+bestaudio/best", height=9999, extension="best"),
            ]
        qualities = {}
        qualities["Audio Only"] = QualityOption(label="Audio Only", format_selector="bestaudio/best", height=0, extension="m4a")
        qualities["Highest Quality"] = QualityOption(label="Highest Quality", format_selector="bestvideo+bestaudio/best", height=9999, extension="best")
        for fmt in formats:
            height = fmt.get("height")
            ext = fmt.get("ext")
            vcodec = fmt.get("vcodec")
            if not height or vcodec == "none":
                continue
            key = f"{height}p ({ext})"
            if key not in qualities:
                qualities[key] = QualityOption(
                    label=key,
                    format_selector=f"bestvideo[height<={height}]+bestaudio/best",
                    height=height,
                    extension=ext,
                    fps=fmt.get("fps"),
                    filesize=fmt.get("filesize") or fmt.get("filesize_approx"),
                    video_codec=vcodec,
                )
        return sorted(qualities.values(), key=lambda q: (q.height, q.extension))
