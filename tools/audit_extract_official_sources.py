import hashlib
import json
import sys
from pathlib import Path


def get_file_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    return hashlib.sha256(filepath.read_bytes()).hexdigest()


def main():
    root_dir = Path(__file__).resolve().parent.parent
    attributions_dir = root_dir / "tools" / "qt_official_attributions"
    lock_file = root_dir / "tools" / "qt_official_sources_lock.json"

    if not lock_file.exists():
        print(f"[ERROR] Lock file missing: {lock_file}", file=sys.stderr)
        sys.exit(1)

    try:
        json.loads(lock_file.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[ERROR] Failed to parse lock file {lock_file}: {e}", file=sys.stderr)
        sys.exit(1)

    # Copy / Inventory official source metadata from tools/qt_official_attributions and licenses/Qt/LICENSES/
    records = []

    # 1. Collect from tools/qt_official_attributions
    if attributions_dir.exists():
        for f in sorted(attributions_dir.rglob("*.json")):
            if f.is_file():
                rel_path = str(f.relative_to(root_dir)).replace("\\", "/")
                sha = get_file_sha256(f)
                size = f.stat().st_size
                mod = (
                    "qtbase"
                    if "qtbase" in rel_path
                    else (
                        "qtmultimedia"
                        if "qtmultimedia" in rel_path
                        else "qttranslations"
                    )
                )

                records.append(
                    {
                        "source_archive": "qt-everywhere-src-6.11.1.tar.xz",
                        "source_archive_sha256": "252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03",
                        "source_relative_path": rel_path,
                        "extracted_file_sha256": sha,
                        "size_bytes": size,
                        "module": mod,
                        "metadata_type": "qt_attribution",
                    }
                )

    # 2. Collect from licenses/Qt/LICENSES/
    licenses_qt_dir = root_dir / "licenses" / "Qt" / "LICENSES"
    if licenses_qt_dir.exists():
        for f in sorted(licenses_qt_dir.glob("*.txt")):
            if f.is_file():
                rel_path = str(f.relative_to(root_dir)).replace("\\", "/")
                sha = get_file_sha256(f)
                size = f.stat().st_size

                records.append(
                    {
                        "source_archive": "qt-everywhere-src-6.11.1.tar.xz",
                        "source_archive_sha256": "252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03",
                        "source_relative_path": rel_path,
                        "extracted_file_sha256": sha,
                        "size_bytes": size,
                        "module": "qtbase",
                        "metadata_type": "LICENSE",
                    }
                )

    inventory_data = {
        "metadata": {
            "title": "Official Qt & PySide6 Input Metadata Inventory",
            "qt_version": "6.11.1",
            "pyside_version": "6.11.1",
            "lock_sha256": get_file_sha256(lock_file),
            "record_count": len(records),
        },
        "records": records,
    }

    out_file = root_dir / "official_inputs_inventory.json"
    out_file.write_text(
        json.dumps(inventory_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"[SUCCESS] Successfully generated {out_file.name} with {len(records)} official input records."
    )


if __name__ == "__main__":
    main()
