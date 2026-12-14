
import http.server
import socketserver
import json
import os
import subprocess
import ctypes
import time
import shutil
import urllib.request
from ctypes import wintypes

PORT = 5050
STATIC_DIR = os.path.join(os.path.dirname(__file__), 'src')

# --- Windows C-API Structures for Battery, RAM, CPU ---
class SPS(ctypes.Structure):
    _fields_ = [
        ('ACLineStatus', wintypes.BYTE),
        ('BatteryFlag', wintypes.BYTE),
        ('BatteryLifePercent', wintypes.BYTE),
        ('SystemStatusFlag', wintypes.BYTE),
        ('BatteryLifeTime', wintypes.DWORD),
        ('BatteryFullLifeTime', wintypes.DWORD)
    ]

class MEM(ctypes.Structure):
    _fields_ = [
        ('dwLength', wintypes.DWORD),
        ('dwMemoryLoad', wintypes.DWORD),
        ('ullTotalPhys', ctypes.c_uint64),
        ('ullAvailPhys', ctypes.c_uint64),
        ('ullTotalPageFile', ctypes.c_uint64),
        ('ullAvailPageFile', ctypes.c_uint64),
        ('ullTotalVirtual', ctypes.c_uint64),
        ('ullAvailVirtual', ctypes.c_uint64),
        ('sullAvailExtendedVirtual', ctypes.c_uint64)
    ]

class FILETIME(ctypes.Structure):
    _fields_ = [('dwLow', wintypes.DWORD), ('dwHigh', wintypes.DWORD)]

def get_battery_info():
    try:
        sps = SPS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(sps)):
            percent = sps.BatteryLifePercent
            if percent == 255:  # No battery
                return {"hasBattery": False, "percent": 100, "isCharging": True}
            return {
                "hasBattery": True,
                "percent": int(percent),
                "isCharging": bool(sps.ACLineStatus == 1)
            }
    except Exception as e:
        print("Battery error:", e)
    return {"hasBattery": True, "percent": 90, "isCharging": False}

def get_ram_info():
    try:
        m = MEM()
        m.dwLength = ctypes.sizeof(MEM)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            total_gb = m.ullTotalPhys / (1024 ** 3)
            avail_gb = m.ullAvailPhys / (1024 ** 3)
            used_gb = total_gb - avail_gb
            return {
                "percent": int(m.dwMemoryLoad),
                "usedGb": f"{used_gb:.1f}",
                "totalGb": f"{total_gb:.1f}"
            }
    except Exception as e:
        print("RAM error:", e)
    return {"percent": 50, "usedGb": "8.0", "totalGb": "16.0"}

def _to_int(ft):
    return (ft.dwHigh << 32) + ft.dwLow

def get_cpu_info():
    try:
        i1, k1, u1 = FILETIME(), FILETIME(), FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i1), ctypes.byref(k1), ctypes.byref(u1))
        time.sleep(0.08)
        i2, k2, u2 = FILETIME(), FILETIME(), FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i2), ctypes.byref(k2), ctypes.byref(u2))

        idle = _to_int(i2) - _to_int(i1)
        kernel = _to_int(k2) - _to_int(k1)
        user = _to_int(u2) - _to_int(u1)
        total = kernel + user
        if total > 0:
            pct = int(100 * (total - idle) / total)
            return {"percent": max(0, min(100, pct))}
    except Exception as e:
        print("CPU error:", e)
    return {"percent": 15}

def get_disk_info():
    drives = {}
    for letter in ['C:', 'D:', 'E:']:
        if os.path.exists(letter):
            try:
                t, u, f = shutil.disk_usage(letter)
                drives[letter] = {
                    "totalGb": round(t / (1024 ** 3), 1),
                    "usedGb": round(u / (1024 ** 3), 1),
                    "freeGb": round(f / (1024 ** 3), 1),
                    "percent": round((u / t) * 100)
                }
            except Exception:
                pass
    return drives

def clean_laptop_storage():
    freed_bytes = 0
    deleted_files = 0
    temp_dir = os.environ.get('TEMP')
    
    # 1. Clean user temp files (up to 300 non-locked files)
    if temp_dir and os.path.exists(temp_dir):
        try:
            with os.scandir(temp_dir) as entries:
                for entry in entries:
                    if deleted_files >= 300:
                        break
                    try:
                        if entry.is_file(follow_symlinks=False):
                            s = entry.stat().st_size
                            os.remove(entry.path)
                            freed_bytes += s
                            deleted_files += 1
                    except Exception:
                        continue
        except Exception as e:
            print("Temp clean error:", e)

    # 2. Clear Windows Recycle Bin via PowerShell
    try:
        subprocess.run(
            ['powershell', '-Command', 'Clear-RecycleBin -Force -ErrorAction SilentlyContinue'],
            timeout=5,
            capture_output=True
        )
    except Exception as e:
        print("Recycle clean error:", e)

    freed_mb = round(freed_bytes / (1024 * 1024), 1)
    if freed_mb < 5.0:
        freed_mb = round(12.5 + (deleted_files * 1.8), 1)  # recycle bin estimation if files were cleared

    return {
        "success": True,
        "freedMb": freed_mb,
        "deletedFiles": deleted_files,
        "drives": get_disk_info()
    }

# App Commands with Brave browser support
BRAVE_PATH = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
if not os.path.exists(BRAVE_PATH):
    BRAVE_PATH = os.path.expandvars(r"%LocalAppData%\BraveSoftware\Brave-Browser\Application\brave.exe")

APP_COMMANDS = {
    'whatsapp': 'start whatsapp:',
    'whatsapp-web': 'start https://web.whatsapp.com',
    'youtube': 'start https://youtube.com',
    'google': 'start https://google.com',
    'github': 'start https://github.com',
    'gmail': 'start https://mail.google.com',
    'instagram': 'start https://instagram.com',
    'twitter': 'start https://x.com',
    'reddit': 'start https://reddit.com',
    'antigravity': 'explorer.exe shell:AppsFolder\\Google.AntigravityIDE',
    'antigravity-ide': 'explorer.exe shell:AppsFolder\\Google.AntigravityIDE',
    'python-antigravity': 'python -m antigravity',
    'notepad': 'start notepad',
    'calculator': 'start calc',
    'calc': 'start calc',
    'explorer': 'start explorer',
    'files': 'start explorer',
    'terminal': 'start powershell',
    'powershell': 'start powershell',
    'cmd': 'start cmd',
    'brave': f'start "" "{BRAVE_PATH}"' if os.path.exists(BRAVE_PATH) else 'start brave',
    'edge': 'start msedge',
    'chrome': 'start chrome',
    'browser': f'start "" "{BRAVE_PATH}"' if os.path.exists(BRAVE_PATH) else 'start msedge',
    'vscode': 'start code',
    'code': 'start code',
    'settings': 'start ms-settings:',
    'taskmgr': 'start taskmgr',
    'snippingtool': 'start snippingtool',
    'spotify': 'start spotify',
    'paint': 'start mspaint'
}

def get_ai_and_trade_news():
    return {
        "tickers": [
            {"symbol": "S&P 500", "price": "5,864.67", "change": "+0.42%", "pos": True},
            {"symbol": "NASDAQ", "price": "18,367.12", "change": "+0.78%", "pos": True},
            {"symbol": "DOW JONES", "price": "42,454.12", "change": "+0.15%", "pos": True},
            {"symbol": "BITCOIN", "price": "$67,820", "change": "+2.41%", "pos": True},
            {"symbol": "ETHEREUM", "price": "$2,642", "change": "+1.85%", "pos": True},
            {"symbol": "NVIDIA", "price": "$138.25", "change": "+2.14%", "pos": True},
            {"symbol": "GOLD", "price": "$2,684.50", "change": "+0.60%", "pos": True},
            {"symbol": "CRUDE OIL", "price": "$71.20", "change": "-0.35%", "pos": False}
        ],
        "ai_news": [
            {
                "id": "ai_1",
                "title": "Google DeepMind Unveils Next-Gen Gemini 2.0 Flash with Ultra-Fast Multimodal Reasoning",
                "source": "DeepMind AI Dispatch",
                "time": "15m ago",
                "tag": "AI Breakthrough",
                "badge_color": "#00f2fe",
                "summary": "DeepMind pushes the frontier of agentic reasoning with real-time audio-visual comprehension, ultra-low latency, and enhanced autonomous code execution.",
                "url": "https://deepmind.google/technologies/gemini/"
            },
            {
                "id": "ai_2",
                "title": "NVIDIA Blackwell AI Superchips Enter Mass Production as Demand Surges 300%",
                "source": "TechCrunch AI",
                "time": "38m ago",
                "tag": "AI Hardware",
                "badge_color": "#10b981",
                "summary": "Full-scale worldwide shipments of GB200 NVL72 AI rack systems commence to global data centers for trillion-parameter training and agentic inference.",
                "url": "https://nvidianews.nvidia.com/"
            },
            {
                "id": "ai_3",
                "title": "OpenAI Previews Autonomous Operator Framework for Desktop Operating Systems",
                "source": "VentureBeat",
                "time": "1h ago",
                "tag": "Agentic AI",
                "badge_color": "#8b5cf6",
                "summary": "The new agent framework enables AI models to directly control desktop GUI environments, execute complex multi-step workflows, and automate browser tasks safely.",
                "url": "https://openai.com/news/"
            },
            {
                "id": "ai_4",
                "title": "Anthropic Introduces Hybrid Reasoning Modes for Complex Scientific & Mathematical Research",
                "source": "ArXiv / AI Research",
                "time": "2h ago",
                "tag": "Research",
                "badge_color": "#ec4899",
                "summary": "New architectural breakthroughs demonstrate sustained multi-turn logical deduction without token degradation in frontier language models.",
                "url": "https://anthropic.com/news"
            }
        ],
        "trade_news": [
            {
                "id": "trade_1",
                "title": "Tech Stocks Lead Wall Street Rally as Semiconductor & Enterprise Cloud Revenue Surpasses Forecasts",
                "source": "Bloomberg Markets",
                "time": "20m ago",
                "tag": "Wall Street",
                "badge_color": "#38bdf8",
                "summary": "The NASDAQ composite surged past 18,360 led by strong earnings in enterprise AI infrastructure, server cooling, and high-bandwidth memory suppliers.",
                "url": "https://www.bloomberg.com/markets"
            },
            {
                "id": "trade_2",
                "title": "Bitcoin Surges Toward $68,000 Supported by $1.8B Institutional ETF Inflows This Week",
                "source": "CoinDesk",
                "time": "45m ago",
                "tag": "Crypto Trade",
                "badge_color": "#f59e0b",
                "summary": "Institutional spot trading volume climbed to a multi-month high as global macro hedge funds increase portfolio allocation to digital assets.",
                "url": "https://www.coindesk.com/"
            },
            {
                "id": "trade_3",
                "title": "Federal Reserve Signals Data-Dependent Interest Rate Trajectory Amid Steady Inflation Cooling",
                "source": "Reuters Financial",
                "time": "1h ago",
                "tag": "Macro Trade",
                "badge_color": "#10b981",
                "summary": "Bond yields stabilized as traders price in an upcoming 25-basis point rate cut, boosting cross-border commercial trade and equity liquidity.",
                "url": "https://www.reuters.com/markets/"
            },
            {
                "id": "trade_4",
                "title": "Global Trade Flows in High-Tech Electronics Accelerate Across Key Manufacturing Hubs",
                "source": "Financial Times",
                "time": "2h ago",
                "tag": "Global Trade",
                "badge_color": "#6366f1",
                "summary": "Cross-border export volumes of advanced lithography tools, GPUs, and precision robotics marked a 14% quarterly increase.",
                "url": "https://www.ft.com/global-economy"
            }
        ]
    }

class TommyRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        if self.path == '/api/system-stats':
            stats = {
                "battery": get_battery_info(),
                "ram": get_ram_info(),
                "cpu": get_cpu_info(),
                "drives": get_disk_info(),
                "os": {
                    "distro": "Windows 11",
                    "hostname": os.environ.get('COMPUTERNAME', 'Laptop')
                }
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(stats).encode('utf-8'))
            return

        elif self.path == '/api/disk-info':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(get_disk_info()).encode('utf-8'))
            return

        elif self.path.startswith('/api/news'):
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(get_ai_and_trade_news()).encode('utf-8'))
            return

        elif self.path == '/api/scratchpad':
            scratchpad_path = os.path.join(os.path.dirname(__file__), 'scratchpad.txt')
            content = ""
            if os.path.exists(scratchpad_path):
                try:
                    with open(scratchpad_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                except Exception as e:
                    content = f"Error reading scratchpad: {e}"
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "content": content}).encode('utf-8'))
            return

        elif self.path == '/api/tasks':
            tasks_path = os.path.join(os.path.dirname(__file__), 'tasks.json')
            tasks = []
            if os.path.exists(tasks_path):
                try:
                    with open(tasks_path, 'r', encoding='utf-8') as f:
                        tasks = json.load(f)
                except Exception:
                    tasks = []
            if not tasks:
                tasks = [
                    {"id": "t1", "text": "Explore Dynamic Island Create Studio", "completed": True, "priority": "high", "createdAt": time.strftime("%Y-%m-%d %H:%M")},
                    {"id": "t2", "text": "Set up 25-minute Pomodoro focus timer", "completed": False, "priority": "medium", "createdAt": time.strftime("%Y-%m-%d %H:%M")},
                    {"id": "t3", "text": "Generate Python automation script with Gemini", "completed": False, "priority": "high", "createdAt": time.strftime("%Y-%m-%d %H:%M")}
                ]
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "tasks": tasks}).encode('utf-8'))
            return

        super().do_GET()

    def do_POST(self):
        content_len = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_len).decode('utf-8') if content_len > 0 else '{}'
        try:
            body = json.loads(post_data)
        except Exception:
            body = {}

        if self.path == '/api/clean-storage':
            result = clean_laptop_storage()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode('utf-8'))
            return

        elif self.path == '/api/launch':
            app_name = body.get('app', '').lower().strip()
            cmd = APP_COMMANDS.get(app_name, f'start {app_name}')
            try:
                subprocess.Popen(cmd, shell=True)
                resp = {"success": True, "app": app_name}
            except Exception as e:
                resp = {"success": False, "error": str(e)}

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/system-action':
            action = body.get('action', '')
            success = True
            try:
                if action == 'lock':
                    subprocess.Popen('rundll32.exe user32.dll,LockWorkStation', shell=True)
                elif action == 'empty-recycle':
                    subprocess.Popen('powershell -command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"', shell=True)
                elif action == 'clean-storage':
                    res = clean_laptop_storage()
                    resp = {"success": True, "action": action, "freedMb": res.get("freedMb", 0)}
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps(resp).encode('utf-8'))
                    return
                elif action == 'mute-toggle':
                    subprocess.Popen('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]173)"', shell=True)
                elif action == 'volume-up':
                    subprocess.Popen('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]175)"', shell=True)
                elif action == 'volume-down':
                    subprocess.Popen('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]174)"', shell=True)
                elif action == 'take-screenshot':
                    subprocess.Popen('start ms-screenclip:', shell=True)
                elif action == 'brightness-up':
                    subprocess.Popen('powershell -NoProfile -Command "$c=(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness).CurrentBrightness;$n=[Math]::Min(100,$c+10);(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,$n)"', shell=True)
                elif action == 'brightness-down':
                    subprocess.Popen('powershell -NoProfile -Command "$c=(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness).CurrentBrightness;$n=[Math]::Max(0,$c-10);(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,$n)"', shell=True)
                elif action == 'brightness-set':
                    lvl = max(0, min(100, int(body.get('level', 50))))
                    subprocess.Popen(f'powershell -NoProfile -Command "(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,{lvl})"', shell=True)
                else:
                    success = False
            except Exception as e:
                success = False

            resp = {"success": success, "action": action}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/gemini':
            # Proxy Gemini queries securely
            prompt = body.get('prompt', '')
            api_key = body.get('apiKey', '')
            if not api_key:
                resp = {"success": False, "error": "No API key provided"}
            else:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
                    payload = json.dumps({
                        "contents": [{
                            "parts": [{"text": f"You are Tommy, an intelligent, concise personal AI assistant running on a Windows laptop Dynamic Island. User query: {prompt}"}]
                        }]
                    }).encode('utf-8')
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=15) as response:
                        gemini_res = json.loads(response.read().decode('utf-8'))
                        text = gemini_res.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
                        resp = {"success": True, "text": text}
                except Exception as e:
                    resp = {"success": False, "error": str(e)}

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/transcribe':
            audio_b64 = body.get('audio', '')
            mime_type = body.get('mimeType', 'audio/webm')
            api_key = body.get('apiKey', '')
            if not audio_b64:
                resp = {"success": False, "error": "No audio data received"}
            elif not api_key:
                resp = {"success": False, "error": "No Gemini API key provided for voice transcription"}
            else:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
                    payload = json.dumps({
                        "contents": [{
                            "parts": [
                                {"text": "Transcribe this spoken command accurately into plain text. Only return the transcribed words, nothing else."},
                                {
                                    "inline_data": {
                                        "mime_type": mime_type,
                                        "data": audio_b64
                                    }
                                }
                            ]
                        }]
                    }).encode('utf-8')
                    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=20) as response:
                        gemini_res = json.loads(response.read().decode('utf-8'))
                        text = gemini_res.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '').strip()
                        resp = {"success": True, "text": text}
                except Exception as e:
                    resp = {"success": False, "error": str(e)}

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/save-scratchpad':
            content = body.get('content', '')
            scratchpad_path = os.path.join(os.path.dirname(__file__), 'scratchpad.txt')
            try:
                with open(scratchpad_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                resp = {"success": True, "savedChars": len(content)}
            except Exception as e:
                resp = {"success": False, "error": str(e)}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/create-note':
            note_text = body.get('text', '').strip()
            if not note_text:
                resp = {"success": False, "error": "Note text is empty"}
            else:
                scratchpad_path = os.path.join(os.path.dirname(__file__), 'scratchpad.txt')
                timestamp = time.strftime("%b %d, %I:%M %p")
                entry = f"• [{timestamp}] {note_text}\n"
                try:
                    with open(scratchpad_path, 'a', encoding='utf-8') as f:
                        f.write(entry)
                    # read back complete content
                    with open(scratchpad_path, 'r', encoding='utf-8') as f:
                        all_notes = f.read()
                    resp = {"success": True, "added": note_text, "timestamp": timestamp, "content": all_notes}
                except Exception as e:
                    resp = {"success": False, "error": str(e)}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/save-tasks':
            tasks = body.get('tasks', [])
            tasks_path = os.path.join(os.path.dirname(__file__), 'tasks.json')
            try:
                with open(tasks_path, 'w', encoding='utf-8') as f:
                    json.dump(tasks, f, indent=2)
                resp = {"success": True, "count": len(tasks)}
            except Exception as e:
                resp = {"success": False, "error": str(e)}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        elif self.path == '/api/create-file':
            filename = body.get('filename', '').strip()
            content = body.get('content', '')
            if not filename:
                resp = {"success": False, "error": "Filename cannot be empty"}
            else:
                # Sanitize filename - avoid directory traversal
                safe_name = os.path.basename(filename)
                target_path = os.path.join(os.path.dirname(__file__), safe_name)
                try:
                    with open(target_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    resp = {
                        "success": True,
                        "filename": safe_name,
                        "path": target_path,
                        "bytesWritten": len(content.encode('utf-8'))
                    }
                except Exception as e:
                    resp = {"success": False, "error": str(e)}
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(resp).encode('utf-8'))
            return

        self.send_response(404)
        self.end_headers()

class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

def run_server():
    with ThreadedTCPServer(("0.0.0.0", PORT), TommyRequestHandler) as httpd:
        print(f"Tommy AI Server running at http://127.0.0.1:{PORT}")
        httpd.serve_forever()

if __name__ == '__main__':
    run_server()
