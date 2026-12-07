import os
import subprocess
import tkinter as tk

import ttkbootstrap as tb
from ttkbootstrap.constants import *

class HistoryPanel(tb.Frame):
    """
    Component responsible for displaying downloaded videos in a sortable,
    filterable grid.
    """

    _SORT_KEYS = {
        "timestamp": lambda e: e.timestamp,
        "title": lambda e: e.title.lower(),
        "size": lambda e: e.file_size_bytes,
        "path": lambda e: e.file_path.lower(),
    }

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._entries = []
        self._sort_col = None
        self._sort_reverse = False

        # Header
        header = tb.Label(self, text="Download History", font=("Segoe UI", 16, "bold"))
        header.grid(row=0, column=0, sticky=W, pady=(0, 6))

        # Filter row
        filter_row = tb.Frame(self)
        filter_row.grid(row=1, column=0, sticky=EW, pady=(0, 6))
        tb.Label(filter_row, text="Filter:").pack(side=LEFT)
        self.filter_var = tk.StringVar()
        self.filter_entry = tb.Entry(filter_row, textvariable=self.filter_var)
        self.filter_entry.pack(side=LEFT, fill=X, expand=True, padx=(6, 0))
        self.filter_var.trace_add("write", lambda *a: self._apply_filter())

        # Treeview (Data Grid)
        columns = ("timestamp", "title", "size", "path")
        self.tree = tb.Treeview(self, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("timestamp", text="Date", command=lambda: self._sort_by("timestamp"))
        self.tree.heading("title", text="Video Title", command=lambda: self._sort_by("title"))
        self.tree.heading("size", text="Size (MB)", command=lambda: self._sort_by("size"))
        self.tree.heading("path", text="File Path", command=lambda: self._sort_by("path"))

        self.tree.column("timestamp", width=150, anchor=W)
        self.tree.column("title", width=300, anchor=W)
        self.tree.column("size", width=100, anchor=E)
        self.tree.column("path", width=300, anchor=W)

        # Scrollbar
        scrollbar = tb.Scrollbar(self, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=2, column=0, sticky=NSEW)
        scrollbar.grid(row=2, column=1, sticky=NS)

        # Right-click context menu
        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_command(label="Open File Location", command=self._open_file_location)
        self.tree.bind("<Button-3>", self._show_context_menu)
        
        # Double click to open folder
        self.tree.bind("<Double-1>", lambda e: self._open_file_location())

    # ----------------------------------------------------------
    # Filtering / sorting
    # ----------------------------------------------------------
    def _apply_filter(self):
        self._repopulate()

    def _sort_by(self, column):
        if self._sort_col == column:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_col = column
            self._sort_reverse = False
        keyfn = self._SORT_KEYS[column]
        self._entries.sort(key=keyfn, reverse=self._sort_reverse)
        self._repopulate()

    def _repopulate(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = self.filter_var.get().strip().lower()

        for entry in self._entries:
            if query:
                haystack = " ".join(
                    [entry.title, entry.file_path, entry.url, entry.timestamp]
                ).lower()
                if query not in haystack:
                    continue

            size_mb = f"{entry.file_size_bytes / (1024 * 1024):.1f} MB" if entry.file_size_bytes else "Unknown"
            try:
                dt = entry.timestamp.replace('T', ' ')
            except Exception:
                dt = entry.timestamp
            self.tree.insert("", "end", values=(dt, entry.title, size_mb, entry.file_path))

    def load_history(self, history_entries):
        self._entries = list(history_entries)
        self._sort_col = None
        self._sort_reverse = False
        self._repopulate()

    # ----------------------------------------------------------
    # Context menu
    # ----------------------------------------------------------
    def _show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.menu.tk_popup(event.x_root, event.y_root)

    def _open_file_location(self):
        selected = self.tree.selection()
        if not selected:
            return
        
        item = self.tree.item(selected[0])
        file_path = item['values'][3]
        
        if os.path.exists(file_path):
            # Windows specific explorer selection (argument list avoids quoting/injection issues)
            subprocess.Popen(["explorer", "/select,", os.path.normpath(file_path)])
        else:
            # Fallback if file was deleted
            folder = os.path.dirname(file_path)
            if os.path.exists(folder):
                os.startfile(folder)
