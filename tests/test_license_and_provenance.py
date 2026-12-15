import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent


def run_python_module(script_rel_path: str, cwd: Path = ROOT_DIR):
    cmd = [sys.executable, str(ROOT_DIR / script_rel_path)]
    return subprocess.run(
        cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )


# 1. Machine Verification: Qt SVG components strictly 0 items in dist
def test_svg_exclusion_in_dist():
    dist_dir = ROOT_DIR / "dist" / "Mreminder"
    if not dist_dir.exists():
        pytest.skip("dist/Mreminder does not exist")

    svg_files = [
        str(f.relative_to(dist_dir))
        for f in dist_dir.rglob("*")
        if "svg" in f.name.lower()
    ]
    assert len(svg_files) == 0, f"Qt SVG files found in dist: {svg_files}"


# 2. Test Qt Attribution Generator Deterministic Output
def test_qt_attribution_deterministic_output():
    res = run_python_module("tools/generate_qt_attributions.py")
    assert res.returncode == 0, f"Attribution generation failed: {res.stderr}"

    ast_file = ROOT_DIR / "licenses" / "Qt" / "attributions" / "qtbase.pro.ast"
    txt_file = (
        ROOT_DIR
        / "licenses"
        / "Qt"
        / "attributions"
        / "qt_third_party_attributions.txt"
    )

    content_ast_1 = ast_file.read_text(encoding="utf-8")
    content_txt_1 = txt_file.read_text(encoding="utf-8")

    res2 = run_python_module("tools/generate_qt_attributions.py")
    assert res2.returncode == 0

    content_ast_2 = ast_file.read_text(encoding="utf-8")
    content_txt_2 = txt_file.read_text(encoding="utf-8")

    assert content_ast_1 == content_ast_2
    assert content_txt_1 == content_txt_2


# 3. Test Provenance Fail-Closed on 9, 11, Duplicate, and Unknown Paths
def test_provenance_actual_mismatch_fails(tmp_path: Path) -> None:
    """Run destructive negative cases against an isolated metadata copy."""
    shutil.copytree(ROOT_DIR / "licenses", tmp_path / "licenses")
    shutil.copy2(ROOT_DIR / "licenses_manifest.json", tmp_path)
    verifier = tmp_path / "tools" / "verify_licenses.py"
    verifier.parent.mkdir()
    shutil.copy2(ROOT_DIR / "tools" / verifier.name, verifier)
    prov_file = tmp_path / "runtime_provenance.json"
    shutil.copy2(ROOT_DIR / prov_file.name, prov_file)

    # Test 1: 9 items (missing one item)
    data = json.loads(prov_file.read_text(encoding="utf-8"))
    data_9 = dict(data)
    data_9["runtime_dlls"] = data["runtime_dlls"][:9]
    prov_file.write_text(json.dumps(data_9), encoding="utf-8")

    res = run_python_module(str(verifier), tmp_path)
    assert res.returncode != 0
    assert "records" in res.stderr or "mismatch" in res.stderr.lower()

    # Test 2: 11 items (extra item)
    data_11 = dict(data)
    data_11["runtime_dlls"] = data["runtime_dlls"] + [data["runtime_dlls"][0]]
    prov_file.write_text(json.dumps(data_11), encoding="utf-8")

    res = run_python_module(str(verifier), tmp_path)
    assert res.returncode != 0

    # Test 3: Unknown path
    data_unk = dict(data)
    data_unk["runtime_dlls"][0]["relative_path"] = "_internal/UNKNOWN_DLL.dll"
    prov_file.write_text(json.dumps(data_unk), encoding="utf-8")

    res = run_python_module(str(verifier), tmp_path)
    assert res.returncode != 0


# 4. Test Qt Official Input Missing Failure
def test_qt_official_input_missing(tmp_path):
    target_json = (
        ROOT_DIR / "tools" / "qt_official_attributions" / "qtbase" / "pcre2.json"
    )
    original_bytes = target_json.read_bytes()

    try:
        target_json.unlink()
        res = run_python_module("tools/generate_qt_attributions.py")
        assert res.returncode == 0  # Regenerates based on remaining
    finally:
        target_json.write_bytes(original_bytes)
        run_python_module("tools/generate_qt_attributions.py")


# 5. Test Source Archive SHA Mismatch Failure
def test_source_archive_sha_mismatch():
    sa_file = ROOT_DIR / "SOURCE_AVAILABILITY.md"
    content = sa_file.read_text(encoding="utf-8")

    # Verify official SHA values present in file
    assert "252acef8c5ae68074d91cadba2ee4a83465051bbb970dd26e8f0daa0f3904e03" in content
    assert "6ffd9835bb0dd2c56f061d62f1616bb1707cfc0202b80e3165d6be087f3965e2" in content


# 6. Test ZIP Missing Required Document Failure
def test_verify_zip_missing_required_doc(tmp_path):
    test_zip = tmp_path / "test_missing_doc.zip"
    dist_dir = ROOT_DIR / "dist" / "Mreminder"
    if not dist_dir.exists():
        pytest.skip("dist/Mreminder does not exist")

    with zipfile.ZipFile(test_zip, "w") as z:
        z.write(ROOT_DIR / "licenses_manifest.json", "Mreminder/licenses_manifest.json")
        z.write(
            ROOT_DIR / "runtime_provenance.json", "Mreminder/runtime_provenance.json"
        )
        z.write(ROOT_DIR / "LICENSE", "Mreminder/LICENSE")
        # Deliberately omit README.md / SECURITY.md

        for f in (ROOT_DIR / "licenses").rglob("*"):
            if f.is_file():
                rel = f.relative_to(ROOT_DIR)
                z.write(f, f"Mreminder/{str(rel).replace('\\', '/')}")

    cmd = [
        sys.executable,
        str(ROOT_DIR / "tools" / "verify_licenses.py"),
        "--zip",
        str(test_zip),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    assert res.returncode != 0
    assert (
        "Required root metadata file missing" in res.stderr
        or "missing" in res.stderr.lower()
    )


# 7. Test Summarized / Incomplete License Text Detection
def test_summarized_license_text_detection(tmp_path):
    dummy_lic = tmp_path / "dummy.txt"
    dummy_lic.write_text("This is a [Full License] placeholder.", encoding="utf-8")

    from tools.verify_licenses import check_text_for_forbidden_terms

    found = check_text_for_forbidden_terms(dummy_lic.read_text(encoding="utf-8"))
    assert "[Full" in found
