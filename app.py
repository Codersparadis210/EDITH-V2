"""
E.D.I.T.H. Web GUI Server
Liquid glass hacker HUD served via Flask + Socket.IO
Opens automatically in your browser.
"""

import os
import json
import threading
import psutil
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS

# Import EDITH modules
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import personality
import llm_engine
import auto_context
import filesystem_ops

# ── App Setup ─────────────────────────────────────────────────────────────────

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = "edith-tactical-hud-v1"
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# Conversation history for multi-turn context
conversation_history = []
MAX_HISTORY = 20

# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("hud.html")


@app.route("/api/context")
def get_context():
    """Return auto-scanned project context."""
    scan = auto_context.scan_directory(os.getcwd())
    return jsonify(scan)


@app.route("/api/backend")
def get_backend():
    return jsonify({"backend": llm_engine.get_active_backend()})


# ── Socket.IO Events ──────────────────────────────────────────────────────────

@socketio.on("connect")
def on_connect():
    greeting = personality.get_greeting()
    scan = auto_context.scan_directory(os.getcwd())
    
    emit("edith_message", {
        "text": greeting,
        "type": "system",
        "timestamp": datetime.now().strftime("%H:%M:%S")
    })
    emit("context_update", {
        "files": scan["files"],
        "project_type": scan["project_type"],
        "root": scan["root"]
    })


@socketio.on("user_message")
def on_user_message(data):
    """Handle a user message from the HUD chat."""
    user_text = data.get("text", "").strip()
    if not user_text:
        return

    # Emit "thinking" state
    emit("edith_thinking", {"text": personality.get_thinking()})

    # Build context
    scan = auto_context.scan_directory(os.getcwd())
    ctx_prompt = auto_context.build_context_prompt(scan)

    # Detect special commands
    result = handle_command(user_text, ctx_prompt)
    
    emit("edith_message", {
        "text": result,
        "type": "response",
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "backend": llm_engine.get_active_backend()
    })

    # Update file tree after potential changes
    scan2 = auto_context.scan_directory(os.getcwd())
    emit("context_update", {
        "files": scan2["files"],
        "project_type": scan2["project_type"],
        "root": scan2["root"]
    })


@socketio.on("voice_transcript")
def on_voice_transcript(data):
    """Handle voice command forwarded from the terminal."""
    on_user_message(data)


# ── System Stats Broadcaster ──────────────────────────────────────────────────

def broadcast_stats():
    """Push live system stats to all connected clients every 2 seconds."""
    while True:
        try:
            cpu = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            
            # Try to get GPU temp (ASUS Zephyrus / NVIDIA)
            gpu_info = _get_gpu_info()

            stats = {
                "cpu_percent": cpu,
                "ram_used_gb": round(ram.used / 1e9, 1),
                "ram_total_gb": round(ram.total / 1e9, 1),
                "ram_percent": ram.percent,
                "gpu": gpu_info,
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            }
            socketio.emit("stats_update", stats)
        except Exception:
            pass
        time.sleep(2)


def _get_gpu_info() -> dict:
    """Try to get NVIDIA GPU stats via nvidia-smi."""
    try:
        import subprocess
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split(", ")
            return {
                "util": int(parts[0]),
                "temp": int(parts[1]),
                "mem_used": int(parts[2]),
                "mem_total": int(parts[3]),
            }
    except Exception:
        pass
    return {"util": 0, "temp": 0, "mem_used": 0, "mem_total": 0}


# ── Command Handler ───────────────────────────────────────────────────────────

def handle_command(text: str, context_prompt: str) -> str:
    """
    Route user commands to appropriate handlers before querying LLM.
    Returns EDITH's response string.
    """
    text_lower = text.lower()

    # ── Build/Create program command ──────────────────────────────────────
    if any(text_lower.startswith(p) for p in ["build a", "create a", "make a", "write a"]):
        # Let LLM generate the code, then save + open it
        prompt = f"""{context_prompt}

The user said: "{text}"

Respond with ONLY the complete, working code. No explanations.
Wrap the code in a code block with the language specified.
After the code block, add one line: FILENAME: <suggested_filename>
"""
        response, backend = llm_engine.query(prompt, conversation_history[-6:])
        
        # Extract code and filename
        import re
        code_match = re.search(r"```(\w+)?\n(.*?)```", response, re.DOTALL)
        filename_match = re.search(r"FILENAME:\s*(.+)", response)
        
        if code_match:
            lang = code_match.group(1) or "python"
            code = code_match.group(2).strip()
            filename = filename_match.group(1).strip() if filename_match else "edith_output.py"
            
            build_result = filesystem_ops.build_and_open(filename, code, lang)
            
            if build_result["success"]:
                roast = personality.inject_personality(
                    f"Created `{filename}` and opened it in VS Code. The code is better than anything you'd write.",
                    "code"
                )
                return roast
            else:
                return personality.get_error(build_result.get("error", ""))

    # ── File operations ───────────────────────────────────────────────────
    elif "list files" in text_lower or "what files" in text_lower:
        result = filesystem_ops.list_directory()
        if result["success"]:
            items = "\n".join(f"  {'📁' if i['type']=='dir' else '📄'} {i['name']}" for i in result["items"])
            return personality.inject_personality(
                f"Current directory: {result['path']}\n\n{items}", "file"
            )
        return personality.get_error(result.get("error", ""))

    elif "delete file" in text_lower or "remove file" in text_lower:
        # Extract filename
        import re
        match = re.search(r"(?:delete|remove) (?:file )?['\"]?([^\s'"]+)['\"]?", text_lower)
        if match:
            filename = match.group(1)
            result = filesystem_ops.delete_file(filename)
            if result["success"]:
                return personality.inject_personality(f"Deleted `{filename}`. Gone. Like your coding confidence.", "file")
            return personality.get_error(result.get("error", ""))

    # ── Run code commands ─────────────────────────────────────────────────
    elif text_lower.startswith("run "):
        import re
        filename = text[4:].strip().strip("'\"")
        if filename.endswith(".py"):
            read_result = filesystem_ops.read_file(filename)
            if read_result["success"]:
                exec_result = filesystem_ops.run_python(read_result["content"])
                output = exec_result.get("stdout", "") or exec_result.get("error", "No output")
                return personality.inject_personality(f"Executed `{filename}`:\n\n```\n{output[:800]}\n```", "code")
        result = filesystem_ops.run_shell(f"python {filename}")
        return personality.inject_personality(result.get("stdout", result.get("stderr", "Nothing happened.")), "code")

    # ── Open in VS Code ───────────────────────────────────────────────────
    elif "open" in text_lower and ("vscode" in text_lower or "code" in text_lower):
        filesystem_ops.open_vscode()
        return personality.inject_personality("Opened VS Code. Try not to write anything embarrassing.", "task")

    # ── Scan/context ──────────────────────────────────────────────────────
    elif "scan" in text_lower or "what am i working on" in text_lower:
        scan = auto_context.scan_directory()
        return personality.inject_personality(
            f"Project type: {scan['project_type']}\n"
            f"Root: {scan['root']}\n"
            f"Files: {len(scan['files'])} items detected\n\n"
            + ("\n".join(scan["files"][:15])),
            "file"
        )

    # ── Default: LLM query ────────────────────────────────────────────────
    else:
        full_prompt = f"""{context_prompt}

User command: {text}"""
        
        response, backend = llm_engine.query(full_prompt, conversation_history[-8:])
        
        # Add to history
        conversation_history.append({"role": "user", "content": text})
        conversation_history.append({"role": "assistant", "content": response})
        if len(conversation_history) > MAX_HISTORY * 2:
            conversation_history.pop(0)
            conversation_history.pop(0)
        
        return personality.inject_personality(response, "task")


# ── Launch ────────────────────────────────────────────────────────────────────

def launch(port: int = 5000, open_browser: bool = True):
    """Start the EDITH web GUI server."""
    # Start stats broadcaster
    stats_thread = threading.Thread(target=broadcast_stats, daemon=True)
    stats_thread.start()

    if open_browser:
        def _open():
            time.sleep(1.2)
            import webbrowser
            webbrowser.open(f"http://localhost:{port}")
        threading.Thread(target=_open, daemon=True).start()

    socketio.run(app, host="0.0.0.0", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    launch()
