import sys
import json
import hashlib
from pathlib import Path


def get_file_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    return hashlib.sha256(filepath.read_bytes()).hexdigest()


def main():
    root_dir = Path(__file__).resolve().parent.parent
    attributions_dir = root_dir / "tools" / "qt_official_attributions"

    if not attributions_dir.exists():
        print(
            f"[ERROR] Official attributions directory missing: {attributions_dir}",
            file=sys.stderr,
        )
        sys.exit(1)

    json_files = sorted([f for f in attributions_dir.rglob("*.json") if f.is_file()])
    if not json_files:
        print(
            f"[ERROR] No official qt_attribution.json files found under {attributions_dir}",
            file=sys.stderr,
        )
        sys.exit(1)

    input_manifest = {}
    components = []

    for jf in json_files:
        rel_path = str(jf.relative_to(root_dir)).replace("\\", "/")
        sha = get_file_sha256(jf)
        if not sha:
            print(
                f"[ERROR] Failed to compute SHA-256 for official input: {jf}",
                file=sys.stderr,
            )
            sys.exit(1)
        input_manifest[rel_path] = sha

        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            data["_source_file"] = rel_path
            components.append(data)
        except Exception as e:
            print(
                f"[ERROR] Failed to parse official attribution JSON {jf}: {e}",
                file=sys.stderr,
            )
            sys.exit(1)

    # 1. Generate qtbase.pro.ast
    qtbase_lines = [
        "// Qt 6.11.1 qtbase Module Third-Party Software Attributions",
        "//",
        "// Automated parsing from official Qt qt_attribution.json files",
        "// Input Directory: tools/qt_official_attributions/qtbase/",
        "// Qt Version: 6.11.1 (Git Tag: v6.11.1)",
        "// Generation Script: tools/generate_qt_attributions.py",
        "//",
        "",
    ]

    # 2. Generate qt_third_party_attributions.txt
    plugin_lines = [
        "# Qt 6.11.1 Third-Party Software Attributions (Submodules & Addons)",
        "#",
        "# Automated parsing from official Qt qt_attribution.json files",
        "# Input Directory: tools/qt_official_attributions/",
        "# Qt Version: 6.11.1 (Git Tag: v6.11.1)",
        "# Generation Script: tools/generate_qt_attributions.py",
        "#",
        "",
    ]

    for comp in components:
        mod = comp.get("QDocModule", "qtbase")
        block = []
        block.append(f"Component: {comp.get('Name')}")
        block.append(f"ID: {comp.get('Id')}")
        block.append(f"QDocModule: {mod}")
        block.append(f"QtUsage: {comp.get('QtUsage')}")
        block.append(f"License: {comp.get('License')}")
        block.append(f"LicenseId: {comp.get('LicenseId')}")
        block.append(f"Version: {comp.get('Version')}")
        block.append(f"Homepage: {comp.get('Homepage')}")
        block.append(f"Copyright:\n{comp.get('Copyright')}")
        block.append("=" * 79)
        block.append("")

        if mod == "qtbase":
            qtbase_lines.extend(block)
        else:
            plugin_lines.extend(block)

    qtbase_out = root_dir / "licenses" / "Qt" / "attributions" / "qtbase.pro.ast"
    plugin_out = (
        root_dir
        / "licenses"
        / "Qt"
        / "attributions"
        / "qt_third_party_attributions.txt"
    )

    qtbase_out.parent.mkdir(parents=True, exist_ok=True)

    qtbase_out.write_text("\n".join(qtbase_lines), encoding="utf-8")
    plugin_out.write_text("\n".join(plugin_lines), encoding="utf-8")

    out1_sha = get_file_sha256(qtbase_out)
    out2_sha = get_file_sha256(plugin_out)

    print(
        f"[SUCCESS] Parsed {len(components)} official attribution files successfully:"
    )
    print(f"  - {qtbase_out.relative_to(root_dir)} (SHA-256: {out1_sha})")
    print(f"  - {plugin_out.relative_to(root_dir)} (SHA-256: {out2_sha})")


if __name__ == "__main__":
    main()
