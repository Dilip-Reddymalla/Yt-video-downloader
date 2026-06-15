from dataclasses import dataclass, field

from models.quality_option import QualityOption


@dataclass(slots=True)
class VideoInfoModel:
    """
    Represents all information the UI needs to display
    after fetching a YouTube URL.

    The UI should consume this model instead of directly
    reading yt-dlp dictionaries.
    """

    # -------------------------
    # Basic information
    # -------------------------

    title: str = "-"
    channel: str = "-"
    duration: str = "Unknown"
    views: str = "Unknown"
    upload_date: str = "Unknown"

    # -------------------------
    # Media
    # -------------------------

    thumbnail: str | None = None
    max_resolution: str = "Unknown"

    # -------------------------
    # Download information
    # -------------------------

    qualities: list[QualityOption] = field(default_factory=list)

    # -------------------------
    # Playlist
    # -------------------------

    is_playlist: bool = False
    playlist_entries: list = field(default_factory=list)

    # -------------------------
    # Raw yt-dlp response
    # Temporary during migration.
    # Will disappear later.
    # -------------------------

    raw_info: dict | None = None