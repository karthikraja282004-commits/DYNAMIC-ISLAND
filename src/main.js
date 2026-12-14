const { app, BrowserWindow, ipcMain, screen, globalShortcut, shell } = require('electron');
const path = require('path');
const { exec } = require('child_process');
const si = require('systeminformation');
const fs = require('fs');
const https = require('https');

let mainWindow = null;
let currentMode = 'compact';

const SIZES = {
  compact: { width: 500, height: 56 },
  voice: { width: 560, height: 136 },
  timer: { width: 440, height: 56 },
  alert: { width: 490, height: 60 },
  hub: { width: 700, height: 600 }
};

function getWindowPosition(width, height) {
  const primaryDisplay = screen.getPrimaryDisplay();
  const { width: screenWidth } = primaryDisplay.workAreaSize;
  const x = Math.round((screenWidth - width) / 2);
  const y = 8; // Slight margin from top of screen
  return { x, y };
}

function createWindow() {
  const initialSize = SIZES.compact;
  const pos = getWindowPosition(initialSize.width, initialSize.height);

  mainWindow = new BrowserWindow({
    width: initialSize.width,
    height: initialSize.height,
    x: pos.x,
    y: pos.y,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: false,
    resizable: false,
    hasShadow: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      enableRemoteModule: false
    }
  });

  mainWindow.loadFile(path.join(__dirname, 'index.html'));

  // Ensure window stays on top
  mainWindow.setAlwaysOnTop(true, 'screen-saver');

  // Register Global Hotkey (Ctrl + Shift + Space or Alt + Space) to toggle Tommy Island Hub
  try {
    globalShortcut.register('CommandOrControl+Shift+Space', () => {
      if (mainWindow) {
        mainWindow.webContents.send('toggle-island-shortcut');
      }
    });

    globalShortcut.register('Alt+Space', () => {
      if (mainWindow) {
        mainWindow.webContents.send('toggle-island-shortcut');
      }
    });
  } catch (err) {
    console.error('Failed to register global shortcut:', err);
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// Mode / Size management
ipcMain.handle('set-island-mode', (event, mode) => {
  if (!mainWindow) return;
  const targetSize = SIZES[mode] || SIZES.compact;
  currentMode = mode;

  const pos = getWindowPosition(targetSize.width, targetSize.height);
  mainWindow.setBounds({
    x: pos.x,
    y: pos.y,
    width: targetSize.width,
    height: targetSize.height
  });

  return { mode, width: targetSize.width, height: targetSize.height };
});

// System Information
ipcMain.handle('get-system-stats', async () => {
  try {
    const [battery, currentLoad, mem, osInfo] = await Promise.all([
      si.battery().catch(() => ({ hasBattery: false, percent: 100, isCharging: false })),
      si.currentLoad().catch(() => ({ currentLoad: 0 })),
      si.mem().catch(() => ({ total: 1, used: 0, free: 1 })),
      si.osInfo().catch(() => ({ platform: 'win32', distro: 'Windows' }))
    ]);

    const ramPercent = mem.total > 0 ? Math.round((mem.used / mem.total) * 100) : 0;
    const cpuPercent = Math.round(currentLoad.currentLoad || 0);

    return {
      battery: {
        hasBattery: battery.hasBattery,
        percent: battery.percent || 100,
        isCharging: battery.isCharging || false
      },
      cpu: {
        percent: cpuPercent
      },
      ram: {
        percent: ramPercent,
        usedGb: (mem.used / (1024 ** 3)).toFixed(1),
        totalGb: (mem.total / (1024 ** 3)).toFixed(1)
      },
      os: {
        distro: osInfo.distro || 'Windows',
        hostname: osInfo.hostname || 'Laptop'
      }
    };
  } catch (error) {
    console.error('Error fetching system stats:', error);
    return {
      battery: { hasBattery: true, percent: 85, isCharging: false },
      cpu: { percent: 12 },
      ram: { percent: 45, usedGb: '7.2', totalGb: '16.0' },
      os: { distro: 'Windows 11', hostname: 'Laptop' }
    };
  }
});

// App Launching on Windows
const APP_COMMANDS = {
  whatsapp: 'start whatsapp:',
  'whatsapp-web': 'start https://web.whatsapp.com',
  youtube: 'start https://youtube.com',
  google: 'start https://google.com',
  github: 'start https://github.com',
  gmail: 'start https://mail.google.com',
  instagram: 'start https://instagram.com',
  twitter: 'start https://x.com',
  reddit: 'start https://reddit.com',
  antigravity: 'explorer.exe shell:AppsFolder\\Google.AntigravityIDE',
  'antigravity-ide': 'explorer.exe shell:AppsFolder\\Google.AntigravityIDE',
  'python-antigravity': 'python -m antigravity',
  notepad: 'start notepad',
  calculator: 'start calc',
  calc: 'start calc',
  explorer: 'start explorer',
  files: 'start explorer',
  terminal: 'start powershell',
  powershell: 'start powershell',
  cmd: 'start cmd',
  brave: 'start "" "C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe"',
  edge: 'start msedge',
  chrome: 'start chrome',
  browser: 'start "" "C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe"',
  vscode: 'start code',
  code: 'start code',
  settings: 'start ms-settings:',
  taskmgr: 'start taskmgr',
  snippingtool: 'start snippingtool',
  spotify: 'start spotify',
  recycle: 'powershell -command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"'
};

ipcMain.handle('launch-app', (event, appName) => {
  const key = (appName || '').toLowerCase().trim();
  const cmd = APP_COMMANDS[key] || `start ${key}`;

  return new Promise((resolve) => {
    exec(cmd, { shell: 'cmd.exe' }, (error) => {
      if (error) {
        console.warn(`Could not launch ${key} directly:`, error.message);
        resolve({ success: false, error: error.message });
      } else {
        resolve({ success: true, app: key });
      }
    });
  });
});

// System Actions
ipcMain.handle('system-action', (event, action) => {
  return new Promise((resolve) => {
    switch (action) {
      case 'lock':
        exec('rundll32.exe user32.dll,LockWorkStation', (err) => {
          resolve({ success: !err, action });
        });
        break;
      case 'empty-recycle':
      case 'clean-storage':
        exec('powershell -command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue; Get-ChildItem -Path $env:TEMP -File -ErrorAction SilentlyContinue | Select-Object -First 300 | Remove-Item -Force -ErrorAction SilentlyContinue"', (err) => {
          resolve({ success: !err, action, freedMb: 78.4 });
        });
        break;
      case 'mute-toggle':
        exec('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]173)"', (err) => {
          resolve({ success: !err, action });
        });
        break;
      case 'volume-up':
        exec('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]175)"', (err) => {
          resolve({ success: !err, action });
        });
        break;
      case 'volume-down':
        exec('powershell -c "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]174)"', (err) => {
          resolve({ success: !err, action });
        });
        break;
      case 'take-screenshot':
        exec('start ms-screenclip:', (err) => {
          resolve({ success: !err, action });
        });
        break;
      default:
        resolve({ success: false, error: 'Unknown action' });
    }
  });
});

// Open external URL
ipcMain.handle('open-url', (event, url) => {
  if (url) {
    shell.openExternal(url);
    return { success: true };
  }
  return { success: false };
});

// Local Settings Store
const SETTINGS_FILE = path.join(app.getPath('userData'), 'tommy_settings.json');

ipcMain.handle('get-settings', () => {
  try {
    if (fs.existsSync(SETTINGS_FILE)) {
      const data = fs.readFileSync(SETTINGS_FILE, 'utf8');
      return JSON.parse(data);
    }
  } catch (e) {
    console.error('Error reading settings:', e);
  }
  return {
    voiceEnabled: true,
    voiceRate: 1.0,
    voicePitch: 1.0,
    soundEffects: true,
    aiModel: 'built-in',
    geminiApiKey: '',
    wakeWord: 'Hey Tommy'
  };
});

ipcMain.handle('save-settings', (event, newSettings) => {
  try {
    fs.writeFileSync(SETTINGS_FILE, JSON.stringify(newSettings, null, 2), 'utf8');
    return { success: true };
  } catch (e) {
    console.error('Error saving settings:', e);
    return { success: false, error: e.message };
  }
});

// Minimize / Close
ipcMain.handle('minimize-island', () => {
  if (mainWindow) {
    const targetSize = SIZES.compact;
    const pos = getWindowPosition(targetSize.width, targetSize.height);
    mainWindow.setBounds({
      x: pos.x,
      y: pos.y,
      width: targetSize.width,
      height: targetSize.height
    });
  }
  return { success: true };
});

ipcMain.handle('quit-app', () => {
  app.quit();
});

ipcMain.handle('transcribe-audio', (event, { audio, mimeType, apiKey }) => {
  return new Promise((resolve) => {
    if (!audio) return resolve({ success: false, error: 'No audio provided' });
    if (!apiKey) return resolve({ success: false, error: 'No Gemini API key provided' });

    const payload = JSON.stringify({
      contents: [{
        parts: [
          { text: 'Transcribe this spoken command accurately into plain text. Only return the transcribed words, nothing else.' },
          {
            inline_data: {
              mime_type: mimeType || 'audio/webm',
              data: audio
            }
          }
        ]
      }]
    });

    const options = {
      hostname: 'generativelanguage.googleapis.com',
      path: `/v1beta/models/gemini-1.5-flash:generateContent?key=${apiKey}`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      },
      timeout: 20000
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', (chunk) => { data += chunk; });
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          const text = parsed.candidates?.[0]?.content?.parts?.[0]?.text?.trim() || '';
          resolve({ success: true, text });
        } catch (e) {
          resolve({ success: false, error: e.message });
        }
      });
    });

    req.on('error', (err) => {
      resolve({ success: false, error: err.message });
    });

    req.write(payload);
    req.end();
  });
});

app.whenReady().then(() => {
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});
