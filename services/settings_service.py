import json
import logging
from pathlib import Path
from models import SettingsModel
from utils.paths import get_app_root

logger = logging.getLogger(__name__)

class SettingsService:
    """
    Handles reading and writing user preferences to disk.
    """
    def __init__(self):
        self.config_dir = get_app_root() / "config"
        self.config_dir.mkdir(exist_ok=True)
        self.config_file = self.config_dir / "settings.json"

    def load_settings(self) -> SettingsModel:
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Filter out any old/invalid keys from the json before unpacking
                    valid_keys = SettingsModel.__dataclass_fields__.keys()
                    filtered_data = {k: v for k, v in data.items() if k in valid_keys}
                    return SettingsModel(**filtered_data)
            except Exception:
                logger.exception("Failed to load settings from %s", self.config_file)
        return SettingsModel()

    def save_settings(self, settings: SettingsModel):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(settings.__dict__, f, indent=4)
        except Exception:
            logger.exception("Failed to save settings to %s", self.config_file)
