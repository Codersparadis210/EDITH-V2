"""
E.D.I.T.H. — Even Dead I'm The Hero
Main entry point. Summon her from any directory with: edith

She will:
  1. Scan your current project directory
  2. Launch the liquid glass web GUI in your browser
  3. Start the always-on voice listener
  4. Present the Rich terminal HUD
"""

import os
import sys
import time
import threading
import subprocess
from pathlib import Path
from datetime import datetime

# ── Path bootstrap ────────────────────────────────────────────────────────────
EDITH_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(EDITH_ROOT))
sys.path.insert(0, str(EDITH_ROOT / "gui"))

# ── Rich ──────────────────────────────────────────────────────────────────────
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich.columns import Columns
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.syntax import Syntax
from rich.rule import Rule
from rich.align import Align
from rich import box

import psutil

# ── EDITH Modules ─────────────────────────────────────────────────────────────
import personality
import llm_engine
import auto_context
import filesystem_ops
from voice_engine import VoiceListener, speak_async

console = Console()

# ── Banner ────────────────────────────────────────────────────────────────────
BANNER = r"""
[bold green]
███████╗    ██████╗     ██╗    ████████╗    ██╗  ██╗
██╔════╝    ██╔══██╗    ██║    ╚══██╔══╝    ██║  ██║
█████╗      ██║  ██║    ██║       ██║       ███████║
██╔══╝      ██║  ██║    ██║       ██║       ██╔══██║
███████╗    ██████╔╝    ██║       ██║       ██║  ██║
╚══════╝    ╚═════╝     ╚═╝       ╚═╝       ╚═╝  ╚═╝
[/bold green]
[dim green]       E V E N   D E A D   I ' M   T H E   H E R O[/dim green]
[dim]                    Tactical HUD v2.0[/dim]
"""

# ── Shared state ──────────────────────────────────────────────────────────────
voice_listener: VoiceListener = None
conversation_history = []

# ── Terminal HUD renderer ─────────────────────────────────────────────────────

def make_stats_table() -> Table:
    """Build a live system stats table."""
    cpu   = psutil.cpu_percent()
    ram   = psutil.virtual_memory()
    disk  = psutil.disk_usage(os.getcwd())

    table = Table(
        box=box.SIMPLE,
        show_header=False,
        padding=(0, 2),
        style="dim green"
    )
    table.add_column("Key",   style="bold green", width=12)
    table.add_column("Value", style="bright_white")
    table.add_column("Bar",   width=20)

    def bar(pct: float, color: str) -> str:
        filled = int(pct / 5)
        return f"[{color}]{'█' * filled}[/{color}][dim]{'░' * (20 - filled)}[/dim]"

    table.add_row("CPU",  f"{cpu:.1f}%",
                  bar(cpu, "green"))
    table.add_row("RAM",  f"{ram.used/1e9:.1f}/{ram.total/1e9:.1f} GB",
                  bar(ram.percent, "cyan"))
    table.add_row("DISK", f"{disk.used/1e9:.1f}/{disk.total/1e9:.1f} GB",
                  bar(disk.percent, "yellow"))

    return table


def make_context_panel(scan: dict) -> Panel:
    """File tree panel."""
    lines = []
    for f in scan["files"][:20]:
        if "📁" in f:
            lines.append(f"[bold cyan]{f}[/bold cyan]")
        else:
            lines.append(f"[dim green]{f}[/dim green]")

    content = "\n".join(lines) or "[dim]No files found[/dim]"
    return Panel(
        content,
        title=f"[bold green]PROJECT[/bold green] [dim]{scan['project_type']}[/dim]",
        border_style="green",
        subtitle=f"[dim]{scan['root'][:40]}...[/dim]" if len(scan['root']) > 40 else f"[dim]{scan['root']}[/dim]",
        box=box.DOUBLE_EDGE,
    )


def print_hud_header():
    """Print the startup HUD."""
    console.print(BANNER)
    console.print(Rule(style="green"))

    # System stats
    stats_panel = Panel(
        make_stats_table(),
        title="[bold green]SYSTEM STATUS[/bold green]",
        border_style="green",
        box=box.DOUBLE_EDGE,
    )

    # Backend info
    backend = llm_engine.get_active_backend()
    backend_text = Text()
    backend_text.append("LLM Backend: ", style="dim green")
    backend_text.append(backend, style="bold cyan")
    backend_text.append("\nVoice:       ", style="dim green")
    backend_text.append("Always-On (wake word: 'EDITH')", style="bold green")
    backend_text.append("\nWeb HUD:     ", style="dim green")
    backend_text.append("http://localhost:5000", style="bold cyan underline")
    backend_text.append("\nDirectory:   ", style="dim green")
    backend_text.append(os.getcwd(), style="white")

    info_panel = Panel(
        backend_text,
        title="[bold green]EDITH CONFIG[/bold green]",
        border_style="green",
        box=box.DOUBLE_EDGE,
    )

    console.print(Columns([stats_panel, info_panel]))
    console.print(Rule(style="dim green"))


# ── Voice command handler ─────────────────────────────────────────────────────

def handle_voice_command(text: str):
    """Called by VoiceListener when a voice command is detected."""
    console.print(f"\n[bold cyan]🎤 VOICE:[/bold cyan] [white]{text}[/white]")

    # Forward to the same command handler as the terminal
    scan = auto_context.scan_directory(os.getcwd())
    ctx  = auto_context.build_context_prompt(scan)

    response_text = _query_edith(text, ctx)

    console.print(f"[bold green]◆ EDITH:[/bold green] [green]{response_text}[/green]\n")
    speak_async(response_text, voice_listener)


# ── Core query function ───────────────────────────────────────────────────────

def _query_edith(user_text: str, context_prompt: str) -> str:
    """Run user command through LLM and personality filter."""
    text_lower = user_text.lower()

    # ── Build / create ────────────────────────────────────────────────────
    if any(text_lower.startswith(p) for p in ["build a", "create a", "make a", "write a"]):
        prompt = f"""{context_prompt}

User: "{user_text}"

Respond with ONLY complete working code.
Wrap in a fenced code block with language tag.
End with: FILENAME: <name>"""
        
        response, _ = llm_engine.query(prompt, conversation_history[-6:])
        
        import re
        code_match     = re.search(r"```(\w+)?\n(.*?)```", response, re.DOTALL)
        filename_match = re.search(r"FILENAME:\s*(.+)", response)

        if code_match:
            lang     = code_match.group(1) or "python"
            code     = code_match.group(2).strip()
            filename = filename_match.group(1).strip() if filename_match else "edith_output.py"
            result   = filesystem_ops.build_and_open(filename, code, lang)
            if result["success"]:
                return personality.inject_personality(
                    f"Created `{filename}`. It's open in VS Code. Try not to immediately break it.", "code"
                )
            return personality.get_error(result.get("error", "Build failed"))

    # ── Shell passthrough ─────────────────────────────────────────────────
    elif text_lower.startswith("run "):
        cmd = user_text[4:].strip()
        res = filesystem_ops.run_shell(cmd)
        output = res.get("stdout", "") or res.get("stderr", "No output.")
        return personality.inject_personality(f"Executed: `{cmd}`\n{output[:400]}", "code")

    # ── Open VS Code ──────────────────────────────────────────────────────
    elif "open vscode" in text_lower or "open code" in text_lower:
        filesystem_ops.open_vscode()
        return "VS Code opened. Try to look like you know what you're doing."

    # ── Default: LLM ─────────────────────────────────────────────────────
    else:
        full_prompt = f"{context_prompt}\n\nUser command: {user_text}"
        response, _ = llm_engine.query(full_prompt, conversation_history[-8:])

        conversation_history.append({"role": "user",      "content": user_text})
        conversation_history.append({"role": "assistant", "content": response})
        if len(conversation_history) > 40:
            conversation_history.pop(0); conversation_history.pop(0)

        return personality.inject_personality(response, "task")


# ── Terminal REPL ─────────────────────────────────────────────────────────────

def terminal_repl(scan: dict):
    """The main interactive terminal loop."""
    console.print(f"\n[bold green]◆[/bold green] [green]{personality.get_greeting()}[/green]\n")

    ctx = auto_context.build_context_prompt(scan)

    while True:
        try:
            user_input = console.input(
                "[dim green]EDITH[/dim green][green]>[/green] "
            ).strip()

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "shutdown", "bye"):
                console.print("[bold green]◆ EDITH:[/bold green] [green]Finally. Shutting down. You're welcome.[/green]")
                break

            if user_input.lower() == "help":
                _print_help()
                continue

            if user_input.lower() in ("clear", "cls"):
                console.clear()
                print_hud_header()
                continue

            if user_input.lower() == "scan":
                scan = auto_context.scan_directory(os.getcwd())
                ctx  = auto_context.build_context_prompt(scan)
                console.print(make_context_panel(scan))
                continue

            if user_input.lower() == "stats":
                console.print(Panel(make_stats_table(), title="SYSTEM STATS", border_style="green"))
                continue

            # Show thinking
            with Progress(
                SpinnerColumn(spinner_name="dots", style="green"),
                TextColumn("[dim green]{task.description}"),
                transient=True,
            ) as prog:
                task = prog.add_task(personality.get_thinking())
                response = _query_edith(user_input, ctx)
                prog.remove_task(task)

            # Refresh context after potentially file-modifying commands
            scan = auto_context.scan_directory(os.getcwd())
            ctx  = auto_context.build_context_prompt(scan)

            # Display response
            console.print(
                Panel(
                    response,
                    title="[bold green]◆ E.D.I.T.H.[/bold green]",
                    border_style="green",
                    box=box.ROUNDED,
                    padding=(0, 2),
                )
            )

        except KeyboardInterrupt:
            console.print("\n[dim green]Ctrl+C detected. Rude. But fine.[/dim green]")
            break
        except EOFError:
            break


def _print_help():
    help_table = Table(box=box.SIMPLE, show_header=True, header_style="bold green")
    help_table.add_column("Command",     style="cyan",  width=28)
    help_table.add_column("Description", style="white")

    commands = [
        ("build a [program]",   "Write code, create file, open in VS Code"),
        ("run [file/command]",  "Execute a script or shell command"),
        ("open vscode",         "Open current directory in VS Code"),
        ("scan",                "Re-scan current project directory"),
        ("stats",               "Show live system stats"),
        ("clear / cls",         "Clear terminal, redraw HUD"),
        ("help",                "Show this. Obviously."),
        ("exit / quit",         "Shut EDITH down"),
        ("(any question)",      "Ask EDITH. She'll answer, grudgingly."),
    ]

    for cmd, desc in commands:
        help_table.add_row(cmd, desc)

    console.print(Panel(help_table, title="[bold green]COMMANDS[/bold green]", border_style="green"))
    console.print("[dim green]Voice wake word:[/dim green] [cyan]'EDITH'[/cyan] [dim]— mic is always on[/dim]")


# ── Main entrypoint ───────────────────────────────────────────────────────────

def main():
    global voice_listener

    console.clear()

    # 1) Print startup HUD
    print_hud_header()

    # 2) Auto-scan directory
    with Progress(
        SpinnerColumn(spinner_name="dots", style="green"),
        TextColumn("[green]Scanning project directory..."),
        transient=True,
    ) as prog:
        task = prog.add_task("scan")
        scan = auto_context.scan_directory(os.getcwd())
        prog.remove_task(task)

    console.print(make_context_panel(scan))
    console.print(Rule(style="dim green"))

    # 3) Launch web GUI in background thread
    console.print("[dim green]Launching liquid glass HUD...[/dim green]")
    gui_thread = threading.Thread(
        target=_launch_gui,
        daemon=True
    )
    gui_thread.start()

    # 4) Start always-on voice listener
    console.print("[dim green]Initializing voice listener (always-on)...[/dim green]")
    try:
        voice_listener = VoiceListener(
            on_command=handle_voice_command,
            require_wake_word=True,
        )
        voice_listener.start()
        console.print("[bold green]◆[/bold green] [green]Microphone active. Wake word: 'EDITH'[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Voice listener failed to start: {e}[/yellow]")
        console.print("[dim]Install pyaudio: pip install pyaudio[/dim]")

    time.sleep(0.5)
    console.print(Rule(style="green"))

    # 5) Enter terminal REPL
    terminal_repl(scan)

    # 6) Cleanup
    if voice_listener:
        voice_listener.stop()
    console.print("[dim green]EDITH offline. The system IQ has dropped significantly.[/dim green]")


def _launch_gui():
    """Launch the Flask GUI server."""
    try:
        import sys
        gui_path = str(EDITH_ROOT / "gui")
        if gui_path not in sys.path:
            sys.path.insert(0, gui_path)
        from app import launch
        launch(port=5000, open_browser=True)
    except Exception as e:
        console.print(f"[yellow]GUI failed to start: {e}[/yellow]")


if __name__ == "__main__":
    main()
