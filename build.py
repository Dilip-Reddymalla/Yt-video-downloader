import subprocess
import sys

def build():
    print("Starting PyInstaller build...")
    
    # Define PyInstaller arguments
    args = [
        sys.executable, "-m", "PyInstaller",
        "--name", "YTDownloader",
        "--noconsole",          # Hide the terminal window
        "--onedir",             # User requested one folder distribution
        "--clean",              # Clean PyInstaller cache
        "--noconfirm",          # Overwrite existing dist output without prompting
        "--hidden-import", "ttkbootstrap",
        "--hidden-import", "PIL",
        # Bundle the local FFmpeg binaries so the build is self-contained
        # and works offline on other machines (no first-run GitHub download).
        "--add-data", "bin/ffmpeg.exe;bin",
        "--add-data", "bin/ffprobe.exe;bin",
        "--add-data", "bin/yt-dlp.exe;bin",
        "--add-data", "bin/deno.exe;bin",
        "app.py"
    ]
    
    try:
        subprocess.run(args, check=True)
        print("\nBuild successful! You can find the executable in the 'dist/YTDownloader' folder.")
    except subprocess.CalledProcessError as e:
        print(f"\nBuild failed: {e}")
    except FileNotFoundError:
        print("\nPyInstaller is not installed. Please run: pip install pyinstaller")

if __name__ == "__main__":
    build()
