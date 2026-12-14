"""
========================================================================================
⚡ JAX — WINDOWS 11 DYNAMIC ISLAND DESKTOP OVERLAY
========================================================================================
A complete, single-file Windows 10/11 Dynamic Island Desktop Overlay built with PyQt6.
Powered by an embedded Voice & Chatbot AI Assistant named JAX.

STRICT DESIGN SPECIFICATIONS:
- Brand identity: ⚡ JAX (Voice: 🎙️ JAX Voice Assistant, Chat: ✨ JAX AI Chatbot & App Hub)
- NO CLOCK OR TIME DISPLAY: Does not display any clock, time, or date.
- 4-State Physics Morphing:
    1. Compact App & JAX Bar (500×44 px at y = 8)
    2. Hidden Stealth Mode (140×8 px at y = 0) with cursor hover-to-reveal
    3. JAX Voice Instruction Mode (490×240 px) with 18-bar waveform & Auto-Loop
    4. JAX Chatbot Mode (490×440 px) with TTS toggle and app launcher hub
- Local Windows Action Engine: WhatsApp, YouTube (search & play), Brave Browser & Search,
  Spotify, Discord, VS Code, Explorer, Settings, Calculator, Notepad, Task Manager,
  and psutil CPU/RAM/Battery telemetry.
- Multi-Provider LLM Fallback: Google Gemini, OpenAI, Local Ollama, and JAX Offline Intelligence.
- Non-blocking SpeechRecognition & pyttsx3 SAPI5 audio threads.
- Global Hotkey: Ctrl + Shift + Space summons JAX Voice from any app.

REQUIREMENTS:
-------------
    pip install PyQt6 psutil requests SpeechRecognition pyttsx3 pyaudio
========================================================================================
"""

import sys
import os

# Ensure console supports UTF-8 on Windows
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

import json
import time
import math
import random
import re
import subprocess
import threading
import webbrowser
import ctypes
from ctypes import wintypes
from urllib.parse import quote_plus
import tempfile

# --------------------------------------------------------------------------------------
# SAFE PACKAGES IMPORT WITH GRACEFUL FALLBACKS
# --------------------------------------------------------------------------------------
try:
    from PyQt6.QtCore import (
        Qt, QPoint, QRect, QSize, QPropertyAnimation, QEasingCurve,
        QTimer, pyqtSignal, QThread, pyqtSlot, QObject
    )
    from PyQt6.QtGui import (
        QColor, QPainter, QBrush, QPen, QLinearGradient, QRadialGradient,
        QFont, QIcon, QPainterPath, QCursor
    )
    from PyQt6.QtWidgets import (
        QApplication, QWidget, QLabel, QPushButton, QLineEdit,
        QScrollArea, QVBoxLayout, QHBoxLayout, QFrame,
        QGraphicsDropShadowEffect, QSizePolicy, QStackedWidget,
        QTextEdit, QSlider
    )
except ImportError:
    print("\n[ERROR] PyQt6 is required to run JAX Dynamic Island.")
    print("Please install it using: pip install PyQt6\n")
    sys.exit(1)

# psutil (Hardware Telemetry)
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# pyttsx3 (Offline Text-to-Speech)
try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False

# SpeechRecognition (Microphone STT)
try:
    import speech_recognition as sr
    HAS_SPEECH_RECOGNITION = True
except ImportError:
    HAS_SPEECH_RECOGNITION = False

# requests (LLM API Calls)
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


# --------------------------------------------------------------------------------------
# EMBEDDED SYSTEM PROMPT FOR JAX
# --------------------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are JAX, a fast, voice-first desktop AI assistant living inside a Windows 11 Dynamic Island overlay.\n"
    "Never display or mention the clock or time.\n"
    "Keep every reply under 1–3 crisp sentences (maximum 40 words) so it fits cleanly inside the Dynamic Island "
    "and sounds natural when spoken aloud via text-to-speech.\n"
    "Confirm desktop actions (opening WhatsApp, YouTube, Brave, Spotify, or hiding the island) directly as JAX."
)


# --------------------------------------------------------------------------------------
# WIN32 GLOBAL HOTKEY & HARDWARE MEDIA KEYS
# --------------------------------------------------------------------------------------
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
VK_SPACE = 0x20
HOTKEY_ID = 102

VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF


def send_media_key(key_code: int):
    """Sends hardware media key event using Windows user32 API."""
    try:
        user32 = ctypes.windll.user32
        user32.keybd_event(key_code, 0, 0, 0)
        time.sleep(0.04)
        user32.keybd_event(key_code, 0, 2, 0)
    except Exception as e:
        print(f"[MediaKey Error] {e}")


def change_volume(steps: int):
    """Changes Windows system volume by simulated hardware media key pulses."""
    try:
        key = VK_VOLUME_UP if steps > 0 else VK_VOLUME_DOWN
        count = abs(steps)
        user32 = ctypes.windll.user32
        for _ in range(count):
            user32.keybd_event(key, 0, 0, 0)
            time.sleep(0.015)
            user32.keybd_event(key, 0, 2, 0)
            time.sleep(0.015)
    except Exception as e:
        print(f"[Volume Error] {e}")


def toggle_mute():
    """Toggles Windows system audio mute."""
    try:
        user32 = ctypes.windll.user32
        user32.keybd_event(VK_VOLUME_MUTE, 0, 0, 0)
        time.sleep(0.02)
        user32.keybd_event(VK_VOLUME_MUTE, 0, 2, 0)
    except Exception as e:
        print(f"[Mute Error] {e}")


def lock_workstation():
    """Locks Windows workstation."""
    try:
        ctypes.windll.user32.LockWorkStation()
    except Exception:
        try:
            subprocess.Popen("rundll32.exe user32.dll,LockWorkStation", shell=True)
        except Exception as e:
            print(f"[Lock Error] {e}")


def open_snipping_tool():
    """Opens Windows Snipping Tool / Screen Clip."""
    try:
        os.startfile("ms-screenclip:")
    except Exception:
        try:
            subprocess.Popen("snippingtool.exe")
        except Exception:
            try:
                subprocess.Popen("explorer.exe ms-screenclip:")
            except Exception as e:
                print(f"[Snipping Error] {e}")


def open_powershell():
    """Opens Windows PowerShell or Windows Terminal."""
    try:
        subprocess.Popen("wt.exe")
    except Exception:
        subprocess.Popen("powershell.exe")


def set_brightness(level: int):
    """Sets monitor brightness using Windows WMI methods."""
    level = max(0, min(100, int(level)))
    cmd = f"(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"
    threading.Thread(target=lambda: subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True), daemon=True).start()


def adjust_brightness(delta: int):
    """Adjusts monitor brightness up or down by delta percent."""
    cmd = f"$cur = (Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness).CurrentBrightness; $new = [Math]::Max(0, [Math]::Min(100, $cur + ({delta}))); (Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $new)"
    threading.Thread(target=lambda: subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True), daemon=True).start()



class GlobalHotkeyThread(QThread):
    """Background listener for global Ctrl+Shift+Space hotkey."""
    hotkey_pressed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True

    def run(self):
        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT, VK_SPACE):
            print("[Hotkey] Note: Ctrl+Shift+Space could not be registered (may be bound by another app).")
            return

        msg = wintypes.MSG()
        try:
            while self.running:
                if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    if msg.message == 0x0312:  # WM_HOTKEY
                        self.hotkey_pressed.emit()
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                time.sleep(0.03)
        finally:
            user32.UnregisterHotKey(None, HOTKEY_ID)

    def stop(self):
        self.running = False


# --------------------------------------------------------------------------------------
# NON-BLOCKING TEXT-TO-SPEECH ENGINE
# --------------------------------------------------------------------------------------
class SpeechEngine(QObject):
    """Speaks JAX's confirmations and replies on a non-blocking daemon thread."""
    speech_started = pyqtSignal()
    speech_finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.enabled = True
        self._lock = threading.Lock()
        self._is_speaking = False

    def speak(self, text: str):
        if not self.enabled or not text or not HAS_PYTTSX3:
            return

        clean_text = re.sub(r'https?://\S+', 'link', text)
        clean_text = re.sub(r'[`*#_~]', '', clean_text)
        clean_text = clean_text.strip()
        if not clean_text:
            return

        def _worker():
            with self._lock:
                self._is_speaking = True
                self.speech_started.emit()
                try:
                    engine = pyttsx3.init('sapi5')
                    engine.setProperty('rate', 185)
                    engine.setProperty('volume', 0.95)
                    voices = engine.getProperty('voices')
                    for v in voices:
                        if "david" in v.name.lower() or "zira" in v.name.lower() or "mark" in v.name.lower():
                            engine.setProperty('voice', v.id)
                            break
                    engine.say(clean_text)
                    engine.runAndWait()
                    engine.stop()
                except Exception as e:
                    print(f"[TTS Notice] {e}")
                finally:
                    self._is_speaking = False
                    self.speech_finished.emit()

        threading.Thread(target=_worker, daemon=True).start()

    def stop_speaking(self):
        self._is_speaking = False


# --------------------------------------------------------------------------------------
# ASYNCHRONOUS MICROPHONE VOICE LISTENER THREAD
# --------------------------------------------------------------------------------------
class VoiceListenThread(QThread):
    """Non-blocking audio capture and Google Speech recognition."""
    calibration_started = pyqtSignal()
    listening_started = pyqtSignal()
    transcription_done = pyqtSignal(str)
    audio_amplitude = pyqtSignal(float)
    error_occurred = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.recognizer = sr.Recognizer() if HAS_SPEECH_RECOGNITION else None

    def run(self):
        if not HAS_SPEECH_RECOGNITION:
            self.error_occurred.emit("SpeechRecognition is not installed. Run: pip install SpeechRecognition pyaudio")
            return

        try:
            with sr.Microphone() as source:
                self.calibration_started.emit()
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                self.recognizer.dynamic_energy_threshold = True

                self.listening_started.emit()
                audio = self.recognizer.listen(source, timeout=6.0, phrase_time_limit=8.0)

            text = self.recognizer.recognize_google(audio)
            if text and text.strip():
                self.transcription_done.emit(text.strip())
            else:
                self.error_occurred.emit("No speech detected.")

        except sr.WaitTimeoutError:
            self.error_occurred.emit("Listening timed out. No speech heard.")
        except sr.UnknownValueError:
            self.error_occurred.emit("Could not understand audio. Try again.")
        except sr.RequestError as e:
            self.error_occurred.emit(f"Speech service network error: {e}")
        except Exception as e:
            err = str(e)
            if "PyAudio" in err or "pyaudio" in err:
                self.error_occurred.emit("PyAudio not found. Install with: pip install pyaudio")
            else:
                self.error_occurred.emit(f"Microphone notice: {err}")


# --------------------------------------------------------------------------------------
# APP HELPERS (BRAVE, WHATSAPP, SPOTIFY, ETC.)
# --------------------------------------------------------------------------------------
def find_brave_browser() -> str | None:
    """Detects brave.exe on Windows across standard program files and local appdata."""
    paths = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
        os.path.expandvars(r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def launch_brave(url_or_query: str = ""):
    """Launches Brave Browser directly or opens URL in it."""
    brave_path = find_brave_browser()
    if brave_path:
        if url_or_query:
            subprocess.Popen([brave_path, url_or_query])
        else:
            subprocess.Popen([brave_path])
    else:
        if url_or_query:
            webbrowser.open(url_or_query)
        else:
            webbrowser.open("https://search.brave.com")


def launch_whatsapp():
    """Launches WhatsApp Desktop via protocol handler or WhatsApp Web."""
    try:
        os.startfile("whatsapp:")
    except Exception:
        webbrowser.open("https://web.whatsapp.com")


def launch_antigravity() -> bool:
    """Launches Google Antigravity IDE."""
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Antigravity IDE\Antigravity IDE.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Antigravity IDE\bin\antigravity-ide.cmd"),
        os.path.expandvars(r"%ProgramFiles%\Antigravity IDE\Antigravity IDE.exe"),
    ]
    for c in candidates:
        if os.path.exists(c):
            subprocess.Popen([c])
            return True
    try:
        subprocess.Popen("antigravity", shell=True)
        return True
    except Exception:
        return False


class StorageOptimizerThread(QThread):
    """Background thread to clean %TEMP% junk files and empty Windows Recycle Bin."""
    cleanup_done = pyqtSignal(float, int, str)

    def run(self):
        freed_bytes = 0
        file_count = 0

        # 1. Clean Temp folders
        temp_folders = [
            tempfile.gettempdir(),
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Temp'),
            r"C:\Windows\Temp"
        ]
        visited = set()
        for folder in temp_folders:
            if not folder or folder in visited or not os.path.exists(folder):
                continue
            visited.add(folder)
            for root, dirs, files in os.walk(folder):
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        sz = os.path.getsize(fp)
                        os.remove(fp)
                        freed_bytes += sz
                        file_count += 1
                    except Exception:
                        pass
                for d in dirs:
                    dp = os.path.join(root, d)
                    try:
                        os.rmdir(dp)
                    except Exception:
                        pass

        # 2. Empty Windows Recycle Bin
        try:
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x00000007)
        except Exception as e:
            print(f"[RecycleBin Notice] {e}")

        freed_mb = round(freed_bytes / (1024 * 1024), 1)
        if freed_mb >= 1024:
            summary = f"{round(freed_mb / 1024, 2)} GB"
        else:
            summary = f"{freed_mb} MB"

        self.cleanup_done.emit(freed_mb, file_count, summary)


class DriveGaugeWidget(QWidget):
    """Visual telemetry gauge bar for Drive C: System and Drive D: Data."""
    def __init__(self, drive_letter: str, drive_name: str, gradient_colors: tuple, parent=None):
        super().__init__(parent)
        self.drive_letter = drive_letter
        self.drive_name = drive_name
        self.gradient_colors = gradient_colors

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(3)

        hdr = QHBoxLayout()
        self.lbl_title = QLabel(f"💾 {drive_name}")
        self.lbl_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 10px;")
        hdr.addWidget(self.lbl_title)

        hdr.addStretch()

        self.lbl_stats = QLabel("-- GB / -- GB (--%)")
        self.lbl_stats.setStyleSheet("color: #38BDF8; font-size: 9px; font-weight: 600;")
        hdr.addWidget(self.lbl_stats)
        layout.addLayout(hdr)

        self.bar = QFrame()
        self.bar.setFixedHeight(8)
        self.bar.setStyleSheet("background: rgba(255, 255, 255, 0.08); border-radius: 4px;")
        layout.addWidget(self.bar)

        self.lbl_free = QLabel("Free: -- GB available")
        self.lbl_free.setStyleSheet("color: #64748B; font-size: 8px;")
        layout.addWidget(self.lbl_free)

        self.refresh()

    def refresh(self):
        try:
            drive_path = f"{self.drive_letter}:\\"
            if os.path.exists(drive_path) and HAS_PSUTIL:
                usage = psutil.disk_usage(drive_path)
                total_gb = round(usage.total / (1024**3), 1)
                used_gb = round(usage.used / (1024**3), 1)
                free_gb = round(usage.free / (1024**3), 1)
                percent = usage.percent

                self.lbl_stats.setText(f"{used_gb} GB / {total_gb} GB ({percent}%)")
                self.lbl_free.setText(f"Free: {free_gb} GB available")

                c1, c2 = self.gradient_colors
                pct = max(2, min(100, int(percent)))
                self.bar.setStyleSheet(f"""
                    QFrame {{
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                            stop:0 {c1}, stop:{pct/100:.2f} {c2},
                            stop:{min(1.0, (pct+1)/100):.2f} rgba(255, 255, 255, 0.08),
                            stop:1 rgba(255, 255, 255, 0.08));
                        border-radius: 4px;
                    }}
                """)
                self.setVisible(True)
            else:
                self.setVisible(False)
        except Exception:
            pass


# --------------------------------------------------------------------------------------
# JAX INSTRUCTION & APP LAUNCHER ENGINE (execute_jax_instruction)
# --------------------------------------------------------------------------------------
class JAXInstructionWorker(QThread):
    """
    Executes spoken or typed instructions for JAX.
    Strips 'JAX' / 'Hey JAX' prefixes, executes instant Windows commands,
    or queries cloud / local LLM backends with JAX's system prompt.
    """
    instruction_executed = pyqtSignal(str, str)  # response_text, action_type
    status_update = pyqtSignal(str)

    def __init__(self, raw_query: str, parent=None):
        super().__init__(parent)
        self.raw_query = raw_query.strip()

    def run(self):
        # Strip optional "hey jax" or "jax" prefix
        cleaned = re.sub(r'^(hey\s+)?jax[,:\s]*', '', self.raw_query, flags=re.IGNORECASE).strip()
        q_lower = cleaned.lower()

        # ----------------------------------------------------------------------
        # 1. STEALTH & RESTORE COMMANDS
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["hide island", "hide dynamic island", "stealth mode", "hide", "go stealth"]):
            self.instruction_executed.emit("JAX entering stealth mode.", "HIDE_ISLAND")
            return

        if any(k in q_lower for k in ["show island", "restore island", "wake up", "show dynamic island"]):
            self.instruction_executed.emit("JAX restored.", "SHOW_ISLAND")
            return

        # ----------------------------------------------------------------------
        # 2. WHATSAPP
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["open whatsapp", "launch whatsapp", "whatsapp"]):
            launch_whatsapp()
            self.instruction_executed.emit("JAX opened WhatsApp.", "APP_LAUNCH")
            return

        # ----------------------------------------------------------------------
        # 3. YOUTUBE (OPEN, SEARCH, OR PLAY)
        # ----------------------------------------------------------------------
        if "search youtube for" in q_lower or "play" in q_lower and "on youtube" in q_lower:
            match = re.search(r'(?:search youtube for|play)\s+(.+?)(?:\s+on youtube)?$', q_lower)
            topic = match.group(1).strip() if match else cleaned
            url = f"https://www.youtube.com/results?search_query={quote_plus(topic)}"
            webbrowser.open(url)
            self.instruction_executed.emit(f"JAX playing {topic} on YouTube.", "YOUTUBE")
            return

        if any(k in q_lower for k in ["open youtube", "launch youtube", "youtube"]):
            webbrowser.open("https://www.youtube.com")
            self.instruction_executed.emit("JAX opened YouTube.", "YOUTUBE")
            return

        # ----------------------------------------------------------------------
        # 4. BRAVE BROWSER & BRAVE SEARCH
        # ----------------------------------------------------------------------
        if "search brave for" in q_lower or "brave search" in q_lower:
            match = re.search(r'search brave for\s+(.+)$', q_lower)
            query = match.group(1).strip() if match else cleaned
            url = f"https://search.brave.com/search?q={quote_plus(query)}"
            launch_brave(url)
            self.instruction_executed.emit(f"JAX searching Brave for {query}.", "BRAVE")
            return

        if any(k in q_lower for k in ["open brave", "launch brave", "brave"]):
            launch_brave()
            self.instruction_executed.emit("JAX opened Brave Browser.", "BRAVE")
            return

        # ----------------------------------------------------------------------
        # 5. SPOTIFY, DISCORD, VS CODE
        # ----------------------------------------------------------------------
        if "spotify" in q_lower:
            try:
                os.startfile("spotify:")
            except Exception:
                webbrowser.open("https://open.spotify.com")
            self.instruction_executed.emit("JAX opened Spotify.", "SPOTIFY")
            return

        if "discord" in q_lower:
            try:
                os.startfile("discord:")
            except Exception:
                webbrowser.open("https://discord.com/app")
            self.instruction_executed.emit("JAX opened Discord.", "DISCORD")
            return

        if any(k in q_lower for k in ["open vs code", "open vscode", "vs code", "vscode"]):
            subprocess.Popen("code", shell=True)
            self.instruction_executed.emit("JAX opened Visual Studio Code.", "VSCODE")
            return

        # ----------------------------------------------------------------------
        # 6. WINDOWS SYSTEM TOOLS
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["open explorer", "open files", "file explorer", "my computer"]):
            subprocess.Popen("explorer.exe")
            self.instruction_executed.emit("JAX opened File Explorer.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["open settings", "windows settings", "settings"]):
            try:
                os.startfile("ms-settings:")
            except Exception:
                pass
            self.instruction_executed.emit("JAX opened Windows Settings.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["open calculator", "calculator", "calc"]):
            subprocess.Popen("calc.exe")
            self.instruction_executed.emit("JAX opened Windows Calculator.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["open notepad", "notepad"]):
            subprocess.Popen("notepad.exe")
            self.instruction_executed.emit("JAX opened Notepad.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["open task manager", "task manager", "taskmgr"]):
            subprocess.Popen("taskmgr.exe")
            self.instruction_executed.emit("JAX opened Windows Task Manager.", "SYS_TOOL")
            return

        # Windows System Updates
        if any(k in q_lower for k in ["system update", "windows update", "check updates", "check for updates", "update windows", "system updates"]):
            try:
                os.startfile("ms-settings:windowsupdate")
            except Exception:
                pass
            self.instruction_executed.emit("JAX opened Windows Update settings to scan for system updates.", "SYS_TOOL")
            return

        # Storage Optimization & Laptop Clean
        if any(k in q_lower for k in ["clean storage", "free up space", "clean my laptop", "clean laptop", "optimize laptop", "clear cache", "empty recycle bin", "clean temp", "storage clean"]):
            self.instruction_executed.emit("OPTIMIZE_STORAGE_TRIGGER", "OPTIMIZE_STORAGE")
            return

        # Google Antigravity IDE Launcher
        if any(k in q_lower for k in ["open antigravity", "launch antigravity", "antigravity ide", "google antigravity", "antigravity"]):
            success = launch_antigravity()
            if success:
                self.instruction_executed.emit("JAX launched Google Antigravity IDE.", "SYS_TOOL")
            else:
                self.instruction_executed.emit("JAX could not find Antigravity IDE in standard program paths.", "SYS_TOOL")
            return

        # Drive & Disk Telemetry Query
        if any(k in q_lower for k in ["drive status", "storage status", "check storage", "check disk", "disk space"]):
            c_info = ""
            d_info = ""
            if HAS_PSUTIL:
                c_u = psutil.disk_usage('C:')
                c_info = f"Drive C has {round(c_u.free/(1024**3), 1)} GB free ({c_u.percent}% used)"
                if os.path.exists('D:\\'):
                    d_u = psutil.disk_usage('D:')
                    d_info = f", and Drive D has {round(d_u.free/(1024**3), 1)} GB free"
                self.instruction_executed.emit(f"JAX storage report: {c_info}{d_info}.", "TELEMETRY")
                return

        # ----------------------------------------------------------------------
        # 7. WORKSTATION LOCK, SNIPPING TOOL & POWERSHELL
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["lock laptop", "lock workstation", "lock screen", "lock pc", "lock computer"]):
            lock_workstation()
            self.instruction_executed.emit("JAX locked your laptop.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["take screenshot", "screenshot", "snipping tool", "screen clip", "capture screen", "snip"]):
            open_snipping_tool()
            self.instruction_executed.emit("JAX opened Snipping Tool for screen clip.", "SYS_TOOL")
            return

        if any(k in q_lower for k in ["open powershell", "launch powershell", "powershell", "open terminal", "terminal"]):
            open_powershell()
            self.instruction_executed.emit("JAX opened Windows PowerShell.", "SYS_TOOL")
            return

        # ----------------------------------------------------------------------
        # 8. AUDIO & VOLUME CONTROLS
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["mute volume", "mute", "unmute", "toggle mute", "silence"]):
            toggle_mute()
            self.instruction_executed.emit("JAX toggled audio mute.", "AUDIO")
            return

        if any(k in q_lower for k in ["volume up", "increase volume", "turn it up", "louder", "boost volume"]):
            change_volume(5)
            self.instruction_executed.emit("JAX increased volume.", "AUDIO")
            return

        if any(k in q_lower for k in ["volume down", "decrease volume", "turn it down", "quieter", "lower volume"]):
            change_volume(-5)
            self.instruction_executed.emit("JAX decreased volume.", "AUDIO")
            return

        if any(k in q_lower for k in ["play music", "pause music", "pause", "resume"]):
            send_media_key(VK_MEDIA_PLAY_PAUSE)
            self.instruction_executed.emit("JAX toggled media playback.", "AUDIO")
            return

        if any(k in q_lower for k in ["next track", "next song", "skip song"]):
            send_media_key(VK_MEDIA_NEXT_TRACK)
            self.instruction_executed.emit("JAX skipped to next track.", "AUDIO")
            return

        if any(k in q_lower for k in ["previous track", "prev track", "previous song"]):
            send_media_key(VK_MEDIA_PREV_TRACK)
            self.instruction_executed.emit("JAX returned to previous track.", "AUDIO")
            return

        # ----------------------------------------------------------------------
        # 9. SCREEN BRIGHTNESS CONTROLS
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["brightness up", "increase brightness", "brighter", "more brightness"]):
            adjust_brightness(10)
            self.instruction_executed.emit("JAX increased screen brightness by 10%.", "BRIGHTNESS")
            return

        if any(k in q_lower for k in ["brightness down", "decrease brightness", "dimmer", "lower brightness", "less brightness"]):
            adjust_brightness(-10)
            self.instruction_executed.emit("JAX decreased screen brightness by 10%.", "BRIGHTNESS")
            return

        b_match = re.search(r'(?:set\s+)?brightness(?:\s+to)?\s+(\d+)', q_lower)
        if b_match:
            b_val = max(0, min(100, int(b_match.group(1))))
            set_brightness(b_val)
            self.instruction_executed.emit(f"JAX set brightness to {b_val}%.", "BRIGHTNESS")
            return

        if "max brightness" in q_lower or "maximum brightness" in q_lower:
            set_brightness(100)
            self.instruction_executed.emit("JAX set brightness to maximum.", "BRIGHTNESS")
            return

        if "min brightness" in q_lower or "minimum brightness" in q_lower:
            set_brightness(10)
            self.instruction_executed.emit("JAX set brightness to minimum.", "BRIGHTNESS")
            return

        # ----------------------------------------------------------------------
        # 10. QUICK NOTES & SCRATCHPAD
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["open notes", "show notes", "open scratchpad", "scratchpad", "my notes", "notes"]):
            self.instruction_executed.emit("SWITCH_TAB_NOTES", "SWITCH_TAB_NOTES")
            return

        note_match = re.search(r'(?:take\s+(?:a\s+)?note|add\s+note|save\s+note|write\s+note)\s+(.+)$', cleaned, flags=re.IGNORECASE)
        if note_match:
            note_content = note_match.group(1).strip()
            self.instruction_executed.emit(f"APPEND_NOTE:{note_content}", "APPEND_NOTE")
            return

        # ----------------------------------------------------------------------
        # 7. SYSTEM TELEMETRY (CPU, RAM, BATTERY) — NO CLOCK/TIME!
        # ----------------------------------------------------------------------
        if any(k in q_lower for k in ["system status", "check cpu and battery", "cpu", "ram", "battery", "telemetry"]):
            if HAS_PSUTIL:
                cpu = int(psutil.cpu_percent(interval=0.2))
                ram = int(psutil.virtual_memory().percent)
                bat = psutil.sensors_battery()
                bat_str = f", Battery is {bat.percent}%" if bat else ""
                reply = f"JAX system status: CPU is at {cpu}%, RAM is at {ram}%{bat_str}."
                self.instruction_executed.emit(reply, "TELEMETRY")
                return
            self.instruction_executed.emit("JAX system telemetry is active.", "TELEMETRY")
            return

        # ----------------------------------------------------------------------
        # 8. MULTI-BACKEND AI CHATBOT ROUTING
        # ----------------------------------------------------------------------
        self.status_update.emit("JAX querying AI backend...")

        # Option A: Google Gemini API (gemini-2.5-flash / gemini-1.5-flash)
        gemini_key = os.environ.get("GEMINI_API_KEY")
        if gemini_key and HAS_REQUESTS:
            reply = self._query_gemini(gemini_key, cleaned)
            if reply:
                self.instruction_executed.emit(reply, "AI_REPLY")
                return

        # Option B: OpenAI API (gpt-4o-mini)
        openai_key = os.environ.get("OPENAI_API_KEY")
        if openai_key and HAS_REQUESTS:
            reply = self._query_openai(openai_key, cleaned)
            if reply:
                self.instruction_executed.emit(reply, "AI_REPLY")
                return

        # Option C: Local Ollama (llama3)
        if HAS_REQUESTS:
            reply = self._query_ollama(cleaned)
            if reply:
                self.instruction_executed.emit(reply, "AI_REPLY")
                return

        # Option D: JAX Intelligent Offline Fallback
        fallback = self._get_offline_fallback(cleaned)
        self.instruction_executed.emit(fallback, "OFFLINE_REPLY")

    def _query_gemini(self, api_key: str, prompt: str) -> str | None:
        endpoints = [
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}",
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        ]
        payload = {
            "contents": [{"parts": [{"text": f"Instruction: {SYSTEM_PROMPT}\n\nUser: {prompt}"}]}],
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 80}
        }
        for url in endpoints:
            try:
                res = requests.post(url, json=payload, timeout=4.5)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        return text.strip()
            except Exception:
                continue
        return None

    def _query_openai(self, api_key: str, prompt: str) -> str | None:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 75,
            "temperature": 0.7
        }
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=4.5)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    def _query_ollama(self, prompt: str) -> str | None:
        url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3",
            "prompt": f"{SYSTEM_PROMPT}\nUser: {prompt}\nJAX:",
            "stream": False
        }
        try:
            res = requests.post(url, json=payload, timeout=3.5)
            if res.status_code == 200:
                return res.json().get("response", "").strip()
        except Exception:
            pass
        return None

    def _get_offline_fallback(self, query: str) -> str:
        q = query.lower()
        if "who are you" in q or "what are you" in q:
            return "I am JAX, your voice and chatbot desktop assistant overlay."
        if "how does a binary search tree work" in q or "binary search tree" in q:
            return "A binary search tree stores sorted keys: left child is smaller, right child is larger. This enables logarithmic lookups, insertions, and deletions."
        if "help" in q or "what can you do" in q:
            return "I launch WhatsApp, YouTube, Brave, Spotify, VS Code, and Windows tools, plus answer questions and check CPU status."
        return f"JAX received: '{query}'. Set GEMINI_API_KEY or OPENAI_API_KEY for live multi-backend cloud intelligence."


# --------------------------------------------------------------------------------------
# 18-BAR ANIMATED VOICE WAVEFORM WIDGET
# --------------------------------------------------------------------------------------
class VoiceWaveformWidget(QWidget):
    """
    Renders an 18-bar Siri-style fluid audio equalizer with dynamic QLinearGradient.
    States: IDLE, LISTENING, PROCESSING, SPEAKING, ERROR.
    """
    STATE_IDLE = 0
    STATE_LISTENING = 1
    STATE_PROCESSING = 2
    STATE_SPEAKING = 3
    STATE_ERROR = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bar_count = 18
        self.state = self.STATE_IDLE
        self.bar_heights = [0.15] * self.bar_count
        self.target_heights = [0.15] * self.bar_count
        self.phase = 0.0

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._update_bars)
        self.anim_timer.start(30)

        self.setMinimumHeight(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_state(self, state: int):
        self.state = state
        self.update()

    def _update_bars(self):
        self.phase += 0.20
        if self.phase > math.pi * 200:
            self.phase = 0.0

        for i in range(self.bar_count):
            norm_idx = i / (self.bar_count - 1)
            bell_curve = math.sin(norm_idx * math.pi)

            if self.state == self.STATE_IDLE:
                base = 0.12 + 0.05 * math.sin(self.phase * 0.9 + norm_idx * 3.0)
                self.target_heights[i] = base * bell_curve

            elif self.state == self.STATE_LISTENING:
                w1 = math.sin(self.phase * 2.8 + i * 0.8)
                w2 = math.cos(self.phase * 1.9 - i * 0.5)
                jitter = random.uniform(0.12, 0.45)
                val = 0.25 + 0.38 * abs(w1 + w2) * bell_curve + jitter * 0.3
                self.target_heights[i] = min(0.96, val)

            elif self.state == self.STATE_PROCESSING:
                scanner = (math.sin(self.phase * 3.2) + 1) / 2
                dist = abs(norm_idx - scanner)
                val = max(0.1, 1.0 - dist * 4.0) * bell_curve
                self.target_heights[i] = max(0.14, val * 0.85)

            elif self.state == self.STATE_SPEAKING:
                pulse = math.sin(self.phase * 4.2 + i * 0.6)
                pulse2 = math.cos(self.phase * 2.3 + i * 1.1)
                val = (0.35 + 0.45 * abs(pulse * pulse2)) * bell_curve
                self.target_heights[i] = min(1.0, val + random.uniform(0.08, 0.25))

            elif self.state == self.STATE_ERROR:
                self.target_heights[i] = 0.18 + 0.1 * math.sin(self.phase * 5.0)

            self.bar_heights[i] += (self.target_heights[i] - self.bar_heights[i]) * 0.36

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width = self.width()
        height = self.height()
        spacing = 4
        total_spacing = spacing * (self.bar_count - 1)
        bar_w = max(4.0, (width - total_spacing) / self.bar_count)
        center_y = height / 2.0

        for i in range(self.bar_count):
            h_pct = max(0.08, min(1.0, self.bar_heights[i]))
            bar_h = max(6.0, h_pct * (height - 12))
            x = i * (bar_w + spacing)
            y = center_y - (bar_h / 2.0)

            gradient = QLinearGradient(x, y, x, y + bar_h)

            if self.state == self.STATE_SPEAKING:
                gradient.setColorAt(0.0, QColor(0, 242, 254))
                gradient.setColorAt(0.5, QColor(168, 85, 247))
                gradient.setColorAt(1.0, QColor(236, 72, 153))
            elif self.state == self.STATE_LISTENING:
                gradient.setColorAt(0.0, QColor(56, 189, 248))
                gradient.setColorAt(0.5, QColor(129, 140, 248))
                gradient.setColorAt(1.0, QColor(52, 211, 153))
            elif self.state == self.STATE_PROCESSING:
                gradient.setColorAt(0.0, QColor(251, 146, 60))
                gradient.setColorAt(1.0, QColor(244, 63, 94))
            elif self.state == self.STATE_ERROR:
                gradient.setColorAt(0.0, QColor(239, 68, 68))
                gradient.setColorAt(1.0, QColor(185, 28, 28))
            else:
                gradient.setColorAt(0.0, QColor(147, 51, 234, 180))
                gradient.setColorAt(1.0, QColor(79, 70, 229, 120))

            painter.setBrush(QBrush(gradient))
            painter.setPen(Qt.PenStyle.NoPen)
            radius = bar_w / 2.0
            painter.drawRoundedRect(QRect(int(x), int(y), int(bar_w), int(bar_h)), radius, radius)


# --------------------------------------------------------------------------------------
# CHAT BUBBLE WIDGET
# --------------------------------------------------------------------------------------
class ChatBubble(QWidget):
    """Clean rounded message bubble with You: and JAX: identity prefixes."""
    def __init__(self, text: str, is_user: bool = False, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)

        prefix = "You: " if is_user else "JAX: "
        label = QLabel(f"<b>{prefix}</b>{text}")
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setFont(QFont("Segoe UI", 9))

        if is_user:
            label.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7C3AED, stop:1 #4F46E5);
                    color: #FFFFFF;
                    border-radius: 12px;
                    padding: 8px 12px;
                }
            """)
            layout.addStretch()
            layout.addWidget(label)
        else:
            label.setStyleSheet("""
                QLabel {
                    background: rgba(255, 255, 255, 0.08);
                    color: #F8FAFC;
                    border: 1px solid rgba(255, 255, 255, 0.12);
                    border-radius: 12px;
                    padding: 8px 12px;
                }
            """)
            layout.addWidget(label)
            layout.addStretch()


# --------------------------------------------------------------------------------------
# MAIN JAX DYNAMIC ISLAND DESKTOP OVERLAY (4-STATE MORPHING)
# --------------------------------------------------------------------------------------
class JAXDynamicIsland(QWidget):
    """
    Windows 10/11 Dynamic Island Desktop Overlay powered by JAX.
    Strictly NO clock or time displays.
    4 Modes:
      0: MODE_COMPACT (500×44 px at y = 8)
      1: MODE_HIDDEN (140×8 px at y = 0) with cursor hover-to-reveal
      2: MODE_VOICE (490×240 px at y = 8) with Auto-Loop toggle
      3: MODE_CHAT (490×440 px at y = 8)
    """

    MODE_COMPACT = 0
    MODE_HIDDEN = 1
    MODE_VOICE = 2
    MODE_CHAT = 3

    def __init__(self):
        super().__init__()

        # Frameless Always-On-Top Translucent Window
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # State Variables
        self.current_mode = self.MODE_COMPACT
        self.auto_loop_enabled = False
        self.drag_position = QPoint()
        self.is_dragging = False

        # Audio & Worker Threads
        self.speech_engine = SpeechEngine()
        self.voice_thread = None
        self.instruction_thread = None
        self.hotkey_thread = None

        # Build UI Structure
        self._init_ui()
        self._setup_threads()
        self._setup_hover_polling()
        self._setup_system_telemetry_timer()

        # Initial Placement: 490x36 at top-center (y = 6)
        self._center_window(490, 36, y=6)

    def _init_ui(self):
        """Constructs containers, button pills, and stacked mode widgets."""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(2, 1, 2, 1)

        # Outer frosted container
        self.container = QFrame(self)
        self.container.setObjectName("JAXContainer")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(6, 2, 6, 2)
        self.main_layout.addWidget(self.container)

        # Windows 11 Drop Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setColor(QColor(0, 0, 0, 190))
        shadow.setOffset(0, 3)
        self.container.setGraphicsEffect(shadow)

        # Stacked Pages
        self.stack = QStackedWidget(self.container)
        self.container_layout.addWidget(self.stack)

        # --------------------------------------------------------------
        # 1. COMPACT APP & JAX BAR (490 x 36 px at y = 6)
        # --------------------------------------------------------------
        self.compact_widget = QWidget()
        c_layout = QHBoxLayout(self.compact_widget)
        c_layout.setContentsMargins(2, 0, 2, 0)
        c_layout.setSpacing(4)

        # ⚡ JAX Badge
        self.jax_badge = QLabel("⚡ JAX")
        self.jax_badge.setFixedHeight(22)
        self.jax_badge.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #4F46E5);
                color: #FFFFFF;
                font-weight: 800;
                font-size: 10px;
                padding: 2px 7px;
                border-radius: 11px;
            }
        """)
        c_layout.addWidget(self.jax_badge)

        # Live System Updates & Telemetry Pill (Click for JAX voice report)
        self.btn_system = QPushButton("⚡ --%  🧠 --%")
        self.btn_system.setFixedHeight(22)
        self.btn_system.setToolTip("Live System Telemetry (Click for full JAX status report)")
        self.btn_system.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: #38BDF8;
                border-radius: 11px;
                padding: 0 6px;
                font-size: 9px;
                font-weight: 600;
                border: 1px solid rgba(56, 189, 248, 0.3);
            }
            QPushButton:hover {
                background: rgba(56, 189, 248, 0.2);
                color: #FFFFFF;
                border: 1px solid #38BDF8;
            }
        """)
        self.btn_system.clicked.connect(lambda: self.execute_jax_instruction("system status"))
        c_layout.addWidget(self.btn_system)

        # 1-Click Windows Task Manager Alignment (taskmgr.exe)
        self.btn_taskmgr = QPushButton("📊 TaskMgr")
        self.btn_taskmgr.setFixedHeight(22)
        self.btn_taskmgr.setToolTip("1-Click Launch Windows Task Manager (taskmgr.exe)")
        self.btn_taskmgr.setStyleSheet("""
            QPushButton {
                background: rgba(56, 189, 248, 0.16);
                color: #38BDF8;
                border-radius: 11px;
                padding: 0 6px;
                font-size: 9px;
                font-weight: 700;
                border: 1px solid rgba(56, 189, 248, 0.4);
            }
            QPushButton:hover {
                background: rgba(56, 189, 248, 0.32);
                color: #FFFFFF;
                border: 1px solid #38BDF8;
            }
        """)
        self.btn_taskmgr.clicked.connect(lambda: self.execute_jax_instruction("open task manager"))
        c_layout.addWidget(self.btn_taskmgr)

        # Quick-Launch App Pills (WhatsApp, Brave, Antigravity IDE, Storage Clean, Snip, Notes, Lock)
        btn_wa = self._create_app_pill("🟢 WA", lambda: launch_whatsapp())
        btn_brave = self._create_app_pill("🦁 Brave", lambda: launch_brave())
        btn_ide = self._create_app_pill("🚀 IDE", lambda: self.execute_jax_instruction("open antigravity"))
        btn_clean = self._create_app_pill("🧹 Clean", lambda: self.execute_jax_instruction("clean storage"))
        btn_snip = self._create_app_pill("✂️ Snip", lambda: self.execute_jax_instruction("take screenshot"))
        btn_notes = self._create_app_pill("📝 Notes", self._open_notes_tab)
        btn_lock = self._create_app_pill("🔒 Lock", lambda: self.execute_jax_instruction("lock laptop"))
        c_layout.addWidget(btn_wa)
        c_layout.addWidget(btn_brave)
        c_layout.addWidget(btn_ide)
        c_layout.addWidget(btn_clean)
        c_layout.addWidget(btn_snip)
        c_layout.addWidget(btn_notes)
        c_layout.addWidget(btn_lock)

        c_layout.addStretch()

        # Mode Action Buttons: 🎙️ Voice, 💬 Hub
        self.btn_open_voice = QPushButton("🎙️ Voice")
        self.btn_open_voice.setFixedHeight(22)
        self.btn_open_voice.setStyleSheet(self._mode_btn_style("#00F2FE", "#38BDF8"))
        self.btn_open_voice.clicked.connect(lambda: self.switch_mode(self.MODE_VOICE, start_listen=True))
        c_layout.addWidget(self.btn_open_voice)

        self.btn_open_chat = QPushButton("💬 Hub")
        self.btn_open_chat.setFixedHeight(22)
        self.btn_open_chat.setStyleSheet(self._mode_btn_style("#A855F7", "#C084FC"))
        self.btn_open_chat.clicked.connect(lambda: self.switch_mode(self.MODE_CHAT))
        c_layout.addWidget(self.btn_open_chat)

        self.stack.addWidget(self.compact_widget)

        # --------------------------------------------------------------
        # 2. HIDDEN STEALTH SENSOR STRIP (140 x 8 px at y = 0)
        # --------------------------------------------------------------
        self.hidden_widget = QWidget()
        h_layout = QHBoxLayout(self.hidden_widget)
        h_layout.setContentsMargins(0, 0, 0, 0)
        sensor_bar = QFrame()
        sensor_bar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:0.5 #00F2FE, stop:1 #9333EA);
            border-radius: 4px;
        """)
        h_layout.addWidget(sensor_bar)
        self.stack.addWidget(self.hidden_widget)

        # --------------------------------------------------------------
        # 3. JAX VOICE INSTRUCTION MODE (490 x 240 px)
        # --------------------------------------------------------------
        self.voice_widget = QWidget()
        v_layout = QVBoxLayout(self.voice_widget)
        v_layout.setContentsMargins(8, 4, 8, 6)
        v_layout.setSpacing(6)

        # Voice Header
        v_header = QHBoxLayout()
        v_title = QLabel("🎙️ JAX Voice Assistant")
        v_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 12px;")
        v_header.addWidget(v_title)

        v_header.addStretch()

        # 🔁 Auto-Loop: ON/OFF Toggle
        self.btn_autoloop = QPushButton("🔁 Auto-Loop: OFF")
        self.btn_autoloop.setFixedHeight(22)
        self.btn_autoloop.setStyleSheet(self._toggle_btn_style(False))
        self.btn_autoloop.clicked.connect(self._toggle_autoloop)
        v_header.addWidget(self.btn_autoloop)

        # Switch to Chat Button
        btn_v_to_chat = QPushButton("💬 Chat")
        btn_v_to_chat.setFixedHeight(22)
        btn_v_to_chat.setStyleSheet(self._mode_btn_style("#A855F7", "#C084FC"))
        btn_v_to_chat.clicked.connect(lambda: self.switch_mode(self.MODE_CHAT))
        v_header.addWidget(btn_v_to_chat)

        # Close Button
        btn_v_close = QPushButton("✕")
        btn_v_close.setFixedSize(22, 22)
        btn_v_close.setStyleSheet(self._close_btn_style())
        btn_v_close.clicked.connect(lambda: self.switch_mode(self.MODE_COMPACT))
        v_header.addWidget(btn_v_close)
        v_layout.addLayout(v_header)

        # Quick-Launch App Bar in Voice Mode
        app_row = QHBoxLayout()
        app_row.setSpacing(4)
        app_row.addWidget(self._create_app_pill("🟢 WA", lambda: launch_whatsapp()))
        app_row.addWidget(self._create_app_pill("🦁 Brave", lambda: launch_brave()))
        app_row.addWidget(self._create_app_pill("🚀 IDE", lambda: self.execute_jax_instruction("open antigravity")))
        app_row.addWidget(self._create_app_pill("🧹 Clean", lambda: self.execute_jax_instruction("clean storage")))
        app_row.addWidget(self._create_app_pill("✂️ Snip", lambda: self.execute_jax_instruction("take screenshot")))
        app_row.addWidget(self._create_app_pill("🔒 Lock", lambda: self.execute_jax_instruction("lock laptop")))
        app_row.addWidget(self._create_app_pill("📝 Notes", self._open_notes_tab))
        app_row.addWidget(self._create_app_pill("⚡ PS", lambda: self.execute_jax_instruction("open powershell")))
        v_layout.addLayout(app_row)

        # 18-Bar Siri-style Audio Equalizer
        self.waveform = VoiceWaveformWidget(self)
        v_layout.addWidget(self.waveform)

        # Live Transcription / Assistant Status Text
        self.voice_status_label = QLabel("Click 'Speak to JAX' or say 'JAX, open WhatsApp'")
        self.voice_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.voice_status_label.setWordWrap(True)
        self.voice_status_label.setStyleSheet("color: #00F2FE; font-size: 11px; font-weight: 500;")
        v_layout.addWidget(self.voice_status_label)

        # 🎙️ Speak to JAX Button
        self.btn_mic_speak = QPushButton("🎙️ Speak to JAX")
        self.btn_mic_speak.setFixedHeight(34)
        self.btn_mic_speak.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #3B82F6);
                color: #FFFFFF;
                font-weight: 700;
                font-size: 12px;
                border-radius: 17px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #A855F7, stop:1 #60A5FA);
            }
        """)
        self.btn_mic_speak.clicked.connect(self.start_voice_listening)
        v_layout.addWidget(self.btn_mic_speak)

        self.stack.addWidget(self.voice_widget)

        # --------------------------------------------------------------
        # 4. JAX CHATBOT MODE (490 x 440 px)
        # --------------------------------------------------------------
        self.chat_widget = QWidget()
        chat_layout = QVBoxLayout(self.chat_widget)
        chat_layout.setContentsMargins(8, 4, 8, 6)
        chat_layout.setSpacing(6)

        # Chat Header Bar
        c_header = QHBoxLayout()
        c_title = QLabel("✨ JAX AI Chatbot & App Hub")
        c_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 12px;")
        c_header.addWidget(c_title)

        c_header.addStretch()

        # 🔊 JAX Voice: ON/OFF TTS Toggle
        self.btn_tts_toggle = QPushButton("🔊 JAX Voice: ON")
        self.btn_tts_toggle.setFixedHeight(22)
        self.btn_tts_toggle.setStyleSheet("""
            QPushButton {
                background: rgba(16, 185, 129, 0.2);
                color: #10B981;
                border: 1px solid rgba(16, 185, 129, 0.4);
                border-radius: 11px;
                padding: 0 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QPushButton:hover { background: rgba(16, 185, 129, 0.35); }
        """)
        self.btn_tts_toggle.clicked.connect(self._toggle_tts)
        c_header.addWidget(self.btn_tts_toggle)

        # Switch to Voice Button
        btn_c_to_voice = QPushButton("🎙️ Voice")
        btn_c_to_voice.setFixedHeight(22)
        btn_c_to_voice.setStyleSheet(self._mode_btn_style("#00F2FE", "#38BDF8"))
        btn_c_to_voice.clicked.connect(lambda: self.switch_mode(self.MODE_VOICE))
        c_header.addWidget(btn_c_to_voice)

        # Close Button
        btn_c_close = QPushButton("✕")
        btn_c_close.setFixedSize(22, 22)
        btn_c_close.setStyleSheet(self._close_btn_style())
        btn_c_close.clicked.connect(lambda: self.switch_mode(self.MODE_COMPACT))
        c_header.addWidget(btn_c_close)
        chat_layout.addLayout(c_header)

        # Segmented Navigation Tabs: 💬 Chat | 🧹 Storage | 🚀 Apps | 📝 Notes | 🎛️ Controls
        tab_row = QHBoxLayout()
        tab_row.setSpacing(4)
        self.btn_tab_chat = QPushButton("💬 Chat")
        self.btn_tab_storage = QPushButton("🧹 Storage")
        self.btn_tab_launch = QPushButton("🚀 Apps")
        self.btn_tab_notes = QPushButton("📝 Notes")
        self.btn_tab_controls = QPushButton("🎛️ Controls")
        for b in [self.btn_tab_chat, self.btn_tab_storage, self.btn_tab_launch, self.btn_tab_notes, self.btn_tab_controls]:
            b.setFixedHeight(24)

        tab_row.addWidget(self.btn_tab_chat)
        tab_row.addWidget(self.btn_tab_storage)
        tab_row.addWidget(self.btn_tab_launch)
        tab_row.addWidget(self.btn_tab_notes)
        tab_row.addWidget(self.btn_tab_controls)
        chat_layout.addLayout(tab_row)

        # Tab Stack
        self.hub_stack = QStackedWidget()
        chat_layout.addWidget(self.hub_stack)

        # --- TAB PAGE 0: CHAT VIEW ---
        page_chat = QWidget()
        p_chat_layout = QVBoxLayout(page_chat)
        p_chat_layout.setContentsMargins(0, 0, 0, 0)
        p_chat_layout.setSpacing(6)

        # Scrollable Conversation Area
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical {
                border: none;
                background: rgba(255, 255, 255, 0.05);
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 3px;
            }
        """)

        self.chat_history_container = QWidget()
        self.chat_history_container.setStyleSheet("background: transparent;")
        self.chat_history_layout = QVBoxLayout(self.chat_history_container)
        self.chat_history_layout.setContentsMargins(4, 4, 4, 4)
        self.chat_history_layout.setSpacing(6)
        self.chat_history_layout.addStretch()

        self.chat_scroll.setWidget(self.chat_history_container)
        p_chat_layout.addWidget(self.chat_scroll)

        # Initial Welcome Message
        self.add_chat_bubble(
            "Hello! I am JAX. Tell me: 'Clean storage', 'Open Antigravity', 'Open WhatsApp', 'Search YouTube', or 'Check CPU'.",
            is_user=False
        )

        # Input Box
        input_box = QHBoxLayout()
        input_box.setSpacing(6)

        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Tell JAX what to do or ask a question...")
        self.chat_input.setFixedHeight(34)
        self.chat_input.setStyleSheet("""
            QLineEdit {
                background: rgba(255, 255, 255, 0.08);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 17px;
                padding: 0 12px;
                font-size: 11px;
            }
            QLineEdit:focus {
                border: 1px solid #A855F7;
                background: rgba(255, 255, 255, 0.12);
            }
        """)
        self.chat_input.returnPressed.connect(self._send_chat_message)
        input_box.addWidget(self.chat_input)

        self.btn_send = QPushButton("➤")
        self.btn_send.setFixedSize(34, 34)
        self.btn_send.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #4F46E5);
                color: #FFFFFF;
                border-radius: 17px;
                font-size: 13px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #A855F7, stop:1 #6366F1);
            }
        """)
        self.btn_send.clicked.connect(self._send_chat_message)
        input_box.addWidget(self.btn_send)
        p_chat_layout.addLayout(input_box)
        self.hub_stack.addWidget(page_chat)

        # --- TAB PAGE 1: STORAGE & DRIVES OPTIMIZER ---
        page_storage = QWidget()
        p_storage_layout = QVBoxLayout(page_storage)
        p_storage_layout.setContentsMargins(4, 4, 4, 4)
        p_storage_layout.setSpacing(8)

        # 1-Click Clean Storage Card
        clean_card = QFrame()
        clean_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        clean_card_layout = QVBoxLayout(clean_card)
        clean_card_layout.setSpacing(5)

        lbl_clean_title = QLabel("🧹 Laptop Storage Clean & Cache Optimizer")
        lbl_clean_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 11px;")
        clean_card_layout.addWidget(lbl_clean_title)

        lbl_clean_desc = QLabel("Cleans %TEMP% junk files, user app cache, and empties Windows Recycle Bin.")
        lbl_clean_desc.setStyleSheet("color: #94A3B8; font-size: 9px;")
        lbl_clean_desc.setWordWrap(True)
        clean_card_layout.addWidget(lbl_clean_desc)

        self.btn_run_clean = QPushButton("🧹 1-Click Clean Storage & Optimize")
        self.btn_run_clean.setFixedHeight(32)
        self.btn_run_clean.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #0D9488);
                color: #FFFFFF;
                font-weight: 700;
                font-size: 11px;
                border-radius: 16px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10B981, stop:1 #14B8A6);
            }
        """)
        self.btn_run_clean.clicked.connect(self.trigger_storage_cleanup)
        clean_card_layout.addWidget(self.btn_run_clean)

        self.lbl_clean_status = QLabel("Ready to optimize | Say 'Clean storage' or click above")
        self.lbl_clean_status.setStyleSheet("color: #10B981; font-size: 9px; font-weight: 500;")
        clean_card_layout.addWidget(self.lbl_clean_status)
        p_storage_layout.addWidget(clean_card)

        # Drive Telemetry Gauges Card
        drives_card = QFrame()
        drives_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        drives_card_layout = QVBoxLayout(drives_card)
        drives_card_layout.setSpacing(6)

        lbl_drives_title = QLabel("📊 Live Drive Telemetry")
        lbl_drives_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 11px;")
        drives_card_layout.addWidget(lbl_drives_title)

        self.gauge_c = DriveGaugeWidget("C", "Drive C: (System)", ("#00F2FE", "#8B5CF6"), self)
        self.gauge_d = DriveGaugeWidget("D", "Drive D: (Data)", ("#10B981", "#06B6D4"), self)
        drives_card_layout.addWidget(self.gauge_c)
        drives_card_layout.addWidget(self.gauge_d)
        p_storage_layout.addWidget(drives_card)

        p_storage_layout.addStretch()
        self.hub_stack.addWidget(page_storage)

        # --- TAB PAGE 2: LAUNCH HUB (ANTIGRAVITY IDE & APPS) ---
        page_launch = QWidget()
        p_launch_layout = QVBoxLayout(page_launch)
        p_launch_layout.setContentsMargins(4, 4, 4, 4)
        p_launch_layout.setSpacing(8)

        # Highlighted Google Antigravity IDE Launch Card
        ide_card = QFrame()
        ide_card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(147, 51, 234, 0.18), stop:1 rgba(79, 70, 229, 0.18));
                border: 1px solid rgba(168, 85, 247, 0.5);
                border-radius: 12px;
                padding: 8px;
            }
        """)
        ide_layout = QVBoxLayout(ide_card)
        ide_layout.setSpacing(4)

        lbl_ide_title = QLabel("🚀 Google Antigravity IDE")
        lbl_ide_title.setStyleSheet("color: #FFFFFF; font-weight: 800; font-size: 12px;")
        ide_layout.addWidget(lbl_ide_title)

        lbl_ide_sub = QLabel("Full-Stack Agentic AI Desktop Coding Environment")
        lbl_ide_sub.setStyleSheet("color: #C084FC; font-size: 9px; font-weight: 500;")
        ide_layout.addWidget(lbl_ide_sub)

        btn_launch_ide = QPushButton("🚀 1-Click Launch Antigravity IDE")
        btn_launch_ide.setFixedHeight(30)
        btn_launch_ide.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #4F46E5);
                color: #FFFFFF;
                font-weight: 700;
                font-size: 11px;
                border-radius: 15px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #A855F7, stop:1 #6366F1);
            }
        """)
        btn_launch_ide.clicked.connect(lambda: self.execute_jax_instruction("open antigravity"))
        ide_layout.addWidget(btn_launch_ide)
        p_launch_layout.addWidget(ide_card)

        # Grid of Essential Apps
        grid_frame = QFrame()
        grid_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        grid_layout = QVBoxLayout(grid_frame)
        grid_layout.setSpacing(4)

        lbl_apps = QLabel("⚡ Quick Desktop App Hub")
        lbl_apps.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 10px;")
        grid_layout.addWidget(lbl_apps)

        r1 = QHBoxLayout()
        r1.addWidget(self._create_app_pill("🚀 Antigravity", lambda: self.execute_jax_instruction("open antigravity")))
        r1.addWidget(self._create_app_pill("🦁 Brave", lambda: launch_brave()))
        r1.addWidget(self._create_app_pill("💻 VS Code", lambda: subprocess.Popen("code", shell=True)))
        grid_layout.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(self._create_app_pill("🟢 WhatsApp", lambda: launch_whatsapp()))
        r2.addWidget(self._create_app_pill("▶️ YouTube", lambda: webbrowser.open("https://www.youtube.com")))
        r2.addWidget(self._create_app_pill("🎵 Spotify", lambda: os.startfile("spotify:") if hasattr(os, 'startfile') else None))
        grid_layout.addLayout(r2)

        r3 = QHBoxLayout()
        r3.addWidget(self._create_app_pill("📁 Explorer", lambda: subprocess.Popen("explorer.exe")))
        r3.addWidget(self._create_app_pill("⚡ PowerShell", lambda: open_powershell()))
        r3.addWidget(self._create_app_pill("📊 Task Manager", lambda: subprocess.Popen("taskmgr.exe")))
        grid_layout.addLayout(r3)

        r4 = QHBoxLayout()
        r4.addWidget(self._create_app_pill("📝 Notepad", lambda: subprocess.Popen("notepad.exe")))
        r4.addWidget(self._create_app_pill("🧮 Calculator", lambda: subprocess.Popen("calc.exe")))
        r4.addWidget(self._create_app_pill("✂️ Snipping Tool", lambda: open_snipping_tool()))
        grid_layout.addLayout(r4)

        p_launch_layout.addWidget(grid_frame)
        p_launch_layout.addStretch()
        self.hub_stack.addWidget(page_launch)

        # --- TAB PAGE 3: QUICK NOTES & SCRATCHPAD ---
        page_notes = QWidget()
        p_notes_layout = QVBoxLayout(page_notes)
        p_notes_layout.setContentsMargins(4, 4, 4, 4)
        p_notes_layout.setSpacing(6)

        notes_card = QFrame()
        notes_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(168, 85, 247, 0.35);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        nc_layout = QVBoxLayout(notes_card)
        nc_layout.setSpacing(5)

        nc_header = QHBoxLayout()
        lbl_notes_title = QLabel("📝 Quick Notes & Scratchpad")
        lbl_notes_title.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 11px;")
        nc_header.addWidget(lbl_notes_title)
        nc_header.addStretch()

        self.lbl_notes_status = QLabel("🟢 Auto-saved")
        self.lbl_notes_status.setStyleSheet("color: #10B981; font-size: 9px; font-weight: 600;")
        nc_header.addWidget(self.lbl_notes_status)
        nc_layout.addLayout(nc_header)

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Type ideas, to-dos, commands, or code snippets here...\nAuto-saves locally to scratchpad.txt.")
        self.notes_edit.setStyleSheet("""
            QTextEdit {
                background: rgba(15, 17, 26, 0.7);
                color: #F1F5F9;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 8px;
                padding: 6px;
                font-size: 11px;
                font-family: 'Consolas', 'Segoe UI', monospace;
            }
            QTextEdit:focus {
                border: 1px solid #A855F7;
                background: rgba(15, 17, 26, 0.9);
            }
        """)
        self._load_scratchpad_notes()
        self.notes_edit.textChanged.connect(self._on_notes_changed)
        nc_layout.addWidget(self.notes_edit)

        notes_bar = QHBoxLayout()
        notes_bar.setSpacing(6)
        btn_copy_notes = self._create_app_pill("📋 Copy Notes", self._copy_scratchpad)
        btn_clear_notes = self._create_app_pill("🧹 Clear", self._clear_scratchpad)
        btn_open_file = self._create_app_pill("📂 Open File", self._open_scratchpad_file)
        notes_bar.addWidget(btn_copy_notes)
        notes_bar.addWidget(btn_clear_notes)
        notes_bar.addWidget(btn_open_file)
        notes_bar.addStretch()
        self.lbl_notes_meta = QLabel("0 words")
        self.lbl_notes_meta.setStyleSheet("color: #64748B; font-size: 8px;")
        notes_bar.addWidget(self.lbl_notes_meta)
        nc_layout.addLayout(notes_bar)

        p_notes_layout.addWidget(notes_card)
        self.hub_stack.addWidget(page_notes)

        # --- TAB PAGE 4: LAPTOP CONTROLS & SHORTCUTS ---
        page_controls = QWidget()
        p_ctrl_layout = QVBoxLayout(page_controls)
        p_ctrl_layout.setContentsMargins(4, 4, 4, 4)
        p_ctrl_layout.setSpacing(6)

        # 1. Audio & Media Controls Card
        audio_card = QFrame()
        audio_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(56, 189, 248, 0.3);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        ac_layout = QVBoxLayout(audio_card)
        ac_layout.setSpacing(4)
        lbl_audio = QLabel("🔊 Audio & Volume Controls")
        lbl_audio.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 10px;")
        ac_layout.addWidget(lbl_audio)

        a_row1 = QHBoxLayout()
        a_row1.setSpacing(4)
        a_row1.addWidget(self._create_app_pill("🔇 Mute Audio", lambda: toggle_mute()))
        a_row1.addWidget(self._create_app_pill("🔉 Vol -10%", lambda: change_volume(-5)))
        a_row1.addWidget(self._create_app_pill("🔊 Vol +10%", lambda: change_volume(5)))
        ac_layout.addLayout(a_row1)

        a_row2 = QHBoxLayout()
        a_row2.setSpacing(4)
        a_row2.addWidget(self._create_app_pill("⏮️ Prev Track", lambda: send_media_key(VK_MEDIA_PREV_TRACK)))
        a_row2.addWidget(self._create_app_pill("⏯️ Play / Pause", lambda: send_media_key(VK_MEDIA_PLAY_PAUSE)))
        a_row2.addWidget(self._create_app_pill("⏭️ Next Track", lambda: send_media_key(VK_MEDIA_NEXT_TRACK)))
        ac_layout.addLayout(a_row2)
        p_ctrl_layout.addWidget(audio_card)

        # 2. Screen Brightness Controls Card
        bright_card = QFrame()
        bright_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(251, 191, 36, 0.3);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        bc_layout = QVBoxLayout(bright_card)
        bc_layout.setSpacing(4)
        lbl_bright = QLabel("🔆 Screen Brightness Controls")
        lbl_bright.setStyleSheet("color: #FBBF24; font-weight: 700; font-size: 10px;")
        bc_layout.addWidget(lbl_bright)

        b_row1 = QHBoxLayout()
        b_row1.setSpacing(4)
        b_row1.addWidget(self._create_app_pill("🔅 Dim -10%", lambda: adjust_brightness(-10)))
        b_row1.addWidget(self._create_app_pill("🔆 Bright +10%", lambda: adjust_brightness(10)))
        b_row1.addWidget(self._create_app_pill("25%", lambda: set_brightness(25)))
        b_row1.addWidget(self._create_app_pill("50%", lambda: set_brightness(50)))
        b_row1.addWidget(self._create_app_pill("75%", lambda: set_brightness(75)))
        b_row1.addWidget(self._create_app_pill("100%", lambda: set_brightness(100)))
        bc_layout.addLayout(b_row1)
        p_ctrl_layout.addWidget(bright_card)

        # 3. Windows System Shortcuts Card
        sys_card = QFrame()
        sys_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(168, 85, 247, 0.3);
                border-radius: 12px;
                padding: 6px;
            }
        """)
        sc_layout = QVBoxLayout(sys_card)
        sc_layout.setSpacing(4)
        lbl_sys = QLabel("⚡ Laptop Shortcuts & System Tools")
        lbl_sys.setStyleSheet("color: #C084FC; font-weight: 700; font-size: 10px;")
        sc_layout.addWidget(lbl_sys)

        s_row1 = QHBoxLayout()
        s_row1.setSpacing(4)
        s_row1.addWidget(self._create_app_pill("🔒 Lock Laptop", lambda: lock_workstation()))
        s_row1.addWidget(self._create_app_pill("✂️ Snipping Tool", lambda: open_snipping_tool()))
        s_row1.addWidget(self._create_app_pill("⚡ PowerShell", lambda: open_powershell()))
        sc_layout.addLayout(s_row1)

        s_row2 = QHBoxLayout()
        s_row2.setSpacing(4)
        s_row2.addWidget(self._create_app_pill("📊 Task Manager", lambda: subprocess.Popen("taskmgr.exe")))
        s_row2.addWidget(self._create_app_pill("🔄 Windows Update", lambda: os.startfile("ms-settings:windowsupdate") if hasattr(os, 'startfile') else None))
        s_row2.addWidget(self._create_app_pill("⚙️ Settings", lambda: os.startfile("ms-settings:") if hasattr(os, 'startfile') else None))
        sc_layout.addLayout(s_row2)
        p_ctrl_layout.addWidget(sys_card)

        p_ctrl_layout.addStretch()
        self.hub_stack.addWidget(page_controls)

        # Connect tab clicks
        self.btn_tab_chat.clicked.connect(lambda: self._set_hub_tab(0))
        self.btn_tab_storage.clicked.connect(lambda: self._set_hub_tab(1))
        self.btn_tab_launch.clicked.connect(lambda: self._set_hub_tab(2))
        self.btn_tab_notes.clicked.connect(lambda: self._set_hub_tab(3))
        self.btn_tab_controls.clicked.connect(lambda: self._set_hub_tab(4))
        self._set_hub_tab(0)

        self.stack.addWidget(self.chat_widget)

        self._update_container_style(self.MODE_COMPACT)

    # ------------------------------------------------------------------
    # UI STYLES & PILLS
    # ------------------------------------------------------------------
    def _create_app_pill(self, label: str, callback) -> QPushButton:
        btn = QPushButton(label)
        btn.setFixedHeight(22)
        btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: #E2E8F0;
                border-radius: 11px;
                padding: 0 6px;
                font-size: 9px;
                font-weight: 500;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.18);
                border: 1px solid rgba(168, 85, 247, 0.6);
                color: #FFFFFF;
            }
        """)
        btn.clicked.connect(callback)
        return btn

    def _update_container_style(self, mode: int):
        if mode == self.MODE_HIDDEN:
            self.container.setStyleSheet("""
                QFrame#JAXContainer {
                    background-color: rgba(15, 10, 25, 220);
                    border: 1px solid rgba(168, 85, 247, 0.6);
                    border-radius: 4px;
                }
            """)
        else:
            radius = 17 if mode == self.MODE_COMPACT else 26
            self.container.setStyleSheet(f"""
                QFrame#JAXContainer {{
                    background-color: rgba(12, 14, 20, 240);
                    border: 1px solid rgba(255, 255, 255, 0.14);
                    border-radius: {radius}px;
                }}
            """)

    def _mode_btn_style(self, border_color: str, hover_color: str) -> str:
        return f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.08);
                color: #F8FAFC;
                border-radius: 11px;
                padding: 0 7px;
                font-size: 9px;
                font-weight: 600;
                border: 1px solid rgba(255, 255, 255, 0.12);
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.18);
                border: 1px solid {border_color};
                color: {hover_color};
            }}
        """

    def _icon_btn_style(self) -> str:
        return """
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: #CBD5E1;
                border-radius: 13px;
                font-size: 10px;
                border: none;
            }
            QPushButton:hover { background: rgba(255, 255, 255, 0.2); color: #FFFFFF; }
        """

    def _close_btn_style(self) -> str:
        return """
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: #94A3B8;
                border-radius: 11px;
                font-size: 10px;
                border: none;
            }
            QPushButton:hover { background: rgba(239, 68, 68, 0.3); color: #EF4444; }
        """

    def _toggle_btn_style(self, active: bool) -> str:
        if active:
            return """
                QPushButton {
                    background: rgba(16, 185, 129, 0.25);
                    color: #10B981;
                    border: 1px solid rgba(16, 185, 129, 0.5);
                    border-radius: 11px;
                    padding: 0 8px;
                    font-size: 10px;
                    font-weight: 600;
                }
            """
        return """
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                color: #94A3B8;
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 11px;
                padding: 0 8px;
                font-size: 10px;
                font-weight: 600;
            }
            QPushButton:hover { background: rgba(255, 255, 255, 0.16); color: #FFFFFF; }
        """

    # ------------------------------------------------------------------
    # BACKGROUND WORKERS & HOVER-TO-REVEAL POLLING
    # ------------------------------------------------------------------
    def _setup_threads(self):
        # Global Hotkey Ctrl+Shift+Space
        self.hotkey_thread = GlobalHotkeyThread(self)
        self.hotkey_thread.hotkey_pressed.connect(self._on_hotkey_triggered)
        self.hotkey_thread.start()

        # Feedback from Speech Engine to Waveform
        self.speech_engine.speech_started.connect(lambda: self.waveform.set_state(VoiceWaveformWidget.STATE_SPEAKING))
        self.speech_engine.speech_finished.connect(self._on_speech_finished)

    def _setup_hover_polling(self):
        """Polls cursor position every 150ms to auto-restore from Stealth Mode when hovering screen top."""
        self.hover_timer = QTimer(self)
        self.hover_timer.timeout.connect(self._check_hover_restore)
        self.hover_timer.start(150)

    def _check_hover_restore(self):
        if self.current_mode == self.MODE_HIDDEN:
            cursor = QCursor.pos()
            primary = QApplication.primaryScreen()
            screen_w = primary.geometry().width() if primary else 1920
            center_x = screen_w // 2

            # If cursor is near top-center edge
            if cursor.y() <= 16 and abs(cursor.x() - center_x) <= 120:
                self.switch_mode(self.MODE_COMPACT)

    # ------------------------------------------------------------------
    # 4-STATE PHYSICS MORPHING (QPropertyAnimation, OutBack, 300ms)
    # ------------------------------------------------------------------
    def switch_mode(self, new_mode: int, start_listen: bool = False):
        if self.current_mode == new_mode:
            if new_mode == self.MODE_VOICE and start_listen:
                self.start_voice_listening()
            return

        self.current_mode = new_mode

        # Dimensions & Y position for each mode
        if new_mode == self.MODE_COMPACT:
            target_w, target_h, target_y = 490, 36, 6
        elif new_mode == self.MODE_HIDDEN:
            target_w, target_h, target_y = 140, 8, 0
        elif new_mode == self.MODE_VOICE:
            target_w, target_h, target_y = 500, 240, 8
        else:  # MODE_CHAT
            target_w, target_h, target_y = 510, 480, 8

        # Calculate horizontally centered target geometry
        current_geo = self.geometry()
        center_x = current_geo.x() + (current_geo.width() // 2)
        new_x = center_x - (target_w // 2)
        target_geo = QRect(new_x, target_y, target_w, target_h)

        # Smooth OutBack physics transition
        self.anim = QPropertyAnimation(self, b"geometry")
        self.anim.setDuration(300)
        self.anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self.anim.setStartValue(current_geo)
        self.anim.setEndValue(target_geo)

        self.stack.setCurrentIndex(new_mode)
        self._update_container_style(new_mode)
        self.anim.start()

        if new_mode == self.MODE_VOICE and start_listen:
            QTimer.singleShot(320, self.start_voice_listening)
        elif new_mode == self.MODE_CHAT:
            QTimer.singleShot(320, self.chat_input.setFocus)

    def _center_window(self, width: int, height: int, y: int = 6):
        primary = QApplication.primaryScreen()
        if primary:
            screen_geo = primary.geometry()
            x = (screen_geo.width() - width) // 2
            self.setGeometry(x, y, width, height)
        else:
            self.setGeometry(500, y, width, height)

    # ------------------------------------------------------------------
    # DRAGGABLE POSITIONING
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.current_mode != self.MODE_HIDDEN:
            self.is_dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_dragging = False

    # ------------------------------------------------------------------
    # JAX VOICE CAPTURE & DISPATCH
    # ------------------------------------------------------------------
    def start_voice_listening(self):
        """Asynchronously begins microphone listening."""
        if self.voice_thread and self.voice_thread.isRunning():
            return

        self.waveform.set_state(VoiceWaveformWidget.STATE_LISTENING)
        self.voice_status_label.setText("Calibrating microphone...")
        self.btn_mic_speak.setEnabled(False)

        self.voice_thread = VoiceListenThread(self)
        self.voice_thread.calibration_started.connect(
            lambda: self.voice_status_label.setText("Calibrating ambient noise...")
        )
        self.voice_thread.listening_started.connect(
            lambda: self.voice_status_label.setText("Listening for JAX instruction...")
        )
        self.voice_thread.transcription_done.connect(self._on_voice_transcribed)
        self.voice_thread.error_occurred.connect(self._on_voice_error)
        self.voice_thread.finished.connect(lambda: self.btn_mic_speak.setEnabled(True))
        self.voice_thread.start()

    def _on_voice_transcribed(self, text: str):
        self.voice_status_label.setText(f'"{text}"')
        self.waveform.set_state(VoiceWaveformWidget.STATE_PROCESSING)
        self.execute_jax_instruction(text)

    def _on_voice_error(self, err_msg: str):
        self.voice_status_label.setText(err_msg)
        self.waveform.set_state(VoiceWaveformWidget.STATE_ERROR)
        QTimer.singleShot(2000, lambda: self.waveform.set_state(VoiceWaveformWidget.STATE_IDLE))

    def execute_jax_instruction(self, raw_instruction: str):
        """Dispatches spoken or typed instruction through JAXInstructionWorker."""
        self.instruction_thread = JAXInstructionWorker(raw_instruction, self)
        self.instruction_thread.status_update.connect(lambda s: self.voice_status_label.setText(s))
        self.instruction_thread.instruction_executed.connect(self._on_instruction_done)
        self.instruction_thread.start()

    def _on_instruction_done(self, reply: str, action_type: str):
        if action_type == "OPTIMIZE_STORAGE":
            self.trigger_storage_cleanup()
            return

        if action_type == "SWITCH_TAB_NOTES":
            self._open_notes_tab()
            reply = "JAX opened your scratchpad notes."
            self.voice_status_label.setText(reply)
            self.add_chat_bubble(reply, is_user=False)
            self.speech_engine.speak(reply)
            return

        if action_type == "APPEND_NOTE":
            note_text = reply.replace("APPEND_NOTE:", "").strip()
            existing = self.notes_edit.toPlainText() if hasattr(self, 'notes_edit') else ""
            prefix = "\n" if existing.strip() else ""
            if hasattr(self, 'notes_edit'):
                self.notes_edit.setPlainText(f"{existing}{prefix}• {note_text}")
                self._on_notes_changed()
            self._open_notes_tab()
            voice_reply = f"JAX saved your note: {note_text}."
            self.voice_status_label.setText(voice_reply)
            self.add_chat_bubble(voice_reply, is_user=False)
            self.speech_engine.speak(voice_reply)
            return

        self.voice_status_label.setText(reply)
        self.add_chat_bubble(reply, is_user=False)
        self.speech_engine.speak(reply)

        if action_type == "HIDE_ISLAND":
            QTimer.singleShot(700, lambda: self.switch_mode(self.MODE_HIDDEN))
        elif action_type == "SHOW_ISLAND":
            self.switch_mode(self.MODE_COMPACT)

    def trigger_storage_cleanup(self):
        """Runs the background storage optimizer to clean temp files and empty Recycle Bin."""
        if hasattr(self, 'storage_thread') and self.storage_thread and self.storage_thread.isRunning():
            return
        if hasattr(self, 'btn_run_clean'):
            self.btn_run_clean.setEnabled(False)
            self.btn_run_clean.setText("🧹 Cleaning junk files & cache...")
        if hasattr(self, 'lbl_clean_status'):
            self.lbl_clean_status.setText("Cleaning in progress...")

        self.storage_thread = StorageOptimizerThread(self)
        self.storage_thread.cleanup_done.connect(self._on_storage_cleaned)
        self.storage_thread.start()

    def _on_storage_cleaned(self, freed_mb: float, files_count: int, summary: str):
        if hasattr(self, 'btn_run_clean'):
            self.btn_run_clean.setEnabled(True)
            self.btn_run_clean.setText("🧹 1-Click Clean Storage & Optimize")
        msg = f"Cleaned {summary} of temporary junk & emptied Recycle Bin ({files_count} items cleared)."
        if hasattr(self, 'lbl_clean_status'):
            self.lbl_clean_status.setText(f"✅ {msg}")
        if hasattr(self, 'gauge_c'):
            self.gauge_c.refresh()
        if hasattr(self, 'gauge_d'):
            self.gauge_d.refresh()

        jax_voice_msg = f"JAX cleaned {summary} of junk files and emptied the Recycle Bin. Laptop is optimized."
        self.add_chat_bubble(jax_voice_msg, is_user=False)
        self.voice_status_label.setText(jax_voice_msg)
        self.speech_engine.speak(jax_voice_msg)

    def _set_hub_tab(self, idx: int):
        """Switches the drawer view between Chat, Storage, Launch Hub, Notes, and Controls."""
        self.hub_stack.setCurrentIndex(idx)
        tabs = [self.btn_tab_chat, self.btn_tab_storage, self.btn_tab_launch, self.btn_tab_notes, self.btn_tab_controls]
        for i, b in enumerate(tabs):
            if i == idx:
                b.setStyleSheet("""
                    QPushButton {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333EA, stop:1 #4F46E5);
                        color: #FFFFFF;
                        border-radius: 12px;
                        font-size: 10px;
                        font-weight: 700;
                        border: 1px solid rgba(168, 85, 247, 0.5);
                    }
                """)
            else:
                b.setStyleSheet("""
                    QPushButton {
                        background: rgba(255, 255, 255, 0.07);
                        color: #94A3B8;
                        border-radius: 12px;
                        font-size: 10px;
                        font-weight: 500;
                        border: 1px solid rgba(255, 255, 255, 0.1);
                    }
                    QPushButton:hover { background: rgba(255, 255, 255, 0.15); color: #FFFFFF; }
                """)
        if idx == 1:
            if hasattr(self, 'gauge_c'):
                self.gauge_c.refresh()
            if hasattr(self, 'gauge_d'):
                self.gauge_d.refresh()
        elif idx == 3:
            if hasattr(self, 'notes_edit'):
                self.notes_edit.setFocus()

    # ------------------------------------------------------------------
    # SCRATCHPAD & NOTES ENGINE
    # ------------------------------------------------------------------
    def _get_scratchpad_path(self) -> str:
        d = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(d, "scratchpad.txt")

    def _load_scratchpad_notes(self):
        try:
            fp = self._get_scratchpad_path()
            if os.path.exists(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    content = f.read()
                self.notes_edit.setPlainText(content)
                self._update_notes_meta(content)
        except Exception as e:
            print(f"[Notes Load Error] {e}")

    def _on_notes_changed(self):
        text = self.notes_edit.toPlainText()
        try:
            fp = self._get_scratchpad_path()
            with open(fp, "w", encoding="utf-8") as f:
                f.write(text)
            self._update_notes_meta(text)
            if hasattr(self, 'lbl_notes_status'):
                self.lbl_notes_status.setText("🟢 Auto-saved")
                self.lbl_notes_status.setStyleSheet("color: #10B981; font-size: 9px; font-weight: 600;")
        except Exception as e:
            if hasattr(self, 'lbl_notes_status'):
                self.lbl_notes_status.setText("⚠️ Save error")
                self.lbl_notes_status.setStyleSheet("color: #EF4444; font-size: 9px;")

    def _update_notes_meta(self, text: str):
        if hasattr(self, 'lbl_notes_meta'):
            words = len(text.split()) if text.strip() else 0
            chars = len(text)
            self.lbl_notes_meta.setText(f"{words} words | {chars} chars")

    def _copy_scratchpad(self):
        text = self.notes_edit.toPlainText()
        QApplication.clipboard().setText(text)
        if hasattr(self, 'lbl_notes_status'):
            self.lbl_notes_status.setText("✅ Copied to clipboard!")
            self.lbl_notes_status.setStyleSheet("color: #38BDF8; font-size: 9px; font-weight: 600;")
            QTimer.singleShot(2000, lambda: self.lbl_notes_status.setText("🟢 Auto-saved"))

    def _clear_scratchpad(self):
        self.notes_edit.clear()

    def _open_scratchpad_file(self):
        fp = self._get_scratchpad_path()
        if not os.path.exists(fp):
            with open(fp, "w", encoding="utf-8") as f:
                f.write("")
        try:
            subprocess.Popen(["notepad.exe", fp])
        except Exception:
            os.startfile(fp)

    def _open_notes_tab(self):
        self.switch_mode(self.MODE_CHAT)
        self._set_hub_tab(3)
        if hasattr(self, 'notes_edit'):
            self.notes_edit.setFocus()


    def _on_speech_finished(self):
        self.waveform.set_state(VoiceWaveformWidget.STATE_IDLE)
        # If Auto-Loop is ON and currently in Voice mode, trigger next listening cycle
        if self.auto_loop_enabled and self.current_mode == self.MODE_VOICE:
            QTimer.singleShot(1200, self.start_voice_listening)

    # ------------------------------------------------------------------
    # AUTO-LOOP & TTS CONTROLS
    # ------------------------------------------------------------------
    def _toggle_autoloop(self):
        self.auto_loop_enabled = not self.auto_loop_enabled
        if self.auto_loop_enabled:
            self.btn_autoloop.setText("🔁 Auto-Loop: ON")
            self.btn_autoloop.setStyleSheet(self._toggle_btn_style(True))
            if self.current_mode == self.MODE_VOICE:
                self.start_voice_listening()
        else:
            self.btn_autoloop.setText("🔁 Auto-Loop: OFF")
            self.btn_autoloop.setStyleSheet(self._toggle_btn_style(False))

    def _toggle_tts(self):
        self.speech_engine.enabled = not self.speech_engine.enabled
        if self.speech_engine.enabled:
            self.btn_tts_toggle.setText("🔊 JAX Voice: ON")
            self.btn_tts_toggle.setStyleSheet("""
                QPushButton {
                    background: rgba(16, 185, 129, 0.2);
                    color: #10B981;
                    border: 1px solid rgba(16, 185, 129, 0.4);
                    border-radius: 11px;
                    padding: 0 8px;
                    font-size: 10px;
                    font-weight: 600;
                }
            """)
        else:
            self.speech_engine.stop_speaking()
            self.btn_tts_toggle.setText("🔊 JAX Voice: OFF")
            self.btn_tts_toggle.setStyleSheet("""
                QPushButton {
                    background: rgba(239, 68, 68, 0.2);
                    color: #EF4444;
                    border: 1px solid rgba(239, 68, 68, 0.4);
                    border-radius: 11px;
                    padding: 0 8px;
                    font-size: 10px;
                    font-weight: 600;
                }
            """)

    # ------------------------------------------------------------------
    # CHAT ACTIONS
    # ------------------------------------------------------------------
    def _send_chat_message(self):
        text = self.chat_input.text().strip()
        if not text:
            return

        self.add_chat_bubble(text, is_user=True)
        self.chat_input.clear()
        self.execute_jax_instruction(text)

    def add_chat_bubble(self, text: str, is_user: bool):
        bubble = ChatBubble(text, is_user=is_user)
        self.chat_history_layout.addWidget(bubble)
        QTimer.singleShot(40, lambda: self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        ))

    def _on_hotkey_triggered(self):
        """Ctrl+Shift+Space summons JAX directly into Voice Assistant Mode."""
        self.show()
        self.raise_()
        self.activateWindow()
        self.switch_mode(self.MODE_VOICE, start_listen=True)

    def _setup_system_telemetry_timer(self):
        """Periodically refreshes live CPU & RAM telemetry in the compact bar."""
        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.timeout.connect(self._update_system_telemetry)
        self.telemetry_timer.start(1500)
        self._update_system_telemetry()

    def _update_system_telemetry(self):
        if HAS_PSUTIL:
            cpu = int(psutil.cpu_percent())
            ram = int(psutil.virtual_memory().percent)
            self.btn_system.setText(f"⚡ {cpu}%  🧠 {ram}%")
            if cpu > 80 or ram > 85:
                border_col = "rgba(239, 68, 68, 0.6)"
                txt_col = "#F87171"
            elif cpu > 50 or ram > 70:
                border_col = "rgba(251, 146, 60, 0.5)"
                txt_col = "#FB923C"
            else:
                border_col = "rgba(56, 189, 248, 0.35)"
                txt_col = "#38BDF8"
            self.btn_system.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(255, 255, 255, 0.08);
                    color: {txt_col};
                    border-radius: 11px;
                    padding: 0 6px;
                    font-size: 9px;
                    font-weight: 600;
                    border: 1px solid {border_col};
                }}
                QPushButton:hover {{
                    background: rgba(255, 255, 255, 0.18);
                    color: #FFFFFF;
                }}
            """)
        else:
            self.btn_system.setText("⚡ System OK")

    def closeEvent(self, event):
        if self.hotkey_thread:
            self.hotkey_thread.stop()
            self.hotkey_thread.wait(350)
        if hasattr(self, 'hover_timer'):
            self.hover_timer.stop()
        if hasattr(self, 'telemetry_timer'):
            self.telemetry_timer.stop()
        self.speech_engine.stop_speaking()
        event.accept()


# --------------------------------------------------------------------------------------
# ENTRYPOINT
# --------------------------------------------------------------------------------------
def main():
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("JAXDynamicIsland")

    font = QFont("Segoe UI Variable", 10)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(font)

    island = JAXDynamicIsland()
    app.aboutToQuit.connect(island.close)
    island.show()

    print("==================================================================")
    print("⚡ JAX Windows Dynamic Island is ACTIVE!")
    print("👉 Docked at top-center of primary screen.")
    print("👉 Press [Ctrl + Shift + Space] from anywhere to summon JAX Voice!")
    print("👉 Storage Clean, Live Drive Telemetry, and Antigravity IDE enabled.")
    print("👉 Say 'JAX hide island' for Stealth Mode (Hover screen top to restore).")
    print("==================================================================")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
