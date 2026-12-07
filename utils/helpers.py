from utils.theme import current


def seconds_to_time(seconds):
    if not seconds:
        return "-"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours:
        return f"{hours}:{minutes:02}:{secs:02}"

    return f"{minutes}:{secs:02}"


def theme_colors():
    """
    Return the active theme's background/foreground colors.

    Raw tkinter widgets (Canvas, Text) do not inherit a theme automatically,
    so they must be colored explicitly to match the current palette.
    """
    pal = current()
    return {"bg": pal["app"], "fg": pal["text"]}


def cleanup_thumbnail_cache(days=7):
    """Remove cached thumbnails older than the given number of days."""
    import time
    from pathlib import Path
    from utils.paths import get_app_root

    try:
        cache_dir = get_app_root() / "config" / "cache"
        if not cache_dir.exists():
            return
        cutoff = time.time() - (days * 86400)
        for file in cache_dir.iterdir():
            if file.is_file() and file.suffix == ".jpg":
                try:
                    if file.stat().st_mtime < cutoff:
                        file.unlink()
                except Exception:
                    pass
    except Exception:
        pass


def restart_app():
    """Restart the application cleanly (used after an appearance change)."""
    import sys
    import os
    import subprocess

    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        if getattr(sys, "frozen", False):
            subprocess.Popen([sys.executable])
        else:
            script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app.py")
            subprocess.Popen([sys.executable, os.path.abspath(script)], creationflags=flags)
    except Exception:
        pass
    sys.exit(0)
