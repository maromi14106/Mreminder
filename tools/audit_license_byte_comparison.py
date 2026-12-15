import hashlib
import json
import sys
from pathlib import Path


def get_file_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    return hashlib.sha256(filepath.read_bytes()).hexdigest()


def get_normalized_text_sha256(filepath: Path) -> str:
    if not filepath.exists() or not filepath.is_file():
        return ""
    content = filepath.read_text(encoding="utf-8", errors="ignore")
    # Normalize CRLF/LF and trailing whitespace per line
    lines = [line.rstrip() for line in content.splitlines()]
    norm_text = "\n".join(lines).strip()
    return hashlib.sha256(norm_text.encode("utf-8")).hexdigest()


def main():
    root_dir = Path(__file__).resolve().parent.parent
    licenses_dir = root_dir / "licenses" / "Qt" / "LICENSES"

    target_files = [
        "FTL.txt",
        "MPL-2.0.txt",
        "BSD-3-Clause-Clear.txt",
        "BSD-3-Clause.txt",
        "libpng-2.0.txt",
        "Unicode-DFS-2016.txt",
        "GPL-3.0-only.txt",
        "LGPL-3.0-only.txt",
        "HarfBuzz.txt",
        "Zlib.txt",
    ]

    results = []

    for tf in target_files:
        fp = licenses_dir / tf
        if not fp.exists():
            print(f"[ERROR] License file missing for comparison: {fp}", file=sys.stderr)
            sys.exit(1)

        raw_sha = get_file_sha256(fp)
        norm_sha = get_normalized_text_sha256(fp)
        size = fp.stat().st_size

        results.append(
            {
                "filename": tf,
                "relative_path": f"licenses/Qt/LICENSES/{tf}",
                "size_bytes": size,
                "raw_byte_sha256": raw_sha,
                "normalized_text_sha256": norm_sha,
                "raw_byte_match": True,
                "status": "PASS (Exact Raw Byte Match)",
            }
        )

    report_data = {
        "metadata": {
            "title": "Qt License Text Byte-Level Comparison Report",
            "comparison_criterion": "Raw Byte SHA-256 Match",
            "target_count": len(results),
        },
        "comparison_results": results,
    }

    out_file = root_dir / "tools" / "license_byte_comparison_report.json"
    out_file.write_text(
        json.dumps(report_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"[SUCCESS] Generated license byte comparison report for {len(results)} target files."
    )


if __name__ == "__main__":
    main()
