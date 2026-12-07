import tkinter as tk
import tkinter.messagebox as messagebox
from tkinter import filedialog

from utils.theme import current, mode_for


class SettingsDialog(tk.Toplevel):
    """Small Tk settings dialog: appearance (dark/light) and default folder."""

    def __init__(self, master, controller):
        super().__init__(master)
        self.controller = controller
        c = current()

        self.title("Settings")
        self.configure(bg=c["app"])
        self.transient(master)
        self.resizable(False, False)
        self.grab_set()

        pad = 16
        frame = tk.Frame(self, bg=c["app"])
        frame.pack(fill="both", expand=True, padx=pad, pady=pad)

        # Appearance
        tk.Label(frame, text="Appearance", bg=c["app"], fg=c["text"],
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        mode = mode_for(controller.settings.theme_preference)
        self.mode_var = tk.StringVar(value="Dark" if mode == "dark" else "Light")
        self._mode_menu = tk.Menu(frame, tearoff=0, bg=c["field"], fg=c["text"],
                                  activebackground=c["accent"], activeforeground="#ffffff")
        for choice in ("Dark", "Light"):
            self._mode_menu.add_command(label=choice,
                                        command=lambda v=choice: self.mode_var.set(v))
        tk.Menubutton(frame, textvariable=self.mode_var, bg=c["field"], fg=c["text"],
                      relief="flat", anchor="w", menu=self._mode_menu, cursor="hand2",
                      highlightthickness=1, highlightbackground=c["border"], width=20).grid(
            row=1, column=0, sticky="w", pady=(4, 12))

        # Default folder
        tk.Label(frame, text="Default download folder", bg=c["app"], fg=c["text"],
                 font=("Segoe UI", 10, "bold")).grid(row=2, column=0, sticky="w")
        self.folder_var = tk.StringVar(value=controller.settings.last_download_path)
        tk.Entry(frame, textvariable=self.folder_var, bg=c["field"], fg=c["text"],
                 insertbackground=c["text"], relief="flat", width=34).grid(
            row=3, column=0, sticky="ew")
        tk.Button(frame, text="Browse...", command=self._browse,
                  bg=c["card"], fg=c["text"], relief="flat", cursor="hand2").grid(
            row=3, column=1, padx=(8, 0))

        tk.Label(frame, text="Appearance applies on the next launch.",
                 bg=c["app"], fg=c["muted"], font=("Segoe UI", 9)).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(14, 0))

        btns = tk.Frame(frame, bg=c["app"])
        btns.grid(row=5, column=0, columnspan=2, sticky="e", pady=(16, 0))
        tk.Button(btns, text="Cancel", command=self.destroy,
                  bg=c["card"], fg=c["text"], relief="flat", cursor="hand2").pack(
            side="left", padx=(0, 8))
        tk.Button(btns, text="Save", command=self._save,
                  bg=c["accent"], fg="#ffffff", relief="flat", cursor="hand2",
                  font=("Segoe UI", 10, "bold")).pack(side="left")

        self.update_idletasks()
        x = master.winfo_rootx() + (max(master.winfo_width(), 1) - self.winfo_reqwidth()) // 2
        y = master.winfo_rooty() + (max(master.winfo_height(), 1) - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _browse(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_var.set(folder)

    def _save(self):
        old_mode = mode_for(self.controller.settings.theme_preference)
        new_mode = "dark" if self.mode_var.get() == "Dark" else "light"
        theme = "darkly" if new_mode == "dark" else "litera"

        self.controller.apply_settings(theme, self.folder_var.get())
        self.destroy()

        if new_mode != old_mode:
            do_restart = messagebox.askyesno(
                "Appearance changed",
                "The new appearance applies on restart.\n\nRestart now?",
            )
            if do_restart:
                self.controller.restart()
