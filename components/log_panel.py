import tkinter as tk
from tkinter import END
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import datetime

from utils.helpers import theme_colors

class LogPanel(tb.Frame):
    """
    Component responsible for displaying application logs.
    Handles thread-safe updates to the text widget and formatting.
    """
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

        colors = theme_colors()
        self.log_box = tk.Text(
            self,
            height=12,
            bg=colors["bg"],
            fg=colors["fg"],
            insertbackground=colors["fg"],
            relief="flat",
            bd=0,
        )
        self.log_box.pack(fill=BOTH, expand=True)
        
        # Configure tags for future text styling (colors, levels, etc.)
        self.log_box.tag_configure("info", foreground=colors["fg"])
        self.log_box.tag_configure("error", foreground="red")
        self.log_box.tag_configure("timestamp", foreground="gray")

    def log(self, text, level="info"):
        """
        Thread-safe logging method.
        """
        # Always use after() to ensure thread safety when modifying widgets
        self.after(0, self._append_log, text, level)

    def _append_log(self, text, level):
        timestamp = datetime.datetime.now().strftime("[%H:%M:%S]")
        
        # Enable state if we ever make it readonly, but default Text is normal
        self.log_box.insert(END, timestamp + " ", "timestamp")
        self.log_box.insert(END, text + "\n", level)
        self.log_box.see(END)
