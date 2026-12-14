# ⚡ JAX AI - Dynamic Island Assistant for Windows Laptop

**JAX AI** is a floating Dynamic Island and intelligent assistant engineered for Windows laptops. Inspired by Apple's Dynamic Island and Google DeepMind's Antigravity platform, JAX provides a sleek pill overlay at the top of your display with live Windows Task Manager hardware telemetry, 1-click `taskmgr.exe` launch, voice assistant HUD, laptop storage optimizer, chatbot, and task automation center.

---

## ✨ Features

### 1. 📊 Windows Task Manager Alignment & Telemetry (New!)
- **Compact Dynamic Island Alignment**: Live Task Manager CPU load %, Memory (RAM) %, and visual mini-meters right in the compact top pill.
- **1-Click TaskMgr Launch**: Dedicated `📊 TaskMgr` button in the compact bar and in the System tab to instantly open `taskmgr.exe`.
- **Voice / Chat Command**: Say *"Open Task Manager"*, *"Taskmgr"*, or *"Check CPU"* for instant launch and status.

### 2. 🌌 Antigravity Zero-G Mode & IDE
- **Antigravity Floating Mode**: Tap the **🌌 Antigravity** button or say *"Antigravity mode"* to activate zero-gravity levitation physics, celestial bobbing animations, and deep cosmic DeepMind neon aura!
- **Launch Google Antigravity IDE**: 1-click launch card in the Launch tab (*"Open Antigravity"*).
- **Python Antigravity Flying**: Say *"Fly"* or *"Python antigravity"* to launch the classic flight Easter egg.

### 3. 🧹 Storage Clean & Laptop Optimizer
- **1-Click Storage Cleanup**: Cleans `%TEMP%` junk files, temporary cache, and empties Windows Recycle Bin.
- **Live Drive Telemetry**: Visual gauges for **Drive C: (System)** and **Drive D: (Data)** with live Free GB, Used GB, and capacity %.
- **Voice / Chat Command**: Say *"Clean storage"*, *"Free up space"*, or *"Clean my laptop"* to trigger optimization anytime.

### 4. 🦁 Brave Browser Integration
- **Default App Mode in Brave**: Launches JAX seamlessly in a standalone app window using Brave Browser (`brave.exe`).
- **1-Click Brave App Card**: Launch Brave from the Quick Launch grid or by voice (*"Open Brave"*).

### 5. 🧠 Google Gemini AI & Trained Chatbot
- **Powered by Google Gemini**: Connect your free Gemini API key right in the chat banner for live generative AI reasoning (`gemini-1.5-flash` / `gemini-2.0-flash`).
- **Trained Intent Router**: Pre-trained on coding (Python, JavaScript), professional emails, study explanations, math, unit conversions, and PC troubleshooting.
- **Interactive Category Examples**: 1-click example chips in the Chatbot for instant testing.

### 6. 🎙️ Voice Assistant ("JAX")
- **Live Real-Time Speech Recognition**: Speak naturally to JAX — words appear dynamically in real time on the island.
- **Smart Silence Auto-Submit**: Pause for 1.2s after speaking and JAX automatically finalizes and executes your command!
- **Siri / Apple Intelligence Aura**: Glowing chromatic gradient aura and responsive audio waveform bars that react directly to your microphone.
- **Universal Browser Support**: Native Web Speech API in Google Chrome and Microsoft Edge, with MediaRecorder and Gemini Audio AI transcription fallback for Brave and offline environments.
- **Microphone Auto-Grant**: App mode launches with `--use-fake-ui-for-media-stream` so you never get stuck by hidden permission dialogs.
- **Quick Voice Chips**: Tap pre-set voice chips (*"Task Manager"*, *"Clean Storage"*, *"Open Brave"*, *"WhatsApp"*) for 1-tap execution.
- **Speech Synthesis**: JAX speaks responses aloud with natural speech feedback.

### 6. 💻 Windows Laptop Automation, Hardware Controls & Shortcuts
- **Lock Workstation**: *"Lock laptop"* or tap **`🔒 Lock`** ➔ Instantly locks Windows (`ctypes.windll.user32.LockWorkStation`).
- **Snipping Tool**: *"Take screenshot"* or tap **`✂️ Snip`** ➔ Opens Windows screen clip tool (`ms-screenclip:`).
- **Volume & Audio Controls**:
  - *"Mute volume"*, *"Unmute"*, or tap **`🔇 Mute`** ➔ Toggles Windows audio mute.
  - *"Volume up"*, *"Louder"*, or tap **`🔊 Vol +10%`** ➔ Steps system volume up via hardware media keys.
  - *"Volume down"*, *"Quieter"*, or tap **`🔉 Vol -10%`** ➔ Steps system volume down via hardware media keys.
  - Hardware playback controls: `⏮️ Prev`, `⏯️ Play/Pause`, `⏭️ Next Track`.
- **Screen Brightness Controls**:
  - *"Brightness up"*, *"Brighter"* ➔ Steps monitor brightness up +10% via Windows WMI.
  - *"Brightness down"*, *"Dimmer"* ➔ Steps monitor brightness down -10% via Windows WMI.
  - *"Set brightness to 70"*, *"Max brightness"*, or tap **`25%` / `50%` / `75%` / `100%`** preset chips.
- **App Launcher Hub**: 1-click instant launch cards and pills for:
  - **Antigravity IDE**, **Brave Browser**, **VS Code**, **PowerShell**, **File Explorer**, **Task Manager**, **Spotify**, **Notepad**, **Calculator**, **WhatsApp**, **YouTube**, **Snipping Tool**.
- **Quick Notes & Scratchpad**:
  - Auto-saved local notes at [`d:\tommy ai\scratchpad.txt`](file:///d:/tommy%20ai/scratchpad.txt).
  - Open via tab or say *"Open notes"*, *"Show notes"*, or tap **`📝 Notes`**.
  - Add voice notes on the fly: Say *"Add note [text]"* or *"Save note [text]"* to append bulleted notes with live audio confirmation.
  - Includes `📋 Copy Notes` to clipboard, `🧹 Clear`, `📂 Open File` in Notepad, and live word/character telemetry.
- **Dynamic Island Timer**: *"Set a 5 minute timer"* ➔ Island morphs into a live countdown timer with progress bar and chimes when complete.

---

## 🚀 How to Run Tommy AI

### Option A: Windows 11 Desktop Dynamic Island Overlay (Recommended)
Double-click **`run_tommy.bat`** or **`run_dynamic_island.bat`** in [`d:\tommy ai`](file:///d:/tommy%20ai).
*(Or in your terminal, run `& "d:\tommy ai\.venv\Scripts\python.exe" "d:\tommy ai\dynamic_island_assistant.py"`)*

> **What launches:** The native Windows 11 frameless always-on-top pill overlay docked at the top of your display!
> - **Global Hotkey**: Press **`Ctrl + Shift + Space`** anytime to summon JAX Voice.
> - **Stealth Mode**: Say *"JAX hide island"* (hover top center of screen to reveal).
> - **1-Click Pills**: Access WhatsApp, Brave, Antigravity IDE, Storage Clean, Snipping Tool, Scratchpad Notes, and Workstation Lock directly from the compact bar.

### Option B: Standalone Brave / Chrome App Window
Double-click **`open_tommy.bat`** or run in terminal:
```powershell
python launch_tommy.py
```
> Tommy will automatically start the background server on port 5050 and launch in **Brave Browser / Chrome App Mode** with full speech recognition, Antigravity Zero-G mode, and laptop optimizer.

### Option C: Electron Desktop Notch
```powershell
npm start
```

---

## 📁 Project Architecture
```
d:\tommy ai\
├── src\
│   ├── index.html        # Dynamic Island structure, Antigravity button, and HUD
│   ├── styles.css        # Zero-G floating animation, OLED styling, and cosmic aura
│   ├── renderer.js       # Antigravity mode, Gemini client, voice engine & cleaner
│   ├── main.js           # Electron window manager, shortcuts, and Antigravity launcher
│   └── preload.js        # Secure IPC bridge
├── server.py             # Multi-threaded server with Windows C-API, storage clean & Antigravity
├── launch_tommy.py       # Standalone launcher prioritizing Brave Browser app mode
├── run_tommy.bat         # 1-click batch launcher
├── package.json          # Node.js project manifest & scripts
└── README.md             # Documentation
```
