import os
import subprocess
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

class HistoryPanel(tb.Frame):
    """
    Component responsible for displaying downloaded videos in a grid format.
    """
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        header = tb.Label(self, text="Download History", font=("Segoe UI", 16, "bold"))
        header.grid(row=0, column=0, sticky=W, pady=(0, 10))

        # Treeview (Data Grid)
        columns = ("timestamp", "title", "size", "path")
        self.tree = tb.Treeview(self, columns=columns, show="headings", selectmode="browse")
        
        self.tree.heading("timestamp", text="Date")
        self.tree.heading("title", text="Video Title")
        self.tree.heading("size", text="Size (MB)")
        self.tree.heading("path", text="File Path")

        self.tree.column("timestamp", width=150, anchor=W)
        self.tree.column("title", width=300, anchor=W)
        self.tree.column("size", width=100, anchor=E)
        self.tree.column("path", width=300, anchor=W)

        # Scrollbar
        scrollbar = tb.Scrollbar(self, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.grid(row=1, column=0, sticky=NSEW)
        scrollbar.grid(row=1, column=1, sticky=NS)

        # Right-click context menu
        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_command(label="Open File Location", command=self._open_file_location)
        self.tree.bind("<Button-3>", self._show_context_menu)
        
        # Double click to open folder
        self.tree.bind("<Double-1>", lambda e: self._open_file_location())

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

    def load_history(self, history_entries):
        # Clear existing
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for entry in history_entries:
            size_mb = f"{entry.file_size_bytes / (1024*1024):.1f} MB" if entry.file_size_bytes else "Unknown"
            # Format timestamp nicely
            try:
                dt = entry.timestamp.replace('T', ' ')
            except:
                dt = entry.timestamp
                
            self.tree.insert("", "end", values=(dt, entry.title, size_mb, entry.file_path))
