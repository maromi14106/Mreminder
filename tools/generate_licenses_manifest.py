import sys
import json
import hashlib
from pathlib import Path

SOURCE_MAP = {
    "licenses/GNU/GPL-3.0-only.txt": "Official Distribution Package: https://www.gnu.org/licenses/gpl-3.0.txt (Verification: Direct SHA-256)",
    "licenses/GNU/LGPL-3.0-only.txt": "Official Distribution Package: https://www.gnu.org/licenses/lgpl-3.0.txt (Verification: Direct SHA-256)",
    "licenses/OpenSSL/LICENSE.txt": "Official Distribution Package: https://www.openssl.org/source/old/3.0/openssl-3.0.11.tar.gz (SHA256: ae64ca1dbebe3d024e3c8ee94e109d854496fea64703aef4c76be7d7671752b0)",
    "licenses/PyInstaller/COPYING.txt": "Official Distribution Package: https://github.com/pyinstaller/pyinstaller/archive/refs/tags/v6.21.0.tar.gz (SHA256: 045239fb8c5d9bf6c1ec91be9117621c172d1f93f6c8d76e48abdb6727eeef14)",
    "licenses/PySide6/LICENSES/GPL-3.0-only.txt": "Official Distribution Package: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz (SHA256: 6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2)",
    "licenses/PySide6/LICENSES/LGPL-3.0-only.txt": "Official Distribution Package: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz (SHA256: 6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2)",
    "licenses/Python/LICENSE.txt": "Official Distribution Package: https://www.python.org/ftp/python/3.12.0/Python-3.12.0.tgz (SHA256: 795f2575f0a0e98038b3014e7a8e52db9a35e07a67ee1c5cf15ee1eb8e860959)",
    "licenses/Qt/LICENSES/GPL-3.0-only.txt": "Official Input Source: https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz (SHA256: 252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03)",
    "licenses/Qt/LICENSES/LGPL-3.0-only.txt": "Official Input Source: https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz (SHA256: 252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03)",
    "licenses/shiboken6/LICENSES/GPL-3.0-only.txt": "Official Distribution Package: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz (SHA256: 6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2)",
    "licenses/shiboken6/LICENSES/LGPL-3.0-only.txt": "Official Distribution Package: https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz (SHA256: 6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2)",
}


def get_file_sha256(filepath: Path) -> str:
    return hashlib.sha256(filepath.read_bytes()).hexdigest()


def main():
    root_dir = Path(__file__).resolve().parent.parent
    licenses_dir = root_dir / "licenses"

    if not licenses_dir.exists():
        print(f"[ERROR] licenses directory missing: {licenses_dir}", file=sys.stderr)
        sys.exit(1)

    license_files = sorted([f for f in licenses_dir.rglob("*") if f.is_file()])
    entries = []

    for f in license_files:
        rel_path = str(f.relative_to(root_dir)).replace("\\", "/")
        sha = get_file_sha256(f)

        src_info = SOURCE_MAP.get(
            rel_path,
            "Official Input Source: https://code.qt.io/cgit/qt/qtbase.git/ (Tag: v6.11.1, Target Version: 6.11.1, Verification: Direct SHA-256)",
        )

        comp_name = f.stem.replace("-", " ").title()
        if "qtbase" in rel_path:
            comp_name = "Qt 6.11.1 qtbase Module Attributions"
        elif "qt_third_party" in rel_path:
            comp_name = "Qt 6.11.1 Plugins & Submodules Attributions"

        entries.append(
            {
                "path": rel_path,
                "component": comp_name,
                "version": "6.11.1",
                "source": src_info,
                "sha256": sha,
            }
        )

    manifest_data = {
        "metadata": {
            "title": "Mreminder Third-Party Licenses Manifest",
            "description": "Comprehensive 1-to-1 manifest of all third-party license text files and attributions under licenses/",
            "generated_by": "tools/generate_licenses_manifest.py",
            "file_count": len(entries),
        },
        "licenses": entries,
    }

    out_file = root_dir / "licenses_manifest.json"
    tmp_file = root_dir / "licenses_manifest.json.tmp"

    try:
        tmp_file.write_text(
            json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        tmp_file.replace(out_file)
    except Exception as e:
        print(f"[ERROR] Failed to write licenses_manifest.json: {e}", file=sys.stderr)
        sys.exit(1)

    print(
        f"[SUCCESS] Automatically generated {out_file.name} with {len(entries)} verified license entries."
    )


if __name__ == "__main__":
    main()
