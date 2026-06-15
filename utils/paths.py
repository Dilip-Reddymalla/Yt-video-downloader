import sys
import os
from pathlib import Path

def get_app_root() -> Path:
    """
    Returns the root directory of the application.
    If running as a compiled PyInstaller .exe, it returns the folder containing the .exe.
    If running as a Python script, it returns the project root folder.
    """
    if getattr(sys, 'frozen', False):
        # PyInstaller creates a temp folder and stores path in _MEIPASS, 
        # but we want the actual directory where the user placed the .exe.
        return Path(os.path.dirname(sys.executable))
    else:
        # We assume this file is in utils/paths.py, so parent.parent is the root
        return Path(__file__).parent.parent
