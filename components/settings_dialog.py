import tkinter as tk
from tkinter import filedialog

import ttkbootstrap as tb
from ttkbootstrap.constants import *


class SettingsDialog(tb.Toplevel):
    """
    Modal dialog for changing the theme and the default download folder.
    Changes persist to settings.json.
    """

    def __init__(self, master, controller):
        super().__init__(master)
        self.controller = controller

        self.title("Settings")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        settings = controller.settings

        frame = tb.Frame(self, padding=20)
        frame.pack(fill=BOTH, expand=True)

        # --- Theme -------------------------------------------------
        tb.Label(frame, text="Theme", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky=W, pady=(0, 4)
        )
        theme_names = sorted(tb.Style().theme_names())
        current = settings.theme_preference if settings.theme_preference in theme_names else "darkly"
        self.theme_var = tk.StringVar(value=current)
        tb.Combobox(
            frame,
            textvariable=self.theme_var,
            values=theme_names,
            state="readonly",
            width=26,
        ).grid(row=1, column=0, sticky=EW, pady=(0, 12))

        # --- Default folder ----------------------------------------
        tb.Label(frame, text="Default download folder", font=("Segoe UI", 10, "bold")).grid(
            row=2, column=0, sticky=W, pady=(0, 4)
        )
        self.folder_var = tk.StringVar(value=settings.last_download_path)
        tb.Entry(frame, textvariable=self.folder_var, width=30).grid(
            row=3, column=0, sticky=EW
        )
        tb.Button(frame, text="Browse...", bootstyle=SECONDARY, command=self._browse).grid(
            row=3, column=1, padx=(8, 0)
        )

        tb.Label(
            frame,
            text="Note: the theme applies fully on the next launch.",
            bootstyle="secondary",
            font=("Segoe UI", 9),
        ).grid(row=4, column=0, columnspan=2, sticky=W, pady=(12, 0))

        # --- Actions ------------------------------------------------
        btns = tb.Frame(frame)
        btns.grid(row=5, column=0, columnspan=2, sticky=E, pady=(16, 0))
        tb.Button(btns, text="Cancel", bootstyle=SECONDARY, command=self.destroy).pack(
            side=LEFT, padx=(0, 8)
        )
        tb.Button(btns, text="Save", bootstyle=SUCCESS, command=self._save).pack(side=LEFT)

        # Center over parent
        self.update_idletasks()
        x = master.winfo_rootx() + (max(master.winfo_width(), 1) - self.winfo_reqwidth()) // 2
        y = master.winfo_rooty() + (max(master.winfo_height(), 1) - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _browse(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_var.set(folder)

    def _save(self):
        self.controller.apply_settings(self.theme_var.get(), self.folder_var.get())
        self.destroy()
