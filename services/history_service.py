import json
import logging
from pathlib import Path
from typing import List
from models import HistoryEntry
from datetime import datetime
from utils.paths import get_app_root

logger = logging.getLogger(__name__)

class HistoryService:
    """
    Manages the persistent history of downloaded videos.
    """
    def __init__(self):
        self.config_dir = get_app_root() / "config"
        self.config_dir.mkdir(exist_ok=True)
        self.history_file = self.config_dir / "history.json"

    def load_history(self) -> List[HistoryEntry]:
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return [HistoryEntry(**item) for item in data]
            except Exception:
                logger.exception("Failed to load download history from %s", self.history_file)
        return []

    def save_history(self, history: List[HistoryEntry]):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump([entry.__dict__ for entry in history], f, indent=4)
        except Exception:
            logger.exception("Failed to save download history to %s", self.history_file)

    def add_entry(self, title: str, url: str, file_path: str, size: int) -> List[HistoryEntry]:
        history = self.load_history()
        entry = HistoryEntry(
            title=title,
            url=url,
            file_path=file_path,
            timestamp=datetime.now().isoformat(timespec='seconds'),
            file_size_bytes=size
        )
        history.insert(0, entry) # Add to top
        self.save_history(history)
        return history
