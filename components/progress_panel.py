import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

class ProgressPanel(tb.Frame):
    """
    Component responsible for displaying download progress.
    Owns the video and overall progress bars and handles double-counting bugs.
    """
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        tb.Label(self, text="Current Video Progress").pack(anchor=W)
        self.video_progress = tb.Progressbar(self, maximum=100)
        self.video_progress.pack(fill=X, pady=5)
        
        tb.Label(self, text="Overall Progress").pack(anchor=W)
        self.total_progress = tb.Progressbar(self, maximum=100)
        self.total_progress.pack(fill=X, pady=5)

        self.total_items = 1
        self.completed_items = 0
        self._completed_ids = set()

    def reset(self, total_items):
        self.total_items = max(1, total_items)
        self.completed_items = 0
        self._completed_ids.clear()
        self._update_ui(0, 0)

    def update_video_progress(self, percent):
        self.after(0, lambda: self.video_progress.configure(value=percent))

    def mark_stream_finished(self, video_id=None):
        """
        Marks a download stream as finished. 
        Uses video_id to prevent double counting when separate audio/video streams finish.
        """
        if video_id and video_id in self._completed_ids:
            return # Already counted this video's first stream

        if video_id:
            self._completed_ids.add(video_id)
            
        self.completed_items += 1
        self._update_total()

    def _update_total(self):
        percent = (self.completed_items / self.total_items) * 100
        percent = min(100.0, percent) # Cap at 100%
        self.after(0, lambda: self.total_progress.configure(value=percent))

    def _update_ui(self, video_val, total_val):
        self.after(0, lambda: self.video_progress.configure(value=video_val))
        self.after(0, lambda: self.total_progress.configure(value=total_val))
