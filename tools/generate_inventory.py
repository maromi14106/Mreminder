import sys
import os
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
import win32api


def get_file_version(filepath):
    try:
        info = win32api.GetFileVersionInfo(str(filepath), "\\")
        ms = info["FileVersionMS"]
        ls = info["FileVersionLS"]
        return f"{win32api.HIWORD(ms)}.{win32api.LOWORD(ms)}.{win32api.HIWORD(ls)}.{win32api.LOWORD(ls)}"
    except Exception:
        return "-"


def get_git_commit(root_dir):
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:
        return "N/A (Git commit unknown)"


def get_sha256_file(filepath):
    if filepath.exists():
        return hashlib.sha256(filepath.read_bytes()).hexdigest()
    return "N/A"


def identify_component(rel_path_str):
    p = rel_path_str.lower()
    if rel_path_str == "Mreminder.exe":
        return "Mreminder Main Executable (PyInstaller Bootloader)"
    elif "vcruntime140" in p or "msvcp140" in p:
        return "Microsoft Visual C++ Runtime DLL"
    elif "shiboken6.abi3.dll" in p:
        return "shiboken6 C++ Binding Library"
    elif "pyside6.abi3.dll" in p:
        return "PySide6 C++ Core Binding Library"
    elif "python3" in p or "base_library.zip" in p or p.endswith(".pyd"):
        if "pyside6" in p:
            return "PySide6 Qt C++ Extension Module"
        elif "shiboken6" in p:
            return "shiboken6 C++ Binding Module"
        else:
            return "Python 3.12 Standard Library Module"
    elif "sqlite3" in p:
        return "SQLite Database Engine"
    elif "libcrypto" in p or "libssl" in p:
        return "OpenSSL Cryptographic Library"
    elif "pyside6" in p:
        if "qt6core" in p:
            return "Qt 6 Core Library"
        elif "qt6gui" in p:
            return "Qt 6 GUI Library"
        elif "qt6widgets" in p:
            return "Qt 6 Widgets Library"
        elif "qt6multimedia" in p:
            return "Qt 6 Multimedia Library"
        elif "qt6network" in p:
            return "Qt 6 Network Library"
        elif "qt6opengl" in p:
            return "Qt 6 OpenGL Library"
        elif "qt6svg" in p:
            return "Qt 6 SVG Library"
        elif "plugins" in p:
            return "Qt 6 Plugin"
        elif "translations" in p:
            return "Qt 6 Translation Resource"
        else:
            return "PySide6 / Qt Component"
    elif "assets" in p:
        return "Application Resource Asset"
    else:
        return "Core Application File"


def main():
    root_dir = Path(__file__).resolve().parent.parent
    dist_dir = root_dir / "dist" / "Mreminder"

    if not dist_dir.exists():
        print(
            f"[ERROR] dist/Mreminder directory does not exist at {dist_dir}",
            file=sys.stderr,
        )
        sys.exit(1)

    files_list = []
    for root, dirs, files in os.walk(dist_dir):
        for f in files:
            full_path = Path(root) / f
            rel_path = full_path.relative_to(dist_dir)
            rel_path_str = str(rel_path).replace("\\", "/")
            size = full_path.stat().st_size
            sha = hashlib.sha256(full_path.read_bytes()).hexdigest()
            ext = f.lower().split(".")[-1]
            ver = get_file_version(full_path) if ext in ["dll", "exe", "pyd"] else "-"
            comp = identify_component(rel_path_str)

            files_list.append(
                {
                    "relative_path": rel_path_str,
                    "size_bytes": size,
                    "sha256": sha,
                    "version": ver,
                    "component": comp,
                }
            )

    if len(files_list) == 0:
        print("[ERROR] dist/Mreminder contains 0 files.", file=sys.stderr)
        sys.exit(1)

    files_list.sort(key=lambda x: x["relative_path"])

    spec_path = root_dir / "Mreminder.spec"
    spec_sha = get_sha256_file(spec_path)

    import PyInstaller

    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "git_commit": get_git_commit(root_dir),
        "python_executable": "python.exe",
        "python_version": sys.version.split()[0],
        "pyinstaller_version": PyInstaller.__version__,
        "spec_sha256": spec_sha,
        "file_count": len(files_list),
    }

    output_data = {"metadata": meta, "files": files_list}

    out_json = root_dir / "dist_inventory.json"
    out_json.write_text(
        json.dumps(output_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"[SUCCESS] Successfully generated {out_json} ({len(files_list)} files)")


if __name__ == "__main__":
    main()
