import logging
import logging.handlers

import ttkbootstrap as tb

from ui import YTDLPApp
from controller import AppController
from services.settings_service import SettingsService
from utils.paths import get_app_root


def setup_logging():
    """Configure rotating file logging under config/logs/app.log."""
    log_dir = get_app_root() / "config" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logging.getLogger().setLevel(logging.INFO)
    logging.getLogger().addHandler(handler)


def _resolve_theme(preferred: str) -> str:
    """Return a valid ttkbootstrap theme, falling back to 'darkly'."""
    try:
        themes = set(tb.Style().theme_names())
        return preferred if preferred in themes else "darkly"
    except Exception:
        return "darkly"


def main():
    setup_logging()
    theme = _resolve_theme(SettingsService().load_settings().theme_preference)

    root = tb.Window(themename=theme)
    controller = AppController()
    app = YTDLPApp(root, controller)
    controller.set_view(app)
    controller.initialize()
    root.mainloop()


if __name__ == "__main__":
    main()
