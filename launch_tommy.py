import os
import sys
import subprocess
import time
import threading
import io

# Ensure UTF-8 output on Windows consoles to prevent charmap encoding errors
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import server

def find_browser():
    paths = [
        # Google Chrome has the best native Web Speech API support with no blockers
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        # Microsoft Edge has native Windows Speech API support
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        # Brave Browser (privacy shields block Web Speech API, handled with audio fallback)
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        os.path.expandvars(r"%LocalAppData%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\BraveSoftware\Brave-Browser\Application\brave.exe")
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return "chrome"

import tempfile
import webbrowser

def open_browser_window():
    time.sleep(1.0)
    url = f"http://127.0.0.1:{server.PORT}"
    browser_exe = find_browser()
    browser_name = "Chrome" if "chrome" in browser_exe.lower() else ("Edge" if "edge" in browser_exe.lower() else os.path.basename(browser_exe))
    print(f"Opening Tommy AI in {browser_name} ({url})...")
    print("Native Voice Assistant: Enabled & Ready")

    temp_profile = os.path.join(tempfile.gettempdir(), "tommy_ai_browser_profile")
    cmd = [
        browser_exe,
        f"--user-data-dir={temp_profile}",
        f"--app={url}",
        "--new-window",
        "--window-size=720,640",
        "--window-position=450,10",
        "--use-fake-ui-for-media-stream",
        "--autoplay-policy=no-user-gesture-required"
    ]
    
    try:
        subprocess.Popen(cmd)
    except Exception as e:
        print("Browser app mode notice:", e)
        try:
            os.system(f'start "" "{url}"')
        except Exception:
            webbrowser.open(url)

    print("==================================================")
    print("✅ Tommy AI Window is ACTIVE on your screen!")
    print(f"👉 Direct URL: {url}")
    print("👉 Use the Tommy AI window on your screen to chat & speak!")
    print("👉 Note: This terminal runs the background server.")
    print("👉 To stop: Press Ctrl + C in this terminal.")
    print("==================================================")

def main():
    print("==================================================")
    print("      🏝️  TOMMY AI - DYNAMIC ISLAND ASSISTANT     ")
    print("==================================================")
    print(f"Starting Tommy AI server on http://127.0.0.1:{server.PORT} ...")

    # Start browser in background thread
    launcher_thread = threading.Thread(target=open_browser_window, daemon=True)
    launcher_thread.start()

    # KEEP SERVER ALIVE ON MAIN THREAD SO IT NEVER EXITS
    try:
        server.run_server()
    except KeyboardInterrupt:
        print("\nStopping Tommy AI...")
    except Exception as e:
        print(f"Server error: {e}")

if __name__ == '__main__':
    main()
