import logging
import logging.handlers
import tkinter as tk

from ui import YTDLPApp
from controller import AppController
from services.settings_service import SettingsService
from utils.paths import get_app_root
from utils.theme import current, set_current, mode_for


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


def main():
    setup_logging()
    settings = SettingsService().load_settings()
    set_current(mode_for(settings.theme_preference))

    root = tk.Tk()
    root.configure(bg=current()["app"])
    controller = AppController()
    app = YTDLPApp(root, controller)
    controller.set_view(app)
    controller.initialize()
    root.mainloop()


if __name__ == "__main__":
    main()
