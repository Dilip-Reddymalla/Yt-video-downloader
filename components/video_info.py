import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from PIL import Image, ImageTk
from urllib.request import Request, urlopen
from io import BytesIO
import threading
import time
import hashlib
from pathlib import Path
from utils.paths import get_app_root

from utils.helpers import seconds_to_time
from models import VideoInfoModel


class VideoInfoPanel:

    def __init__(self, parent):

        self.frame = tb.LabelFrame(
            parent,
            text="Video Information"
        )

        self.frame.pack(
            fill=X,
            padx=15,
            pady=5
        )

        self.thumbnail_label = tb.Label(self.frame)
        self.thumbnail_label.grid(
            row=0,
            column=0,
            rowspan=6,
            padx=10,
            pady=10
        )

        self.title_label = tb.Label(
            self.frame,
            text="Title: -",
            font=("Segoe UI", 11, "bold")
        )
        self.title_label.grid(row=0, column=1, sticky="w")

        self.channel_label = tb.Label(
            self.frame,
            text="Channel: -"
        )
        self.channel_label.grid(row=1, column=1, sticky="w")

        self.duration_label = tb.Label(
            self.frame,
            text="Duration: -"
        )
        self.duration_label.grid(row=2, column=1, sticky="w")

        self.views_label = tb.Label(
            self.frame,
            text="Views: -"
        )
        self.views_label.grid(row=3, column=1, sticky="w")

        self.date_label = tb.Label(
            self.frame,
            text="Upload Date: -"
        )
        self.date_label.grid(row=4, column=1, sticky="w")

        self.resolution_label = tb.Label(
            self.frame,
            text="Maximum Resolution: -"
        )
        self.resolution_label.grid(row=5, column=1, sticky="w")

    def update(self, model:VideoInfoModel):
        """
        Update the video information panel using a VideoInfoModel.
        This panel should only display data, not process it.
        """

        # -------------------------
        # Update text labels
        # -------------------------

        self.title_label.configure(
            text=f"Title: {model.title}"
        )

        self.channel_label.configure(
            text=f"Channel: {model.channel}"
        )

        self.duration_label.configure(
            text=f"Duration: {model.duration}"
        )

        self.views_label.configure(
            text=f"Views: {model.views}"
        )

        self.date_label.configure(
            text=f"Upload Date: {model.upload_date}"
        )

        self.resolution_label.configure(
            text=f"Maximum Resolution: {model.max_resolution}"
        )

        # -------------------------
        # Update thumbnail
        # -------------------------

        thumb = model.thumbnail

        if thumb:
            threading.Thread(target=self._load_image, args=(thumb,), daemon=True).start()
        else:
            # No thumbnail available
            self.thumbnail_label.configure(image="")
            self.thumbnail_label.image = None

    def _load_image(self, url):
        try:
            cache_dir = get_app_root() / "config" / "cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            url_hash = hashlib.md5(url.encode()).hexdigest()
            cache_file = cache_dir / f"{url_hash}.jpg"
            
            if cache_file.exists():
                image = Image.open(cache_file)
            else:
                req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urlopen(req) as response:
                    image_data = response.read()
                image = Image.open(BytesIO(image_data))
                
                if image.mode in ('RGBA', 'P'):
                    image = image.convert('RGB')
                image.save(cache_file, "JPEG")
            
            image.thumbnail((220, 125))
            photo = ImageTk.PhotoImage(image)
            
            self.thumbnail_label.after(0, self._update_image_ui, photo)
        except Exception as e:
            self.thumbnail_label.after(0, self._update_image_ui, None)

    def _update_image_ui(self, photo):
        if photo:
            self.thumbnail_label.configure(image=photo)
            self.thumbnail_label.image = photo
        else:
            self.thumbnail_label.configure(image="")
            self.thumbnail_label.image = None

    @staticmethod
    def cleanup_cache(days=7):
        """Removes cached thumbnails older than the specified number of days."""
        try:
            cache_dir = get_app_root() / "config" / "cache"
            if not cache_dir.exists():
                return
            
            now = time.time()
            cutoff = now - (days * 86400)
            
            for file in cache_dir.iterdir():
                if file.is_file() and file.suffix == '.jpg':
                    if file.stat().st_mtime < cutoff:
                        try:
                            file.unlink()
                        except:
                            pass
        except Exception:
            pass