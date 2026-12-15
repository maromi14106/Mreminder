import hashlib
import json
import re
import sys
from pathlib import Path


def get_file_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    return hashlib.sha256(filepath.read_bytes()).hexdigest()


def check_absolute_paths(text: str) -> list[str]:
    pattern = re.compile(
        r'([A-Za-z]:\\[^\s"\']+|C:\\Users\\[^\s"\']+|D:\\Deliverable\\[^\s"\']+)',
        re.IGNORECASE,
    )
    return pattern.findall(text)


def verify_audit_package(root_dir: Path):
    print("=== RUNNING AUDIT PACKAGE FAIL-CLOSED VERIFICATION ===")

    # 1. Check lock file
    lock_file = root_dir / "tools" / "qt_official_sources_lock.json"
    if not lock_file.exists():
        print(f"[ERROR] Required lock file missing: {lock_file}", file=sys.stderr)
        sys.exit(1)

    # 2. Check official_inputs_inventory.json
    inv_file = root_dir / "official_inputs_inventory.json"
    if not inv_file.exists():
        print(f"[ERROR] Required inventory file missing: {inv_file}", file=sys.stderr)
        sys.exit(1)

    inv_data = json.loads(inv_file.read_text(encoding="utf-8"))
    records = inv_data.get("records", [])

    if len(records) == 0:
        print(
            "[ERROR] official_inputs_inventory.json contains 0 records.",
            file=sys.stderr,
        )
        sys.exit(1)

    for rec in records:
        rel_path = rec.get("source_relative_path")
        exp_sha = rec.get("extracted_file_sha256")

        fp = root_dir / rel_path.replace("/", "\\")
        if not fp.exists():
            print(
                f"[ERROR] Inventory target file missing on disk: {rel_path}",
                file=sys.stderr,
            )
            sys.exit(1)

        actual_sha = get_file_sha256(fp)
        if actual_sha != exp_sha:
            print(
                f"[ERROR] SHA-256 mismatch for inventory file {rel_path}:\n  Expected: {exp_sha}\n  Actual:   {actual_sha}",
                file=sys.stderr,
            )
            sys.exit(1)

    # 3. Check SVG exclusion in dist
    dist_dir = root_dir / "dist" / "Mreminder"
    if dist_dir.exists():
        svg_files = [
            str(f.relative_to(dist_dir))
            for f in dist_dir.rglob("*")
            if "svg" in f.name.lower()
        ]
        if len(svg_files) > 0:
            print(f"[ERROR] SVG components found in dist: {svg_files}", file=sys.stderr)
            sys.exit(1)

    # 4. Check build logs existence
    warn_log = root_dir / "build" / "Mreminder" / "warn-Mreminder.txt"
    xref_log = root_dir / "build" / "Mreminder" / "xref-Mreminder.html"

    if not warn_log.exists() or not xref_log.exists():
        print(
            "[ERROR] PyInstaller build log files (warn-Mreminder.txt / xref-Mreminder.html) missing.",
            file=sys.stderr,
        )
        sys.exit(1)

    # 5. Check absolute path leaks
    public_files = [
        "official_inputs_inventory.json",
        "SOURCE_AVAILABILITY.md",
        "THIRD_PARTY_NOTICES.md",
        "README.md",
        "LICENSE",
        "SECURITY.md",
        "runtime_provenance.json",
        "licenses_manifest.json",
        "dist_inventory.json",
    ]

    for pub in public_files:
        fp = root_dir / pub.replace("/", "\\")
        if fp.exists():
            text = fp.read_text(encoding="utf-8", errors="ignore")
            abs_matches = check_absolute_paths(text)
            if abs_matches:
                print(
                    f"[ERROR] Local absolute path leak detected in {pub}: {abs_matches}",
                    file=sys.stderr,
                )
                sys.exit(1)

    print(
        f"[SUCCESS] Audit Package Verification Passed! ({len(records)} official inputs verified 1-to-1)"
    )


def main():
    root_dir = Path(__file__).resolve().parent.parent
    verify_audit_package(root_dir)


if __name__ == "__main__":
    main()
