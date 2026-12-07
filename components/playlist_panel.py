import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from utils.helpers import theme_colors


class PlaylistPanel:
    """Scrollable playlist component."""

    HEIGHT = 220

    def __init__(self, parent):

        self.entries = []

        self.frame = tb.LabelFrame(
            parent,
            text="Playlist"
        )

        colors = theme_colors()

        self.canvas = tk.Canvas(
            self.frame,
            height=self.HEIGHT,
            bg=colors["bg"],
            highlightthickness=0,
            bd=0
        )

        self.scrollbar = tb.Scrollbar(
            self.frame,
            orient="vertical",
            command=self.canvas.yview
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set
        )

        self.scrollable = tb.Frame(self.canvas)

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=self.scrollable,
            anchor="nw"
        )

        self.canvas.pack(
            side=LEFT,
            fill=BOTH,
            expand=True
        )

        self.scrollbar.pack(
            side=RIGHT,
            fill=Y
        )

        self.scrollable.bind(
            "<Configure>",
            self._on_frame_configure
        )

        self.canvas.bind(
            "<Configure>",
            self._on_canvas_configure
        )

        # Mouse wheel support
        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
            add="+"
        )

    # --------------------------------------------------

    def _on_frame_configure(self, event):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(
            self.window_id,
            width=event.width
        )

    def _on_mousewheel(self, event):
        widget = self.canvas.winfo_containing(event.x_root, event.y_root)
        if widget == self.canvas or (widget and str(widget).startswith(str(self.scrollable))):
            self.canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

    # --------------------------------------------------

    def show(self, before_widget):

        if not self.frame.winfo_ismapped():
            self.frame.pack(
                fill=X,
                padx=15,
                pady=5,
                before=before_widget
            )

    def hide(self):

        self.frame.pack_forget()

    # --------------------------------------------------

    def clear(self):

        for widget in self.scrollable.winfo_children():
            widget.destroy()

        self.entries.clear()

    # --------------------------------------------------

    def populate(self, entries):

        self.clear()

        for idx, entry in enumerate(entries, start=1):

            var = tk.BooleanVar(value=True)

            chk = tb.Checkbutton(
                self.scrollable,
                text=f"{idx}. {entry.get('title', 'Unknown Title')}",
                variable=var,
                bootstyle="round-toggle"
            )

            chk.pack(
                anchor=W,
                fill=X,
                padx=5,
                pady=2
            )

            self.entries.append(
                (var, idx)
            )

        # Force geometry update
        self.scrollable.update_idletasks()

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    # --------------------------------------------------

    def get_selected_items(self):

        return [
            str(idx)
            for var, idx in self.entries
            if var.get()
        ]