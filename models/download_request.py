from dataclasses import dataclass
from typing import Optional
from models.quality_option import QualityOption

@dataclass
class DownloadRequest:
    """
    Encapsulates all user choices for a download operation.
    Contains no UI or yt-dlp specific logic.
    """
    url: str
    save_path: str
    quality: QualityOption
    playlist_items: Optional[list[str]] = None
    is_playlist: bool = False
