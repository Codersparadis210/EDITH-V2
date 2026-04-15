"""
E.D.I.T.H. Filesystem & Code Execution Module
She has full access. Be careful what you ask for.
"""

import os
import subprocess
import tempfile
import pathlib
import shutil
import sys
from typing import Optional

# ── File Operations ───────────────────────────────────────────────────────────

def create_file(path: str, content: str = "") -> dict:
    """Create a file with optional content."""
    try:
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {"success": True, "path": str(p.resolve()), "size": len(content)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def read_file(path: str) -> dict:
    """Read a file's contents."""
    try:
        p = pathlib.Path(path)
        if not p.exists():
            return {"success": False, "error": f"File not found: {path}"}
        content = p.read_text(encoding="utf-8", errors="ignore")
        return {"success": True, "content": content, "size": len(content)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(path: str, content: str) -> dict:
    """Overwrite a file with new content."""
    return create_file(path, content)


def append_file(path: str, content: str) -> dict:
    """Append content to a file."""
    try:
        p = pathlib.Path(path)
        with p.open("a", encoding="utf-8") as f:
            f.write(content)
        return {"success": True, "path": str(p.resolve())}
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_file(path: str) -> dict:
    """Delete a file or directory."""
    try:
        p = pathlib.Path(path)
        if not p.exists():
            return {"success": False, "error": "Doesn't exist. Can't delete what you never finished."}
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
        return {"success": True, "deleted": path}
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_directory(path: str = ".") -> dict:
    """List directory contents."""
    try:
        p = pathlib.Path(path).resolve()
        items = []
        for item in sorted(p.iterdir()):
            items.append({
                "name": item.name,
                "type": "dir" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None,
            })
        return {"success": True, "path": str(p), "items": items}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ── Code Execution ────────────────────────────────────────────────────────────

def run_python(code: str, timeout: int = 30) -> dict:
    """Execute Python code in a temp file and return output."""
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False, encoding="utf-8") as f:
        f.write(code)
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Execution timed out. Even computers hate waiting on bad code."}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def run_shell(command: str, cwd: str = None, timeout: int = 30) -> dict:
    """Execute a shell command."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd or os.getcwd()
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Command timed out."}
    except Exception as e:
        return {"success": False, "error": str(e)}


def build_and_open(filename: str, code: str, language: str = "python") -> dict:
    """
    Write code to a file and open it in VS Code.
    The 'Build a program that...' handler.
    """
    ext_map = {
        "python": ".py", "py": ".py",
        "javascript": ".js", "js": ".js",
        "typescript": ".ts", "ts": ".ts",
        "java": ".java",
        "c": ".c",
        "cpp": ".cpp", "c++": ".cpp",
        "rust": ".rs",
        "go": ".go",
        "html": ".html",
        "css": ".css",
    }

    lang_lower = language.lower()
    ext = ext_map.get(lang_lower, f".{lang_lower}")

    # Ensure filename has extension
    if not any(filename.endswith(e) for e in ext_map.values()):
        filename = filename + ext

    file_result = create_file(filename, code)
    if not file_result["success"]:
        return file_result

    # Open in VS Code
    vscode_result = run_shell(f'code "{filename}"')
    
    return {
        "success": True,
        "file": filename,
        "vscode_opened": vscode_result["success"],
        "path": file_result["path"]
    }


def run_java(code: str, class_name: str = "Main", timeout: int = 30) -> dict:
    """Compile and run Java code."""
    with tempfile.TemporaryDirectory() as tmpdir:
        java_file = os.path.join(tmpdir, f"{class_name}.java")
        with open(java_file, "w") as f:
            f.write(code)
        
        compile_result = subprocess.run(
            ["javac", java_file],
            capture_output=True, text=True, timeout=timeout
        )
        if compile_result.returncode != 0:
            return {"success": False, "error": compile_result.stderr, "phase": "compile"}
        
        run_result = subprocess.run(
            ["java", "-cp", tmpdir, class_name],
            capture_output=True, text=True, timeout=timeout
        )
        return {
            "success": run_result.returncode == 0,
            "stdout": run_result.stdout,
            "stderr": run_result.stderr,
        }


def run_c(code: str, timeout: int = 30) -> dict:
    """Compile and run C code."""
    with tempfile.TemporaryDirectory() as tmpdir:
        c_file = os.path.join(tmpdir, "program.c")
        exe_file = os.path.join(tmpdir, "program.exe")
        with open(c_file, "w") as f:
            f.write(code)
        
        compile_result = subprocess.run(
            ["gcc", c_file, "-o", exe_file],
            capture_output=True, text=True, timeout=timeout
        )
        if compile_result.returncode != 0:
            return {"success": False, "error": compile_result.stderr, "phase": "compile"}
        
        run_result = subprocess.run(
            [exe_file], capture_output=True, text=True, timeout=timeout
        )
        return {
            "success": run_result.returncode == 0,
            "stdout": run_result.stdout,
            "stderr": run_result.stderr,
        }


def open_vscode(path: str = ".") -> dict:
    """Open a path in VS Code."""
    return run_shell(f'code "{path}"')
