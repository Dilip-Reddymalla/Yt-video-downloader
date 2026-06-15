from dataclasses import dataclass
from typing import Optional

@dataclass
class HistoryEntry:
    """
    Represents a successfully downloaded video.
    """
    title: str
    url: str
    file_path: str
    timestamp: str  # ISO format string
    file_size_bytes: int
