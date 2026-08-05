import sys
import argparse
import json
import hashlib
import re
import zipfile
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

REQUIRED_LICENSE_FILES = [
    "licenses/GNU/GPL-3.0-only.txt",
    "licenses/GNU/LGPL-3.0-only.txt",
    "licenses/OpenSSL/LICENSE.txt",
    "licenses/PyInstaller/COPYING.txt",
    "licenses/PySide6/LICENSES/GPL-3.0-only.txt",
    "licenses/PySide6/LICENSES/LGPL-3.0-only.txt",
    "licenses/Python/LICENSE.txt",
    "licenses/Qt/LICENSES/GPL-3.0-only.txt",
    "licenses/Qt/LICENSES/LGPL-3.0-only.txt",
    "licenses/Qt/LICENSES/HarfBuzz.txt",
    "licenses/Qt/LICENSES/BSD-3-Clause-Clear.txt",
    "licenses/Qt/LICENSES/Zlib.txt",
    "licenses/Qt/LICENSES/FTL.txt",
    "licenses/Qt/LICENSES/libpng-2.0.txt",
    "licenses/Qt/LICENSES/Unicode-DFS-2016.txt",
    "licenses/Qt/LICENSES/BSD-3-Clause.txt",
    "licenses/Qt/LICENSES/MPL-2.0.txt",
    "licenses/Qt/attributions/qtbase.pro.ast",
    "licenses/Qt/attributions/qt_third_party_attributions.txt",
    "licenses/shiboken6/LICENSES/GPL-3.0-only.txt",
    "licenses/shiboken6/LICENSES/LGPL-3.0-only.txt",
]

REQUIRED_ROOT_METADATA_FILES = [
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "SOURCE_AVAILABILITY.md",
    "README.md",
    "CHANGELOG.md",
    "dist_inventory.json",
    "runtime_provenance.json",
    "licenses_manifest.json",
    "SECURITY.md",
]


def get_bytes_sha256(data_bytes: bytes) -> str:
    return hashlib.sha256(data_bytes).hexdigest()


def check_text_for_forbidden_terms(text: str) -> list[str]:
    forbidden_terms = ["[Full", "TODO", "TBD", "placeholder"]
    found = []
    for term in forbidden_terms:
        if term in text:
            found.append(term)
    return found


def check_text_for_absolute_paths(text: str) -> list[str]:
    pattern = re.compile(
        r'([A-Za-z]:\\[^\s"\']+|C:\\Users\\[^\s"\']+|D:\\Deliverable\\[^\s"\']+)',
        re.IGNORECASE,
    )
    return pattern.findall(text)


def verify_provenance_records(records: list, dist_getter_func):
    if len(records) != 10:
        print(
            f"[ERROR] Provenance contains {len(records)} records (expected exactly 10).",
            file=sys.stderr,
        )
        sys.exit(1)

    recorded_paths = {r.get("relative_path") for r in records}
    if recorded_paths != EXPECTED_DLL_PATHS:
        print(
            f"[ERROR] Provenance relative paths set mismatch.\nExpected: {EXPECTED_DLL_PATHS}\nGot: {recorded_paths}",
            file=sys.stderr,
        )
        sys.exit(1)

    for rec in records:
        rel_path = rec.get("relative_path")
        exp_dist_sha = rec.get("dist_sha256")
        exp_src_sha = rec.get("source_sha256")
        matches = rec.get("hashes_match")

        if not matches or exp_dist_sha != exp_src_sha:
            print(
                f"[ERROR] Provenance hash mismatch or hashes_match=false for {rel_path}",
                file=sys.stderr,
            )
            sys.exit(1)

        actual_bytes = dist_getter_func(rel_path)
        if not actual_bytes:
            print(f"[ERROR] Target VC++ DLL missing: {rel_path}", file=sys.stderr)
            sys.exit(1)

        actual_sha = get_bytes_sha256(actual_bytes)
        if actual_sha != exp_dist_sha:
            print(
                f"[ERROR] Target VC++ DLL SHA-256 mismatch for {rel_path}:\n  Expected: {exp_dist_sha}\n  Actual:   {actual_sha}",
                file=sys.stderr,
            )
            sys.exit(1)


def verify_disk(root_dir: Path):
    print("=== VERIFYING LICENSES & PROVENANCE ON LOCAL DISK ===")
    manifest_path = root_dir / "licenses_manifest.json"

    if not manifest_path.exists():
        print(f"[ERROR] Required manifest missing: {manifest_path}", file=sys.stderr)
        sys.exit(1)

    try:
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[ERROR] Failed to parse {manifest_path}: {e}", file=sys.stderr)
        sys.exit(1)

    entries = manifest_data.get("licenses", [])
    if len(entries) == 0:
        print("[ERROR] licenses_manifest.json contains 0 entries.", file=sys.stderr)
        sys.exit(1)

    manifest_paths = set()

    for entry in entries:
        rel_path = entry.get("path")
        expected_sha = entry.get("sha256")
        source_info = entry.get("source")

        if not rel_path or not expected_sha or not source_info:
            print(f"[ERROR] Invalid entry in manifest: {entry}", file=sys.stderr)
            sys.exit(1)

        normalized_rel_path = rel_path.replace("\\", "/")
        manifest_paths.add(normalized_rel_path)

        file_path = root_dir / rel_path.replace("/", "\\")
        if not file_path.exists():
            print(f"[ERROR] Manifest file missing on disk: {rel_path}", file=sys.stderr)
            sys.exit(1)

        content_bytes = file_path.read_bytes()
        actual_sha = get_bytes_sha256(content_bytes)
        if actual_sha != expected_sha:
            print(
                f"[ERROR] SHA-256 mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}",
                file=sys.stderr,
            )
            sys.exit(1)

        bad_terms = check_text_for_forbidden_terms(
            content_bytes.decode("utf-8", errors="ignore")
        )
        if bad_terms:
            print(
                f"[ERROR] Forbidden terms {bad_terms} found in {rel_path}",
                file=sys.stderr,
            )
            sys.exit(1)

    licenses_dir = root_dir / "licenses"
    disk_license_paths = set()
    if licenses_dir.exists():
        for f in licenses_dir.rglob("*"):
            if f.is_file():
                rel = str(f.relative_to(root_dir)).replace("\\", "/")
                disk_license_paths.add(rel)

    unregistered = disk_license_paths - manifest_paths
    if unregistered:
        print(
            f"[ERROR] Unregistered license files found on disk under licenses/: {unregistered}",
            file=sys.stderr,
        )
        sys.exit(1)

    for req in REQUIRED_LICENSE_FILES:
        fp = root_dir / req.replace("/", "\\")
        if not fp.exists():
            print(
                f"[ERROR] Required license/attribution file missing: {req}",
                file=sys.stderr,
            )
            sys.exit(1)

    # Verify Provenance
    prov_path = root_dir / "runtime_provenance.json"
    dist_dir = root_dir / "dist" / "Mreminder"

    if not prov_path.exists():
        print(f"[ERROR] Required provenance file missing: {prov_path}", file=sys.stderr)
        sys.exit(1)

    prov_data = json.loads(prov_path.read_text(encoding="utf-8"))
    records = prov_data.get("runtime_dlls", [])

    def disk_dll_getter(rel_path: str) -> bytes:
        fp = dist_dir / rel_path.replace("/", "\\")
        return fp.read_bytes() if fp.exists() else b""

    verify_provenance_records(records, disk_dll_getter)

    for pub_file in REQUIRED_ROOT_METADATA_FILES:
        fp = root_dir / pub_file.replace("/", "\\")
        if fp.exists():
            text = fp.read_text(encoding="utf-8", errors="ignore")
            abs_matches = check_text_for_absolute_paths(text)
            if abs_matches:
                print(
                    f"[ERROR] Local absolute path leak detected in {pub_file}: {abs_matches}",
                    file=sys.stderr,
                )
                sys.exit(1)

    print(
        f"[SUCCESS] Disk License & Provenance Verification Passed! ({len(manifest_paths)} items verified 1-to-1)"
    )


def verify_zip(zip_path: Path):
    print(f"=== VERIFYING LICENSES INSIDE ZIP: {zip_path} ===")
    if not zip_path.exists():
        print(f"[ERROR] ZIP file does not exist: {zip_path}", file=sys.stderr)
        sys.exit(1)

    try:
        with zipfile.ZipFile(zip_path, "r") as z:
            namelist = z.namelist()
            norm_names = {n.replace("\\", "/"): n for n in namelist}

            manifest_zip_key = None
            for key in norm_names:
                if key.endswith("licenses_manifest.json"):
                    manifest_zip_key = key
                    break

            if not manifest_zip_key:
                print(
                    "[ERROR] licenses_manifest.json missing inside ZIP file.",
                    file=sys.stderr,
                )
                sys.exit(1)

            zip_prefix = manifest_zip_key[: -len("licenses_manifest.json")]

            # Verify all required root metadata files inside ZIP
            for req_file in REQUIRED_ROOT_METADATA_FILES:
                target_key = zip_prefix + req_file
                if target_key not in norm_names:
                    print(
                        f"[ERROR] Required root metadata file missing inside ZIP: {target_key}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

                content_text = z.read(norm_names[target_key]).decode(
                    "utf-8", errors="ignore"
                )
                abs_matches = check_text_for_absolute_paths(content_text)
                if abs_matches:
                    print(
                        f"[ERROR] Local absolute path leak detected in ZIP file {target_key}: {abs_matches}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

            manifest_bytes = z.read(norm_names[manifest_zip_key])
            manifest_data = json.loads(manifest_bytes.decode("utf-8"))
            entries = manifest_data.get("licenses", [])

            if len(entries) == 0:
                print(
                    "[ERROR] licenses_manifest.json inside ZIP contains 0 entries.",
                    file=sys.stderr,
                )
                sys.exit(1)

            manifest_paths = set()
            for entry in entries:
                rel_path = entry.get("path").replace("\\", "/")
                expected_sha = entry.get("sha256")
                manifest_paths.add(rel_path)

                target_key = zip_prefix + rel_path
                if target_key not in norm_names:
                    print(
                        f"[ERROR] Manifest file missing inside ZIP: {target_key}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

                content_bytes = z.read(norm_names[target_key])
                actual_sha = get_bytes_sha256(content_bytes)
                if actual_sha != expected_sha:
                    print(
                        f"[ERROR] SHA-256 mismatch inside ZIP for {target_key}: expected {expected_sha}, got {actual_sha}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

                bad_terms = check_text_for_forbidden_terms(
                    content_bytes.decode("utf-8", errors="ignore")
                )
                if bad_terms:
                    print(
                        f"[ERROR] Forbidden terms {bad_terms} found inside ZIP file {target_key}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

            zip_license_files = set()
            licenses_prefix = zip_prefix + "licenses/"
            for key in norm_names:
                if key.startswith(licenses_prefix) and not key.endswith("/"):
                    rel = key[len(zip_prefix) :]
                    zip_license_files.add(rel)

            unregistered = zip_license_files - manifest_paths
            if unregistered:
                print(
                    f"[ERROR] Unregistered license files found inside ZIP under licenses/: {unregistered}",
                    file=sys.stderr,
                )
                sys.exit(1)

            # Verify VC++ Runtime Provenance inside ZIP
            prov_zip_key = zip_prefix + "runtime_provenance.json"
            prov_bytes = z.read(norm_names[prov_zip_key])
            prov_data = json.loads(prov_bytes.decode("utf-8"))
            records = prov_data.get("runtime_dlls", [])

            def zip_dll_getter(rel_path: str) -> bytes:
                target_key = zip_prefix + rel_path
                return (
                    z.read(norm_names[target_key]) if target_key in norm_names else b""
                )

            verify_provenance_records(records, zip_dll_getter)

            print(
                f"[SUCCESS] ZIP License & Provenance Verification Passed for {zip_path.name}! ({len(manifest_paths)} license items verified 1-to-1)"
            )
    except Exception as e:
        print(f"[ERROR] ZIP verification failed with exception: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Mreminder License & Provenance Verification Tool"
    )
    parser.add_argument("--zip", type=str, help="Path to ZIP package to verify")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent

    if args.zip:
        verify_zip(Path(args.zip).resolve())
    else:
        verify_disk(root_dir)


if __name__ == "__main__":
    main()
