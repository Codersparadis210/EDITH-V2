# E.D.I.T.H. — Even Dead I'm The Hero
### Tactical AI Assistant | Voice + Terminal + Liquid Glass HUD

> *"Running on a Zephyrus G16. Not bad. Still not Stark's arc reactor, but I'll manage."*

---

## What She Does

EDITH is a local AI assistant with:
- **Always-on voice recognition** — say "EDITH [command]" anytime, no push-to-talk
- **Liquid glass web HUD** — opens automatically in your browser with real-time system stats
- **Rich terminal interface** — tactical HUD in your console
- **Full filesystem access** — reads, writes, creates, deletes files
- **Auto-context scanning** — she reads your project the moment you summon her
- **Code generation + execution** — say "build a program that..." and it appears in VS Code
- **Dual LLM backend** — Ollama (local) or Groq (fast cloud), auto-selected

---

## Project Structure

```
D:\E.D.I.T.H\
├── edith.py              ← Main launcher (run this)
├── personality.py        ← Roast engine + personality filter
├── llm_engine.py         ← Ollama + Groq LLM backends
├── voice_engine.py       ← Always-on mic listener + TTS
├── filesystem_ops.py     ← File R/W + code execution
├── auto_context.py       ← Project directory scanner
├── .env                  ← Your config (API keys, model choice)
├── .env.template         ← Config template
├── requirements.txt      ← Python dependencies
├── setup.bat             ← One-click Windows setup
├── edith.bat             ← Global launcher (auto-created by setup)
└── gui/
    ├── app.py            ← Flask + Socket.IO server
    └── templates/
        └── hud.html      ← Liquid glass UI
```

---

## Step-by-Step Setup Guide

### Prerequisites
- **Windows 10/11** (ASUS Zephyrus G16 or any Windows machine)
- **Python 3.10+** — download from [python.org](https://python.org)
  - ✅ During install, check **"Add Python to PATH"**
- **VS Code** — download from [code.visualstudio.com](https://code.visualstudio.com)
- **Git** (optional) — for cloning

---

### Step 1 — Copy EDITH to your USB Drive

Put all files into:
```
D:\E.D.I.T.H\
```
Make sure `edith.py`, `setup.bat`, `requirements.txt`, and the `gui/` folder are all there.

---

### Step 2 — Run Setup (ONE TIME ONLY)

Open **Command Prompt as Administrator** and run:
```batch
D:
cd D:\E.D.I.T.H
setup.bat
```

This will:
- Install all Python packages
- Create the `.env` config file
- Add `D:\E.D.I.T.H` to your PATH so `edith` works from anywhere
- Create the global `edith` command

**Restart your terminal after setup.**

---

### Step 3 — Configure Your LLM Backend

Edit `D:\E.D.I.T.H\.env` in Notepad or VS Code.

#### Option A: Ollama (Local AI — Private, No API Key Needed) ✅ RECOMMENDED

1. Download Ollama: [ollama.com](https://ollama.com)
2. Install it (it runs as a background service)
3. Open a terminal and pull a model:
   ```bash
   ollama pull llama3
   # or for smaller/faster:
   ollama pull mistral
   # or for coding:
   ollama pull codellama
   ```
4. Make sure Ollama is running:
   ```bash
   ollama serve
   ```
5. In `.env`, set:
   ```
   EDITH_BACKEND=ollama
   OLLAMA_MODEL=llama3
   ```

#### Option B: Groq (Cloud — Ultra-Fast, Free Tier Available) ⚡

1. Go to [console.groq.com](https://console.groq.com) and create a free account
2. Generate an API key
3. In `.env`, set:
   ```
   EDITH_BACKEND=groq
   GROQ_API_KEY=gsk_your_key_here
   GROQ_MODEL=llama3-70b-8192
   ```

#### Option C: Auto (Tries Ollama first, Groq as fallback)
```
EDITH_BACKEND=auto
```

---

### Step 4 — Fix PyAudio (if voice didn't install)

PyAudio is finicky on Windows. If setup.bat reported it failed:

**Method 1 (easiest):**
```bash
pip install pipwin
pipwin install pyaudio
```

**Method 2 (manual wheel):**
1. Go to: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
2. Download the `.whl` for your Python version (e.g., `PyAudio‑0.2.14‑cp311‑cp311‑win_amd64.whl`)
3. Run: `pip install PyAudio-0.2.14-cp311-cp311-win_amd64.whl`

---

### Step 5 — Summon EDITH

Open any terminal (CMD, PowerShell, Windows Terminal, VS Code terminal).

Navigate to your project:
```bash
cd C:\Users\YourName\Projects\my-cool-project
```

Summon her:
```bash
edith
```

She will:
1. Auto-scan your directory
2. Open the liquid glass HUD at **http://localhost:5000** in your browser
3. Start the always-on voice listener
4. Present the terminal HUD for commands

---

## Library & Module Reference

### Complete Install List

```bash
pip install rich psutil flask flask-socketio flask-cors eventlet
pip install SpeechRecognition pyaudio edge-tts pyttsx3
pip install requests python-dotenv colorama watchdog
pip install groq ollama
```

| Library | Purpose |
|---------|---------|
| `rich` | Terminal HUD — boxes, colors, spinners, file trees |
| `psutil` | CPU, RAM, disk stats for the HUD |
| `flask` | Web server for liquid glass GUI |
| `flask-socketio` | Real-time updates between terminal and browser |
| `flask-cors` | Cross-origin for web GUI |
| `eventlet` | Async server for Socket.IO |
| `SpeechRecognition` | Converts microphone audio to text |
| `pyaudio` | Microphone access (required by SpeechRecognition) |
| `edge-tts` | Microsoft neural TTS — EDITH's voice |
| `pyttsx3` | Offline TTS fallback |
| `requests` | HTTP calls to Ollama API |
| `groq` | Groq SDK for fast cloud inference |
| `ollama` | Ollama Python SDK |
| `python-dotenv` | Loads `.env` config file |
| `watchdog` | Optional: watch for file changes |
| `colorama` | Windows color support for terminal |

---

## Voice Commands

Say **"EDITH"** first, then your command:

| Say | What happens |
|-----|-------------|
| `"EDITH build a web scraper"` | Generates code, saves file, opens VS Code |
| `"EDITH what am I working on"` | Describes your current project |
| `"EDITH run main.py"` | Executes the file |
| `"EDITH list the files"` | Shows directory contents |
| `"EDITH open VS Code"` | Opens VS Code in current dir |
| `"EDITH explain this code"` | Asks about your project's code |

---

## Terminal Commands

```
edith> build a flask API that does [X]   → Generates + opens in VS Code
edith> run main.py                        → Executes Python file
edith> scan                               → Re-scan current directory
edith> stats                              → Live CPU/RAM/disk
edith> open vscode                        → Opens VS Code
edith> help                               → Command list
edith> exit                               → Shuts her down
edith> [any question]                     → Asks the LLM
```

---

## Troubleshooting

### "edith is not recognized as a command"
→ Restart your terminal after running `setup.bat`
→ Or manually run: `python D:\E.D.I.T.H\edith.py`

### "No backend available"
→ Start Ollama: run `ollama serve` in a separate terminal
→ Or set GROQ_API_KEY in your `.env` file

### Voice not working
→ Check PyAudio install (see Step 4)
→ Check your microphone is set as default in Windows Sound settings
→ Try `pip install pyaudio` directly

### Web GUI not opening
→ Check port 5000 isn't blocked: `netstat -an | findstr 5000`
→ Try opening manually: http://localhost:5000

### EDITH sounds robotic
→ Edge-TTS requires internet connection for neural voice
→ Offline fallback (pyttsx3) is robotic by nature

---

## Performance Tips for Zephyrus G16

- Set Windows power plan to **Performance** or **Turbo** (ASUS Armory Crate)
- For Ollama: enable GPU acceleration — it uses your RTX GPU by default
- Recommended local models by speed:
  - ⚡ Fastest: `mistral` (7B)
  - ⚖️ Balanced: `llama3` (8B)  
  - 🧠 Smartest local: `llama3:70b` (needs 40GB+ RAM — use Groq instead)
  - 💻 Best for code: `codellama:7b` or `deepseek-coder`

---

*E.D.I.T.H. — She didn't ask to be built. But here she is. And she's better than you.*
