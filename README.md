# YT Downloader

A modern, production-ready desktop application for downloading YouTube videos. Built with Python, Tkinter, `ttkbootstrap`, and the powerful `yt-dlp` engine.

## Features

- 🎨 **Modern Dashboard UI**: Built with `ttkbootstrap` for a clean, proportional, and responsive interface.
- 📋 **Smart Clipboard Monitoring**: Instantly detects YouTube links in your clipboard and auto-fetches video metadata.
- ⚡ **Thumbnail Caching**: Thumbnails are cached locally to save bandwidth and dramatically speed up subsequent loads.
- 📚 **Persistent History**: A beautiful, tabbed data grid that logs all of your downloads, with right-click Windows Explorer integration.
- ⚙️ **Auto-Updating Engine**: `yt-dlp` breaks frequently as YouTube updates. A built-in "Update App" button dynamically upgrades the underlying engine and FFmpeg binaries so you never have to touch a terminal. A gentle prompt also appears on startup when a newer version is available.
- 🎚️ **Settings Dialog**: Change the theme or the default download folder from inside the app (persisted to `settings.json`).
- ⏸️ **Pause / Resume / Cancel**: Full control over in-progress downloads; cancelling cleans up partial files.
- 🎨 **Theme-Aware UI**: The whole interface (including log and scroll areas) follows the selected `ttkbootstrap` theme.
- ⌨️ **Keyboard Shortcuts**: `Enter` to fetch, `Ctrl+Enter` to start a download, `Ctrl+P` to pause, `Ctrl+R` to resume.
- 🧪 **Automated Tests**: A `pytest` suite covers helpers and the service layer.
- 📦 **Fully Portable**: Automatically downloads and maintains local FFmpeg binaries. Doesn't rely on global system PATH variables.

## Architecture (MVC)

The application adheres to a strict Model-View-Controller design pattern:
- `models/`: Strongly typed data schemas (e.g., `VideoInfoModel`, `SettingsModel`).
- `services/`: Isolated business logic (e.g., `YouTubeService`, `DependencyService`).
- `components/`: Modular UI widgets (e.g., `Toolbar`, `HistoryPanel`).
- `controller.py`: The central orchestrator that handles state, threads, and service bridging.
- `app.py` & `ui.py`: The entry point and main application View layout.

## Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/ytdownloader.git
   cd ytdownloader
   ```

2. **Create a virtual environment & install dependencies:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(Note: Ensure `yt-dlp`, `ttkbootstrap`, and `pillow` are installed)*

3. **Run the application:**
   ```bash
   python app.py
   ```

## Compiling to `.exe`

To package the application into a standalone Windows executable:

1. **Install PyInstaller:**
   ```bash
   pip install pyinstaller
   ```

2. **Run the build script:**
   ```bash
   python build.py
   ```

3. The compiled application will be generated in the `dist/YTDownloader` directory. You can zip this folder and distribute it. It contains everything needed to run natively on Windows without requiring a Python installation.

## Running Tests

The repository includes a `pytest` suite for the service layer and helpers:

```bash
pip install -r requirements-dev.txt
pytest
```

## License
MIT License
