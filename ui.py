"""
YT Downloader UI — clean rewrite on plain Tkinter with a single palette.

No ttkbootstrap theme inheritance: every surface is colored explicitly, so
there are no white boxes, no half-themed widgets, and no extra windows.
"""

import hashlib
import logging
import threading
import tkinter as tk
import tkinter.messagebox as messagebox
from io import BytesIO
from tkinter import ttk
from tkinter import filedialog
from urllib.request import Request, urlopen

from PIL import Image, ImageTk

from utils.theme import current as P
from utils.paths import get_app_root

APP_VERSION = "0.5.0"

# ---------------------------------------------------------------------------
# Reusable pieces
# ---------------------------------------------------------------------------


def card(parent):
    """A bordered card frame."""
    f = tk.Frame(parent, bg=P()["card"], highlightthickness=1,
                 highlightbackground=P()["border"])
    return f


def label(parent, text="", **kw):
    kw.setdefault("bg", P()["card"])
    kw.setdefault("fg", P()["text"])
    return tk.Label(parent, text=text, **kw)


def title_label(parent, text):
    return tk.Label(parent, text=text, bg=P()["card"], fg=P()["muted"],
                    font=("Segoe UI", 9, "bold"), anchor="w")


def button(parent, text, command, kind="accent", width=None):
    c = P()
    bg = {"accent": c["accent"], "secondary": c["card"],
          "success": c["success"], "danger": c["danger"],
          "warning": c["warning"]}[kind]
    if kind == "secondary":
        fg = c["text"]
    elif kind in ("success", "warning"):
        fg = "#0d1117"
    else:
        fg = "#ffffff"
    b = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                  activebackground=c["accent2"], activeforeground="#ffffff",
                  relief="flat", bd=0, cursor="hand2",
                  font=("Segoe UI", 10, "bold"), width=width)
    return b


class Bar(tk.Canvas):
    """A simple flat progress bar."""

    def __init__(self, parent, height=12):
        c = P()
        super().__init__(parent, height=height, bg=c["field"],
                         highlightthickness=0, bd=0)
        self._fill = c["accent"]
        self._val = 0.0
        self._bw = 1
        self.bind("<Configure>", lambda e: self._resize())

    def _resize(self):
        self._bw = max(1, self.winfo_width())
        self._render()

    def set(self, value):
        self._val = max(0.0, min(100.0, value))
        self._render()

    def _render(self):
        self.delete("all")
        w, h = self._bw, int(self.cget("height"))
        fill = int(w * self._val / 100.0)
        if fill > 0:
            self.create_rectangle(0, 0, fill, h, fill=self._fill, width=0)


# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------


class VideoInfoPanel:
    def __init__(self, parent):
        c = P()
        self.frame = card(parent)
        self.frame.columnconfigure(1, weight=1)

        self.thumb_box = tk.Frame(self.frame, bg=c["field"], width=320, height=180)
        self.thumb_box.grid_propagate(False)
        self.thumb_box.grid(row=0, column=0, rowspan=5, padx=(12, 14), pady=12)
        self.thumb = tk.Label(self.thumb_box, text="No preview", bg=c["field"],
                              fg=c["muted"], font=("Segoe UI", 10))
        self.thumb.place(relx=0.5, rely=0.5, anchor="center")

        self.title = tk.Label(self.frame, text="Title: -", bg=c["card"],
                              fg=c["text"], font=("Segoe UI", 11, "bold"),
                              wraplength=500, justify="left")
        self.title.grid(row=0, column=1, sticky="w", pady=(10, 2))
        self.channel = label(self.frame, "Channel: -")
        self.channel.grid(row=1, column=1, sticky="w", pady=2)
        self.duration = label(self.frame, "Duration: -")
        self.duration.grid(row=2, column=1, sticky="w", pady=2)
        self.views = label(self.frame, "Views: -")
        self.views.grid(row=3, column=1, sticky="w", pady=2)
        self.date = label(self.frame, "Upload date: -")
        self.date.grid(row=4, column=1, sticky="w", pady=2)

    def update(self, model):
        self.title.configure(text=f"Title: {model.title}")
        self.channel.configure(text=f"Channel: {model.channel}")
        self.duration.configure(text=f"Duration: {model.duration}")
        self.views.configure(text=f"Views: {model.views}")
        self.date.configure(text=f"Upload date: {model.upload_date}")

        if model.thumbnail:
            threading.Thread(target=self._load_thumbnail, args=(model.thumbnail,),
                             daemon=True).start()
        else:
            self._reset_thumb()

    def _reset_thumb(self):
        self.thumb.configure(image="", text="No preview")
        self.thumb.image = None

    def _load_thumbnail(self, url):
        try:
            cache_dir = get_app_root() / "config" / "cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            key = hashlib.md5(url.encode()).hexdigest()
            cache_file = cache_dir / f"{key}.jpg"
            if cache_file.exists():
                img = Image.open(cache_file)
            else:
                req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urlopen(req, timeout=15) as resp:
                    data = resp.read()
                img = Image.open(BytesIO(data))
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                img.save(cache_file, "JPEG")
            img.thumbnail((320, 180))
            photo = ImageTk.PhotoImage(img)
            self.thumb.after(0, self._set_thumb, photo)
        except Exception:
            self.thumb.after(0, self._reset_thumb)

    def _set_thumb(self, photo):
        self.thumb.configure(image=photo, text="")
        self.thumb.image = photo


class DownloadOptionsPanel:
    def __init__(self, parent, path_var, quality_var, start_command,
                 path_changed_callback=None):
        c = P()
        self.frame = card(parent)
        self.frame.columnconfigure(0, weight=1)
        self.frame.columnconfigure(2, weight=1)

        self.path_var = path_var
        self.quality_var = quality_var
        self._changed = path_changed_callback

        title_label(self.frame, "DOWNLOAD OPTIONS").grid(
            row=0, column=0, columnspan=4, sticky="w", padx=12, pady=(10, 6))

        label(self.frame, "Download folder").grid(row=1, column=0, sticky="w",
                                                  padx=(12, 0))
        label(self.frame, "Quality").grid(row=1, column=2, sticky="w",
                                          padx=(14, 0))

        self.path_entry = tk.Entry(self.frame, textvariable=path_var,
                                   bg=c["field"], fg=c["text"],
                                   insertbackground=c["text"], relief="flat")
        self.path_entry.grid(row=2, column=0, sticky="ew", padx=(12, 6))
        button(self.frame, "Browse", self._browse, "secondary").grid(
            row=2, column=1, padx=(0, 6))

        quality_var.set("Select quality...")
        self.quality_opt = tk.OptionMenu(self.frame, quality_var, "Select quality...")
        self.quality_opt.configure(
            bg=c["field"], fg=c["text"], activebackground=c["accent"],
            activeforeground="#ffffff", relief="flat", cursor="hand2",
            highlightthickness=1, highlightbackground=c["border"])
        self._quality_menu = self.quality_opt["menu"]
        self._quality_menu.configure(
            bg=c["field"], fg=c["text"], activebackground=c["accent"],
            activeforeground="#ffffff")
        self.quality_opt.grid(row=2, column=2, sticky="ew", padx=(14, 6))
        button(self.frame, "Start Download", start_command, "success").grid(
            row=2, column=3, padx=(0, 12))

    def _browse(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)
            if self._changed:
                self._changed(folder)

    def set_qualities(self, qualities):
        labels = [q.label for q in qualities]
        self._quality_menu.delete(0, "end")
        for lab in labels:
            self._quality_menu.add_command(label=lab,
                                           command=lambda v=lab: self.quality_var.set(v))
        self.quality_var.set(labels[-1] if labels else "Select quality...")


class ProgressPanel:
    def __init__(self, parent, pause_command=None, resume_command=None,
                 cancel_command=None):
        self.frame = card(parent)

        title_label(self.frame, "PROGRESS").pack(anchor="w", padx=12, pady=(10, 4))
        label(self.frame, "Current video").pack(anchor="w", padx=12)
        self.video_bar = Bar(self.frame)
        self.video_bar.pack(fill="x", padx=12, pady=(2, 2))
        self.current_title = tk.Label(self.frame, text="", bg=P()["card"],
                                      fg=P()["muted"], anchor="w")
        self.current_title.pack(fill="x", padx=12, pady=(0, 6))

        label(self.frame, "Overall").pack(anchor="w", padx=12)
        self.total_bar = Bar(self.frame)
        self.total_bar.pack(fill="x", padx=12, pady=(2, 4))

        ctrl = tk.Frame(self.frame, bg=P()["card"])
        ctrl.pack(fill="x", padx=12, pady=(4, 10))
        if pause_command:
            button(ctrl, "Pause", pause_command, "warning").pack(side="left", padx=(0, 6))
        if resume_command:
            button(ctrl, "Resume", resume_command, "secondary").pack(side="left", padx=(0, 6))
        if cancel_command:
            button(ctrl, "Cancel", cancel_command, "danger").pack(side="left")

        self.total_items = 1
        self.completed_items = 0
        self._done_ids = set()
        self._last = None

    def reset(self, total_items, title=""):
        self.total_items = max(1, total_items)
        self.completed_items = 0
        self._done_ids.clear()
        self._last = None
        self._set_title(title)
        self.video_bar.set(0)
        self.total_bar.set(0)

    def set_current_title(self, title):
        if title and title != self._last:
            self._last = title
            self._set_title(title)

    def _set_title(self, title):
        text = f"Downloading: {title}" if title else ""
        self.current_title.configure(text=text)

    def update_video_progress(self, percent):
        self.video_bar.set(percent)

    def mark_stream_finished(self, video_id=None):
        if video_id and video_id in self._done_ids:
            return
        if video_id:
            self._done_ids.add(video_id)
        self.completed_items += 1
        self.total_bar.set(min(100.0, self.completed_items / self.total_items * 100))


class LogPanel:
    def __init__(self, parent):
        c = P()
        self.frame = card(parent)
        title_label(self.frame, "LOG").pack(anchor="w", padx=12, pady=(10, 4))
        self.box = tk.Text(self.frame, height=8, bg=c["field"], fg=c["text"],
                           insertbackground=c["text"], relief="flat",
                           bd=0, font=("Consolas", 9))
        self.box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.box.tag_configure("error", foreground=c["danger"])
        self.box.tag_configure("stamp", foreground=c["muted"])

    def log(self, text, level="info"):
        self.box.after(0, self._append, text, level)

    def _append(self, text, level):
        import datetime
        stamp = datetime.datetime.now().strftime("[%H:%M:%S] ")
        self.box.insert("end", stamp, "stamp")
        self.box.insert("end", text + "\n", "error" if level == "error" else "")
        self.box.see("end")


class PlaylistPanel:
    def __init__(self, parent):
        c = P()
        self.frame = card(parent)
        title_label(self.frame, "PLAYLIST").pack(anchor="w", padx=12, pady=(10, 4))
        self.canvas = tk.Canvas(self.frame, bg=c["card"], highlightthickness=0, bd=0, height=160)
        sb = tk.Scrollbar(self.frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=(0, 12))
        sb.pack(side="right", fill="y", padx=(0, 8), pady=(0, 12))
        self.inner = tk.Frame(self.canvas, bg=c["card"])
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._win, width=e.width))
        self._entries = []

    def show(self, before_widget=None):
        if not self.frame.winfo_ismapped():
            self.frame.pack(fill="x", pady=8)

    def hide(self):
        self.frame.pack_forget()

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self._entries = []

    def populate(self, entries):
        self.clear()
        for idx, entry in enumerate(entries, start=1):
            var = tk.BooleanVar(value=True)
            cb = tk.Checkbutton(self.inner, text=f"{idx}. {entry.get('title', 'Unknown')}",
                                variable=var, bg=P()["card"], fg=P()["text"],
                                activebackground=P()["card"], activeforeground=P()["text"],
                                selectcolor=P()["field"], anchor="w", padx=6)
            cb.pack(fill="x", pady=1)
            self._entries.append((var, idx))

    def get_selected_items(self):
        return [str(idx) for var, idx in self._entries if var.get()]


class HistoryPanel:
    def __init__(self, parent):
        c = P()
        self.frame = parent
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(2, weight=1)

        tk.Label(self.frame, text="Download History", bg=c["app"], fg=c["text"],
                 font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))

        frow = tk.Frame(self.frame, bg=c["app"])
        frow.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        tk.Label(frow, text="Filter:", bg=c["app"], fg=c["muted"]).pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_entry = tk.Entry(frow, textvariable=self.filter_var, bg=c["field"],
                                     fg=c["text"], insertbackground=c["text"], relief="flat")
        self.filter_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.filter_var.trace_add("write", lambda *a: self._repopulate())

        style = ttk.Style()
        style.configure("App.Treeview", background=c["card"], fieldbackground=c["card"],
                        foreground=c["text"], bordercolor=c["border"], rowheight=24)
        style.map("App.Treeview", background=[("selected", c["accent2"])],
                  foreground=[("selected", "#ffffff")])
        style.configure("App.Treeview.Heading", background=c["sidebar"], foreground=c["text"],
                        relief="flat", font=("Segoe UI", 9, "bold"))
        style.map("App.Treeview.Heading", background=[("active", c["border"])])
        style.configure("App.Vertical.TScrollbar",
                        background=c["border"], troughcolor=c["field"],
                        arrowcolor=c["text"], bordercolor=c["border"])

        columns = ("timestamp", "title", "size", "path")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings",
                                  style="App.Treeview", selectmode="browse")
        for col, text, anchor, width in (
                ("timestamp", "Date", "w", 150),
                ("title", "Video Title", "w", 320),
                ("size", "Size (MB)", "e", 110),
                ("path", "File Path", "w", 320)):
            self.tree.heading(col, text=text)
            self.tree.column(col, anchor=anchor, width=width)
        self.tree.grid(row=2, column=0, sticky="nsew")
        sb = ttk.Scrollbar(self.frame, orient="vertical", command=self.tree.yview,
                           style="App.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        sb.grid(row=2, column=1, sticky="ns")
        self.tree.tag_configure("row", background=c["card"], foreground=c["text"])

        self._entries = []
        self._sort = None
        self._rev = False
        for col in columns:
            self.tree.heading(col, command=lambda cname=col: self._sort_by(cname))

    def _sort_by(self, column):
        if self._sort == column:
            self._rev = not self._rev
        else:
            self._sort, self._rev = column, False
        key = {
            "timestamp": lambda e: e.timestamp,
            "title": lambda e: e.title.lower(),
            "size": lambda e: e.file_size_bytes,
            "path": lambda e: e.file_path.lower(),
        }[column]
        self._entries.sort(key=key, reverse=self._rev)
        self._repopulate()

    def _repopulate(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        q = self.filter_var.get().strip().lower()
        for e in self._entries:
            if q:
                hay = " ".join([e.title, e.file_path, e.url, e.timestamp]).lower()
                if q not in hay:
                    continue
            size = f"{e.file_size_bytes / 1048576:.1f} MB" if e.file_size_bytes else "Unknown"
            dt = e.timestamp.replace("T", " ")
            self.tree.insert("", "end", values=(dt, e.title, size, e.file_path),
                             tags=("row",))

    def load_history(self, entries):
        self._entries = list(entries)
        self._sort = None
        self._rev = False
        self._repopulate()


# ---------------------------------------------------------------------------
# Main application shell
# ---------------------------------------------------------------------------


class ScrollablePage(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=P()["app"])
        self.canvas = tk.Canvas(self, bg=P()["app"], highlightthickness=0, bd=0)
        sb = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.inner = tk.Frame(self.canvas, bg=P()["app"])
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._win, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._wheel, add="+")

    def _wheel(self, event):
        w = self.winfo_containing(event.x_root, event.y_root)
        if w == self.canvas or (w and str(w).startswith(str(self.inner))):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


class YTDLPApp:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        c = P()

        self.root.title(f"YT Downloader  v{APP_VERSION}")
        self.root.geometry("1360x920")
        self.root.minsize(1020, 700)
        self.root.configure(bg=c["app"])

        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=controller.settings.last_download_path)
        self.quality_var = tk.StringVar()
        self._current_page = "downloader"

        self._build()
        self.root.after(500, self._check_clipboard)
        self._bind_shortcuts()

        self.root.report_callback_exception = self._safe_report

    def _safe_report(self, exc, val, tb):
        logging.getLogger("ui").exception("Unhandled UI callback error",
                                          exc_info=(exc, val, tb))

    # ---------------- layout ----------------
    def _build(self):
        c = P()
        self.root.configure(bg=c["app"])

        # Top bar
        top = tk.Frame(self.root, bg=c["app"])
        top.pack(side="top", fill="x", padx=22, pady=14)
        brand = tk.Frame(top, bg=c["app"])
        brand.pack(side="left")
        tk.Label(brand, text=f"▶  YT DOWNLOADER   v{APP_VERSION}", bg=c["app"],
                 fg=c["text"], font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(brand, text="Paste a link · choose a quality · download",
                 bg=c["app"], fg=c["muted"], font=("Segoe UI", 10)).pack(anchor="w")
        actions = tk.Frame(top, bg=c["app"])
        actions.pack(side="right")
        button(actions, "Update App", self.controller.update_dependencies, "secondary").pack(
            side="left", padx=(0, 8))
        button(actions, "Settings", self.controller.open_settings, "secondary").pack(side="left")

        # Main row
        row = tk.Frame(self.root, bg=c["app"])
        row.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        sidebar = tk.Frame(row, bg=c["sidebar"], width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self._sidebar = sidebar

        content = tk.Frame(row, bg=c["app"])
        content.pack(side="left", fill="both", expand=True, padx=(10, 0))

        self._page_dl = ScrollablePage(content)
        self._page_hist = tk.Frame(content, bg=c["app"])
        self._pages = {"downloader": self._page_dl, "history": self._page_hist}

        self._build_downloader()
        self._build_history()

        self._nav = {}
        for key, text in (("downloader", "⤓  Downloader"), ("history", "🕘  History")):
            b = tk.Button(sidebar, text=text, relief="flat", bd=0, anchor="w",
                          padx=14, pady=11, cursor="hand2",
                          font=("Segoe UI", 10, "bold"))
            b.configure(command=lambda k=key: self._show_page(k))
            b.pack(fill="x", padx=8, pady=3)
            self._nav[key] = b
        self._show_page("downloader")

        # Status bar
        status = tk.Frame(self.root, bg=c["card"], height=30)
        status.pack(side="bottom", fill="x")
        status.pack_propagate(False)
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(status, textvariable=self.status_var, bg=c["card"], fg=c["text"],
                 font=("Segoe UI", 9)).pack(side="left", padx=14)

    def _show_page(self, name):
        self._current_page = name
        c = P()
        for k, page in self._pages.items():
            if k == name:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
        for k, b in self._nav.items():
            active = k == name
            b.configure(bg=c["accent"] if active else c["sidebar"],
                        fg="#ffffff" if active else c["text"])

    def _build_downloader(self):
        page = self._page_dl.inner

        # Hero
        hero = card(page)
        hero.columnconfigure(0, weight=1)
        hero.pack(fill="x", pady=(0, 8))
        title_label(hero, "PASTE A YOUTUBE LINK").grid(row=0, column=0, sticky="w",
                                                       padx=14, pady=(10, 6))
        self.url_entry = tk.Entry(hero, textvariable=self.url_var, bg=P()["field"],
                                  fg=P()["text"], insertbackground=P()["text"],
                                  relief="flat", font=("Segoe UI", 11))
        self.url_entry.grid(row=1, column=0, sticky="ew", padx=(14, 8), pady=(0, 12))
        self.url_entry.bind("<Return>", lambda e: self._fetch())
        button(hero, "Fetch", self._fetch, "accent", width=12).grid(
            row=1, column=1, padx=(0, 14), pady=(0, 12))

        # Playlist (hidden until needed)
        self.playlist = PlaylistPanel(page)
        self.playlist.hide()

        # Two columns
        cols = tk.Frame(page, bg=P()["card"], highlightthickness=1,
                        highlightbackground=P()["border"])
        cols.pack(fill="x")
        left = tk.Frame(cols, bg=P()["card"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        right = tk.Frame(cols, bg=P()["card"])
        right.pack(side="left", fill="both", expand=True, padx=(6, 0))

        self.video_info = VideoInfoPanel(left)
        self.video_info.frame.pack(fill="x", pady=(0, 8))

        self.options_panel = DownloadOptionsPanel(
            left, self.path_var, self.quality_var,
            start_command=self._trigger_start,
            path_changed_callback=self.controller.update_download_path)
        self.options_panel.frame.pack(fill="x")

        self.progress_panel = ProgressPanel(
            right,
            pause_command=self.controller.pause_download,
            resume_command=self.controller.resume_download,
            cancel_command=self.controller.cancel_download)
        self.progress_panel.frame.pack(fill="x", pady=(0, 8))

        self.log_panel = LogPanel(right)
        self.log_panel.frame.pack(fill="x")

    def _build_history(self):
        self.history_panel = HistoryPanel(self._page_hist)
        self.history_panel.load_history(self.controller.get_history())

    # ---------------- actions ----------------
    def _fetch(self):
        self.controller.fetch_info(self.url_var.get().strip())

    def _trigger_start(self):
        self.controller.start_download(
            self.url_var.get().strip(),
            self.path_var.get().strip(),
            self.quality_var.get(),
            self.playlist.get_selected_items(),
        )

    def _bind_shortcuts(self):
        self.root.bind_all("<Control-Return>", lambda e: self._trigger_start())
        for seq in ("<Control-p>", "<Control-P>"):
            self.root.bind_all(seq, lambda e: self.controller.pause_download())
        for seq in ("<Control-r>", "<Control-R>"):
            self.root.bind_all(seq, lambda e: self.controller.resume_download())

    def _check_clipboard(self):
        try:
            text = self.root.clipboard_get().strip()
            if ("youtube.com/" in text or "youtu.be/" in text) and text != getattr(
                    self, "_last_clip", ""):
                self._last_clip = text
                if self.url_var.get().strip() != text:
                    self.url_var.set(text)
                    self.controller.fetch_info(text)
        except Exception:
            pass
        self.root.after(1000, self._check_clipboard)

    def log(self, text):
        self.log_panel.log(text)

    def show_error(self, title, message):
        self.root.after(0, lambda: messagebox.showerror(title, message))

    def show_info(self, title, message):
        self.root.after(0, lambda: messagebox.showinfo(title, message))

    def set_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))

    # ---------------- controller callbacks ----------------
    def on_fetch_success(self, model):
        self.root.after(0, lambda: self.video_info.update(model))
        self.root.after(0, lambda: self.options_panel.set_qualities(model.qualities))
        self.root.after(0, self.playlist.clear)
        if model.is_playlist:
            self.log("Playlist detected")
            self.root.after(0, lambda: (self.playlist.populate(model.playlist_entries),
                                        self.playlist.show()))
        else:
            self.log("Single video detected")
            self.root.after(0, self.playlist.hide)
        self.log("Ready")
        self.set_status("Ready")

    def on_download_start(self, total_videos):
        self.log("Starting download...")
        self.root.after(0, lambda: self.progress_panel.reset(total_videos))

    def on_download_success(self):
        self.root.after(0, lambda: self.progress_panel.total_bar.set(100))
        self.log("All downloads completed!")
        self.set_status("Completed")

    def progress_hook(self, d):
        if d.get("status") == "downloading":
            info = d.get("info_dict", {})
            self.progress_panel.set_current_title(info.get("title"))
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            dn = d.get("downloaded_bytes", 0)
            self.progress_panel.update_video_progress((dn / total) * 100 if total else 0)
            msg = f"Downloading: {dn / total * 100:.1f}%" if total else "Downloading..."
            if d.get("speed"):
                msg += f" | {d['speed'] / 1048576:.2f} MB/s"
            if d.get("eta"):
                msg += f" | ETA {d['eta']}s"
            self.set_status(msg)
        elif d.get("status") == "finished":
            self.progress_panel.update_video_progress(100)
            vid = d.get("info_dict", {}).get("id")
            self.progress_panel.mark_stream_finished(vid)
            self.log(f"Finished stream {vid or 'video'} "
                     f"({self.progress_panel.completed_items}/{self.progress_panel.total_items})")
