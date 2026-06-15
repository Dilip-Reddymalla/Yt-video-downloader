import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *


class StatusBar(tb.Frame):
    """
    A persistent status bar at the bottom of the window
    for showing current state, speed, ETA, etc.
    """
    def __init__(self, parent, padding=5, **kwargs):
        super().__init__(parent, padding=padding, **kwargs)

        # Apply a distinct bootstyle or rely on the theme defaults
        self.status_var = tk.StringVar(value="Ready")

        self.label = tb.Label(
            self,
            textvariable=self.status_var,
            font=("Segoe UI", 9)
        )
        self.label.pack(side=LEFT, fill=X, expand=True, padx=5)

    def set_status(self, text: str):
        self.status_var.set(text)
