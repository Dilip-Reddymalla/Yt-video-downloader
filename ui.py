import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from utils.helpers import seconds_to_time, theme_colors
from components.video_info import VideoInfoPanel
from components.playlist_panel import PlaylistPanel
from components.log_panel import LogPanel
from components.progress_panel import ProgressPanel
from components.toolbar import Toolbar
from components.download_options import DownloadOptionsPanel
from components.status_bar import StatusBar
from components.history_panel import HistoryPanel


class ScrollableFrame(tb.Frame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        colors = theme_colors()
        self.canvas = tk.Canvas(self, bg=colors["bg"], highlightthickness=0, bd=0)
        self.scrollbar = tb.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable = tb.Frame(self.canvas)
        self.window_id = self.canvas.create_window((0, 0), window=self.scrollable, anchor="nw")
        
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)
        self.scrollbar.pack(side=RIGHT, fill=Y)
        
        self.scrollable.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window_id, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel, add="+")

    def _on_mousewheel(self, event):
        widget = self.winfo_containing(event.x_root, event.y_root)
        if widget == self.canvas or (widget and str(widget).startswith(str(self.scrollable))):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class YTDLPApp:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        
        self.root.title("YT Downloader")
        self.root.geometry("800x800")
        self.root.minsize(700, 600)

        # UI Variables
        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=self.controller.settings.last_download_path)
        self.quality_var = tk.StringVar()
        self.last_clipboard_text = ""

        self.build_ui()
        self.root.after(500, self._check_clipboard)
        self._bind_shortcuts()

    def _bind_shortcuts(self):
        # Ctrl+Enter -> start download
        self.root.bind_all("<Control-Return>", lambda e: self._trigger_start())
        # Ctrl+P -> pause, Ctrl+R -> resume
        for seq in ("<Control-p>", "<Control-P>"):
            self.root.bind_all(seq, lambda e: self.controller.pause_download())
        for seq in ("<Control-r>", "<Control-R>"):
            self.root.bind_all(seq, lambda e: self.controller.resume_download())

    def _trigger_start(self):
        self.controller.start_download(
            self.url_var.get().strip(),
            self.path_var.get().strip(),
            self.quality_var.get(),
            self.playlist.get_selected_items(),
        )

    def _check_clipboard(self):
        try:
            text = self.root.clipboard_get().strip()
            if ("youtube.com/" in text or "youtu.be/" in text) and text != self.last_clipboard_text:
                self.last_clipboard_text = text
                # Don't interrupt if they are already typing something else
                if self.url_var.get().strip() != text:
                    self.url_var.set(text)
                    self.controller.fetch_info(text)
        except Exception:
            pass
        self.root.after(1000, self._check_clipboard)

    def build_ui(self):
        # Status Bar (Absolute bottom)
        self.status_bar = StatusBar(self.root)
        self.status_bar.pack(side=BOTTOM, fill=X)

        # Notebook (Tabs)
        self.notebook = tb.Notebook(self.root)
        self.notebook.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # Tab 1: Downloader
        self.downloader_tab = tb.Frame(self.notebook)
        self.notebook.add(self.downloader_tab, text="Downloader")
        
        self.main = ScrollableFrame(self.downloader_tab, padding=20)
        self.main.pack(fill=BOTH, expand=True)

        # Tab 2: History
        self.history_tab = tb.Frame(self.notebook)
        self.notebook.add(self.history_tab, text="History")
        
        self.history_panel = HistoryPanel(self.history_tab, padding=20)
        self.history_panel.pack(fill=BOTH, expand=True)
        self.history_panel.load_history(self.controller.get_history())

        self.toolbar = Toolbar(
            self.main.scrollable,
            self.url_var,
            fetch_command=lambda: self.controller.fetch_info(self.url_var.get().strip()),
            update_command=self.controller.update_dependencies,
            settings_command=self.controller.open_settings,
            padding=15
        )
        self.toolbar.pack(fill=X)

        self.video_info = VideoInfoPanel(self.main.scrollable)

        self.playlist = PlaylistPanel(self.main.scrollable)

        self.options_panel = DownloadOptionsPanel(
            self.main.scrollable,
            self.path_var,
            self.quality_var,
            start_command=lambda: self.controller.start_download(
                self.url_var.get().strip(),
                self.path_var.get().strip(),
                self.quality_var.get(),
                self.playlist.get_selected_items()
            ),
            path_changed_callback=self.controller.update_download_path,
            padding=15
        )
        self.options_panel.pack(fill=X)

        self.bottom_frame = tb.Frame(self.main.scrollable, padding=15)
        self.bottom_frame.pack(fill=BOTH, expand=True)

        self.progress_panel = ProgressPanel(
            self.bottom_frame,
            pause_command=self.controller.pause_download,
            resume_command=self.controller.resume_download,
            cancel_command=self.controller.cancel_download,
        )
        self.progress_panel.pack(fill=X, pady=5)

        self.log_panel = LogPanel(self.bottom_frame)
        self.log_panel.pack(fill=BOTH, expand=True, pady=10)

        self.playlist.hide()

    def log(self, text):
        self.log_panel.log(text)

    def show_error(self, title, message):
        self.root.after(
            0,
            lambda: messagebox.showerror(title, message)
        )

    def show_info(self, title, message):
        self.root.after(
            0,
            lambda: messagebox.showinfo(title, message)
        )

    # Progress is now handled by ProgressPanel

    def set_status(self, text):
        self.root.after(
            0,
            lambda: self.status_bar.set_status(text)
        )


    # --------------------------------------------------
    # View Callbacks (Invoked by Controller)
    # --------------------------------------------------

    def on_fetch_success(self, model):
        self.root.after(0, lambda: self.video_info.update(model))
        self.root.after(0, lambda: self.options_panel.set_qualities(model.qualities))
        self.root.after(0, self.playlist.clear)

        if model.is_playlist:
            self.log("Playlist detected")
            self.root.after(
                0,
                lambda: (
                    self.playlist.populate(model.playlist_entries),
                    self.playlist.show(self.options_panel)
                )
            )
        else:
            self.log("Single video detected")
            self.root.after(0, self.playlist.hide)

        self.log("Ready")
        self.set_status("Ready")

    def on_download_start(self, total_videos):
        self.log("Starting download...")
        self.root.after(0, lambda: self.progress_panel.reset(total_videos))

    def on_download_success(self):
        self.root.after(0, lambda: self.progress_panel._update_ui(100, 100))
        self.log("All downloads completed!")
        self.set_status("Completed")

    def progress_hook(self, d):
        if d['status'] == 'downloading':

            info = d.get('info_dict', {})
            self.progress_panel.set_current_title(info.get('title'))

            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)

            percent = 0

            if total > 0:
                percent = (downloaded / total) * 100

            self.progress_panel.update_video_progress(percent)

            speed = d.get('speed')
            eta = d.get('eta')

            msg = f"Downloading: {percent:.1f}%"

            if speed:
                msg += f" | Speed: {speed/1024/1024:.2f} MB/s"

            if eta:
                msg += f" | ETA: {eta}s"

            self.set_status(msg)

        elif d['status'] == 'finished':

            self.progress_panel.update_video_progress(100)
            
            vid_id = d.get('info_dict', {}).get('id')
            self.progress_panel.mark_stream_finished(vid_id)

            self.log(
                f"Finished stream for {vid_id or 'video'} ({self.progress_panel.completed_items}/{self.progress_panel.total_items})"
            )

            self.log(
                "Download finished, merging/converting..."
            )

    # --------------------------------------------------
