from dataclasses import dataclass
import os

@dataclass
class SettingsModel:
    """
    Represents the persistent application settings.
    """
    last_download_path: str = ""
    theme_preference: str = "darkly"
    
    def __post_init__(self):
        if not self.last_download_path:
            self.last_download_path = os.path.join(os.path.expanduser("~"), "Downloads")
