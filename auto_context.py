"""
E.D.I.T.H. Auto-Context Module
She scans your directory so she knows what disaster she's walking into.
"""

import os
import pathlib
from typing import Optional


IGNORELIST = {
    "__pycache__", ".git", "node_modules", ".venv", "venv",
    "env", ".env", "dist", "build", ".mypy_cache", ".pytest_cache",
    "*.pyc", ".DS_Store", "Thumbs.db"
}

MAX_FILE_READ_BYTES = 4000   # Max bytes to read per file
MAX_FILES_SHOWN     = 30     # Max files in tree


def _should_ignore(name: str) -> bool:
    return name in IGNORELIST or name.startswith(".")


def scan_directory(path: str = ".") -> dict:
    """
    Scan a directory and return structured context:
    - file tree
    - README contents
    - main script contents
    - detected project type
    """
    base = pathlib.Path(path).resolve()
    result = {
        "root": str(base),
        "project_type": "unknown",
        "files": [],
        "readme": None,
        "main_script": None,
        "package_info": None,
        "summary": ""
    }

    # ── Walk directory tree ───────────────────────────────────────────────
    all_files = []
    for item in base.iterdir():
        if _should_ignore(item.name):
            continue
        if item.is_file():
            all_files.append(item)
        elif item.is_dir():
            # One level deep for subfolders
            result["files"].append(f"📁 {item.name}/")
            try:
                for sub in item.iterdir():
                    if not _should_ignore(sub.name) and sub.is_file():
                        result["files"].append(f"   └─ {sub.name}")
            except PermissionError:
                pass

    for f in all_files:
        result["files"].append(f"📄 {f.name}")

    result["files"] = result["files"][:MAX_FILES_SHOWN]

    # ── Detect project type ───────────────────────────────────────────────
    file_names = {f.name.lower() for f in all_files}
    
    if any(f.endswith(".py") for f in file_names):
        result["project_type"] = "Python"
    elif any(f in file_names for f in ["package.json", "index.js", "index.ts"]):
        result["project_type"] = "JavaScript/Node"
    elif any(f.endswith(".java") for f in file_names):
        result["project_type"] = "Java"
    elif any(f.endswith(".cs") for f in file_names):
        result["project_type"] = "C#"
    elif any(f.endswith(".cpp") or f.endswith(".c") for f in file_names):
        result["project_type"] = "C/C++"
    elif any(f.endswith(".go") for f in file_names):
        result["project_type"] = "Go"
    elif any(f.endswith(".rs") for f in file_names):
        result["project_type"] = "Rust"
    elif "dockerfile" in file_names or "docker-compose.yml" in file_names:
        result["project_type"] = "Docker/DevOps"

    # ── Read README ───────────────────────────────────────────────────────
    for readme_name in ["README.md", "readme.md", "README.txt", "readme.txt", "README"]:
        readme_path = base / readme_name
        if readme_path.exists():
            try:
                content = readme_path.read_text(encoding="utf-8", errors="ignore")
                result["readme"] = content[:MAX_FILE_READ_BYTES]
                break
            except Exception:
                pass

    # ── Find main script ──────────────────────────────────────────────────
    main_candidates = [
        "main.py", "app.py", "index.py", "run.py", "server.py",
        "main.js", "index.js", "app.js",
        "main.java", "Main.java",
        "main.go", "main.c", "main.cpp",
        "Program.cs",
    ]
    for candidate in main_candidates:
        main_path = base / candidate
        if main_path.exists():
            try:
                content = main_path.read_text(encoding="utf-8", errors="ignore")
                result["main_script"] = {
                    "name": candidate,
                    "content": content[:MAX_FILE_READ_BYTES]
                }
                break
            except Exception:
                pass

    # ── Read package info ─────────────────────────────────────────────────
    for pkg_file in ["package.json", "requirements.txt", "pyproject.toml", "pom.xml"]:
        pkg_path = base / pkg_file
        if pkg_path.exists():
            try:
                content = pkg_path.read_text(encoding="utf-8", errors="ignore")
                result["package_info"] = {
                    "name": pkg_file,
                    "content": content[:1500]
                }
                break
            except Exception:
                pass

    # ── Build human-readable summary ──────────────────────────────────────
    summary_parts = [f"Project root: {base}"]
    summary_parts.append(f"Type: {result['project_type']}")
    summary_parts.append(f"Files detected: {len(result['files'])}")
    
    if result["readme"]:
        first_lines = "\n".join(result["readme"].split("\n")[:5])
        summary_parts.append(f"README preview:\n{first_lines}")
    
    if result["main_script"]:
        name = result["main_script"]["name"]
        first_lines = "\n".join(result["main_script"]["content"].split("\n")[:10])
        summary_parts.append(f"Main file ({name}):\n{first_lines}")

    result["summary"] = "\n\n".join(summary_parts)
    return result


def build_context_prompt(scan_result: dict) -> str:
    """
    Build a prompt string for the LLM that includes project context.
    EDITH uses this to know what she's dealing with.
    """
    parts = [
        f"[PROJECT CONTEXT — AUTO-SCANNED]",
        f"Working directory: {scan_result['root']}",
        f"Project type detected: {scan_result['project_type']}",
        f"\nFile structure:\n" + "\n".join(scan_result["files"][:20]),
    ]

    if scan_result.get("readme"):
        parts.append(f"\nREADME (truncated):\n{scan_result['readme'][:1000]}")

    if scan_result.get("main_script"):
        ms = scan_result["main_script"]
        parts.append(f"\nMain entry point ({ms['name']}):\n```\n{ms['content'][:1500]}\n```")

    if scan_result.get("package_info"):
        pi = scan_result["package_info"]
        parts.append(f"\n{pi['name']}:\n{pi['content'][:500]}")

    return "\n".join(parts)
