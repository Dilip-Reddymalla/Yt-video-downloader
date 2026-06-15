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
        "--hidden-import", "ttkbootstrap",
        "--hidden-import", "PIL",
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
