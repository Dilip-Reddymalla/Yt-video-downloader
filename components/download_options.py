import tkinter as tk
from tkinter import filedialog
import ttkbootstrap as tb
from ttkbootstrap.constants import *

class DownloadOptionsPanel(tb.Frame):
    """
    Component responsible for download settings.
    Owns the target folder, quality selection, and the Start Download button.
    """
    def __init__(self, parent, path_var, quality_var, start_command, path_changed_callback=None, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.path_var = path_var
        self.quality_var = quality_var
        self.path_changed_callback = path_changed_callback
        
        # Layout columns
        self.columnconfigure(0, weight=3) # Path entry
        self.columnconfigure(1, weight=0) # Browse button
        self.columnconfigure(2, weight=1) # Quality dropdown
        self.columnconfigure(3, weight=0) # Download button

        # Labels (Row 0)
        tb.Label(self, text="Download Folder", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky=W, padx=(0, 5), pady=(0, 2))
        tb.Label(self, text="Quality", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky=W, padx=(10, 5), pady=(0, 2))

        # Inputs (Row 1)
        tb.Entry(self, textvariable=self.path_var).grid(row=1, column=0, sticky=EW, padx=(0, 5))
        tb.Button(self, text="Browse", bootstyle=SECONDARY, command=self._browse_path).grid(row=1, column=1, padx=(0, 10))
        
        self.quality_combo = tb.Combobox(self, textvariable=self.quality_var, state="readonly")
        self.quality_combo.grid(row=1, column=2, sticky=EW, padx=(10, 5))
        
        tb.Button(self, text="Start Download", bootstyle=(SUCCESS, OUTLINE), command=start_command).grid(row=1, column=3, padx=(10, 0))
        
    def _browse_path(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)
            if self.path_changed_callback:
                self.path_changed_callback(folder)

    def set_qualities(self, qualities):
        """Populates the combobox from a list of QualityOption objects."""
        quality_labels = [quality.label for quality in qualities]
        self.quality_combo.configure(values=quality_labels)
        
        if quality_labels:
            self.quality_var.set(quality_labels[-1])
        else:
            self.quality_var.set("")
