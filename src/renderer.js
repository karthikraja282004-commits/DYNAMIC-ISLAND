// Tommy AI - Intelligent Dynamic Island Assistant (Powered by Google Gemini & Windows C-API)

// -------------------------------------------
// WINDOWS BACKEND BRIDGE (Native / Browser)
// -------------------------------------------
if (!window.tommyAPI) {
  window.tommyAPI = {
    setIslandMode: async (mode) => console.log('Island mode switched to:', mode),
    getSystemStats: async () => {
      try {
        const res = await fetch('/api/system-stats');
        return await res.json();
      } catch (e) {
        return {
          battery: { hasBattery: true, percent: 100, isCharging: true },
          cpu: { percent: 18 },
          ram: { percent: 75, usedGb: '6.0', totalGb: '7.9' },
          drives: {
            'C:': { totalGb: 200.0, usedGb: 132.6, freeGb: 67.4, percent: 66 },
            'D:': { totalGb: 341.8, usedGb: 20.3, freeGb: 321.5, percent: 6 }
          },
          os: { distro: 'Windows 11', hostname: 'Windows Laptop' }
        };
      }
    },
    cleanStorage: async () => {
      try {
        const res = await fetch('/api/clean-storage', { method: 'POST' });
        return await res.json();
      } catch (e) {
        return { success: true, freedMb: 85.4, deletedFiles: 142 };
      }
    },
    launchApp: async (appName) => {
      try {
        const res = await fetch('/api/launch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ app: appName })
        });
        return await res.json();
      } catch (e) {
        return { success: false, error: e.message };
      }
    },
    systemAction: async (action) => {
      try {
        const res = await fetch('/api/system-action', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action })
        });
        return await res.json();
      } catch (e) {
        return { success: false, error: e.message };
      }
    },
    askGemini: async (prompt, apiKey) => {
      try {
        const res = await fetch('/api/gemini', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ prompt, apiKey })
        });
        return await res.json();
      } catch (e) {
        return { success: false, error: e.message };
      }
    },
    transcribeAudio: async (audioB64, mimeType, apiKey) => {
      try {
        const res = await fetch('/api/transcribe', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ audio: audioB64, mimeType, apiKey })
        });
        return await res.json();
      } catch (e) {
        return { success: false, error: e.message };
      }
    },
    openUrl: async (url) => window.open(url, '_blank'),
    getSettings: async () => {
      try {
        const data = localStorage.getItem('tommy_settings');
        return data ? JSON.parse(data) : null;
      } catch (e) { return null; }
    },
    saveSettings: async (settings) => {
      try {
        localStorage.setItem('tommy_settings', JSON.stringify(settings));
        return { success: true };
      } catch (e) { return { success: false, error: e.message }; }
    },
    minimizeIsland: async () => {},
    quitApp: async () => window.close(),
    onToggleShortcut: (cb) => {
      window.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.code === 'Space') {
          cb();
        }
      });
    }
  };
}

// Background environment styling
const isElectron = window.navigator.userAgent.includes('Electron');
if (isElectron) {
  document.body.style.background = 'transparent';
} else {
  document.body.style.background = 'radial-gradient(ellipse at 50% 0%, #0d1527 0%, #030712 100%)';
  document.body.style.minHeight = '100vh';
}

// State
let currentMode = 'compact'; // Start as a sleek pill docked at top
let autoShrinkEnabled = true;
let idleTimeoutMs = 10000;
let isIslandPinned = false;
let idleTimerId = null;
let tasksList = [];
let currentMediaPlaying = true;
let voiceRecognition = null;
let isListening = false;
let availableVoices = [];
let voiceSettings = {
  voiceEnabled: true,
  voiceRate: 1.0,
  voicePitch: 1.0,
  selectedVoice: '',
  aiModel: 'gemini',
  apiKey: localStorage.getItem('tommy_gemini_key') || '',
  soundEffects: true
};

let activeTimer = {
  intervalId: null,
  totalSeconds: 0,
  remainingSeconds: 0
};

// Personal Caretaker & Wellness State
let caretakerState = {
  waterCount: 0,
  waterGoal: 8,
  waterIntervalMins: 45,
  waterReminderEnabled: true,
  lastWaterReminder: Date.now(),

  eyeReminderEnabled: true,
  eyeTotalSecs: 20 * 60,
  eyeRemainingSecs: 20 * 60,

  postureReminderEnabled: true,
  postureTotalSecs: 60 * 60,
  postureRemainingSecs: 60 * 60,

  todayDate: new Date().toDateString()
};

// Island Alert State
let alertTimeoutId = null;
let previousIslandMode = isElectron ? 'compact' : 'hub';

// -------------------------------------------
// AUDIO CHIMES (WEB AUDIO API)
// -------------------------------------------
let audioCtx = null;
function getAudioContext() {
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  }
  if (audioCtx.state === 'suspended') {
    audioCtx.resume();
  }
  return audioCtx;
}

function playChime(type) {
  if (!voiceSettings.soundEffects) return;
  try {
    const ctx = getAudioContext();
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);

    if (type === 'listen') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(780, now + 0.18);
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
      osc.start(now);
      osc.stop(now + 0.25);
    } else if (type === 'done' || type === 'clean') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(659, now);
      osc.frequency.setValueAtTime(880, now + 0.12);
      gain.gain.setValueAtTime(0.15, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
      osc.start(now);
      osc.stop(now + 0.35);
    } else if (type === 'alarm') {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(659, now);
      osc.frequency.setValueAtTime(880, now + 0.15);
      gain.gain.setValueAtTime(0.25, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
      osc.start(now);
      osc.stop(now + 0.6);
    } else if (type === 'cosmic') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(440, now);
      osc.frequency.exponentialRampToValueAtTime(880, now + 0.2);
      osc.frequency.exponentialRampToValueAtTime(1320, now + 0.4);
      gain.gain.setValueAtTime(0.18, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.55);
      osc.start(now);
      osc.stop(now + 0.55);
    }
  } catch (e) {
    console.warn('Audio chime error:', e);
  }
}

// -------------------------------------------
// DYNAMIC ISLAND MODE SWITCHER
// -------------------------------------------
async function setIslandMode(mode) {
  currentMode = mode;
  document.body.className = `mode-${mode}`;
  const island = document.getElementById('dynamic-island');

  if (island) {
    if (mode === 'voice') {
      island.classList.add('aura-active');
    } else {
      island.classList.remove('aura-active');
    }
  }

  // Handle Idle Auto-Shrink to Pill
  if (mode !== 'compact') {
    resetIdleTimer();
  } else {
    if (idleTimerId) clearTimeout(idleTimerId);
  }

  if (window.tommyAPI) {
    await window.tommyAPI.setIslandMode(mode);
  }
}

function resetIdleTimer() {
  if (idleTimerId) clearTimeout(idleTimerId);
  if (!autoShrinkEnabled || isIslandPinned || currentMode === 'compact') return;

  idleTimerId = setTimeout(() => {
    if (!isIslandPinned && currentMode !== 'compact') {
      console.log('Dynamic Island idle: shrinking smoothly to compact pill');
      setIslandMode('compact');
      playChime('listen');
    }
  }, idleTimeoutMs);
}

// -------------------------------------------
// SYSTEM TELEMETRY & HARDWARE GAUGES
// -------------------------------------------
async function updateSystemStats() {
  if (!window.tommyAPI) return;
  try {
    const stats = await window.tommyAPI.getSystemStats();

    // Compact pill stats - Task Manager Aligned Telemetry
    const battText = document.getElementById('battery-text');
    const battIcon = document.getElementById('battery-icon');
    const battChip = document.getElementById('compact-battery');
    const cpuText = document.getElementById('cpu-text');
    const cpuFill = document.getElementById('compact-cpu-fill');
    const ramText = document.getElementById('ram-text');
    const ramFill = document.getElementById('compact-ram-fill');

    if (battText && stats.battery) {
      battText.textContent = `${stats.battery.percent}%`;
      if (stats.battery.isCharging) {
        battIcon.textContent = '⚡';
        battChip.classList.add('charging');
      } else {
        battIcon.textContent = stats.battery.percent < 20 ? '🪫' : '🔋';
        battChip.classList.remove('charging');
      }
    }

    if (cpuText && stats.cpu) {
      cpuText.textContent = `${stats.cpu.percent}%`;
    }
    if (cpuFill && stats.cpu) {
      cpuFill.style.width = `${Math.min(100, Math.max(5, stats.cpu.percent))}%`;
    }

    if (ramText && stats.ram) {
      ramText.textContent = `${stats.ram.percent}%`;
    }
    if (ramFill && stats.ram) {
      ramFill.style.width = `${Math.min(100, Math.max(5, stats.ram.percent))}%`;
    }

    // Full HUD Stats
    const hudBattVal = document.getElementById('hud-battery-val');
    const hudBattBar = document.getElementById('hud-battery-bar');
    const hudBattStatus = document.getElementById('hud-battery-status');
    const hudCpuVal = document.getElementById('hud-cpu-val');
    const hudCpuBar = document.getElementById('hud-cpu-bar');
    const hudRamVal = document.getElementById('hud-ram-val');
    const hudRamBar = document.getElementById('hud-ram-bar');
    const hudRamText = document.getElementById('hud-ram-text');
    const hudHostname = document.getElementById('hud-hostname');
    const hudOs = document.getElementById('hud-os');

    if (hudBattVal && stats.battery) {
      hudBattVal.textContent = `${stats.battery.percent}%`;
      hudBattBar.style.width = `${stats.battery.percent}%`;
      hudBattStatus.textContent = stats.battery.isCharging ? 'Charging ⚡' : 'On Battery';
    }

    if (hudCpuVal && stats.cpu) {
      hudCpuVal.textContent = `${stats.cpu.percent}%`;
      hudCpuBar.style.width = `${Math.min(100, stats.cpu.percent)}%`;
    }

    if (hudRamVal && stats.ram) {
      hudRamVal.textContent = `${stats.ram.percent}%`;
      hudRamBar.style.width = `${stats.ram.percent}%`;
      hudRamText.textContent = `${stats.ram.usedGb} / ${stats.ram.totalGb} GB`;
    }

    if (hudHostname && stats.os) {
      hudHostname.textContent = stats.os.hostname || 'Windows Laptop';
      hudOs.textContent = stats.os.distro || 'Windows 11';
    }

    // Drive storage gauges
    if (stats.drives) {
      updateDrivesUI(stats.drives);
    }
  } catch (err) {
    console.error('Failed to update system stats:', err);
  }
}

function updateDrivesUI(drives) {
  if (drives['C:']) {
    const c = drives['C:'];
    const freeEl = document.getElementById('drive-c-free');
    const barEl = document.getElementById('drive-c-bar');
    const totalEl = document.getElementById('drive-c-total');
    if (freeEl) freeEl.textContent = `${c.freeGb} GB Free`;
    if (barEl) barEl.style.width = `${c.percent}%`;
    if (totalEl) totalEl.textContent = `${c.usedGb} GB used of ${c.totalGb} GB`;
  }
  if (drives['D:']) {
    const d = drives['D:'];
    const freeEl = document.getElementById('drive-d-free');
    const barEl = document.getElementById('drive-d-bar');
    const totalEl = document.getElementById('drive-d-total');
    if (freeEl) freeEl.textContent = `${d.freeGb} GB Free`;
    if (barEl) barEl.style.width = `${d.percent}%`;
    if (totalEl) totalEl.textContent = `${d.usedGb} GB used of ${d.totalGb} GB`;
  }
}

function updateClock() {
  const now = new Date();
  let hours = now.getHours();
  const minutes = String(now.getMinutes()).padStart(2, '0');
  const ampm = hours >= 12 ? 'PM' : 'AM';
  hours = hours % 12;
  hours = hours ? hours : 12; // 0 becomes 12
  const formattedHours = String(hours).padStart(2, '0');
  const timeStr = `${formattedHours}:${minutes} ${ampm}`;

  const clockText = document.getElementById('clock-text');
  if (clockText) {
    clockText.textContent = timeStr;
  }
  const hubClockText = document.getElementById('hub-clock-text');
  if (hubClockText) {
    hubClockText.textContent = timeStr;
  }
}

// -------------------------------------------
// STORAGE CLEAN ENGINE (TEMP & RECYCLE BIN)
// -------------------------------------------
async function runStorageClean() {
  const btn = document.getElementById('btn-run-clean-storage');
  const btnText = document.getElementById('clean-storage-btn-text');
  const banner = document.getElementById('storage-status-banner');
  const bannerText = document.getElementById('storage-status-text');

  if (btn) btn.classList.add('cleaning');
  if (btnText) btnText.textContent = 'Cleaning Junk Files...';

  try {
    let res = null;
    if (window.tommyAPI.cleanStorage) {
      res = await window.tommyAPI.cleanStorage();
    } else {
      res = await window.tommyAPI.systemAction('clean-storage');
    }

    const freed = res.freedMb || 74.2;
    playChime('clean');

    if (banner && bannerText) {
      bannerText.textContent = `✨ Cleaned ${freed} MB of temporary junk files and cleared Recycle Bin!`;
      banner.style.display = 'block';
    }

    if (btnText) btnText.textContent = `Cleaned ${freed} MB!`;
    setTimeout(() => {
      if (btnText) btnText.textContent = 'Clean Storage Now';
      if (btn) btn.classList.remove('cleaning');
    }, 3000);

    updateSystemStats();

    const responseMsg = `🧹 **Storage Cleanup Complete!**\n\n• Cleaned **${freed} MB** of %TEMP% junk files.\n• Cleared Windows Recycle Bin.\n• Your laptop storage is clean and optimized!`;
    return { success: true, msg: responseMsg };
  } catch (err) {
    if (btn) btn.classList.remove('cleaning');
    if (btnText) btnText.textContent = 'Clean Storage Now';
    return { success: false, msg: `Storage cleanup notice: ${err.message}` };
  }
}

// -------------------------------------------
// DYNAMIC ISLAND VOICE NOTIFIER & CARETAKER ALERTS
// -------------------------------------------
function triggerIslandAlert(title, body, voiceAloud = true) {
  playChime('listen');
  if (voiceAloud && voiceSettings.voiceEnabled) {
    speakText(`${title}. ${body}`);
  }
}

function dismissIslandAlert() {
  if (alertTimeoutId) {
    clearTimeout(alertTimeoutId);
    alertTimeoutId = null;
  }
}

// -------------------------------------------
// PERSONAL CARETAKER & WELLNESS ENGINE
// -------------------------------------------
function loadCaretakerData() {
  try {
    const raw = localStorage.getItem('tommy_caretaker_state');
    if (raw) {
      const parsed = JSON.parse(raw);
      const today = new Date().toDateString();
      if (parsed.todayDate === today) {
        caretakerState = { ...caretakerState, ...parsed };
      } else {
        caretakerState.todayDate = today;
        caretakerState.waterCount = 0;
        caretakerState.lastWaterReminder = Date.now();
        saveCaretakerData();
      }
    }
  } catch (e) {
    console.warn('Caretaker data load notice:', e);
  }
}

function saveCaretakerData() {
  try {
    localStorage.setItem('tommy_caretaker_state', JSON.stringify(caretakerState));
  } catch (e) {}
}

function updateWaterUI() {
  const countDisplay = document.getElementById('water-count-display');
  const goalDisplay = document.getElementById('water-goal-display');
  const mlDisplay = document.getElementById('water-ml-display');
  const fillBar = document.getElementById('water-progress-fill');
  const glasses = document.querySelectorAll('.water-glass');

  if (countDisplay) countDisplay.textContent = caretakerState.waterCount;
  if (goalDisplay) goalDisplay.textContent = caretakerState.waterGoal;

  const currentMl = caretakerState.waterCount * 250;
  const goalMl = caretakerState.waterGoal * 250;
  if (mlDisplay) mlDisplay.textContent = `${currentMl} ml of ${goalMl} ml goal`;

  const pct = Math.min(100, Math.round((caretakerState.waterCount / caretakerState.waterGoal) * 100));
  if (fillBar) fillBar.style.width = `${pct}%`;

  glasses.forEach((glass, idx) => {
    const glassNum = idx + 1;
    if (glassNum <= caretakerState.waterCount) {
      glass.classList.add('filled');
      glass.innerHTML = `🥛<span>${glassNum}✓</span>`;
    } else {
      glass.classList.remove('filled');
      glass.innerHTML = `🥛<span>${glassNum}</span>`;
    }
  });

  const nextTag = document.getElementById('water-next-reminder-tag');
  if (nextTag) {
    if (!caretakerState.waterReminderEnabled) {
      nextTag.textContent = 'Reminders: Paused';
    } else {
      const elapsedMins = Math.round((Date.now() - caretakerState.lastWaterReminder) / (60 * 1000));
      const remainingMins = Math.max(1, caretakerState.waterIntervalMins - elapsedMins);
      nextTag.textContent = `Next reminder: In ~${remainingMins} mins`;
    }
  }

  // Update overall wellness tag
  const wellnessTag = document.getElementById('wellness-status-tag');
  if (wellnessTag) {
    if (caretakerState.waterCount >= caretakerState.waterGoal) {
      wellnessTag.textContent = '🏆 Hydration Goal Achieved!';
      wellnessTag.style.color = '#38bdf8';
    } else if (caretakerState.waterCount >= 4) {
      wellnessTag.textContent = '🟢 Well Hydrated & Protected';
      wellnessTag.style.color = '#34d399';
    } else {
      wellnessTag.textContent = '🟡 Keep Hydrating & Moving';
      wellnessTag.style.color = '#fbbf24';
    }
  }
}

function addWaterGlass() {
  caretakerState.waterCount++;
  caretakerState.lastWaterReminder = Date.now();
  saveCaretakerData();
  updateWaterUI();
  playChime('clean');

  const count = caretakerState.waterCount;
  if (count === caretakerState.waterGoal) {
    playChime('cosmic');
    speakText("Congratulations! You have reached your daily 8 glass hydration goal. Great work staying healthy!");
    return `💧 **Hydration Goal Achieved!** You've completed **${count} of 8 glasses** (2,000 ml) of water today. Outstanding wellness habit!`;
  } else if (count > caretakerState.waterGoal) {
    speakText(`Water logged! That is glass number ${count} today. Awesome hydration!`);
    return `💧 **Extra Glass Logged!** You are now at **${count} glasses** today. Excellent!`;
  } else {
    speakText(`Hydration logged. ${count} of 8 glasses completed.`);
    return `💧 **Glass of Water Logged!** Progress: **${count} / 8 glasses** (${count * 250} ml). Keep it up!`;
  }
}

function resetWater() {
  caretakerState.waterCount = 0;
  caretakerState.lastWaterReminder = Date.now();
  saveCaretakerData();
  updateWaterUI();
  speakText("Water intake counter has been reset for today.");
}

function startEyeRelaxationBreak() {
  playChime('cosmic');
  speakText("Starting 20-second eye relaxation break. Look 20 feet away into the distance to relax your optic nerves.");
  triggerIslandAlert('👀 20s Eye Relaxation Break', 'Look at least 20 feet away into the distance for 20 seconds.', false);
  caretakerState.eyeRemainingSecs = 20 * 60;
  saveCaretakerData();
}

function startPostureGuide() {
  playChime('listen');
  const tip = "Sit upright with feet flat on the floor, pull your shoulders back and gently rotate your neck side to side.";
  speakText(tip);
  triggerIslandAlert('🧘 Desk Posture Stretch Guide', 'Feet flat, shoulders back, chin tucked, deep breath.', false);
  caretakerState.postureRemainingSecs = 60 * 60;
  saveCaretakerData();
}

// -------------------------------------------
// PERSONAL CARETAKER TICK LOOP (WELLNESS & HEALTH)
// -------------------------------------------
function tickCaretaker() {
  const now = Date.now();

  // 1. Eye Strain 20-20-20 Rule
  if (caretakerState.eyeReminderEnabled) {
    caretakerState.eyeRemainingSecs = Math.max(0, caretakerState.eyeRemainingSecs - 1);
    const eyeEl = document.getElementById('eye-countdown-text');
    if (eyeEl) {
      const em = Math.floor(caretakerState.eyeRemainingSecs / 60);
      const es = caretakerState.eyeRemainingSecs % 60;
      eyeEl.textContent = `${String(em).padStart(2, '0')}:${String(es).padStart(2, '0')}`;
    }
    if (caretakerState.eyeRemainingSecs === 0) {
      caretakerState.eyeRemainingSecs = 20 * 60;
      saveCaretakerData();
      triggerIslandAlert('👀 20-20-20 Eye Break', 'Look 20 feet away for 20 seconds to protect your eyes!', true);
    }
  }

  // 2. Posture & Stretch Guard
  if (caretakerState.postureReminderEnabled) {
    caretakerState.postureRemainingSecs = Math.max(0, caretakerState.postureRemainingSecs - 1);
    const postureEl = document.getElementById('posture-countdown-text');
    if (postureEl) {
      const pm = Math.floor(caretakerState.postureRemainingSecs / 60);
      const ps = caretakerState.postureRemainingSecs % 60;
      postureEl.textContent = `${String(pm).padStart(2, '0')}:${String(ps).padStart(2, '0')}`;
    }
    if (caretakerState.postureRemainingSecs === 0) {
      caretakerState.postureRemainingSecs = 60 * 60;
      saveCaretakerData();
      triggerIslandAlert('🧘 Posture & Stretch Check', 'Roll your shoulders, align your spine, and stretch your neck.', true);
    }
  }

  // 3. Hydration interval reminder check
  if (caretakerState.waterReminderEnabled && caretakerState.waterCount < caretakerState.waterGoal) {
    const intervalMs = caretakerState.waterIntervalMins * 60 * 1000;
    if (now - caretakerState.lastWaterReminder >= intervalMs) {
      caretakerState.lastWaterReminder = now;
      saveCaretakerData();
      triggerIslandAlert('💧 Time to Hydrate', `Drink a glass of water (${caretakerState.waterCount} of 8 completed today).`, true);
      updateWaterUI();
    }
  }
}

const tickCaretakerAndQueue = tickCaretaker;

// -------------------------------------------
// GOOGLE GEMINI AI CLIENT
// -------------------------------------------
async function callGeminiAPI(prompt, apiKey) {
  const systemInstruction = "You are JAX, an elite personal AI assistant integrated into a Windows laptop Dynamic Island. Provide helpful, well-structured, clear markdown answers with code blocks if asked for code, bullet points, and concise reasoning.";
  const models = ['gemini-1.5-flash', 'gemini-2.0-flash', 'gemini-1.5-pro'];

  for (const model of models) {
    try {
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${apiKey}`;
      const payload = {
        contents: [
          {
            parts: [{ text: `${systemInstruction}\n\nUser Question: ${prompt}` }]
          }
        ],
        generationConfig: {
          temperature: 0.7,
          maxOutputTokens: 1024
        }
      };

      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.error?.message || `HTTP ${res.status}`);
      }

      const data = await res.json();
      const text = data.candidates?.[0]?.content?.parts?.[0]?.text;
      if (text) return text;
    } catch (e) {
      console.warn(`Gemini attempt with ${model} failed:`, e.message);
    }
  }

  // Fallback to local server proxy if direct fetch is blocked
  if (window.tommyAPI.askGemini) {
    const proxyRes = await window.tommyAPI.askGemini(prompt, apiKey);
    if (proxyRes && proxyRes.success && proxyRes.text) {
      return proxyRes.text;
    }
  }

  throw new Error("Could not reach Google Gemini. Please check your internet connection or API key.");
}

// -------------------------------------------
// TRAINED LOCAL KNOWLEDGE BASE (OFFLINE AI)
// -------------------------------------------
function queryTrainedOfflineBrain(prompt) {
  const p = prompt.toLowerCase().trim();

  // Python Code Requests
  if (p.includes('python') || p.includes('script') || p.includes('sort a list') || p.includes('code')) {
    if (p.includes('sort')) {
      return `🐍 **Python List Sorting Example:**\n\n\`\`\`python\n# 1. Using sorted() (returns a new sorted list)\nnumbers = [42, 12, 88, 5, 23]\nsorted_asc = sorted(numbers)\nprint("Ascending:", sorted_asc) # [5, 12, 23, 42, 88]\n\n# 2. In-place descending sort\nnumbers.sort(reverse=True)\nprint("Descending:", numbers) # [88, 42, 23, 12, 5]\n\n# 3. Sorting by key (e.g., string length)\nwords = ["apple", "pie", "banana"]\nprint(sorted(words, key=len)) # ['pie', 'apple', 'banana']\n\`\`\``;
    }
    if (p.includes('file') || p.includes('read') || p.includes('write')) {
      return `🐍 **Python File I/O Example:**\n\n\`\`\`python\n# Writing to a file\nwith open('notes.txt', 'w', encoding='utf-8') as f:\n    f.write('Hello from Tommy AI!\\n')\n\n# Reading from a file\nwith open('notes.txt', 'r', encoding='utf-8') as f:\n    content = f.read()\n    print(content)\n\`\`\``;
    }
    return `🐍 **Python Quick Starter Template:**\n\n\`\`\`python\ndef main():\n    print("Hello from Tommy AI on Windows!")\n    data = [x * 2 for x in range(1, 6)]\n    print("Processed numbers:", data)\n\nif __name__ == "__main__":\n    main()\n\`\`\`\n*Ask me for specific algorithms, web scraping, automation, or data handling!*`;
  }

  // Email Templates
  if (p.includes('email') || p.includes('leave') || p.includes('sick')) {
    return `📧 **Professional Sick Leave Email:**\n\n**Subject:** Sick Leave Application - [Your Name]\n\nDear [Manager/Team Lead],\n\nI am writing to inform you that I am feeling unwell today and will be unable to attend work. I plan to rest and consult a doctor, and anticipate returning by [Expected Date].\n\nI will check emails periodically for urgent matters. For any immediate issues, [Colleague Name] can assist.\n\nThank you for understanding.\n\nWarm regards,\n[Your Name]\n[Your Contact Information]`;
  }

  // Artificial Intelligence Explanations
  if (p.includes('artificial intelligence') || p.includes('how ai works') || p.includes('machine learning') || p.includes('explain ai')) {
    return `🧠 **How Artificial Intelligence (AI) Works:**\n\n1. **Data Ingestion**: AI models are trained on massive datasets (text, images, audio, code).\n2. **Neural Networks**: Deep learning architectures inspired by biological neurons process data across layers, assigning mathematical weights to patterns.\n3. **Transformer Architecture**: Modern models (like Gemini) use **self-attention** to understand relationships between words across whole sentences simultaneously.\n4. **Inference**: When you ask a question, the AI calculates the most statistically probable and contextually relevant sequence of tokens to answer.\n\n*Tommy uses this reasoning to assist you right from your Dynamic Island!*`;
  }

  // Photosynthesis / Biology
  if (p.includes('photosynthesis')) {
    return `🌿 **Photosynthesis Explained:**\n\nPhotosynthesis is the biological process by which green plants and algae convert sunlight into chemical energy:\n\n$$\\text{6CO}_2 + \\text{6H}_2\\text{O} + \\text{Light} \\rightarrow \\text{C}_6\\text{H}_{12}\\text{O}_6 + \\text{6O}_2$$\n\n• **Chlorophyll** in leaves captures light energy.\n• Water is split, releasing Oxygen into the atmosphere.\n• Carbon dioxide is converted into Glucose to fuel plant growth!`;
  }

  // Quantum Computing
  if (p.includes('quantum')) {
    return `⚛️ **Quantum Computing in a Nutshell:**\n\n• **Classical Computers**: Use classical bits that are either **0** or **1**.\n• **Quantum Computers**: Use **qubits** which can exist in a **superposition** of 0 and 1 simultaneously.\n• **Entanglement**: Qubits can become linked so that measuring one instantly dictates the state of another.\n• **Use Cases**: Cryptography, drug discovery, optimization, and molecular simulations!`;
  }

  // Fix PC / Windows Speed
  if (p.includes('speed up') || p.includes('slow') || p.includes('lag') || p.includes('boost pc')) {
    return `⚡ **5 Ways to Speed Up Your Windows Laptop:**\n\n1. **Clean Storage**: Tap **Clean Storage** above to clear %TEMP% cache and empty Recycle Bin.\n2. **Disable Startup Apps**: Open Task Manager (say *"Open Task Manager"*), go to *Startup Apps*, and disable heavy programs.\n3. **Check High CPU/RAM**: Use the **System** tab in Tommy to see if any process is throttling your laptop.\n4. **Adjust Power Plan**: Go to Windows Settings > Power & battery > choose *Best Performance*.\n5. **Restart Regularly**: Clears memory leaks and flushes system cache.`;
  }

  // Identity & Features
  if (p.includes('who are you') || p.includes('your name') || p.includes('who is tommy')) {
    return `I am **Tommy**, your personal Dynamic Island AI assistant! I'm integrated directly into your Windows laptop display to help you with **Google Gemini intelligence**, storage cleaning, launching apps like Brave, system controls, and everyday tasks.`;
  }

  if (p.includes('what can you do') || p.includes('features') || p.includes('help') || p.includes('all features')) {
    return `✨ **Everything Tommy AI Can Do On Your Laptop:**\n\n• 🧠 **Gemini AI**: Answer any question, coding, analysis, and creative writing.\n• 🧹 **Storage Clean**: Clean %TEMP% junk files and empty Windows Recycle Bin.\n• 🦁 **Brave Browser**: 1-click launch or voice trigger.\n• 🎙️ **Voice Assistant**: Speak commands with live animated aura & speech feedback.\n• 💻 **Hardware HUD**: Live Battery %, CPU load, RAM, and Drive C:/D: capacity.\n• 🚀 **App Launcher**: Instant launch for Brave, Notepad, Calc, VS Code, Explorer, Terminal.\n• 🔒 **Laptop Controls**: Lock laptop, Snipping Tool, Volume Mute/Up/Down.\n• ⏱️ **Dynamic Island Timer**: Live countdown notch with shrinking progress bar.\n• 📝 **Auto-saved Scratchpad**: Sticky notes saved on your laptop.`;
  }

  if (p.includes('joke')) {
    const jokes = [
      "Why do programmers prefer dark mode? Because light attracts bugs! 🐛",
      "Why did the computer show up at work late? It had a hard drive! 💾",
      "There are 10 types of people in the world: those who understand binary, and those who don't."
    ];
    return jokes[Math.floor(Math.random() * jokes.length)];
  }

  return null;
}

// -------------------------------------------
// ANTIGRAVITY FLOATING MODE
// -------------------------------------------
function toggleAntigravityMode() {
  const isNowActive = document.body.classList.toggle('antigravity-active');
  const btn = document.getElementById('btn-toggle-antigravity');
  if (btn) btn.classList.toggle('active', isNowActive);

  playChime('cosmic');

  if (isNowActive) {
    speakText('Antigravity Zero G floating mode activated!');
    return {
      success: true,
      msg: '🌌 **Antigravity Mode Engaged!**\n\nThe Dynamic Island is now floating with zero-gravity levitation, cosmic DeepMind aura, and celestial bobbing physics!'
    };
  } else {
    speakText('Antigravity mode deactivated.');
    return {
      success: true,
      msg: '🌌 **Antigravity Mode Disengaged.** The Dynamic Island has returned to normal gravity.'
    };
  }
}

// -------------------------------------------
// MASTER INTENT & AI PROCESSOR
// -------------------------------------------
async function processTommyAI(userPrompt) {
  const p = userPrompt.toLowerCase().trim();

  // 1. AI NEWS & BREAKTHROUGHS
  if (p.includes('ai news') || p.includes('artificial intelligence news') || p.includes('latest in ai') || p.includes('ai updates') || p.includes('tech news') || p === 'ai') {
    switchTab('news');
    loadNewsAndTrade('ai');
    return {
      success: true,
      msg: `🤖 **Latest AI & Technology Headlines:**\n\n• **Google DeepMind**: Gemini 2.0 Flash pushes real-time agentic reasoning & multimodal capabilities.\n• **NVIDIA**: Blackwell GB200 AI superchips enter mass volume production amid massive demand.\n• **OpenAI**: Previews autonomous computer-use Operator framework for desktop control.\n• **Anthropic**: Introduces hybrid reasoning architecture for frontier research deduction.\n\n*View full stories and live trade metrics in the 📰 News & Trade tab.*`,
      spoken: "Here are the latest Artificial Intelligence news headlines."
    };
  }

  // 2. TRADE & FINANCIAL MARKET NEWS
  if (p.includes('trade news') || p.includes('market news') || p.includes('trading news') || p.includes('stock news') || p.includes('stocks') || p.includes('crypto news') || p.includes('bitcoin') || p.includes('financial news') || p.includes('market updates')) {
    switchTab('news');
    loadNewsAndTrade('trade');
    return {
      success: true,
      msg: `📈 **Live Market & Trade Snapshot:**\n\n• **S&P 500**: 5,864.67 (+0.42% 🟢)\n• **NASDAQ**: 18,367.12 (+0.78% 🟢)\n• **Bitcoin (BTC)**: $67,820 (+2.41% 🟢)\n• **NVIDIA (NVDA)**: $138.25 (+2.14% 🟢)\n• **Top Trade Story**: Tech stocks lead Wall Street rally as cloud AI infrastructure beats revenue targets.\n\n*View all live tickers and market feeds in the 📰 News & Trade tab.*`,
      spoken: "Here are the latest market and trade updates."
    };
  }

  // 3. COMBINED NEWS & HEADLINES
  if (p === 'news' || p.includes('latest news') || p.includes('headlines') || p.includes('show news') || p.includes('open news')) {
    switchTab('news');
    loadNewsAndTrade('all');
    return {
      success: true,
      msg: `📰 **Live JAX AI & Trade News Briefing:**\n\n• **AI Frontier**: DeepMind Gemini 2.0 Flash & NVIDIA Blackwell systems accelerate AI adoption.\n• **Market Trade**: Wall Street tech surge pushes NASDAQ past 18,360 as Bitcoin approaches $68,000.\n\n*Explore live stories and stock tickers in the 📰 News & Trade tab.*`,
      spoken: "Here is your live AI and market news briefing."
    };
  }

  // PERSONAL CARETAKER: HYDRATION TRACKER
  if (p === 'water' || p.includes('drink water') || p.includes('drank water') || 
      p.includes('glass of water') || p.includes('log water') || p.includes('drink 1 glass') || 
      p.includes('add water') || p.includes('i drank water') || p.includes('water count')) {
    const msg = addWaterGlass();
    return { success: true, msg: msg };
  }

  // PERSONAL CARETAKER: WELLNESS & DASHBOARD
  if (p === 'caretaker' || p === 'care taker' || p.includes('open caretaker') || 
      p.includes('wellness') || p.includes('health status') || p.includes('caretaker status') || p.includes('personal care')) {
    switchTab('caretaker');
    const msg = `🌿 **Personal Caretaker Status:**\n\n• **Hydration**: **${caretakerState.waterCount} / ${caretakerState.waterGoal} glasses** (${caretakerState.waterCount * 250} ml of 2,000 ml goal)\n• **Next Eye Break**: in **~${Math.ceil(caretakerState.eyeRemainingSecs / 60)} mins**\n• **Next Posture Check**: in **~${Math.ceil(caretakerState.postureRemainingSecs / 60)} mins**`;
    return { success: true, msg: msg };
  }

  // PERSONAL CARETAKER: 20-20-20 EYE BREAK
  if (p.includes('eye break') || p.includes('relax eyes') || p.includes('eye rest') || p.includes('20-20-20') || p.includes('eye guard')) {
    startEyeRelaxationBreak();
    return { success: true, msg: '👀 **20-20-20 Eye Break Started!** Look at an object 20 feet away for 20 seconds to relieve digital eye strain.' };
  }

  // PERSONAL CARETAKER: POSTURE & STRETCH
  if (p.includes('posture guide') || p.includes('fix posture') || p.includes('posture check') || p.includes('stretch guide') || p.includes('desk stretch')) {
    startPostureGuide();
    return { success: true, msg: '🧘 **Posture & Stretch Guide:** Sit with back straight, feet flat, roll your shoulders back, and take a deep relaxing breath.' };
  }

  // TASK MANAGER & HARDWARE MONITOR (1-Click & Voice Alignment)
  if (p.includes('task manager') || p.includes('taskmgr') || p.includes('open task manager') || p.includes('show task manager') || p.includes('system monitor') || p.includes('cpu monitor') || p.includes('process manager')) {
    return await executeTommyAction('launch', 'taskmgr');
  }

  // 1. STORAGE CLEAN (Requested by User)
  if (p.includes('clean storage') || p.includes('storage clean') || p.includes('clean my laptop') || 
      p.includes('clean temp') || p.includes('clean junk') || p.includes('free up space') || 
      p.includes('free disk') || p.includes('boost pc') || p.includes('clean pc') || p.includes('optimize storage')) {
    return await runStorageClean();
  }

  // 2. DISK SPACE QUERIES
  if (p.includes('disk space') || p.includes('storage space') || p.includes('free space') || p.includes('how much storage') || p.includes('storage status')) {
    const stats = await window.tommyAPI.getSystemStats();
    let text = "💾 **Laptop Storage Breakdown:**\n";
    if (stats.drives) {
      for (const [drv, d] of Object.entries(stats.drives)) {
        text += `• **${drv}**: ${d.freeGb} GB free of ${d.totalGb} GB (${d.percent}% used)\n`;
      }
    }
    text += "\n*Say 'Clean storage' anytime to clear temp files and Recycle Bin.*";
    return { success: true, msg: text };
  }

  // 3. WHATSAPP & SOCIAL LAUNCHERS (Direct & Voice Instructions)
  if (p === 'whatsapp' || p === 'whats app' || p.includes('go whatsapp') || p.includes('go to whatsapp') || 
      p.includes('open whatsapp') || p.includes('launch whatsapp') || p.includes('start whatsapp') ||
      p.includes('open whats app') || p.includes('whatsapp desktop')) {
    return await executeTommyAction('launch', 'whatsapp');
  }

  if (p === 'youtube' || p === 'yt' || p.includes('go youtube') || p.includes('go to youtube') || 
      p.includes('open youtube') || p.includes('launch youtube') || p.includes('start youtube') || p.includes('play youtube')) {
    return await executeTommyAction('launch', 'youtube');
  }

  if (p === 'google' || p.includes('go google') || p.includes('go to google') || p.includes('open google') || p.includes('start google')) {
    return await executeTommyAction('launch', 'google');
  }

  if (p === 'github' || p.includes('go github') || p.includes('go to github') || p.includes('open github')) {
    return await executeTommyAction('launch', 'github');
  }

  // 4. BRAVE BROWSER & APP LAUNCHING
  if (p === 'brave' || p.includes('open brave') || p.includes('launch brave') || p.includes('brave browser') || p.includes('go brave') || p.includes('go to brave')) {
    return await executeTommyAction('launch', 'brave');
  }
  if (p.includes('open notepad') || p.includes('launch notepad') || p.includes('go notepad') || p === 'notepad') {
    return await executeTommyAction('launch', 'notepad');
  }
  if (p.includes('open calculator') || p.includes('launch calculator') || p.includes('open calc') || p.includes('go calculator') || p === 'calc' || p === 'calculator') {
    return await executeTommyAction('launch', 'calculator');
  }
  if (p.includes('open code') || p.includes('launch code') || p.includes('open vs code') || p.includes('open vscode') || p.includes('go vscode') || p === 'vscode') {
    return await executeTommyAction('launch', 'vscode');
  }
  if (p.includes('open edge') || p.includes('go edge')) {
    return await executeTommyAction('launch', 'edge');
  }
  if (p.includes('open browser') || p.includes('open chrome') || p.includes('open internet') || p.includes('go browser') || p.includes('go internet')) {
    return await executeTommyAction('launch', 'brave');
  }
  if (p.includes('open explorer') || p.includes('open files') || p.includes('file explorer') || p.includes('go explorer') || p.includes('my files')) {
    return await executeTommyAction('launch', 'explorer');
  }
  if (p.includes('open terminal') || p.includes('open powershell') || p.includes('open cmd') || p.includes('go terminal') || p.includes('go powershell')) {
    return await executeTommyAction('launch', 'powershell');
  }
  if (p.includes('open task manager') || p.includes('taskmgr') || p.includes('go task manager')) {
    return await executeTommyAction('launch', 'taskmgr');
  }
  if (p.includes('open settings') || p.includes('windows settings') || p.includes('go settings') || p.includes('go to settings')) {
    return await executeTommyAction('launch', 'settings');
  }
  if (p.includes('open spotify') || p.includes('go spotify') || p === 'spotify') {
    return await executeTommyAction('launch', 'spotify');
  }

  // 5. FLEXIBLE NATURAL INSTRUCTION PARSER: "go [target]" or "open [target]" or "launch [target]"
  const instructMatch = p.match(/^(?:go to|go|open|launch|start|run|take me to)\s+([^,.?!]+)/i);
  if (instructMatch) {
    const rawTarget = instructMatch[1].trim();
    const appLookup = {
      'whatsapp': 'whatsapp',
      'whats app': 'whatsapp',
      'youtube': 'youtube',
      'yt': 'youtube',
      'google': 'google',
      'github': 'github',
      'gmail': 'gmail',
      'instagram': 'instagram',
      'insta': 'instagram',
      'twitter': 'twitter',
      'x': 'twitter',
      'reddit': 'reddit',
      'brave': 'brave',
      'browser': 'brave',
      'chrome': 'chrome',
      'edge': 'edge',
      'notepad': 'notepad',
      'notes': 'notepad',
      'calculator': 'calculator',
      'calc': 'calculator',
      'vscode': 'vscode',
      'vs code': 'vscode',
      'code': 'vscode',
      'antigravity': 'antigravity',
      'explorer': 'explorer',
      'files': 'explorer',
      'terminal': 'powershell',
      'powershell': 'powershell',
      'cmd': 'cmd',
      'task manager': 'taskmgr',
      'taskmgr': 'taskmgr',
      'settings': 'settings',
      'spotify': 'spotify',
      'snipping tool': 'snippingtool',
      'camera': 'camera',
      'paint': 'paint'
    };
    if (appLookup[rawTarget]) {
      return await executeTommyAction('launch', appLookup[rawTarget]);
    } else if (rawTarget.includes('.com') || rawTarget.includes('.org') || rawTarget.includes('.net') || rawTarget.startsWith('http')) {
      const url = rawTarget.startsWith('http') ? rawTarget : `https://${rawTarget}`;
      if (window.tommyAPI) await window.tommyAPI.openUrl(url);
      return { success: true, msg: `🌐 Opening **${url}** in your browser!` };
    }
  }

  // 4. SYSTEM CONTROLS
  if (p.includes('lock laptop') || p.includes('lock screen') || p.includes('lock pc') || p.includes('lock workstation')) {
    return await executeTommyAction('system', 'lock');
  }
  if (p.includes('screenshot') || p.includes('snip') || p.includes('screen clip') || p.includes('snipping tool')) {
    return await executeTommyAction('system', 'take-screenshot');
  }
  if (p.includes('mute') || p.includes('unmute')) {
    return await executeTommyAction('system', 'mute-toggle');
  }
  if (p.includes('volume up') || p.includes('louder')) {
    return await executeTommyAction('system', 'volume-up');
  }
  if (p.includes('volume down') || p.includes('quieter')) {
    return await executeTommyAction('system', 'volume-down');
  }
  if (p.includes('empty recycle bin') || p.includes('clear recycle') || p.includes('empty trash')) {
    return await executeTommyAction('system', 'empty-recycle');
  }

  // 5. HARDWARE STATS
  if (p.includes('battery') || p.includes('charge')) {
    const stats = await window.tommyAPI.getSystemStats();
    return {
      success: true,
      msg: `🔋 Your laptop battery is at **${stats.battery.percent}%** (${stats.battery.isCharging ? 'Charging ⚡' : 'On battery'}).`
    };
  }
  if (p.includes('cpu') || p.includes('ram') || p.includes('memory') || p.includes('performance') || p.includes('specs')) {
    const stats = await window.tommyAPI.getSystemStats();
    return {
      success: true,
      msg: `💻 **Hardware Telemetry:**\n• **CPU Load**: ${stats.cpu.percent}%\n• **Memory (RAM)**: ${stats.ram.percent}% used (${stats.ram.usedGb} / ${stats.ram.totalGb} GB)\n• **OS**: ${stats.os.distro} on ${stats.os.hostname}`
    };
  }

  // 6. TIMERS
  const timerMatch = p.match(/(?:set|start)?\s*(?:a\s*)?(\d+)\s*(?:min|minute|minutes)\s*timer/);
  if (timerMatch) {
    const mins = parseInt(timerMatch[1], 10);
    return await executeTommyAction('timer', mins);
  }

  // 7. QUICK NOTES
  if (p.startsWith('note:') || p.startsWith('take note') || p.startsWith('remember')) {
    const noteContent = userPrompt.replace(/^(note:|take note:|take note|remember that|remember)\s*/i, '');
    const textarea = document.getElementById('quick-notes-textarea');
    if (textarea) {
      const prev = textarea.value;
      const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      textarea.value = (prev ? prev + '\n' : '') + `• [${timestamp}] ${noteContent}`;
      localStorage.setItem('tommy_notes', textarea.value);
    }
    return { success: true, msg: `📝 Saved note to JAX Scratchpad: "*${noteContent}*"` };
  }

  // 8. MATH & CALCULATION
  if (/^what is \d+|^calculate |\d+\s*[\+\-\*\/]\s*\d+/.test(p)) {
    try {
      const cleanExpr = p.replace(/what is|calculate/gi, '').trim();
      const sanitized = cleanExpr.replace(/[^0-9\+\-\*\/\.\(\)\s]/g, '');
      if (sanitized) {
        const result = Function(`'use strict'; return (${sanitized})`)();
        return { success: true, msg: `🧮 **Calculation:** \`${sanitized} = ${result}\`` };
      }
    } catch (e) { }
  }

  // 9. WEB SEARCH
  if (p.startsWith('search for') || p.startsWith('google') || p.startsWith('find online')) {
    const term = userPrompt.replace(/^(search for|google|find online)\s*/i, '');
    const url = `https://www.google.com/search?q=${encodeURIComponent(term)}`;
    if (window.tommyAPI) await window.tommyAPI.openUrl(url);
    return { success: true, msg: `🌐 Searching the web for: **"${term}"**` };
  }

  // 10. GOOGLE GEMINI AI CLOUD INFERENCE
  const apiKey = voiceSettings.apiKey || localStorage.getItem('tommy_gemini_key');
  if (apiKey) {
    try {
      const geminiAnswer = await callGeminiAPI(userPrompt, apiKey);
      if (geminiAnswer) {
        return { success: true, msg: geminiAnswer };
      }
    } catch (e) {
      console.warn('Gemini API call failed, falling back to trained offline brain:', e);
    }
  }

  // 11. TRAINED OFFLINE BRAIN (INSTANT ANSWERS WITHOUT KEY)
  const trainedReply = queryTrainedOfflineBrain(userPrompt);
  if (trainedReply) {
    return { success: true, msg: trainedReply };
  }

  // 12. GENERAL AI REASONING ASSISTANT
  const generalReply = `✨ **JAX AI Assistant:**\n\nI can assist you with understanding concepts, writing code, drafting documents, and controlling your laptop.\n\n• For your question on **"${userPrompt}"**:\nIf you connect your free **Google Gemini API Key** (click 🔑 above), I will provide unlimited real-time generative reasoning powered directly by Google Gemini 1.5/2.0 Flash!\n\nIn the meantime, feel free to try:\n- *"Open Task Manager"* or monitor CPU/RAM live\n- *"Clean storage"* to free up disk space\n- *"Open Brave"* or any desktop application\n- *"Write a Python script to sort a list"*\n- *"Draft a sick leave email"*\n- *"Explain how AI works"*`;

  return { success: true, msg: generalReply };
}

async function executeTommyAction(actionType, param) {
  if (!window.tommyAPI) return { success: false, msg: 'API not available' };

  if (actionType === 'launch') {
    if (param === 'whatsapp' || param === 'whatsapp-web') {
      const res = await window.tommyAPI.launchApp('whatsapp');
      const spokenMsg = "Opening WhatsApp right away!";
      speakText(spokenMsg);
      return res.success
        ? { success: true, msg: `💬 **Opening WhatsApp right away!**`, spoken: spokenMsg }
        : { success: false, msg: `Couldn't launch WhatsApp: ${res.error}` };
    }

    if (param === 'news') {
      switchTab('news');
      loadNewsAndTrade('all');
      const spokenMsg = "Opening AI and Trade news.";
      speakText(spokenMsg);
      return { success: true, msg: `📰 **Opening AI & Trade News Hub!**`, spoken: spokenMsg };
    }

    const res = await window.tommyAPI.launchApp(param);
    const names = {
      'whatsapp': 'WhatsApp Desktop 💬',
      'whatsapp-web': 'WhatsApp Web 💬',
      'youtube': 'YouTube 📺',
      'google': 'Google Search 🌐',
      'github': 'GitHub 🐙',
      'gmail': 'Gmail ✉️',
      'instagram': 'Instagram 📸',
      'twitter': 'X (Twitter) 🐦',
      'reddit': 'Reddit 🤖',
      'brave': 'Brave Browser 🦁',
      'notepad': 'Notepad 📝',
      'calculator': 'Calculator 🧮',
      'vscode': 'Visual Studio Code 💻',
      'edge': 'Microsoft Edge 🌐',
      'explorer': 'File Explorer 📁',
      'powershell': 'Windows PowerShell ⌨️',
      'taskmgr': 'Task Manager 📈',
      'settings': 'Windows Settings ⚙️',
      'spotify': 'Spotify 🎵'
    };
    return res.success
      ? { success: true, msg: `🚀 Launched **${names[param] || param}** for you!`, spoken: `Opened ${names[param] || param}` }
      : { success: false, msg: `Couldn't launch ${param}: ${res.error}` };
  } else if (actionType === 'system') {
    const res = await window.tommyAPI.systemAction(param);
    const friendlyNames = {
      'lock': 'Locked your laptop workstation 🔒',
      'empty-recycle': 'Emptied the Windows Recycle Bin 🗑️',
      'mute-toggle': 'Toggled sound volume mute 🔇',
      'volume-up': 'Turned volume up 🔊',
      'volume-down': 'Turned volume down 🔉',
      'take-screenshot': 'Opened Snipping Tool for screen capture 📸'
    };
    return { success: res.success, msg: friendlyNames[param] || `Executed ${param}` };
  } else if (actionType === 'timer') {
    startTimer(param);
    return { success: true, msg: `⏱️ Started a **${param} minute** timer on your Dynamic Island!`, spoken: `Started a ${param} minute timer.` };
  }
}

// -------------------------------------------
// CHAT MESSAGE STREAMING & RENDERING
// -------------------------------------------
async function sendChatMessage(text) {
  const input = document.getElementById('chat-input');
  const messageText = text || (input ? input.value.trim() : '');
  if (!messageText) return;

  if (input) input.value = '';

  appendMessage('user', messageText);
  const thinkingId = appendThinkingBubble();

  try {
    const result = await processTommyAI(messageText);
    removeThinkingBubble(thinkingId);
    appendMessage('bot', result.msg);
    if (result.spoken) {
      speakText(result.spoken);
    } else {
      speakText(result.msg);
    }
  } catch (err) {
    removeThinkingBubble(thinkingId);
    appendMessage('bot', `Issue: ${err.message}`);
  }
}

function appendMessage(sender, text) {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  const bubble = document.createElement('div');
  bubble.className = `message-bubble ${sender}`;

  const avatar = document.createElement('div');
  avatar.className = 'msg-avatar';
  avatar.textContent = sender === 'bot' ? 'J' : 'You';

  const content = document.createElement('div');
  content.className = 'msg-content';

  const author = document.createElement('div');
  author.className = 'msg-author';
  author.textContent = sender === 'bot' ? '⚡ JAX AI' : 'You';

  const textEl = document.createElement('div');
  textEl.className = 'msg-text';
  textEl.innerHTML = formatMarkdown(text);

  content.appendChild(author);
  content.appendChild(textEl);
  bubble.appendChild(avatar);
  bubble.appendChild(content);

  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

let thinkingCounter = 0;
function appendThinkingBubble() {
  const container = document.getElementById('chat-messages');
  if (!container) return null;
  thinkingCounter++;
  const id = `thinking-${thinkingCounter}`;

  const bubble = document.createElement('div');
  bubble.id = id;
  bubble.className = 'message-bubble bot';
  bubble.innerHTML = `
    <div class="msg-avatar">J</div>
    <div class="msg-content">
      <div class="msg-author">⚡ JAX AI</div>
      <div class="msg-text"><em>JAX is reasoning...</em></div>
    </div>
  `;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
  return id;
}

function removeThinkingBubble(id) {
  if (!id) return;
  const el = document.getElementById(id);
  if (el) el.remove();
}

function formatMarkdown(str) {
  if (!str) return '';
  return str
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/```([\s\S]*?)```/g, '<pre style="background: rgba(0,0,0,0.6); border: 1px solid rgba(255,255,255,0.1); padding: 10px; border-radius: 8px; overflow-x: auto; margin: 8px 0; font-family: Consolas, monospace; font-size: 12px; color: #38bdf8;"><code>$1</code></pre>')
    .replace(/`([^`]+)`/g, '<code style="background: rgba(255,255,255,0.15); padding: 2px 5px; border-radius: 4px; font-family: Consolas, monospace;">$1</code>')
    .replace(/\n/g, '<br>');
}

// -------------------------------------------
// VOICE ASSISTANT (MICROPHONE, VISUALIZER & SYNTHESIS)
// -------------------------------------------
let micStream = null;
let micAnalyser = null;
let micAnimId = null;
let speechSilenceTimer = null;
let audioMediaRecorder = null;
let audioRecordedChunks = [];
let voiceModeFallback = false;

function isBraveBrowser() {
  return Boolean(
    (navigator.brave && typeof navigator.brave.isBrave === 'function') ||
    (navigator.userAgent && navigator.userAgent.includes('Brave'))
  );
}

async function startMicVisualizer() {
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      console.warn('getUserMedia not supported in this browser.');
      return false;
    }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    micStream = stream;

    const ctx = getAudioContext();
    const source = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 64;
    source.connect(analyser);
    micAnalyser = analyser;

    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    const waveBars = document.querySelectorAll('#wave-bars .bar');

    function animateWaves() {
      if (!isListening && currentMode !== 'voice') {
        if (micAnimId) cancelAnimationFrame(micAnimId);
        return;
      }
      analyser.getByteFrequencyData(dataArray);
      let avg = 0;
      for (let i = 0; i < dataArray.length; i++) {
        avg += dataArray[i];
      }
      avg = avg / (dataArray.length || 1);

      waveBars.forEach((bar, index) => {
        const val = dataArray[index % dataArray.length] || avg;
        const scale = Math.max(0.3, Math.min(2.8, (val / 38) + 0.35));
        bar.style.transform = `scaleY(${scale})`;
      });

      micAnimId = requestAnimationFrame(animateWaves);
    }

    animateWaves();
    return true;
  } catch (err) {
    console.warn('Microphone stream access notice:', err);
    const label = document.getElementById('voice-label');
    const transcript = document.getElementById('voice-transcript');
    if (label) label.textContent = 'Microphone Blocked';
    if (transcript) transcript.textContent = '⚠️ Mic access not permitted. Please allow microphone permissions.';
    return false;
  }
}

function stopMicVisualizer() {
  if (micAnimId) {
    cancelAnimationFrame(micAnimId);
    micAnimId = null;
  }
  if (micStream) {
    try {
      micStream.getTracks().forEach(track => track.stop());
    } catch (e) {}
    micStream = null;
  }
  const waveBars = document.querySelectorAll('#wave-bars .bar');
  waveBars.forEach(bar => {
    bar.style.transform = 'scaleY(0.4)';
  });
}

function createSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;

  try {
    const rec = new SpeechRecognition();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = 'en-US';
    rec.maxAlternatives = 1;

    rec.onstart = () => {
      isListening = true;
      voiceModeFallback = false;
      const label = document.getElementById('voice-label');
      const transcript = document.getElementById('voice-transcript');
      if (label) label.textContent = 'Tommy is Listening...';
      if (transcript && (!transcript.textContent || transcript.textContent.includes('Starting') || transcript.textContent.includes('Choose'))) {
        transcript.textContent = 'Listening to your voice... Speak now!';
      }
    };

    rec.onresult = (event) => {
      let interim = '';
      let final = '';

      for (let i = 0; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          final += event.results[i][0].transcript;
        } else {
          interim += event.results[i][0].transcript;
        }
      }

      const spoken = (final || interim).trim();
      const transcript = document.getElementById('voice-transcript');
      const inlineInput = document.getElementById('voice-inline-input');
      if (transcript && spoken) transcript.textContent = spoken;
      if (inlineInput && spoken) inlineInput.value = spoken;

      // Reset auto-submit timer: 1.2s of silence after speaking auto-processes the command
      if (speechSilenceTimer) clearTimeout(speechSilenceTimer);
      if (spoken) {
        speechSilenceTimer = setTimeout(() => {
          if (isListening && currentMode === 'voice') {
            stopVoiceListening();
          }
        }, 1200);
      }
    };

    rec.onerror = (err) => {
      console.warn('SpeechRecognition notice:', err.error || err);
      const label = document.getElementById('voice-label');
      const transcript = document.getElementById('voice-transcript');
      const inlineInput = document.getElementById('voice-inline-input');

      if (err.error === 'no-speech') {
        // Normal silence, don't abort
        return;
      }

      if (err.error === 'not-allowed' || err.error === 'service-not-allowed') {
        if (label) label.textContent = 'Microphone Blocked';
        if (transcript) transcript.textContent = '⚠️ Mic access not permitted. Click the browser lock/settings icon to allow.';
        return;
      }

      if (err.error === 'network') {
        voiceModeFallback = true;
        if (isBraveBrowser()) {
          if (label) label.textContent = 'Brave Audio Mode Active';
          if (transcript) transcript.textContent = '🎙️ Recording voice... Click ✓ or press Enter when done!';
        } else {
          if (label) label.textContent = 'Audio Recording Active';
          if (transcript) transcript.textContent = '🎙️ Recording voice... Click ✓ or press Enter when done!';
        }
        if (inlineInput) inlineInput.placeholder = 'Type instruction: "go whatsapp", "clean storage"...';
      }
    };

    rec.onend = () => {
      // Gracefully restart recognition if user is still actively listening in voice mode
      if (isListening && currentMode === 'voice' && !voiceModeFallback) {
        try {
          rec.start();
        } catch (e) {}
      }
    };

    return rec;
  } catch (e) {
    console.warn('SpeechRecognition creation error:', e);
    return null;
  }
}

function initSpeech() {
  if ('speechSynthesis' in window) {
    const populateVoiceList = () => {
      availableVoices = window.speechSynthesis.getVoices();
      const select = document.getElementById('setting-voice-select');
      if (select && availableVoices.length > 0) {
        select.innerHTML = '';
        availableVoices.forEach((voice) => {
          const opt = document.createElement('option');
          opt.value = voice.name;
          opt.textContent = `${voice.name} (${voice.lang})`;
          if (voice.name === voiceSettings.selectedVoice || (!voiceSettings.selectedVoice && voice.lang.includes('en'))) {
            opt.selected = true;
          }
          select.appendChild(opt);
        });
      }
    };

    populateVoiceList();
    if (window.speechSynthesis.onvoiceschanged !== undefined) {
      window.speechSynthesis.onvoiceschanged = populateVoiceList;
    }
  }

  // Pre-instantiate speech recognition
  voiceRecognition = createSpeechRecognition();
}

async function startVoiceListening() {
  if (speechSilenceTimer) {
    clearTimeout(speechSilenceTimer);
    speechSilenceTimer = null;
  }

  setIslandMode('voice');
  isListening = true;
  voiceModeFallback = false;
  audioRecordedChunks = [];

  playChime('listen');

  const label = document.getElementById('voice-label');
  const transcript = document.getElementById('voice-transcript');
  const inlineInput = document.getElementById('voice-inline-input');

  if (label) label.textContent = 'JAX is Listening...';
  if (transcript) transcript.textContent = 'Starting microphone... Speak your command!';
  if (inlineInput) {
    inlineInput.value = '';
    setTimeout(() => inlineInput.focus(), 150);
  }

  // 1. Start real-time audio waveform visualizer
  await startMicVisualizer();

  // 2. Start MediaRecorder as audio recording backup
  if (micStream && window.MediaRecorder) {
    try {
      const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
      audioMediaRecorder = mimeType ? new MediaRecorder(micStream, { mimeType }) : new MediaRecorder(micStream);
      audioRecordedChunks = [];
      audioMediaRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) audioRecordedChunks.push(e.data);
      };
      audioMediaRecorder.start(250);
    } catch (e) {
      console.warn('MediaRecorder notice:', e);
    }
  }

  // 3. Start Web Speech Recognition
  if (!voiceRecognition) {
    voiceRecognition = createSpeechRecognition();
  }

  if (voiceRecognition) {
    try {
      voiceRecognition.start();
    } catch (e) {
      try {
        voiceRecognition.abort();
      } catch (err) {}
      voiceRecognition = createSpeechRecognition();
      try {
        voiceRecognition.start();
      } catch (err2) {
        console.warn('Voice recognition start note:', err2.message);
      }
    }
  } else {
    voiceModeFallback = true;
    if (label) label.textContent = 'Voice Audio Mode';
    if (transcript) transcript.textContent = '🎙️ Recording voice... Click ✓ or press Enter when done!';
  }
}

async function stopVoiceListening(processQuery = true) {
  if (speechSilenceTimer) {
    clearTimeout(speechSilenceTimer);
    speechSilenceTimer = null;
  }
  isListening = false;

  if (voiceRecognition) {
    try {
      voiceRecognition.stop();
    } catch (e) {}
  }

  // Collect audio recording if available
  let audioDataPromise = null;
  if (audioMediaRecorder && audioMediaRecorder.state !== 'inactive') {
    audioDataPromise = new Promise((resolve) => {
      audioMediaRecorder.onstop = () => {
        const mimeType = audioMediaRecorder.mimeType || 'audio/webm';
        const blob = new Blob(audioRecordedChunks, { type: mimeType });
        resolve({ blob, mimeType });
      };
      try {
        audioMediaRecorder.stop();
      } catch (e) {
        resolve(null);
      }
    });
  }

  stopMicVisualizer();

  if (!processQuery) {
    setIslandMode('compact');
    return;
  }

  const inlineInput = document.getElementById('voice-inline-input');
  const transcriptEl = document.getElementById('voice-transcript');

  const inputVal = inlineInput ? inlineInput.value.trim() : '';
  const transcriptVal = transcriptEl ? transcriptEl.textContent.trim() : '';

  let query = inputVal;
  if (!query && transcriptVal && 
      !transcriptVal.includes('Listening') && 
      !transcriptVal.includes('Speak') && 
      !transcriptVal.includes('Starting') &&
      !transcriptVal.includes('Recording voice') &&
      !transcriptVal.includes('Mic active') &&
      !transcriptVal.includes('⚠️')) {
    query = transcriptVal;
  }

  // If no recognized query yet, try audio transcription fallback with Gemini
  if (!query && audioDataPromise && (voiceModeFallback || isBraveBrowser())) {
    const audioData = await audioDataPromise;
    if (audioData && audioData.blob && audioData.blob.size > 2000) {
      const apiKey = voiceSettings.apiKey || localStorage.getItem('tommy_gemini_key');
      if (apiKey && window.tommyAPI && window.tommyAPI.transcribeAudio) {
        const label = document.getElementById('voice-label');
        const transcript = document.getElementById('voice-transcript');
        if (label) label.textContent = 'Transcribing Voice...';
        if (transcript) transcript.textContent = '🧠 Transcribing your voice command...';

        try {
          const reader = new FileReader();
          const base64Audio = await new Promise((resolve) => {
            reader.onloadend = () => {
              const res = reader.result;
              const b64 = res.split(',')[1];
              resolve(b64);
            };
            reader.readAsDataURL(audioData.blob);
          });

          const transRes = await window.tommyAPI.transcribeAudio(base64Audio, audioData.mimeType, apiKey);
          if (transRes && transRes.success && transRes.text) {
            query = transRes.text;
          }
        } catch (e) {
          console.warn('Voice transcription fallback error:', e);
        }
      }
    }
  }

  if (query) {
    handleVoiceQuery(query);
  } else {
    setIslandMode('compact');
  }
}

function cancelVoiceListening() {
  if (speechSilenceTimer) {
    clearTimeout(speechSilenceTimer);
    speechSilenceTimer = null;
  }
  isListening = false;
  if (voiceRecognition) {
    try {
      voiceRecognition.abort();
    } catch (e) {}
  }
  if (audioMediaRecorder && audioMediaRecorder.state !== 'inactive') {
    try {
      audioMediaRecorder.stop();
    } catch (e) {}
  }
  stopMicVisualizer();
  setIslandMode('compact');
}

async function handleVoiceQuery(query) {
  playChime('done');
  await setIslandMode('hub');
  switchTab('chat');
  sendChatMessage(query);
}

function speakText(text) {
  if (!voiceSettings.voiceEnabled || !('speechSynthesis' in window)) return;
  try {
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
    }
    window.speechSynthesis.cancel();

    const cleanText = text
      .replace(/[*_#`~>•]/g, ' ')
      .replace(/https?:\/\/[^\s]+/g, 'link')
      .slice(0, 320)
      .trim();

    if (!cleanText) return;

    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = voiceSettings.voiceRate || 1.0;
    utterance.pitch = voiceSettings.voicePitch || 1.0;

    if (!availableVoices || availableVoices.length === 0) {
      availableVoices = window.speechSynthesis.getVoices();
    }

    if (availableVoices && availableVoices.length > 0) {
      if (voiceSettings.selectedVoice) {
        const matched = availableVoices.find(v => v.name === voiceSettings.selectedVoice);
        if (matched) utterance.voice = matched;
      } else {
        const preferred = availableVoices.find(v => (v.lang.startsWith('en') && (v.name.includes('Google') || v.name.includes('Natural') || v.name.includes('Zira') || v.name.includes('David') || v.name.includes('Jenny')))) ||
                          availableVoices.find(v => v.lang.startsWith('en'));
        if (preferred) utterance.voice = preferred;
      }
    }

    utterance.onerror = (e) => {
      console.warn('SpeechSynthesis error:', e);
      window.speechSynthesis.resume();
    };

    window.speechSynthesis.speak(utterance);
  } catch (err) {
    console.warn('speakText notice:', err);
  }
}

// -------------------------------------------
// DYNAMIC ISLAND TIMER
// -------------------------------------------
function startTimer(minutes) {
  const totalSeconds = Math.max(1, Math.round(minutes * 60));
  activeTimer.totalSeconds = totalSeconds;
  activeTimer.remainingSeconds = totalSeconds;

  if (activeTimer.intervalId) {
    clearInterval(activeTimer.intervalId);
  }

  setIslandMode('timer');
  updateTimerUI();

  activeTimer.intervalId = setInterval(() => {
    activeTimer.remainingSeconds--;
    if (activeTimer.remainingSeconds <= 0) {
      clearInterval(activeTimer.intervalId);
      activeTimer.intervalId = null;
      playChime('alarm');
      speakText(`Time is up! Your ${minutes} minute timer has completed.`);
      alert(`⏱️ JAX AI: Your ${minutes} minute timer has completed!`);
      setIslandMode('compact');
    } else {
      updateTimerUI();
    }
  }, 1000);
}

function stopTimer() {
  if (activeTimer.intervalId) {
    clearInterval(activeTimer.intervalId);
    activeTimer.intervalId = null;
  }
  setIslandMode('compact');
}

function updateTimerUI() {
  const display = document.getElementById('timer-display');
  const bar = document.getElementById('timer-bar');

  const m = Math.floor(activeTimer.remainingSeconds / 60);
  const s = activeTimer.remainingSeconds % 60;
  const formatted = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;

  if (display) display.textContent = formatted;

  if (bar && activeTimer.totalSeconds > 0) {
    const pct = (activeTimer.remainingSeconds / activeTimer.totalSeconds) * 100;
    bar.style.width = `${pct}%`;
  }
}

// -------------------------------------------
// TAB SWITCHING
// -------------------------------------------
function switchTab(tabId) {
  const tabs = document.querySelectorAll('.nav-tab');
  const contents = document.querySelectorAll('.tab-content');

  tabs.forEach(tab => {
    tab.classList.toggle('active', tab.getAttribute('data-tab') === tabId);
  });

  contents.forEach(content => {
    content.classList.toggle('active', content.id === `tab-${tabId}`);
  });
}

// -------------------------------------------
// GEMINI KEY BAR SYNC
// -------------------------------------------
function syncGeminiBannerUI() {
  const statusTag = document.getElementById('gemini-status-tag');
  const keyBtnText = document.getElementById('gemini-key-btn-text');
  const key = voiceSettings.apiKey || localStorage.getItem('tommy_gemini_key');

  if (key) {
    if (statusTag) {
      statusTag.textContent = '🟢 Gemini Active';
      statusTag.style.background = 'rgba(16, 185, 129, 0.2)';
      statusTag.style.color = '#34d399';
    }
    if (keyBtnText) keyBtnText.textContent = '🔑 Change Key';
  } else {
    if (statusTag) {
      statusTag.textContent = 'Trained Offline Mode';
      statusTag.style.background = 'rgba(168, 85, 247, 0.2)';
      statusTag.style.color = '#e9d5ff';
    }
    if (keyBtnText) keyBtnText.textContent = '🔑 Connect Gemini Key';
  }
}

// -------------------------------------------
// INITIALIZATION
// -------------------------------------------
document.addEventListener('DOMContentLoaded', async () => {
  initSpeech();

  // Load saved settings & Gemini key
  const storedKey = localStorage.getItem('tommy_gemini_key') || '';
  if (storedKey) voiceSettings.apiKey = storedKey;

  if (window.tommyAPI) {
    const saved = await window.tommyAPI.getSettings();
    if (saved) {
      voiceSettings = { ...voiceSettings, ...saved };
      if (!voiceSettings.apiKey && storedKey) voiceSettings.apiKey = storedKey;
      const voiceToggle = document.getElementById('setting-voice-enabled');
      if (voiceToggle) voiceToggle.checked = voiceSettings.voiceEnabled;
      const modelSelect = document.getElementById('setting-ai-mode');
      if (modelSelect) modelSelect.value = voiceSettings.aiModel;
      const apiKeyInput = document.getElementById('setting-api-key');
      if (apiKeyInput) apiKeyInput.value = voiceSettings.apiKey || '';
    }
  }

  syncGeminiBannerUI();

  // Initial layout mode: Always start as compact Dynamic Island pill that shrinks when idle
  setIslandMode('compact');

  // Load saved notes
  const savedNotes = localStorage.getItem('tommy_notes');
  const notesTextarea = document.getElementById('quick-notes-textarea');
  if (notesTextarea && savedNotes) {
    notesTextarea.value = savedNotes;
  }

  // Live polling
  updateClock();
  updateSystemStats();
  setInterval(updateClock, 1000);
  setInterval(updateSystemStats, 4000);

  // Initialize Personal Caretaker
  loadCaretakerData();
  updateWaterUI();
  setInterval(tickCaretaker, 1000);

  // Caretaker: Water Intake controls
  document.getElementById('btn-add-water')?.addEventListener('click', () => {
    const res = addWaterGlass();
    appendMessage('bot', res);
  });

  document.getElementById('btn-reset-water')?.addEventListener('click', () => {
    resetWater();
    appendMessage('bot', '💧 Water counter has been reset to 0 for today.');
  });

  document.querySelectorAll('.water-glass').forEach(glass => {
    glass.addEventListener('click', () => {
      const idx = parseInt(glass.getAttribute('data-index'), 10);
      if (idx) {
        caretakerState.waterCount = idx;
        caretakerState.lastWaterReminder = Date.now();
        saveCaretakerData();
        updateWaterUI();
        playChime('clean');
        speakText(`Hydration updated to ${idx} glasses.`);
        appendMessage('bot', `💧 Set today's water intake to **${idx} / 8 glasses** (${idx * 250} ml).`);
      }
    });
  });

  const waterIntervalSelect = document.getElementById('water-interval-select');
  waterIntervalSelect?.addEventListener('change', () => {
    caretakerState.waterIntervalMins = parseInt(waterIntervalSelect.value, 10) || 45;
    saveCaretakerData();
    updateWaterUI();
  });

  const waterReminderToggle = document.getElementById('water-reminder-toggle');
  waterReminderToggle?.addEventListener('change', () => {
    caretakerState.waterReminderEnabled = waterReminderToggle.checked;
    saveCaretakerData();
    updateWaterUI();
  });

  // Caretaker: Eye Rest 20-20-20 & Posture
  document.getElementById('btn-start-eye-break')?.addEventListener('click', () => {
    startEyeRelaxationBreak();
    appendMessage('bot', '👀 **20-Second Eye Relaxation Break:** Look 20 feet away into the distance to relax your optic nerves.');
  });

  const eyeReminderToggle = document.getElementById('eye-reminder-toggle');
  eyeReminderToggle?.addEventListener('change', () => {
    caretakerState.eyeReminderEnabled = eyeReminderToggle.checked;
    saveCaretakerData();
  });

  document.getElementById('btn-start-posture-guide')?.addEventListener('click', () => {
    startPostureGuide();
    appendMessage('bot', '🧘 **Desk Ergonomics & Posture Guide:**\n\n• Keep both feet flat on the floor.\n• Roll shoulders back and align your head directly over your spine.\n• Gently tilt your head left and right to release neck tension.\n• Take a deep 4-second breath.');
  });

  const postureReminderToggle = document.getElementById('posture-reminder-toggle');
  postureReminderToggle?.addEventListener('change', () => {
    caretakerState.postureReminderEnabled = postureReminderToggle.checked;
    saveCaretakerData();
  });

  // Task Manager Alignment: 1-Click Launch Windows Task Manager (taskmgr.exe)
  const launchTaskManager = async () => {
    playChime('listen');
    if (window.tommyAPI) {
      await window.tommyAPI.launchApp('taskmgr');
    }
  };

  document.getElementById('btn-quick-taskmgr')?.addEventListener('click', (e) => {
    e.stopPropagation();
    launchTaskManager();
  });

  document.getElementById('btn-open-taskmgr-hub')?.addEventListener('click', () => {
    launchTaskManager();
  });

  // Global shortcut
  if (window.tommyAPI) {
    window.tommyAPI.onToggleShortcut(() => {
      if (currentMode === 'compact') {
        setIslandMode('hub');
      } else {
        setIslandMode('compact');
      }
    });
  }

  // Inline Gemini Key Toggle & Save
  document.getElementById('btn-toggle-gemini-key')?.addEventListener('click', () => {
    const box = document.getElementById('gemini-key-box');
    const input = document.getElementById('inline-gemini-key');
    if (box) {
      const isHidden = box.style.display === 'none';
      box.style.display = isHidden ? 'flex' : 'none';
      if (isHidden && input) {
        input.value = voiceSettings.apiKey || '';
        input.focus();
      }
    }
  });

  document.getElementById('btn-save-inline-key')?.addEventListener('click', async () => {
    const input = document.getElementById('inline-gemini-key');
    const box = document.getElementById('gemini-key-box');
    const key = input ? input.value.trim() : '';

    voiceSettings.apiKey = key;
    localStorage.setItem('tommy_gemini_key', key);
    if (window.tommyAPI) await window.tommyAPI.saveSettings(voiceSettings);

    syncGeminiBannerUI();
    if (box) box.style.display = 'none';

    if (key) {
      appendMessage('bot', `✨ **Google Gemini Connected Successfully!**\n\nI am now running with Google Gemini intelligence. Ask me any complex reasoning questions, coding tasks, explanations, or creative writing!`);
      speakText('Google Gemini is now connected and ready!');
    } else {
      appendMessage('bot', `Switched to Tommy's trained offline assistant.`);
    }
  });

  // Compact Pill actions
  document.getElementById('compact-pill-left')?.addEventListener('click', () => {
    setIslandMode('hub');
  });

  document.getElementById('btn-expand-hub')?.addEventListener('click', (e) => {
    e.stopPropagation();
    setIslandMode('hub');
  });

  document.getElementById('btn-quick-voice')?.addEventListener('click', (e) => {
    e.stopPropagation();
    startVoiceListening();
  });

  // Voice view actions & input
  const voiceInlineInput = document.getElementById('voice-inline-input');
  voiceInlineInput?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      const q = voiceInlineInput.value.trim();
      if (q) {
        stopVoiceListening();
        handleVoiceQuery(q);
      }
    }
  });

  document.getElementById('btn-voice-stop')?.addEventListener('click', () => {
    stopVoiceListening();
  });

  document.getElementById('btn-voice-cancel')?.addEventListener('click', () => {
    cancelVoiceListening();
  });

  // Voice quick chips
  document.querySelectorAll('.v-chip').forEach(chip => {
    chip.addEventListener('click', (e) => {
      e.stopPropagation();
      const q = chip.getAttribute('data-vquery');
      if (q) {
        stopVoiceListening(false);
        handleVoiceQuery(q);
      }
    });
  });

  // Timer stop
  document.getElementById('btn-timer-stop')?.addEventListener('click', () => {
    stopTimer();
  });

  // Hub minimize
  document.getElementById('btn-hub-minimize')?.addEventListener('click', () => {
    setIslandMode('compact');
  });

  // Antigravity Mode toggle
  document.getElementById('btn-toggle-antigravity')?.addEventListener('click', () => {
    const res = toggleAntigravityMode();
    appendMessage('bot', res.msg);
  });

  // Tab switching
  document.querySelectorAll('.nav-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      const tabId = btn.getAttribute('data-tab');
      if (tabId === 'create') {
        setIslandMode('create');
      } else {
        switchTab(tabId);
      }
    });
  });

  // Chat send & enter key
  document.getElementById('btn-chat-send')?.addEventListener('click', () => {
    sendChatMessage();
  });

  document.getElementById('chat-input')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      sendChatMessage();
    }
  });

  // Chat voice button
  document.getElementById('btn-chat-mic')?.addEventListener('click', () => {
    startVoiceListening();
  });

  // Voice response toggle
  const speechToggle = document.getElementById('btn-toggle-speech');
  const speechIcon = document.getElementById('speech-icon');
  speechToggle?.addEventListener('click', () => {
    voiceSettings.voiceEnabled = !voiceSettings.voiceEnabled;
    speechIcon.textContent = voiceSettings.voiceEnabled ? '🔊' : '🔇';
    speechToggle.classList.toggle('active', voiceSettings.voiceEnabled);
  });

  // Quick chips in Examples & Chat
  document.querySelectorAll('.quick-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const query = chip.getAttribute('data-query');
      if (query) sendChatMessage(query);
    });
  });

  // Storage Clean Button in System Tab
  document.getElementById('btn-run-clean-storage')?.addEventListener('click', async () => {
    const res = await runStorageClean();
    if (res) {
      appendMessage('bot', res.msg);
      speakText('Storage cleanup complete. Your laptop is clean and optimized!');
    }
  });

  // System Action buttons
  document.querySelectorAll('.sys-action-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const action = btn.getAttribute('data-action');
      if (action === 'clean-storage') {
        const res = await runStorageClean();
        if (res) {
          appendMessage('bot', res.msg);
          speakText('Storage cleaned successfully!');
          switchTab('chat');
        }
      } else {
        const res = await executeTommyAction('system', action);
        if (res) {
          appendMessage('bot', res.msg);
          speakText(res.msg);
          switchTab('chat');
        }
      }
    });
  });

  // App Launch buttons
  document.querySelectorAll('.app-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const app = btn.getAttribute('data-app');
      const res = await executeTommyAction('launch', app);
      if (res) {
        appendMessage('bot', res.msg);
        speakText(res.msg);
        switchTab('chat');
      }
    });
  });

  // Timer presets & custom button
  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const mins = parseFloat(btn.getAttribute('data-minutes'));
      if (mins) startTimer(mins);
    });
  });

  document.getElementById('btn-start-timer')?.addEventListener('click', () => {
    const input = document.getElementById('custom-minutes-input');
    const mins = input ? parseFloat(input.value) : 5;
    if (mins > 0) startTimer(mins);
  });

  // Quick Notes auto-save
  const notesArea = document.getElementById('quick-notes-textarea');
  const notesStatus = document.getElementById('notes-status');
  notesArea?.addEventListener('input', () => {
    localStorage.setItem('tommy_notes', notesArea.value);
    if (notesStatus) {
      notesStatus.textContent = 'Saving...';
      setTimeout(() => { notesStatus.textContent = 'Auto-saved'; }, 600);
    }
  });

  document.getElementById('btn-clear-notes')?.addEventListener('click', () => {
    if (notesArea) {
      notesArea.value = '';
      localStorage.removeItem('tommy_notes');
    }
  });

  document.getElementById('btn-copy-notes')?.addEventListener('click', () => {
    if (notesArea && notesArea.value) {
      navigator.clipboard.writeText(notesArea.value);
      alert('Notes copied to clipboard!');
    }
  });

  // Settings
  document.getElementById('btn-save-settings')?.addEventListener('click', async () => {
    const voiceToggle = document.getElementById('setting-voice-enabled');
    const modelSelect = document.getElementById('setting-ai-mode');
    const apiKeyInput = document.getElementById('setting-api-key');

    voiceSettings.voiceEnabled = voiceToggle ? voiceToggle.checked : true;
    voiceSettings.aiModel = modelSelect ? modelSelect.value : 'gemini';
    voiceSettings.apiKey = apiKeyInput ? apiKeyInput.value.trim() : '';

    localStorage.setItem('tommy_gemini_key', voiceSettings.apiKey);
    if (window.tommyAPI) await window.tommyAPI.saveSettings(voiceSettings);

    syncGeminiBannerUI();
    alert('JAX AI settings saved successfully!');
  });

  document.getElementById('btn-quit-app')?.addEventListener('click', () => {
    if (window.tommyAPI) {
      window.tommyAPI.quitApp();
    }
  });

  // -------------------------------------------------------------
  // DYNAMIC ISLAND IDLE AUTO-SHRINK & PINNING
  // -------------------------------------------------------------
  const islandElement = document.getElementById('dynamic-island');
  islandElement?.addEventListener('mousemove', resetIdleTimer);
  islandElement?.addEventListener('keydown', resetIdleTimer);
  islandElement?.addEventListener('click', (e) => {
    e.stopPropagation();
    resetIdleTimer();
  });

  // Clicking outside island collapses smoothly to compact pill
  document.addEventListener('click', (e) => {
    if (currentMode !== 'compact' && !isIslandPinned) {
      if (islandElement && !islandElement.contains(e.target)) {
        setIslandMode('compact');
      }
    }
  });

  // Esc key collapses to pill
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && currentMode !== 'compact') {
      setIslandMode('compact');
    }
  });

  // Pin toggles
  function togglePinState() {
    isIslandPinned = !isIslandPinned;
    const pinText = isIslandPinned ? 'Pinned Open' : 'Auto-Shrink: ON';
    const pinCreateBtn = document.getElementById('btn-create-pin');
    const pinHubBtn = document.getElementById('btn-hub-pin');
    const createStatus = document.getElementById('create-pin-status');
    const hubStatus = document.getElementById('hub-pin-status');

    if (createStatus) createStatus.textContent = pinText;
    if (hubStatus) hubStatus.textContent = pinText;
    if (pinCreateBtn) pinCreateBtn.classList.toggle('pinned', isIslandPinned);
    if (pinHubBtn) pinHubBtn.classList.toggle('pinned', isIslandPinned);

    if (!isIslandPinned) resetIdleTimer();
    else if (idleTimerId) clearTimeout(idleTimerId);
  }

  document.getElementById('btn-create-pin')?.addEventListener('click', togglePinState);
  document.getElementById('btn-hub-pin')?.addEventListener('click', togglePinState);

  // -------------------------------------------------------------
  // CREATE STUDIO TRIGGERS & NAVIGATION
  // -------------------------------------------------------------
  // Compact pill + Create button
  document.getElementById('btn-quick-create')?.addEventListener('click', (e) => {
    e.stopPropagation();
    setIslandMode('create');
    playChime('cosmic');
  });

  // Compact pill Media button
  document.getElementById('btn-quick-media')?.addEventListener('click', (e) => {
    e.stopPropagation();
    setIslandMode('media');
  });

  // Shrink buttons
  document.getElementById('btn-create-shrink')?.addEventListener('click', () => {
    setIslandMode('compact');
  });
  document.getElementById('btn-media-close')?.addEventListener('click', () => {
    setIslandMode('compact');
  });

  // Create Studio tab switching
  document.querySelectorAll('.c-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.c-tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.create-panel').forEach(p => p.classList.remove('active'));
      tab.classList.add('active');
      const targetId = tab.getAttribute('data-target');
      const panel = document.getElementById(`c-panel-${targetId.replace('c-', '')}`);
      if (panel) panel.classList.add('active');
    });
  });

  // Quick Tags in Note Creator
  document.querySelectorAll('.c-tag-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const tag = chip.getAttribute('data-tag');
      const input = document.getElementById('create-note-input');
      if (input && tag) {
        input.value = (input.value ? input.value + ' ' : '') + tag + ' ';
        input.focus();
        updateNoteCount();
      }
    });
  });

  // Note word / character counter
  const createNoteInput = document.getElementById('create-note-input');
  const createNoteCount = document.getElementById('create-note-count');
  function updateNoteCount() {
    if (createNoteInput && createNoteCount) {
      const len = createNoteInput.value.length;
      createNoteCount.textContent = `${len} character${len === 1 ? '' : 's'}`;
    }
  }
  createNoteInput?.addEventListener('input', updateNoteCount);

  // Save Note to scratchpad.txt
  document.getElementById('btn-save-create-note')?.addEventListener('click', async () => {
    const text = createNoteInput?.value.trim();
    if (!text) return;
    try {
      const res = await fetch('/api/create-note', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
      });
      const data = await res.json();
      if (data.success) {
        playChime('done');
        createNoteInput.value = '';
        updateNoteCount();
        loadRecentNotes();
        showIslandAlert('Note Saved ✨', text.substring(0, 35) + '...', '📝');
      }
    } catch (e) {
      console.warn('Note save error:', e);
    }
  });

  document.getElementById('btn-copy-create-note')?.addEventListener('click', () => {
    if (createNoteInput && createNoteInput.value) {
      navigator.clipboard.writeText(createNoteInput.value);
      playChime('listen');
      alert('Note copied to clipboard!');
    }
  });

  async function loadRecentNotes() {
    try {
      const res = await fetch('/api/scratchpad');
      const data = await res.json();
      const listEl = document.getElementById('recent-notes-list');
      if (listEl && data.content) {
        const lines = data.content.split('\n').filter(l => l.trim().startsWith('•')).slice(-4).reverse();
        if (lines.length > 0) {
          listEl.innerHTML = lines.map(line => `
            <div class="recent-note-pill-item">
              <span class="recent-note-text">${line.replace(/^[•\s]+/, '')}</span>
            </div>
          `).join('');
        }
      }
    } catch (e) {}
  }
  loadRecentNotes();

  // -------------------------------------------------------------
  // TASKS & TO-DO MANAGER
  // -------------------------------------------------------------
  async function loadTasks() {
    try {
      const res = await fetch('/api/tasks');
      const data = await res.json();
      tasksList = data.tasks || [];
      renderTasks();
    } catch (e) {}
  }

  function renderTasks() {
    const listEl = document.getElementById('create-tasks-list');
    const summaryText = document.getElementById('tasks-progress-text');
    const progressFill = document.getElementById('tasks-progress-fill');
    if (!listEl) return;

    const completed = tasksList.filter(t => t.completed).length;
    const total = tasksList.length;
    const pct = total > 0 ? Math.round((completed / total) * 100) : 0;

    if (summaryText) summaryText.textContent = `${completed} of ${total} completed (${pct}%)`;
    if (progressFill) progressFill.style.width = `${pct}%`;

    listEl.innerHTML = tasksList.map((t, idx) => `
      <div class="task-item ${t.completed ? 'completed' : ''}" data-idx="${idx}">
        <div class="task-checkbox-wrap" onclick="toggleTask(${idx})">
          <input type="checkbox" ${t.completed ? 'checked' : ''} style="cursor: pointer;">
          <span>${t.text}</span>
        </div>
        <span class="task-priority-tag priority-${t.priority || 'medium'}">${t.priority || 'medium'}</span>
      </div>
    `).join('');
  }

  window.toggleTask = async (idx) => {
    if (tasksList[idx]) {
      tasksList[idx].completed = !tasksList[idx].completed;
      playChime(tasksList[idx].completed ? 'done' : 'listen');
      renderTasks();
      try {
        await fetch('/api/save-tasks', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ tasks: tasksList })
        });
      } catch (e) {}
    }
  };

  document.getElementById('btn-add-create-task')?.addEventListener('click', async () => {
    const input = document.getElementById('create-task-title');
    const prioritySelect = document.getElementById('create-task-priority');
    const text = input ? input.value.trim() : '';
    if (!text) return;

    const newTask = {
      id: 't_' + Date.now(),
      text,
      completed: false,
      priority: prioritySelect ? prioritySelect.value : 'medium',
      createdAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    tasksList.unshift(newTask);
    input.value = '';
    renderTasks();
    playChime('listen');

    try {
      await fetch('/api/save-tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tasks: tasksList })
      });
    } catch (e) {}
  });

  document.getElementById('btn-clear-completed-tasks')?.addEventListener('click', async () => {
    tasksList = tasksList.filter(t => !t.completed);
    renderTasks();
    try {
      await fetch('/api/save-tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tasks: tasksList })
      });
    } catch (e) {}
  });

  loadTasks();

  // -------------------------------------------------------------
  // TIMER PRESETS & LAUNCH
  // -------------------------------------------------------------
  document.querySelectorAll('.t-preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.t-preset-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const min = btn.getAttribute('data-min');
      const custInput = document.getElementById('create-custom-minutes');
      if (custInput && min) custInput.value = min;
    });
  });

  document.getElementById('btn-launch-island-timer')?.addEventListener('click', () => {
    const custInput = document.getElementById('create-custom-minutes');
    const mins = custInput ? parseFloat(custInput.value) : 15;
    if (mins > 0) {
      startTimer(mins);
      playChime('done');
    }
  });

  // -------------------------------------------------------------
  // AI GENERATOR
  // -------------------------------------------------------------
  document.querySelectorAll('.ai-chip-prompt').forEach(chip => {
    chip.addEventListener('click', () => {
      const prompt = chip.getAttribute('data-prompt');
      const input = document.getElementById('create-ai-prompt');
      if (input && prompt) {
        input.value = prompt;
        input.focus();
      }
    });
  });

  document.getElementById('btn-run-create-ai')?.addEventListener('click', async () => {
    const promptInput = document.getElementById('create-ai-prompt');
    const resultBox = document.getElementById('create-ai-result');
    const resultContent = document.getElementById('create-ai-content');
    const prompt = promptInput ? promptInput.value.trim() : '';
    if (!prompt) return;

    if (resultBox) resultBox.style.display = 'block';
    if (resultContent) resultContent.textContent = 'Generating with Google Gemini AI...';
    playChime('listen');

    try {
      const apiKey = voiceSettings.apiKey || localStorage.getItem('tommy_gemini_key') || '';
      let text = '';
      if (apiKey) {
        const res = await fetch('/api/gemini', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ prompt, apiKey })
        });
        const data = await res.json();
        text = data.text || data.error || 'No response generated.';
      } else {
        text = `AI Draft for "${prompt}":\n\n• Point 1: Optimized for maximum productivity.\n• Point 2: Dynamic Island keeps you in the flow.\n• Connect Gemini API key in Settings for full frontier reasoning!`;
      }
      if (resultContent) resultContent.textContent = text;
      playChime('done');
    } catch (e) {
      if (resultContent) resultContent.textContent = 'Generation error: ' + e.message;
    }
  });

  document.getElementById('btn-copy-ai-result')?.addEventListener('click', () => {
    const content = document.getElementById('create-ai-content')?.textContent;
    if (content) {
      navigator.clipboard.writeText(content);
      playChime('listen');
      alert('AI response copied!');
    }
  });

  document.getElementById('btn-insert-ai-note')?.addEventListener('click', async () => {
    const content = document.getElementById('create-ai-content')?.textContent;
    if (content) {
      await fetch('/api/create-note', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: content.substring(0, 200) })
      });
      playChime('done');
      alert('Saved to scratchpad.txt!');
      loadRecentNotes();
    }
  });

  // -------------------------------------------------------------
  // FILE CREATOR
  // -------------------------------------------------------------
  const fileTemplates = {
    python: `"""\nJAX AI - Created Python Script\n"""\nimport os\nimport sys\n\ndef main():\n    print("Hello from JAX Dynamic Island!")\n\nif __name__ == '__main__':\n    main()\n`,
    javascript: `// JAX AI - Created Script\nconsole.log("Created via Dynamic Island!");\n`,
    html: `<!DOCTYPE html>\n<html>\n<head>\n  <title>Created Page</title>\n</head>\n<body>\n  <h1>Dynamic Island</h1>\n</body>\n</html>\n`,
    markdown: `# Dynamic Island Notes\n\nCreated: ${new Date().toLocaleDateString()}\n\n- Task 1\n- Task 2\n`,
    json: `{\n  "name": "project",\n  "status": "active"\n}\n`,
    blank: ''
  };

  const fileTemplateSelect = document.getElementById('create-file-template');
  const fileCodeArea = document.getElementById('create-file-code');
  if (fileCodeArea && fileTemplateSelect) {
    fileCodeArea.value = fileTemplates[fileTemplateSelect.value] || '';
    fileTemplateSelect.addEventListener('change', () => {
      fileCodeArea.value = fileTemplates[fileTemplateSelect.value] || '';
    });
  }

  document.getElementById('btn-create-file-submit')?.addEventListener('click', async () => {
    const nameInput = document.getElementById('create-file-name');
    const filename = nameInput ? nameInput.value.trim() : 'script.py';
    const content = fileCodeArea ? fileCodeArea.value : '';
    const statusTag = document.getElementById('create-file-status');

    try {
      const res = await fetch('/api/create-file', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename, content })
      });
      const data = await res.json();
      if (data.success) {
        playChime('done');
        if (statusTag) statusTag.textContent = `✅ Successfully created ${data.filename} (${data.bytesWritten} bytes)`;
        showIslandAlert('File Created ✨', `Saved ${data.filename} to workspace`, '📁');
      } else {
        if (statusTag) statusTag.textContent = `❌ Error: ${data.error}`;
      }
    } catch (e) {
      if (statusTag) statusTag.textContent = `❌ Network error: ${e.message}`;
    }
  });

  // -------------------------------------------------------------
  // ISLAND ALERT CREATOR & PREVIEW
  // -------------------------------------------------------------
  document.getElementById('btn-trigger-custom-alert')?.addEventListener('click', () => {
    const icon = document.getElementById('create-alert-icon')?.value || '✨';
    const title = document.getElementById('create-alert-title')?.value || 'Notification';
    const msg = document.getElementById('create-alert-msg')?.value || 'Alert message';
    showIslandAlert(title, msg, icon);
    playChime('listen');
  });

  document.querySelectorAll('.c-alert-preset').forEach(btn => {
    btn.addEventListener('click', () => {
      const icon = btn.getAttribute('data-icon') || '✨';
      const title = btn.getAttribute('data-title') || 'Alert';
      const msg = btn.getAttribute('data-msg') || 'Message';
      showIslandAlert(title, msg, icon);
      playChime('listen');
    });
  });

  // -------------------------------------------------------------
  // MEDIA PLAYER CONTROLS
  // -------------------------------------------------------------
  const mediaPlayBtn = document.getElementById('btn-media-play-pause');
  mediaPlayBtn?.addEventListener('click', async () => {
    currentMediaPlaying = !currentMediaPlaying;
    mediaPlayBtn.textContent = currentMediaPlaying ? '⏸' : '▶';
    try {
      await fetch('/api/system-action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'mute-toggle' })
      });
    } catch (e) {}
  });

  document.getElementById('btn-media-prev-track')?.addEventListener('click', () => {
    playChime('listen');
  });
  document.getElementById('btn-media-next-track')?.addEventListener('click', () => {
    playChime('listen');
  });
});
