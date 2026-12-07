import ttkbootstrap as tb
from ttkbootstrap.constants import *

class Toolbar(tb.Frame):
    """
    Component responsible for the top toolbar.
    Contains the URL input, Fetch, Update App, and Settings buttons.
    """
    def __init__(self, parent, url_var, fetch_command, update_command, settings_command, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Configure columns: label(0) -> entry(1, expandable) -> buttons(2..4)
        self.columnconfigure(1, weight=1)

        tb.Label(
            self, 
            text="YouTube URL:", 
            font=("Segoe UI", 11, "bold")
        ).grid(row=0, column=0, padx=(0, 10), pady=10, sticky=W)
        
        self.url_entry = tb.Entry(
            self,
            textvariable=url_var,
            font=("Segoe UI", 11)
        )
        self.url_entry.grid(row=0, column=1, sticky=EW, padx=(0, 10), pady=10)
        # Pressing Enter in the URL box fetches the info
        self.url_entry.bind("<Return>", lambda e: fetch_command())
        
        tb.Button(
            self,
            text="Fetch",
            bootstyle=PRIMARY,
            command=fetch_command
        ).grid(row=0, column=2, pady=10)

        tb.Button(
            self,
            text="Update App",
            bootstyle=INFO,
            command=update_command
        ).grid(row=0, column=3, padx=(10, 0), pady=10)

        tb.Button(
            self,
            text="Settings",
            bootstyle=SECONDARY,
            command=settings_command
        ).grid(row=0, column=4, padx=(10, 0), pady=10)
