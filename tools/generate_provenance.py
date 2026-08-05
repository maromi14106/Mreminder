import sys
import os
import json
import hashlib
import ctypes
import importlib.util
from pathlib import Path

EXPECTED_DLL_PATHS = {
    "_internal/VCRUNTIME140.dll",
    "_internal/VCRUNTIME140_1.dll",
    "_internal/PySide6/MSVCP140.dll",
    "_internal/PySide6/MSVCP140_1.dll",
    "_internal/PySide6/MSVCP140_2.dll",
    "_internal/PySide6/VCRUNTIME140.dll",
    "_internal/PySide6/VCRUNTIME140_1.dll",
    "_internal/shiboken6/MSVCP140.dll",
    "_internal/shiboken6/VCRUNTIME140.dll",
    "_internal/shiboken6/VCRUNTIME140_1.dll",
}


def get_file_version(filepath: Path) -> str:
    try:
        filepath_str = str(filepath)
        size = ctypes.windll.version.GetFileVersionInfoSizeW(filepath_str, None)
        if size == 0:
            return "-"
        buffer = ctypes.create_string_buffer(size)
        if not ctypes.windll.version.GetFileVersionInfoW(filepath_str, 0, size, buffer):
            return "-"
        ver_ptr = ctypes.c_void_p()
        ver_len = ctypes.c_uint()
        if not ctypes.windll.version.VerQueryValueW(
            buffer, "\\", ctypes.byref(ver_ptr), ctypes.byref(ver_len)
        ):
            return "-"

        class VS_FIXEDFILEINFO(ctypes.Structure):
            _fields_ = [
                ("dwSignature", ctypes.c_uint32),
                ("dwStrucVersion", ctypes.c_uint32),
                ("dwFileVersionMS", ctypes.c_uint32),
                ("dwFileVersionLS", ctypes.c_uint32),
                ("dwProductVersionMS", ctypes.c_uint32),
                ("dwProductVersionLS", ctypes.c_uint32),
                ("dwFileFlagsMask", ctypes.c_uint32),
                ("dwFileFlags", ctypes.c_uint32),
                ("dwFileOS", ctypes.c_uint32),
                ("dwFileType", ctypes.c_uint32),
                ("dwFileSubtype", ctypes.c_uint32),
                ("dwFileDateMS", ctypes.c_uint32),
                ("dwFileDateLS", ctypes.c_uint32),
            ]

        vs_info = VS_FIXEDFILEINFO.from_address(ver_ptr.value)
        ms = vs_info.dwFileVersionMS
        ls = vs_info.dwFileVersionLS
        return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
    except Exception:
        return "-"


def get_sha256(filepath: Path) -> str:
    if filepath.exists() and filepath.is_file():
        try:
            return hashlib.sha256(filepath.read_bytes()).hexdigest()
        except Exception:
            return ""
    return ""


def main():
    root_dir = Path(__file__).resolve().parent.parent
    dist_dir = root_dir / "dist" / "Mreminder"
    out_file = root_dir / "runtime_provenance.json"
    tmp_file = root_dir / "runtime_provenance.json.tmp"

    # Step 1: Remove existing output file at startup (Fail-Closed prerequisite)
    if out_file.exists():
        try:
            out_file.unlink()
        except Exception as e:
            print(f"[ERROR] Failed to remove existing {out_file}: {e}", file=sys.stderr)
            sys.exit(1)

    if tmp_file.exists():
        try:
            tmp_file.unlink()
        except Exception:
            pass

    # Resolve Python Base Directory dynamically
    python_base = Path(sys.base_prefix)

    # Resolve PySide6 package directory dynamically
    pyside_spec = importlib.util.find_spec("PySide6")
    if not pyside_spec or not pyside_spec.submodule_search_locations:
        print(
            "[ERROR] PySide6 package not found in current environment.", file=sys.stderr
        )
        sys.exit(1)
    pyside_dir = Path(pyside_spec.submodule_search_locations[0])

    # Resolve shiboken6 package directory dynamically
    shiboken_spec = importlib.util.find_spec("shiboken6")
    if not shiboken_spec or not shiboken_spec.submodule_search_locations:
        print(
            "[ERROR] shiboken6 package not found in current environment.",
            file=sys.stderr,
        )
        sys.exit(1)
    shiboken_dir = Path(shiboken_spec.submodule_search_locations[0])

    target_dlls = [
        (
            "_internal/VCRUNTIME140.dll",
            "Python 3.12 Standard Distribution",
            "VCRUNTIME140.dll",
            python_base / "VCRUNTIME140.dll",
        ),
        (
            "_internal/VCRUNTIME140_1.dll",
            "Python 3.12 Standard Distribution",
            "VCRUNTIME140_1.dll",
            python_base / "VCRUNTIME140_1.dll",
        ),
        (
            "_internal/PySide6/MSVCP140.dll",
            "PySide6 Wheel Package",
            "PySide6/MSVCP140.dll",
            pyside_dir / "MSVCP140.dll",
        ),
        (
            "_internal/PySide6/MSVCP140_1.dll",
            "PySide6 Wheel Package",
            "PySide6/MSVCP140_1.dll",
            pyside_dir / "MSVCP140_1.dll",
        ),
        (
            "_internal/PySide6/MSVCP140_2.dll",
            "PySide6 Wheel Package",
            "PySide6/MSVCP140_2.dll",
            pyside_dir / "MSVCP140_2.dll",
        ),
        (
            "_internal/PySide6/VCRUNTIME140.dll",
            "PySide6 Wheel Package",
            "PySide6/VCRUNTIME140.dll",
            pyside_dir / "VCRUNTIME140.dll",
        ),
        (
            "_internal/PySide6/VCRUNTIME140_1.dll",
            "PySide6 Wheel Package",
            "PySide6/VCRUNTIME140_1.dll",
            pyside_dir / "VCRUNTIME140_1.dll",
        ),
        (
            "_internal/shiboken6/MSVCP140.dll",
            "shiboken6 Wheel Package",
            "shiboken6/MSVCP140.dll",
            shiboken_dir / "MSVCP140.dll",
        ),
        (
            "_internal/shiboken6/VCRUNTIME140.dll",
            "shiboken6 Wheel Package",
            "shiboken6/VCRUNTIME140.dll",
            shiboken_dir / "VCRUNTIME140.dll",
        ),
        (
            "_internal/shiboken6/VCRUNTIME140_1.dll",
            "shiboken6 Wheel Package",
            "shiboken6/VCRUNTIME140_1.dll",
            shiboken_dir / "VCRUNTIME140_1.dll",
        ),
    ]

    # Verify exact set of expected target paths (Fail-Closed)
    processed_paths = {t[0] for t in target_dlls}
    if processed_paths != EXPECTED_DLL_PATHS:
        print(
            f"[ERROR] Target DLL paths set mismatch.\nExpected: {EXPECTED_DLL_PATHS}\nGot: {processed_paths}",
            file=sys.stderr,
        )
        sys.exit(1)

    if len(target_dlls) != 10:
        print(
            f"[ERROR] Expected exactly 10 target DLLs, found {len(target_dlls)}",
            file=sys.stderr,
        )
        sys.exit(1)

    records = []

    for rel_path, src_pkg, src_rel_path, src_abs_path in target_dlls:
        dist_path = dist_dir / rel_path.replace("/", os.sep)

        # 1. Source file existence check
        if not src_abs_path.exists():
            print(f"[ERROR] Source DLL missing: {src_abs_path}", file=sys.stderr)
            sys.exit(1)

        # 2. Dist file existence check
        if not dist_path.exists():
            print(f"[ERROR] Dist DLL missing: {dist_path}", file=sys.stderr)
            sys.exit(1)

        # 3. Compute hashes
        dist_sha = get_sha256(dist_path)
        src_sha = get_sha256(src_abs_path)

        if not dist_sha or not src_sha:
            print(f"[ERROR] Failed to compute SHA-256 for {rel_path}", file=sys.stderr)
            sys.exit(1)

        # 4. Check hash matching
        if dist_sha != src_sha:
            print(
                f"[ERROR] SHA-256 hash mismatch for {rel_path}:\n  Source: {src_sha}\n  Dist:   {dist_sha}",
                file=sys.stderr,
            )
            sys.exit(1)

        ver = get_file_version(dist_path)

        records.append(
            {
                "relative_path": rel_path,
                "version": ver,
                "source_package": src_pkg,
                "source_relative_path": src_rel_path,
                "source_sha256": src_sha,
                "dist_sha256": dist_sha,
                "hashes_match": True,
            }
        )

    provenance_data = {
        "metadata": {
            "title": "Microsoft Visual C++ Runtime DLL Provenance Records",
            "description": "Provenance and hash verification for VC++ Runtime DLLs bundled in dist/Mreminder (Anonymized)",
            "generated_by": "tools/generate_provenance.py",
            "dll_count": len(records),
        },
        "runtime_dlls": records,
    }

    # Write to temporary file first
    try:
        tmp_file.write_text(
            json.dumps(provenance_data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    except Exception as e:
        print(
            f"[ERROR] Failed to write temporary provenance file: {e}", file=sys.stderr
        )
        sys.exit(1)

    # Atomic replace to final output location only after full verification success
    try:
        tmp_file.replace(out_file)
    except Exception as e:
        print(f"[ERROR] Atomic replace failed for {out_file}: {e}", file=sys.stderr)
        sys.exit(1)

    print(
        f"[SUCCESS] Successfully generated anonymized {out_file} with {len(records)} verified DLL records"
    )


if __name__ == "__main__":
    main()
